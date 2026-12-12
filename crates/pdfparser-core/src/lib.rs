//! Core PDF load path: open document, page tree, stream decode under limits.
#![deny(missing_docs)]

mod error;
mod filters;
mod limits;
mod nesting;
mod object_streams;
mod objects;
mod page_tree;

pub use error::{Error, Result};
pub use filters::decode_stream_data;
pub use limits::{hard_max, CachedStream, LimitKind, ResourceGovernor, ResourceLimits};
pub use objects::{extract_objects, DocumentObjects, FormField, ImageObject, LinkAnnotation};
pub use page_tree::{PageInfo, PageResources, PageTree};

use lopdf::{Document as LopdfDocument, Object, ObjectId as LopdfId};
use pdfparser_ir::Rect;
use std::path::Path;
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::Mutex;

/// Opened PDF document (encoded access + page tree).
pub struct PdfDocument {
    inner: Mutex<LopdfDocument>,
    /// Governor.
    pub governor: ResourceGovernor,
    /// Page tree.
    pub pages: PageTree,
    /// Trailer encrypt present.
    pub encrypted: bool,
    /// PDF version.
    pub version: String,
    /// Full-page renders started for this document (SEC-15).
    pages_rendered: AtomicU32,
}

impl PdfDocument {
    /// Open from path. Encrypted files return Error::Encryption (K15).
    pub fn open(path: impl AsRef<Path>, limits: ResourceLimits) -> Result<Self> {
        let data = std::fs::read(path.as_ref()).map_err(Error::Io)?;
        Self::from_bytes(&data, limits)
    }

    /// Open from bytes.
    pub fn from_bytes(data: &[u8], limits: ResourceLimits) -> Result<Self> {
        if data.len() as u64 > limits.max_file_bytes {
            return Err(Error::LimitExceeded {
                kind: LimitKind::FileSize,
            });
        }
        // SEC-9: lopdf recurses without a depth limit; refuse deep nesting first.
        nesting::check_document(data, &limits)?;
        let governor = ResourceGovernor::new(limits);
        let mut doc = LopdfDocument::load_mem(data).map_err(|e| Error::Syntax(e.to_string()))?;

        // Encryption gate (K15): any Encrypt in trailer
        let encrypted = doc
            .trailer
            .get(b"Encrypt")
            .ok()
            .map(|_| true)
            .unwrap_or(false);
        if encrypted {
            return Err(Error::Encryption);
        }
        object_streams::resolve_compressed_objects(&mut doc);

        let version = doc.version.clone();
        let pages = PageTree::from_document(&doc)?;

        Ok(Self {
            inner: Mutex::new(doc),
            governor,
            pages,
            encrypted: false,
            version,
            pages_rendered: AtomicU32::new(0),
        })
    }

    /// Reserve one full-page render, or `false` once `max` renders have been started for
    /// this document (SEC-15). Counted across every call on the document, so separate
    /// per-page calls can't each start fresh.
    pub fn reserve_page_render(&self, max: u32) -> bool {
        let mut used = self.pages_rendered.load(Ordering::SeqCst);
        loop {
            if used >= max {
                return false;
            }
            match self.pages_rendered.compare_exchange(
                used,
                used + 1,
                Ordering::SeqCst,
                Ordering::SeqCst,
            ) {
                Ok(_) => return true,
                Err(actual) => used = actual,
            }
        }
    }

    /// Page count.
    pub fn page_count(&self) -> u32 {
        self.pages.len() as u32
    }

    /// Extract images, URI links, AcroForm fields, and outline titles.
    pub fn objects(&self) -> Result<DocumentObjects> {
        let doc = self
            .inner
            .lock()
            .map_err(|_| Error::Internal("lock".into()))?;
        extract_objects(&doc, &self.pages)
    }

    /// Metadata from Info dict.
    pub fn info_string(&self, key: &[u8]) -> Option<String> {
        let doc = self.inner.lock().ok()?;
        let info = doc.trailer.get(b"Info").ok()?;
        let id = match info {
            Object::Reference(r) => *r,
            _ => return None,
        };
        let dict = doc.get_dictionary(id).ok()?;
        let obj = dict.get(key).ok()?;
        object_to_string(obj)
    }

    /// Decode a content stream for page index (0-based).
    pub fn page_content_bytes(&self, page_index: usize) -> Result<Vec<u8>> {
        let page = self.pages.get(page_index).ok_or(Error::PageOutOfRange {
            index: page_index as u32,
        })?;
        let doc = self
            .inner
            .lock()
            .map_err(|_| Error::Internal("lock".into()))?;
        let mut out = Vec::new();
        collect_contents(&doc, &page.id, &mut out, &self.governor)?;
        Ok(out)
    }

