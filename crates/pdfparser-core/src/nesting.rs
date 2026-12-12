//! Nesting check before the PDF is parsed (SEC-9).
//!
//! `lopdf` parses arrays and dictionaries recursively, with no depth limit, while it
//! loads the file. A few thousand nested `[` overflow the stack, which aborts the
//! process; no `Result` or `catch_unwind` can stop that. So before handing the bytes to
//! `lopdf`, this scans them for bracket depth and refuses the document if any object
//! nests deeper than [`MAX_OBJECT_NESTING`].
//!
//! `lopdf` also parses the objects inside object streams (`/Type /ObjStm`) during the
//! load, so those are decoded here with the crate's own filters, under a resource
//! governor, and scanned too. A decompression bomb in an object stream therefore hits
//! the expansion budget here instead of being inflated without limit by `lopdf`.
//!
//! The scan skips literal strings (with escapes and nested parentheses), hex strings,
//! comments and stream data, so brackets inside them don't count.
use crate::error::{Error, Result};
use crate::filters::decode_stream_data;
use crate::limits::{LimitKind, ResourceGovernor, ResourceLimits};
use lopdf::{Dictionary, Object};

/// Deepest array or dictionary nesting accepted in one object. Real files nest a few
/// levels. `lopdf` overflows a 2 MiB thread stack at about 250 levels in a debug build
/// (about 1,000 in release), so 128 leaves room for callers on small stacks.
pub const MAX_OBJECT_NESTING: usize = 128;

/// Refuse `data` if any object nests deeper than [`MAX_OBJECT_NESTING`], counting the
/// objects inside object streams.
pub(crate) fn check_document(data: &[u8], limits: &ResourceLimits) -> Result<()> {
    let gov = ResourceGovernor::new(limits.clone());
    let mut scanner = Scanner::default();
    let mut obj_start = 0;
    let mut i = 0;
    while i < data.len() {
        if scanner.at_token_boundary() {
            if keyword_at(data, i, b"stream") && stream_eol(data, i + 6).is_some() {
                let body = stream_eol(data, i + 6).unwrap_or(i + 6);
                let end = find(data, body, b"endstream").unwrap_or(data.len());
                let dict = &data[obj_start..i];
                if contains(dict, b"/ObjStm") {
                    scan_object_stream(dict, &data[body..end], &gov)?;
                }
                scanner = Scanner::default();
                i = (end + b"endstream".len()).min(data.len());
                continue;
            }
            if keyword_at(data, i, b"endobj") {
                scanner = Scanner::default();
                i += b"endobj".len();
                obj_start = i;
                continue;
            }
            if keyword_at(data, i, b"obj") {
                i += b"obj".len();
                obj_start = i;
                continue;
            }
        }
        scanner.feed(data[i])?;
        i += 1;
    }
    Ok(())
}

/// Decode an object stream as `lopdf` will, and scan the objects in it.
fn scan_object_stream(dict_text: &[u8], encoded: &[u8], gov: &ResourceGovernor) -> Result<()> {
    let dict = filter_dict(dict_text);
    let decoded = match decode_stream_data(&dict, encoded, gov) {
        Ok(d) => d,
        // Over budget: refuse, rather than let lopdf inflate it without a limit.
        Err(e @ Error::LimitExceeded { .. }) => return Err(e),
        // Undecodable here: lopdf can't decode it either, so it has no objects to parse.
        Err(_) => return Ok(()),
    };
    let mut scanner = Scanner::default();
    for &b in &decoded {
        scanner.feed(b)?;
    }
    Ok(())
}

/// `/Filter` and `/DecodeParms` from a stream dictionary's text, as a `Dictionary`.
fn filter_dict(text: &[u8]) -> Dictionary {
    let mut dict = Dictionary::new();
    if let Some(at) = find(text, 0, b"/Filter") {
        let rest = skip_ws(text, at + b"/Filter".len());
        let names = match text.get(rest) {
            Some(b'[') => {
                let end = find(text, rest, b"]").unwrap_or(text.len());
                names_in(&text[rest..end])
            }
            Some(b'/') => names_in(&text[rest..]).into_iter().take(1).collect(),
            _ => Vec::new(),
        };
        let arr = names.into_iter().map(Object::Name).collect::<Vec<_>>();
        dict.set("Filter", Object::Array(arr));
    }
    if find(text, 0, b"/DecodeParms").is_some() {
        let mut parms = Dictionary::new();
        for key in ["Predictor", "Columns", "Colors", "BitsPerComponent"] {
            if let Some(v) = int_after(text, key.as_bytes()) {
                parms.set(key, Object::Integer(v));
            }
        }
        dict.set("DecodeParms", Object::Dictionary(parms));
    }
    dict
}

