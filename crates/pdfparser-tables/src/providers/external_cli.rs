//! Full-page render via external CLI tools (PR3 spike).
//!
//! Tries, in order: `pdftoppm` (poppler), `mutool` (mupdf), `gs` (ghostscript).
//! No native library link — optional process isolation. Fail-soft if none present.

use super::render::{PageRenderer, ProviderError, RenderSafety};
use crate::raster::RasterPage;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::OnceLock;
use std::time::{Duration, Instant};

/// Renders a PDF page to grayscale using host CLI tools.
#[derive(Debug, Clone)]
pub struct ExternalCliPageRenderer {
    /// Absolute path to the PDF file.
    pub pdf_path: PathBuf,
    /// Page width in PDF user units (for RasterPage mapping).
    pub page_width: f32,
    /// Page height in PDF user units.
    pub page_height: f32,
    /// Working directory for temp files (defaults to std::env::temp_dir).
    pub temp_dir: PathBuf,
}

impl ExternalCliPageRenderer {
    /// Create a renderer for one PDF path and page size.
    pub fn new(pdf_path: impl Into<PathBuf>, page_width: f32, page_height: f32) -> Self {
        Self {
            pdf_path: pdf_path.into(),
            page_width: page_width.max(1.0),
            page_height: page_height.max(1.0),
            temp_dir: std::env::temp_dir(),
        }
    }

    /// Which tool would be used, if any. Looked up once per process: it used to run
    /// `which` up to three times for every page rendered.
    pub fn detect_tool() -> Option<&'static str> {
        static TOOL: OnceLock<Option<&'static str>> = OnceLock::new();
        *TOOL.get_or_init(|| {
            ["pdftoppm", "mutool", "gs"]
                .into_iter()
                .find(|&tool| which(tool))
        })
    }
}

/// A new, empty directory under `base` for one render (SEC-16).
///
/// Render files used to be named by process id and page index, so two documents
/// rendered at once in one process collided, and the cleanup removed every file whose
/// name started with the prefix, so page 1's cleanup deleted page 10's output. Each
/// render now gets a directory that `create_dir` made for it alone, and the whole
/// directory is removed afterwards.
fn unique_render_dir(base: &Path) -> std::io::Result<PathBuf> {
    static SEQ: AtomicU64 = AtomicU64::new(0);
    loop {
        let n = SEQ.fetch_add(1, Ordering::Relaxed);
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.subsec_nanos())
            .unwrap_or(0);
        let dir = base.join(format!(
            "pdfparser_render_{}_{n}_{nanos}",
            std::process::id()
        ));
        match std::fs::create_dir(&dir) {
            Ok(()) => return Ok(dir),
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    }
}

fn which(bin: &str) -> bool {
    let finder = if cfg!(windows) { "where" } else { "which" };
    Command::new(finder)
        .arg(bin)
        .output()
        .map(|o| o.status.success())
        .unwrap_or(false)
}

impl PageRenderer for ExternalCliPageRenderer {
    fn render_gray(
        &self,
        page_index: u32,
        dpi: u32,
        safety: &RenderSafety,
    ) -> Result<RasterPage, ProviderError> {
        let dpi = dpi.min(safety.max_dpi).max(36);
        let w_in = self.page_width / 72.0;
        let h_in = self.page_height / 72.0;
        if !safety.allows_page(w_in, h_in, dpi) {
            return Err(ProviderError {
                message: format!("page exceeds RenderSafety at dpi={dpi}"),
            });
        }
        if !self.pdf_path.is_file() {
            return Err(ProviderError {
                message: format!("pdf not found: {}", self.pdf_path.display()),
            });
        }
        let tool = ExternalCliPageRenderer::detect_tool().ok_or_else(|| ProviderError {
            message: "no full-page render CLI (install pdftoppm, mutool, or gs)".into(),
        })?;

        let dir = unique_render_dir(&self.temp_dir).map_err(|e| ProviderError {
            message: format!("render dir: {e}"),
        })?;
        let result = render_with_tool(
            tool,
            &self.pdf_path,
            page_index,
            dpi,
            &dir.join("page"),
            safety.timeout_ms,
        )
        .and_then(|png| load_png_as_raster_page(&png, self.page_width, self.page_height));
        // Everything the tool wrote is in this directory, which is ours alone.
        let _ = std::fs::remove_dir_all(&dir);
        result
    }
}

