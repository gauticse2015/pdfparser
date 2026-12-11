"""pdfparser benchmark metric primitives (split from metrics.py)."""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional

def normalize_text(s: str) -> str:
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    s = s.replace("\x00", " ")
    s = s.replace("\r", "\n")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


# DEC-7: goldens keep the dash printed on the page; scoring treats these as one character.
_DASHES = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d"})


def normalize_cell(s: str) -> str:
    """Aggressive normalize for cell matching."""
    s = normalize_text(s)
    s = s.replace("\n", " ")
    s = re.sub(r"\s+", " ", s)
    # collapse common MuPDF underscore corruption: "TOKEN SIDE L" vs TOKEN_SIDE_L
    s = s.replace(" _", "_").replace("_ ", "_")
    s = s.translate(_DASHES)
    return s.lower().strip()


# A number with an optional currency, sign or accounting parentheses, thousands groups
# separated by a comma or a space, a decimal part, and an optional percent sign.
_NUMBER = re.compile(
    r"^(?P<open>\()?\s*(?P<sign1>[-+])?\s*(?P<cur>[$€£¥])?\s*(?P<sign2>[-+])?\s*"
    r"(?P<int>\d{1,3}(?:[, ]\d{3})+|\d+)(?P<dec>\.\d+)?\s*(?P<pct>%)?\s*(?P<close>\))?$"
)


def normalize_numeric_soft(s: str) -> str:
    """Canonical form of a numeric cell, or "" when the cell isn't a single number.

    Thousands separators (comma or space) are ignored, so `98 452`, `98,452` and `98452`
    match. Units are kept: `100%`, `$100` and `100` are three different values. A comma
    that isn't a thousands separator stops the match, so `1,5` never matches `15`.
    """
    m = _NUMBER.match(normalize_cell(s))
    if not m or bool(m["open"]) != bool(m["close"]):
        return ""
    if m["sign1"] and m["sign2"]:
        return ""
    negative = bool(m["open"]) or (m["sign1"] or m["sign2"]) == "-"
    digits = re.sub(r"[, ]", "", m["int"]) + (m["dec"] or "")
    return f"{m['cur'] or ''}|{'-' if negative else ''}{digits}|{m['pct'] or ''}"


# ─────────────────────────── text metrics ───────────────────────────

def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            ins = cur[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (ca != cb)
            cur.append(min(ins, delete, sub))
        prev = cur
    return prev[-1]


def character_error_rate(ref: str, hyp: str) -> Optional[float]:
    ref_n = normalize_text(ref)
    hyp_n = normalize_text(hyp)
    if not ref_n:
        return None
    dist = levenshtein(ref_n, hyp_n)
    return dist / max(len(ref_n), 1)


def word_error_rate(ref: str, hyp: str) -> Optional[float]:
    ref_w = normalize_text(ref).split()
    hyp_w = normalize_text(hyp).split()
    if not ref_w:
        return None
    # classic WER via edit distance on tokens
    dist = _seq_levenshtein(ref_w, hyp_w)
    return dist / max(len(ref_w), 1)


def _seq_levenshtein(a: list, b: list) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            ins = cur[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (ca != cb)
            cur.append(min(ins, delete, sub))
        prev = cur
    return prev[-1]


def token_set_metrics(text: str, tokens: list[str]) -> dict[str, Any]:
    """Precision/recall/F1 treating must_contain tokens as bag (each token once)."""
    if not tokens:
        return {
            "precision": None,
            "recall": None,
            "f1": None,
            "hit": 0,
            "total": 0,
            "missing": [],
            "skipped": True,
        }
    text_n = text  # substring match on raw-ish text (tokens are designed as exact)
    missing = [t for t in tokens if t not in text_n]
    hit = len(tokens) - len(missing)
    recall = hit / len(tokens)
    # must_contain is a recall protocol (gold tokens ⊂ pred text). Precision is
    # not defined without a predicted token inventory — do not mirror recall.
    precision = None
    f1 = recall  # recall-only protocol; do not invent precision
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "hit": hit,
        "total": len(tokens),
        "missing": missing,
        "skipped": False,
    }


def text_accuracy(pred_text: str, gold: dict) -> dict[str, Any]:
    tokens = gold.get("must_contain") or []
    any_tokens = gold.get("must_contain_any") or []
    ref = gold.get("reference_text")

    tok = token_set_metrics(pred_text, tokens)
    any_hit = None
    any_matched = None
    if any_tokens:
        for t in any_tokens:
            if t in pred_text:
                any_hit = True
                any_matched = t
                break
        if any_hit is None:
            any_hit = False

    cer = character_error_rate(ref, pred_text) if ref else None
    wer = word_error_rate(ref, pred_text) if ref else None
    sim = (1.0 - min(cer, 1.0)) if cer is not None else None

    # composite text score 0-100
    parts = []
    weights = []
    if tok.get("f1") is not None and not tok.get("skipped"):
        parts.append(tok["f1"])
        weights.append(0.5 if ref else 1.0)
    if sim is not None:
        parts.append(sim)
        weights.append(0.5)
    if any_hit is True:
        parts.append(1.0)
        weights.append(0.15)
    elif any_hit is False:
        parts.append(0.0)
        weights.append(0.15)

    if parts and sum(weights) > 0:
        score = 100.0 * sum(p * w for p, w in zip(parts, weights)) / sum(weights)
    else:
        score = None

    return {
        "token": tok,
        "must_contain_any_hit": any_hit,
        "must_contain_any_matched": any_matched,
        "cer": cer,
        "wer": wer,
        "normalized_similarity": sim,
        "score_0_100": score,
        "has_reference_text": bool(ref),
    }

