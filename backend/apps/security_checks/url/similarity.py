"""Domain similarity and typosquatting detector (Levenshtein + Jaro-Winkler)."""

from __future__ import annotations

import re
from typing import Any, Sequence

from apps.recruiters.services.consistency import registrable_root
from apps.security_checks.url.lexical import decompose_url

PROTECTED_BRAND_DOMAINS: tuple[str, ...] = (
    "amazon.com",
    "google.com",
    "microsoft.com",
    "accenture.com",
    "infosys.com",
    "tcs.com",
    "deloitte.com",
    "apple.com",
    "meta.com",
    "linkedin.com",
    "paypal.com",
    "ibm.com",
)

ROLE_SUFFIX_RE = re.compile(r"-(careers|jobs|hr|hiring|recruit|recruiting|talent|portal)$", re.IGNORECASE)
LEET_TRANSLATION = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t"})


def levenshtein_distance(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        curr = [i]
        for j, ch_b in enumerate(b, start=1):
            cost = 0 if ch_a == ch_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def jaro_winkler_similarity(a: str, b: str) -> float:
    """Compute Jaro-Winkler string similarity in [0.0, 1.0]."""
    if a == b:
        return 1.0
    len_a, len_b = len(a), len(b)
    if len_a == 0 or len_b == 0:
        return 0.0

    match_dist = max(0, max(len_a, len_b) // 2 - 1)
    a_matches = [False] * len_a
    b_matches = [False] * len_b
    matches = 0

    for i in range(len_a):
        start = max(0, i - match_dist)
        end = min(i + match_dist + 1, len_b)
        for j in range(start, end):
            if not b_matches[j] and a[i] == b[j]:
                a_matches[i] = True
                b_matches[j] = True
                matches += 1
                break

    if matches == 0:
        return 0.0

    transpositions = 0
    k = 0
    for i in range(len_a):
        if not a_matches[i]:
            continue
        while not b_matches[k]:
            k += 1
        if a[i] != b[k]:
            transpositions += 1
        k += 1

    jaro = (matches / len_a + matches / len_b + (matches - transpositions / 2.0) / matches) / 3.0
    prefix = 0
    for ch_a, ch_b in zip(a[:4], b[:4]):
        if ch_a == ch_b:
            prefix += 1
        else:
            break
    return round(jaro + prefix * 0.1 * (1.0 - jaro), 4)


def _brand_stem(domain: str) -> str:
    root = registrable_root(domain)
    label = root.split(".", 1)[0] if root else ""
    stripped = ROLE_SUFFIX_RE.sub("", label)
    return stripped.translate(LEET_TRANSLATION)


def detect_typosquatting(
    raw_url: str | None,
    expected_domain: str | None = "",
    protected_domains: Sequence[str] = PROTECTED_BRAND_DOMAINS,
) -> dict[str, Any]:
    """Detect lookalike/typosquatted domains via Levenshtein and Jaro-Winkler metrics."""
    lex = decompose_url(raw_url)
    candidate_root = registrable_root(lex["host"])
    if not candidate_root:
        return {
            "candidate_domain": "",
            "typosquat_detected": False,
            "matched_brand_domain": "",
            "levenshtein_distance": None,
            "jaro_winkler": 0.0,
            "flags": [],
            "risk_penalty": 0.0,
        }

    targets = list(protected_domains)
    if expected_domain:
        exp_root = registrable_root(expected_domain)
        if exp_root and exp_root not in targets:
            targets.insert(0, exp_root)

    if candidate_root in targets:
        return {
            "candidate_domain": candidate_root,
            "typosquat_detected": False,
            "matched_brand_domain": candidate_root,
            "levenshtein_distance": 0,
            "jaro_winkler": 1.0,
            "flags": [],
            "risk_penalty": 0.0,
        }

    cand_label = candidate_root.split(".", 1)[0]
    cand_stem = _brand_stem(candidate_root)

    best_target = ""
    best_jw = 0.0
    best_lev = 999
    detected = False

    for target in targets:
        target_label = target.split(".", 1)[0]
        lev_full = levenshtein_distance(candidate_root, target)
        lev_stem = levenshtein_distance(cand_stem, target_label)
        jw_full = jaro_winkler_similarity(candidate_root, target)
        jw_stem = jaro_winkler_similarity(cand_stem, target_label)

        jw = max(jw_full, jw_stem)
        lev = min(lev_full, lev_stem)

        is_hit = (
            (lev_stem == 0 and candidate_root != target)
            or (lev_full <= 2 and len(target) >= 6)
            or (lev_stem <= 2 and len(target_label) >= 5 and jw_stem >= 0.85)
            or (jaro_winkler_similarity(cand_label, target_label) >= 0.90)
        )
        if is_hit and jw >= best_jw:
            detected = True
            best_target = target
            best_jw = jw
            best_lev = lev

    flags = ["TYPOSQUATTING_LOOKALIKE_DOMAIN"] if detected else []
    return {
        "candidate_domain": candidate_root,
        "typosquat_detected": detected,
        "matched_brand_domain": best_target,
        "levenshtein_distance": best_lev if detected else None,
        "jaro_winkler": best_jw if detected else 0.0,
        "flags": flags,
        "risk_penalty": 40.0 if detected else 0.0,
    }