fn run_timed(
    cmd: &mut Command,
    timeout_ms: u64,
) -> Result<std::process::ExitStatus, ProviderError> {
    let mut child = cmd.spawn().map_err(|e| ProviderError {
        message: format!("spawn: {e}"),
    })?;
    let start = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(st)) => return Ok(st),
            Ok(None) if start.elapsed().as_millis() as u64 >= timeout_ms => {
                let _ = child.kill();
                let _ = child.wait();
                return Err(ProviderError {
                    message: format!("render exceeded timeout_ms={timeout_ms}"),
                });
            }
            Ok(None) => std::thread::sleep(Duration::from_millis(20)),
            Err(e) => {
                return Err(ProviderError {
                    message: format!("wait: {e}"),
                });
            }
        }
    }
}

fn render_with_tool(
    tool: &str,
    pdf: &Path,
    page_index: u32,
    dpi: u32,
    prefix: &Path,
    timeout_ms: u64,
) -> Result<PathBuf, ProviderError> {
    let page_1based = page_index + 1;
    match tool {
        "pdftoppm" => {
            let status = run_timed(
                Command::new("pdftoppm")
                    .args([
                        "-gray",
                        "-png",
                        "-r",
                        &dpi.to_string(),
                        "-f",
                        &page_1based.to_string(),
                        "-l",
                        &page_1based.to_string(),
                        "-singlefile",
                    ])
                    .arg(pdf)
                    .arg(prefix),
                timeout_ms,
            )?;
            if !status.success() {
                return Err(ProviderError {
                    message: format!("pdftoppm failed: {status}"),
                });
            }
            let png = prefix.with_extension("png");
            if png.is_file() {
                Ok(png)
            } else {
                Err(ProviderError {
                    message: format!("pdftoppm output missing: {}", png.display()),
                })
            }
        }
        "mutool" => {
            let out = prefix.with_extension("png");
            let status = run_timed(
                Command::new("mutool")
                    .args([
                        "draw",
                        "-F",
                        "png",
                        "-c",
                        "gray",
                        "-r",
                        &dpi.to_string(),
                        "-o",
                    ])
                    .arg(&out)
                    .arg(pdf)
                    .arg(page_1based.to_string()),
                timeout_ms,
            )?;
            if !status.success() || !out.is_file() {
                return Err(ProviderError {
                    message: format!("mutool draw failed: {status}"),
                });
            }
            Ok(out)
        }
        "gs" => {
            let out = prefix.with_extension("png");
            let status = run_timed(
                Command::new("gs")
                    .args([
                        "-dSAFER",
                        "-dBATCH",
                        "-dNOPAUSE",
                        "-sDEVICE=pnggray",
                        &format!("-r{dpi}"),
                        &format!("-dFirstPage={page_1based}"),
                        &format!("-dLastPage={page_1based}"),
                        &format!("-sOutputFile={}", out.display()),
                    ])
                    .arg(pdf),
                timeout_ms,
            )?;
            if !status.success() || !out.is_file() {
                return Err(ProviderError {
                    message: format!("gs failed: {status}"),
                });
            }
            Ok(out)
        }
        other => Err(ProviderError {
            message: format!("unknown tool {other}"),
        }),
    }
}

