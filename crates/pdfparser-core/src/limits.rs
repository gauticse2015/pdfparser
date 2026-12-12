//! Resource governor and limits.
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};

/// Limit kinds (structured).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LimitKind {
    /// File size.
    FileSize,
    /// Expanded stream bytes.
    ExpandedBytes,
    /// Single stream expansion.
    StreamExpansion,
    /// Operations.
    Operations,
    /// Nesting depth.
    NestingDepth,
    /// Other.
    Other,
}

/// Compile-time hard maxima.
pub mod hard_max {
    /// Max file bytes (512 MiB).
    pub const MAX_FILE_BYTES: u64 = 512 * 1024 * 1024;
    /// Max total expanded.
    pub const MAX_TOTAL_EXPANDED: u64 = 1024 * 1024 * 1024;
    /// Max single stream expansion ratio.
    pub const MAX_EXPAND_RATIO: u64 = 1000;
    /// Max ops per page.
    pub const MAX_PAGE_OPS: u64 = 10_000_000;
    /// Max page-tree / outline / q-Q graphics-state nesting (shared with
    /// [`super::ResourceLimits::max_nesting_depth`]).
    pub const MAX_NESTING_DEPTH: u32 = 64;
    /// Output below which a stream's compression ratio isn't checked (SEC-17). Real
    /// content can compress far beyond `max_expand_ratio`: 2 KB of a repeated show
    /// operator inflates to 1.4 MB (669:1). Below this size only the document's total
    /// budget applies; above it, the ratio still stops bombs early.
    pub const RATIO_CHECK_FLOOR_BYTES: u64 = 16 * 1024 * 1024;
    /// Max pages in one document's page tree (SEC-8). Far above real documents; it
    /// bounds a hostile tree even before the visited set does.
    pub const MAX_PAGES: usize = 1_000_000;
}

/// Configurable limits (clamped to hard_max).
#[derive(Debug, Clone)]
pub struct ResourceLimits {
    /// Max input file size.
    pub max_file_bytes: u64,
    /// Max total expanded stream bytes (process budget for this document).
    pub max_total_expanded_bytes: u64,
    /// Max expansion ratio per stream.
    pub max_expand_ratio: u64,
    /// Max content operators per page.
    pub max_page_ops: u64,
    /// Max page-tree / outline / q-Q graphics-state nesting.
    pub max_nesting_depth: u32,
}

impl Default for ResourceLimits {
    fn default() -> Self {
        Self {
            max_file_bytes: 128 * 1024 * 1024,
            max_total_expanded_bytes: 256 * 1024 * 1024,
            max_expand_ratio: 200,
            max_page_ops: 2_000_000,
            max_nesting_depth: hard_max::MAX_NESTING_DEPTH,
        }
    }
}

impl ResourceLimits {
    /// Clamp to hard maxima.
    pub fn clamped(mut self) -> Self {
        self.max_file_bytes = self.max_file_bytes.min(hard_max::MAX_FILE_BYTES);
        self.max_total_expanded_bytes = self
            .max_total_expanded_bytes
            .min(hard_max::MAX_TOTAL_EXPANDED);
        self.max_expand_ratio = self.max_expand_ratio.min(hard_max::MAX_EXPAND_RATIO);
        self.max_page_ops = self.max_page_ops.min(hard_max::MAX_PAGE_OPS);
        self.max_nesting_depth = self.max_nesting_depth.min(hard_max::MAX_NESTING_DEPTH);
        self
    }
}

/// A shared stream decoded once per document (SEC-19).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CachedStream {
    /// Decoded bytes.
    Decoded(Arc<[u8]>),
    /// Nothing usable.
    Missing,
    /// Refused by the document's resource budget.
    OverBudget,
}

/// Process-wide-ish budget for one document open.
#[derive(Debug)]
pub struct ResourceGovernor {
    /// Limits.
    pub limits: ResourceLimits,
    expanded: AtomicU64,
    /// Streams shared across pages, such as a font's ToUnicode CMap, decoded once.
    shared: Mutex<HashMap<(u32, u16), CachedStream>>,
}

impl ResourceGovernor {
    /// Create with clamped limits.
    pub fn new(limits: ResourceLimits) -> Self {
        Self {
            limits: limits.clamped(),
            expanded: AtomicU64::new(0),
            shared: Mutex::new(HashMap::new()),
        }
    }

    /// Charge expanded bytes; error if over budget.
    pub fn charge_expanded(&self, n: u64) -> Result<(), crate::Error> {
        loop {
            let prev = self.expanded.load(Ordering::SeqCst);
            let next = prev.saturating_add(n);
            if next > self.limits.max_total_expanded_bytes {
                return Err(crate::Error::LimitExceeded {
                    kind: LimitKind::ExpandedBytes,
                });
            }
            if self
                .expanded
                .compare_exchange(prev, next, Ordering::SeqCst, Ordering::SeqCst)
                .is_ok()
            {
                return Ok(());
            }
        }
    }

    /// The cached result for the stream `id`, decoding it with `decode` the first time.
    ///
    /// SEC-19: fonts are loaded per page, so a CMap shared by 300 pages was decoded and
    /// charged 300 times, and later pages lost their ToUnicode when the budget ran out.
    /// Now it is decoded and charged once. A refusal is cached too, so a bomb is
    /// inflated once per document rather than on every page and pass.
    pub fn shared_stream(
        &self,
        id: (u32, u16),
        decode: impl FnOnce() -> CachedStream,
    ) -> CachedStream {
        if let Some(hit) = self.shared.lock().ok().and_then(|m| m.get(&id).cloned()) {
            return hit;
        }
        let value = decode();
        if let Ok(mut m) = self.shared.lock() {
            m.insert(id, value.clone());
        }
        value
    }

    /// Expanded bytes still allowed for this document.
    pub fn remaining_expanded(&self) -> u64 {
        self.limits
            .max_total_expanded_bytes
            .saturating_sub(self.expanded.load(Ordering::SeqCst))
    }

    /// Check single-stream expansion ratio.
    pub fn check_expand_ratio(&self, encoded: u64, decoded: u64) -> Result<(), crate::Error> {
        if encoded == 0 || decoded <= hard_max::RATIO_CHECK_FLOOR_BYTES {
            return Ok(());
        }
        if decoded / encoded.max(1) > self.limits.max_expand_ratio {
            return Err(crate::Error::LimitExceeded {
                kind: LimitKind::StreamExpansion,
            });
        }
        Ok(())
    }
}