    /// Font resources dict object id for page (merged Resources/Font).
    pub fn page_font_map(&self, page_index: usize) -> Result<Vec<(String, LopdfId)>> {
        let page = self.pages.get(page_index).ok_or(Error::PageOutOfRange {
            index: page_index as u32,
        })?;
        let doc = self
            .inner
            .lock()
            .map_err(|_| Error::Internal("lock".into()))?;
        let mut fonts = Vec::new();
        match &page.resources {
            PageResources::Reference(res_id) => {
                if let Ok(res) = doc.get_dictionary(*res_id) {
                    collect_font_refs(&doc, res, &mut fonts);
                }
            }
            PageResources::Inline(res) => {
                collect_font_refs(&doc, res, &mut fonts);
            }
            PageResources::None => {}
        }
        // Also try page dict Resources
        if fonts.is_empty() {
            if let Ok(page_dict) = doc.get_dictionary(page.id) {
                if let Ok(Object::Dictionary(res)) = page_dict.get(b"Resources") {
                    if let Ok(Object::Dictionary(font_dict)) = res.get(b"Font") {
                        for (name, obj) in font_dict.iter() {
                            let name = String::from_utf8_lossy(name).into_owned();
                            if let Object::Reference(id) = obj {
                                fonts.push((name, *id));
                            }
                        }
                    }
                } else if let Ok(Object::Reference(res_ref)) = page_dict.get(b"Resources") {
                    if let Ok(res) = doc.get_dictionary(*res_ref) {
                        if let Ok(Object::Dictionary(font_dict)) = res.get(b"Font") {
                            for (name, obj) in font_dict.iter() {
                                let name = String::from_utf8_lossy(name).into_owned();
                                if let Object::Reference(id) = obj {
                                    fonts.push((name, *id));
                                }
                            }
                        } else if let Ok(Object::Reference(fr)) = res.get(b"Font") {
                            if let Ok(font_dict) = doc.get_dictionary(*fr) {
                                for (name, obj) in font_dict.iter() {
                                    let name = String::from_utf8_lossy(name).into_owned();
                                    if let Object::Reference(id) = obj {
                                        fonts.push((name, *id));
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        Ok(fonts)
    }

    /// Access raw lopdf document for font loading.
    pub fn with_doc<R>(&self, f: impl FnOnce(&LopdfDocument) -> R) -> Result<R> {
        let doc = self
            .inner
            .lock()
            .map_err(|_| Error::Internal("lock".into()))?;
        Ok(f(&doc))
    }

    /// Decode stream by object id under governor.
    pub fn decode_stream_id(&self, id: LopdfId) -> Result<Vec<u8>> {
        let doc = self
            .inner
            .lock()
            .map_err(|_| Error::Internal("lock".into()))?;
        let mut out = Vec::new();
        append_content_object(&doc, Object::Reference(id), &mut out, &self.governor)?;
        Ok(out)
    }
}

fn collect_font_refs(
    doc: &LopdfDocument,
    res: &lopdf::Dictionary,
    fonts: &mut Vec<(String, LopdfId)>,
) {
    if let Ok(Object::Dictionary(font_dict)) = res.get(b"Font") {
        for (name, obj) in font_dict.iter() {
            let name = String::from_utf8_lossy(name).into_owned();
            if let Object::Reference(id) = obj {
                fonts.push((name, *id));
            }
        }
    } else if let Ok(Object::Reference(fr)) = res.get(b"Font") {
        if let Ok(font_dict) = doc.get_dictionary(*fr) {
            for (name, obj) in font_dict.iter() {
                let name = String::from_utf8_lossy(name).into_owned();
                if let Object::Reference(id) = obj {
                    fonts.push((name, *id));
                }
            }
        }
    }
}

fn object_to_string(obj: &Object) -> Option<String> {
    match obj {
        Object::String(s, _) => Some(String::from_utf8_lossy(s).into_owned()),
        Object::Name(n) => Some(String::from_utf8_lossy(n).into_owned()),
        _ => None,
    }
}

fn collect_contents(
    doc: &LopdfDocument,
    page_id: &LopdfId,
    out: &mut Vec<u8>,
    gov: &ResourceGovernor,
) -> Result<()> {
    let page = doc
        .get_dictionary(*page_id)
        .map_err(|e| Error::Syntax(e.to_string()))?;
    match page.get(b"Contents") {
        Ok(Object::Reference(id)) => {
            append_content_object(doc, Object::Reference(*id), out, gov)?;
        }
        Ok(Object::Array(arr)) => {
            for obj in arr {
                append_content_object(doc, obj.clone(), out, gov)?;
            }
        }
        Ok(Object::Stream(stream)) => {
            let bytes = filters::decode_stream_data(&stream.dict, &stream.content, gov)?;
            append_stream_bytes(out, bytes);
        }
        _ => {}
    }
    Ok(())
}

/// Decode a Contents entry (stream, ref→stream, ref→array of streams, or array).
/// Deepest nesting of arrays and references followed inside one `/Contents` entry.
/// Real files use one or two levels; the limit only stops hostile ones (SEC-2).
const MAX_CONTENTS_DEPTH: usize = 32;

fn append_content_object(
    doc: &LopdfDocument,
    obj: Object,
    out: &mut Vec<u8>,
    gov: &ResourceGovernor,
) -> Result<()> {
    append_content_inner(doc, obj, out, gov, &mut Vec::new(), 0)
}

/// `path` holds the references being expanded, outermost first. A reference already on
/// the path is a cycle and adds nothing new, so it is skipped; the same stream listed
/// twice side by side is not a cycle and is still drawn twice.
fn append_content_inner(
    doc: &LopdfDocument,
    obj: Object,
    out: &mut Vec<u8>,
    gov: &ResourceGovernor,
    path: &mut Vec<LopdfId>,
    depth: usize,
) -> Result<()> {
    if depth > MAX_CONTENTS_DEPTH {
        return Err(Error::Syntax("/Contents nested too deeply".into()));
    }
    match obj {
        Object::Stream(stream) => {
            let bytes = filters::decode_stream_data(&stream.dict, &stream.content, gov)?;
            append_stream_bytes(out, bytes);
        }
        Object::Reference(id) => {
            if path.contains(&id) {
                return Ok(());
            }
            let resolved = doc
                .get_object(id)
                .map_err(|e| Error::Syntax(e.to_string()))?
                .clone();
            path.push(id);
            // Contents may be an indirect array of content streams.
            let r = match resolved {
                Object::Array(arr) => arr.into_iter().try_for_each(|item| {
                    append_content_inner(doc, item, out, gov, path, depth + 1)
                }),
                other => append_content_inner(doc, other, out, gov, path, depth + 1),
            };
            path.pop();
            r?;
        }
        Object::Array(arr) => {
            for item in arr {
                append_content_inner(doc, item, out, gov, path, depth + 1)?;
            }
        }
        other => {
            return Err(Error::Syntax(format!(
                "expected stream, got {}",
                object_kind(&other)
            )));
        }
    }
    Ok(())
}

/// Append one decoded content stream, with a newline between streams so a token
/// can't run from one stream into the next.
///
/// SEC-14: the first stream is moved in rather than copied, and the separator goes
/// before later streams rather than after each one. Pushing it after a moved, exactly
/// sized buffer reallocated and copied the whole page: 100 MB of content held 300 MB.
fn append_stream_bytes(out: &mut Vec<u8>, bytes: Vec<u8>) {
    if out.is_empty() {
        *out = bytes;
    } else {
        out.reserve(bytes.len() + 1);
        out.push(b'\n');
        out.extend_from_slice(&bytes);
    }
}

fn object_kind(obj: &Object) -> &'static str {
    match obj {
        Object::Null => "null",
        Object::Boolean(_) => "bool",
        Object::Integer(_) => "int",
        Object::Real(_) => "real",
        Object::Name(_) => "name",
        Object::String(_, _) => "string",
        Object::Array(_) => "array",
        Object::Dictionary(_) => "dictionary",
        Object::Stream(_) => "stream",
        Object::Reference(_) => "reference",
    }
}

/// Convert lopdf rectangle array to Rect.
pub fn rect_from_object(obj: &Object) -> Option<Rect> {
    let arr = match obj {
        Object::Array(a) => a,
        _ => return None,
    };
    if arr.len() < 4 {
        return None;
    }
    let nums: Vec<f32> = arr
        .iter()
        .take(4)
        .filter_map(|o| match o {
            Object::Integer(i) => Some(*i as f32),
            Object::Real(r) => Some(*r),
            _ => None,
        })
        .collect();
    if nums.len() < 4 {
        return None;
    }
    Some(Rect {
        x0: nums[0].min(nums[2]),
        y0: nums[1].min(nums[3]),
        x1: nums[0].max(nums[2]),
        y1: nums[1].max(nums[3]),
    })
}

#[cfg(test)]
mod render_budget_tests {
    use super::*;

    fn one_page_pdf() -> Vec<u8> {
        let objs = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>",
        ];
        let mut out = b"%PDF-1.4\n".to_vec();
        let mut offsets = Vec::new();
        for (i, body) in objs.iter().enumerate() {
            offsets.push(out.len());
            out.extend_from_slice(format!("{} 0 obj\n{body}\nendobj\n", i + 1).as_bytes());
        }
        let xref = out.len();
        out.extend_from_slice(b"xref\n0 4\n0000000000 65535 f \n");
        for off in offsets {
            out.extend_from_slice(format!("{off:010} 00000 n \n").as_bytes());
        }
        out.extend_from_slice(
            format!("trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n").as_bytes(),
        );
        out
    }

    #[test]
    fn page_renders_stop_at_the_document_cap() {
        // SEC-15: max_pages_rendered was never applied.
        let doc = PdfDocument::from_bytes(&one_page_pdf(), ResourceLimits::default()).unwrap();
        let granted = (0..10).filter(|_| doc.reserve_page_render(3)).count();
        assert_eq!(granted, 3);
        assert!(!doc.reserve_page_render(3));
        // Shared across threads, still exactly the cap.
        let doc = PdfDocument::from_bytes(&one_page_pdf(), ResourceLimits::default()).unwrap();
        let granted: usize = std::thread::scope(|s| {
            let hs: Vec<_> = (0..8)
                .map(|_| s.spawn(|| (0..20).filter(|_| doc.reserve_page_render(50)).count()))
                .collect();
            hs.into_iter().map(|h| h.join().unwrap()).sum()
        });
        assert_eq!(granted, 50);
    }
}