fn load_png_as_raster_page(
    path: &Path,
    page_width: f32,
    page_height: f32,
) -> Result<RasterPage, ProviderError> {
    let img = image::open(path).map_err(|e| ProviderError {
        message: format!("open png: {e}"),
    })?;
    let gray = img.to_luma8();
    let (w, h) = gray.dimensions();
    if w == 0 || h == 0 {
        return Err(ProviderError {
            message: "empty render".into(),
        });
    }
    Ok(RasterPage {
        width: w as usize,
        height: h as usize,
        pixels: gray.into_raw(),
        scale_x: page_width / w as f32,
        scale_y: page_height / h as f32,
        origin_x: 0.0,
        origin_y: 0.0,
        // PNG row 0 is top; PDF y grows up.
        y_down_pixels: true,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn detect_tool_does_not_panic() {
        let _ = ExternalCliPageRenderer::detect_tool();
    }

    #[test]
    fn missing_pdf_errors() {
        let r = ExternalCliPageRenderer::new("/no/such/file.pdf", 612.0, 792.0);
        let err = r
            .render_gray(0, 72, &RenderSafety::default())
            .expect_err("missing pdf");
        assert!(err.message.contains("not found") || err.message.contains("CLI"));
    }

    /// Live render when a host CLI tool is present (pdftoppm/mutool/gs).
    /// Skips cleanly when none installed — pure-Rust CI stays green.
    #[test]
    fn live_render_soft_gold_when_tool_present() {
        if ExternalCliPageRenderer::detect_tool().is_none() {
            return;
        }
        // Prefer soft-gold real lattice; fall back to synthetic lattice.
        let candidates = [
            "benchmark/corpus/real/35_real_camelot_fuel.pdf",
            "benchmark/corpus/06_table_lattice.pdf",
        ];
        let mut pdf: Option<PathBuf> = None;
        for c in candidates {
            let p = PathBuf::from(c);
            if p.is_file() {
                pdf = Some(p);
                break;
            }
            // tests may run from crate dir
            let alt = PathBuf::from("../..").join(c);
            if alt.is_file() {
                pdf = Some(alt);
                break;
            }
        }
        let Some(pdf) = pdf else {
            return;
        };
        let r = ExternalCliPageRenderer::new(&pdf, 612.0, 792.0);
        let page = r
            .render_gray(0, 72, &RenderSafety::default())
            .expect("pdftoppm/mutool/gs should render soft-gold PDF");
        assert!(page.width > 10 && page.height > 10);
        assert_eq!(page.pixels.len(), page.width * page.height);
        assert!(page.y_down_pixels);
    }

    #[test]
    fn render_dirs_are_unique_across_threads() {
        let base = std::env::temp_dir().join(format!("pdfparser-sec16-{}", std::process::id()));
        std::fs::create_dir_all(&base).unwrap();
        let dirs: Vec<PathBuf> = std::thread::scope(|s| {
            let handles: Vec<_> = (0..8)
                .map(|_| {
                    s.spawn(|| {
                        (0..25)
                            .map(|_| unique_render_dir(&base).unwrap())
                            .collect::<Vec<_>>()
                    })
                })
                .collect();
            handles
                .into_iter()
                .flat_map(|h| h.join().unwrap())
                .collect()
        });
        let distinct: std::collections::HashSet<_> = dirs.iter().collect();
        assert_eq!(distinct.len(), 200);
        std::fs::remove_dir_all(&base).unwrap();
    }

    /// SEC-16: rendering page index 1 used to delete every temp file whose name started
    /// with `pdfparser_render_<pid>_1`, including page 10's.
    #[test]
    fn a_render_leaves_other_files_alone_and_cleans_up() {
        if ExternalCliPageRenderer::detect_tool().is_none() {
            return;
        }
        let pdf = [
            "benchmark/corpus/11_rotated_page.pdf",
            "../../benchmark/corpus/11_rotated_page.pdf",
        ]
        .into_iter()
        .map(PathBuf::from)
        .find(|p| p.is_file());
        let Some(pdf) = pdf else {
            return;
        };
        let base = std::env::temp_dir().join(format!("pdfparser-sec16b-{}", std::process::id()));
        std::fs::create_dir_all(&base).unwrap();
        let other = base.join(format!("pdfparser_render_{}_10.png", std::process::id()));
        std::fs::write(&other, b"another render's output").unwrap();
        let mut r = ExternalCliPageRenderer::new(&pdf, 612.0, 792.0);
        r.temp_dir = base.clone();
        // A two-page file, so the page-index-1 render succeeds and its cleanup runs.
        r.render_gray(1, 72, &RenderSafety::default())
            .expect("render page 2");
        let left: Vec<_> = std::fs::read_dir(&base)
            .unwrap()
            .map(|e| e.unwrap().file_name())
            .collect();
        assert_eq!(left, vec![other.file_name().unwrap().to_owned()]);
        std::fs::remove_dir_all(&base).unwrap();
    }
}
