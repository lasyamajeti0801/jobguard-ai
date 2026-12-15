"""Duplicate recruiter and sockpuppet cluster detector."""

from __future__ import annotations

import re
from typing import Any
import uuid

from apps.recruiters.models import RecruiterProfile

NON_DIGIT_RE = re.compile(r"\D+")
WORD_RE = re.compile(r"[a-z0-9]+")


def normalize_phone(phone: str | None) -> str:
    """Extract normalized numeric phone digits (ignoring formatting)."""
    digits = NON_DIGIT_RE.sub("", phone or "")
    return digits if len(digits) >= 7 else ""


def _token_jaccard(text_a: str, text_b: str) -> float:
    tokens_a = set(WORD_RE.findall(text_a.lower()))
    tokens_b = set(WORD_RE.findall(text_b.lower()))
    if len(tokens_a) < 5 or len(tokens_b) < 5:
        return 0.0
    union = tokens_a | tokens_b
    return len(tokens_a & tokens_b) / len(union) if union else 0.0


def detect_duplicate_recruiters(profile: RecruiterProfile) -> dict[str, Any]:
    """Identify sockpuppet/duplicate recruiter accounts and assign a shared cluster UUID."""
    my_phone = normalize_phone(profile.phone_number)
    my_linkedin = (profile.linkedin_url or "").strip().lower().rstrip("/")
    my_bio = (profile.company.bio if profile.company else "") or ""

    peers = RecruiterProfile.objects.select_related("company").exclude(id=profile.id)
    matched: list[RecruiterProfile] = []
    reasons: set[str] = set()

    for peer in peers:
        peer_matched = False
        if my_phone and my_phone == normalize_phone(peer.phone_number):
            reasons.add("SHARED_PHONE_NUMBER")
            peer_matched = True
        peer_linkedin = (peer.linkedin_url or "").strip().lower().rstrip("/")
        if my_linkedin and my_linkedin == peer_linkedin:
            reasons.add("SHARED_LINKEDIN_URL")
            peer_matched = True
        peer_bio = (peer.company.bio if peer.company else "") or ""
        if my_bio and peer_bio and _token_jaccard(my_bio, peer_bio) >= 0.85:
            reasons.add("NEAR_DUPLICATE_COMPANY_BIO")
            peer_matched = True
        if peer_matched:
            matched.append(peer)

    if not matched:
        return {
            "is_duplicate": False,
            "duplicate_cluster_id": str(profile.duplicate_cluster_id) if profile.duplicate_cluster_id else None,
            "matched_profile_ids": [],
            "reasons": [],
            "risk_penalty": 0.0,
        }

    existing_clusters = [p.duplicate_cluster_id for p in matched if p.duplicate_cluster_id]
    cluster_id = profile.duplicate_cluster_id or (existing_clusters[0] if existing_clusters else uuid.uuid4())

    if profile.duplicate_cluster_id != cluster_id:
        profile.duplicate_cluster_id = cluster_id
        profile.save(update_fields=["duplicate_cluster_id"])

    for peer in matched:
        if peer.duplicate_cluster_id != cluster_id:
            peer.duplicate_cluster_id = cluster_id
            peer.save(update_fields=["duplicate_cluster_id"])

    return {
        "is_duplicate": True,
        "duplicate_cluster_id": str(cluster_id),
        "matched_profile_ids": [str(p.id) for p in matched],
        "reasons": sorted(reasons),
        "risk_penalty": 30.0,
    }
