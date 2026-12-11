//! Resolve compressed objects through the cross-reference table.
//!
//! A multi-revision PDF can hold the same object id in several object streams.
//! Only the xref says which one is current (ISO 32000-1 7.5.8). `lopdf` 0.34
//! merges all object streams and keeps the first copy it sees, so it can return
//! an old revision: a superseded `/Pages` node loses pages, for example.
use lopdf::xref::XrefEntry;
use lopdf::{Document, Object, ObjectStream};
use std::collections::BTreeMap;

/// Replace each compressed object with the copy its xref entry points to.
///
/// Fail-soft: an unusable container leaves what `lopdf` loaded for those ids.
pub(crate) fn resolve_compressed_objects(doc: &mut Document) {
    let mut ids_by_container: BTreeMap<u32, Vec<u32>> = BTreeMap::new();
    for (&id, entry) in &doc.reference_table.entries {
        if let XrefEntry::Compressed { container, .. } = entry {
            ids_by_container.entry(*container).or_default().push(id);
        }
    }
    for (container, ids) in ids_by_container {
        let Some(Object::Stream(stream)) = doc.objects.get(&(container, 0)) else {
            continue;
        };
        let mut stream = stream.clone();
        let Ok(mut parsed) = ObjectStream::new(&mut stream) else {
            continue;
        };
        for id in ids {
            // Compressed objects always have generation 0 (7.5.7).
            if let Some(object) = parsed.objects.remove(&(id, 0)) {
                doc.objects.insert((id, 0), object);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::{PdfDocument, ResourceLimits};

    const STALE: &str = "<< /Type /Pages /Kids [3 0 R] /Count 1 >>";
    const CURRENT: &str = "<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>";
    /// Object id both object streams contain.
    const PAGES_ID: u32 = 2;

    fn object_stream(id: u32, body: &str, out: &mut Vec<u8>) -> usize {
        let header = format!("{PAGES_ID} 0 ");
        let content = format!("{header}{body}");
        let offset = out.len();
        out.extend_from_slice(
            format!(
                "{id} 0 obj\n<< /Type /ObjStm /N 1 /First {} /Length {} >>\nstream\n{content}\nendstream\nendobj\n",
                header.len(),
                content.len()
            )
            .as_bytes(),
        );
        offset
    }

    /// Two object streams hold object 2; the xref says `current_in` is current.
    fn two_revision_pdf(body_10: &str, body_11: &str, current_in: u32) -> Vec<u8> {
        let mut out = b"%PDF-1.5\n".to_vec();
        let plain = |id: u32, body: &str, out: &mut Vec<u8>| {
            let offset = out.len();
            out.extend_from_slice(format!("{id} 0 obj\n{body}\nendobj\n").as_bytes());
            (id, offset)
        };
        const PAGE: &str = "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] >>";
        let catalog = plain(1, "<< /Type /Catalog /Pages 2 0 R >>", &mut out);
        let page_a = plain(3, PAGE, &mut out);
        let page_b = plain(4, PAGE, &mut out);
        let stream_10 = (10, object_stream(10, body_10, &mut out));
        let stream_11 = (11, object_stream(11, body_11, &mut out));

        // Xref stream with /W [1 4 2]: type, offset or container, generation or index.
        let xref_offset = out.len();
        let mut rows = [[0u8; 7]; 13];
        let normal = [
            catalog,
            page_a,
            page_b,
            stream_10,
            stream_11,
            (12, xref_offset),
        ];
        for (id, offset) in normal {
            let be = (offset as u32).to_be_bytes();
            rows[id as usize] = [1, be[0], be[1], be[2], be[3], 0, 0];
        }
        let be = current_in.to_be_bytes();
        rows[PAGES_ID as usize] = [2, be[0], be[1], be[2], be[3], 0, 0];
        let table = rows.concat();
        out.extend_from_slice(
            format!(
                "12 0 obj\n<< /Type /XRef /Size 13 /W [1 4 2] /Root 1 0 R /Length {} >>\nstream\n",
                table.len()
            )
            .as_bytes(),
        );
        out.extend_from_slice(&table);
        out.extend_from_slice(
            format!("\nendstream\nendobj\nstartxref\n{xref_offset}\n%%EOF\n").as_bytes(),
        );
        out
    }

    fn page_count(bytes: &[u8]) -> u32 {
        PdfDocument::from_bytes(bytes, ResourceLimits::default())
            .unwrap()
            .page_count()
    }

    #[test]
    fn xref_selects_current_copy_in_higher_container() {
        assert_eq!(page_count(&two_revision_pdf(STALE, CURRENT, 11)), 2);
    }

    #[test]
    fn xref_selects_current_copy_in_lower_container() {
        assert_eq!(page_count(&two_revision_pdf(CURRENT, STALE, 10)), 2);
    }

    #[test]
    fn real_multi_revision_pdf_keeps_every_page() {
        // Two revisions of this file disagree on the page tree: the current has
        // 52 pages (with a cover page), the old one 51. MuPDF and pypdf say 52.
        let path = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../benchmark/corpus/real/41_real_nist_withdrawn_notice.pdf"
        );
        assert_eq!(page_count(&std::fs::read(path).unwrap()), 52);
    }
}