fn names_in(text: &[u8]) -> Vec<Vec<u8>> {
    let mut out = Vec::new();
    let mut i = 0;
    while let Some(at) = find(text, i, b"/") {
        let start = at + 1;
        let end = (start..text.len())
            .find(|&j| is_delimiter(text[j]) || text[j].is_ascii_whitespace())
            .unwrap_or(text.len());
        out.push(text[start..end].to_vec());
        i = end;
    }
    out
}

fn int_after(text: &[u8], key: &[u8]) -> Option<i64> {
    let mut name = b"/".to_vec();
    name.extend_from_slice(key);
    let at = find(text, 0, &name)? + name.len();
    let start = skip_ws(text, at);
    let end = (start..text.len())
        .find(|&j| !(text[j].is_ascii_digit() || (j == start && text[j] == b'-')))
        .unwrap_or(text.len());
    std::str::from_utf8(&text[start..end]).ok()?.parse().ok()
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
enum State {
    #[default]
    Normal,
    Comment,
    Literal,
    LiteralEscape,
    Hex,
}

/// Bracket depth over a byte stream, outside strings and comments.
#[derive(Debug, Default)]
struct Scanner {
    state: State,
    depth: usize,
    /// Open parentheses inside a literal string.
    parens: usize,
    /// A `<` was seen: the next byte decides between `<<` and a hex string.
    pending_lt: bool,
    /// A `>` was seen: the next byte decides whether it closes a dictionary.
    pending_gt: bool,
}

impl Scanner {
    /// Outside any token, where a keyword can start.
    fn at_token_boundary(&self) -> bool {
        self.state == State::Normal && !self.pending_lt && !self.pending_gt
    }

    fn feed(&mut self, b: u8) -> Result<()> {
        match self.state {
            State::Comment => {
                if b == b'\r' || b == b'\n' {
                    self.state = State::Normal;
                }
            }
            State::Literal => match b {
                b'\\' => self.state = State::LiteralEscape,
                b'(' => self.parens += 1,
                b')' => {
                    self.parens -= 1;
                    if self.parens == 0 {
                        self.state = State::Normal;
                    }
                }
                _ => {}
            },
            State::LiteralEscape => self.state = State::Literal,
            State::Hex => {
                if b == b'>' {
                    self.state = State::Normal;
                }
            }
            State::Normal => {
                if self.pending_lt {
                    self.pending_lt = false;
                    if b == b'<' {
                        return self.open();
                    }
                    self.state = State::Hex;
                    return self.feed(b);
                }
                if self.pending_gt {
                    self.pending_gt = false;
                    if b == b'>' {
                        self.depth = self.depth.saturating_sub(1);
                        return Ok(());
                    }
                }
                match b {
                    b'%' => self.state = State::Comment,
                    b'(' => {
                        self.state = State::Literal;
                        self.parens = 1;
                    }
                    b'<' => self.pending_lt = true,
                    b'>' => self.pending_gt = true,
                    b'[' => return self.open(),
                    b']' => self.depth = self.depth.saturating_sub(1),
                    _ => {}
                }
            }
        }
        Ok(())
    }

    fn open(&mut self) -> Result<()> {
        self.depth += 1;
        if self.depth > MAX_OBJECT_NESTING {
            return Err(Error::LimitExceeded {
                kind: LimitKind::NestingDepth,
            });
        }
        Ok(())
    }
}

fn is_delimiter(b: u8) -> bool {
    matches!(
        b,
        b'(' | b')' | b'<' | b'>' | b'[' | b']' | b'{' | b'}' | b'/' | b'%'
    )
}

/// `word` at `i`, as a whole token.
fn keyword_at(data: &[u8], i: usize, word: &[u8]) -> bool {
    if !data[i..].starts_with(word) {
        return false;
    }
    let before_ok = i == 0 || data[i - 1].is_ascii_whitespace() || is_delimiter(data[i - 1]);
    let after = i + word.len();
    let after_ok =
        after >= data.len() || data[after].is_ascii_whitespace() || is_delimiter(data[after]);
    before_ok && after_ok
}

/// Where stream data starts: after the end-of-line that must follow `stream`.
fn stream_eol(data: &[u8], i: usize) -> Option<usize> {
    match (data.get(i), data.get(i + 1)) {
        (Some(b'\r'), Some(b'\n')) => Some(i + 2),
        (Some(b'\n'), _) | (Some(b'\r'), _) => Some(i + 1),
        _ => None,
    }
}

fn skip_ws(data: &[u8], mut i: usize) -> usize {
    while i < data.len() && data[i].is_ascii_whitespace() {
        i += 1;
    }
    i
}

fn find(data: &[u8], from: usize, needle: &[u8]) -> Option<usize> {
    if from >= data.len() {
        return None;
    }
    data[from..]
        .windows(needle.len())
        .position(|w| w == needle)
        .map(|p| p + from)
}

fn contains(data: &[u8], needle: &[u8]) -> bool {
    find(data, 0, needle).is_some()
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::write::ZlibEncoder;
    use flate2::Compression;
    use std::io::Write;

    fn check(data: &[u8]) -> Result<()> {
        check_document(data, &ResourceLimits::default())
    }

    fn refused(r: Result<()>) -> bool {
        matches!(
            r,
            Err(Error::LimitExceeded {
                kind: LimitKind::NestingDepth
            })
        )
    }

    fn obj(body: &str) -> Vec<u8> {
        format!("%PDF-1.4\n1 0 obj\n{body}\nendobj\n").into_bytes()
    }

    #[test]
    fn deep_arrays_and_dicts_are_refused() {
        let deep = MAX_OBJECT_NESTING + 1;
        assert!(refused(check(&obj(&"[".repeat(deep)))));
        assert!(refused(check(&obj(&"<</A ".repeat(deep)))));
        let ok = MAX_OBJECT_NESTING;
        let arr = format!("{}{}", "[".repeat(ok), "]".repeat(ok));
        assert!(check(&obj(&arr)).is_ok());
    }

    #[test]
    fn brackets_in_strings_comments_and_streams_dont_count() {
        let many = "[".repeat(MAX_OBJECT_NESTING * 2);
        assert!(check(&obj(&format!("({many})"))).is_ok());
        assert!(check(&obj(&format!("(a \\( {many} \\) (nested {many}) b)"))).is_ok());
        assert!(check(&obj(&format!("% {many}\n[1 2]"))).is_ok());
        assert!(check(&obj("<0A1B2C> <</K <ABCD>>>")).is_ok());
        let stream = format!("<< /Length 10 >>\nstream\n{many}\nendstream");
        assert!(check(&obj(&stream)).is_ok());
    }

    #[test]
    fn depth_resets_between_objects() {
        // Each object is balanced and under the limit on its own.
        let one = format!("{}{}", "[".repeat(100), "]".repeat(100));
        let mut pdf = Vec::new();
        for i in 0..5 {
            pdf.extend(format!("{i} 0 obj\n{one}\nendobj\n").bytes());
        }
        assert!(check(&pdf).is_ok());
        // Unbalanced junk in one object doesn't carry into the next.
        let junk = "[".repeat(100);
        let pdf = format!("1 0 obj\n{junk}\nendobj\n2 0 obj\n{junk}\nendobj\n");
        assert!(check(pdf.as_bytes()).is_ok());
    }

    #[test]
    fn deep_nesting_inside_an_object_stream_is_refused() {
        let mut z = ZlibEncoder::new(Vec::new(), Compression::default());
        z.write_all(b"5 0 ").unwrap();
        z.write_all("[".repeat(MAX_OBJECT_NESTING + 1).as_bytes())
            .unwrap();
        let packed = z.finish().unwrap();
        let mut pdf = format!(
            "%PDF-1.5\n4 0 obj\n<< /Type /ObjStm /N 1 /First 4 /Filter /FlateDecode /Length {} >>\nstream\n",
            packed.len()
        )
        .into_bytes();
        pdf.extend_from_slice(&packed);
        pdf.extend_from_slice(b"\nendstream\nendobj\n");
        assert!(refused(check(&pdf)));
    }
}
