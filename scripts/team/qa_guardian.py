"""
Role 5: QA, Compliance & Brand Guardian (Automated Gatekeeper).

Hard-blocks publishing if a campaign violates Florix brand accuracy,
safety, quality, or deduplication rules.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from PIL import Image

FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"\bflorix\s+store\b", "Brand name violation: use 'Florix', never 'Florix Store'."),
    (r"\b(rs\.?|npr|usd|\$)\s*\d+", "Unverified price detected in copy."),
    (r"\b\d+%\s*(off|discount|cashback)\b", "Unverified discount claim detected in copy."),
    (r"\b(promo\s*code|coupon\s*code|limited\s*time\s*offer|buy\s*1\s*get\s*1|flash\s*sale)\b", "Unverified promotion/urgency claim detected."),
    (r"\b(cures?|treats?\s+disease|permanently\s+removes?|100%\s+guaranteed|miracle\s+cure)\b", "Unsupported medical or guaranteed result claim detected."),
]

ALLOWED_IMAGE_PREFIX = "https://raw.githubusercontent.com/technosid11/florix-social-assets/"
MAX_IMAGE_BYTES = 4 * 1024 * 1024  # Facebook Pages 4 MB limit
MIN_IMAGE_WIDTH = 1344


def audit_copy(caption: str, title: str = "", description: str = "") -> list[str]:
    issues: list[str] = []
    combined = f"{caption}\n{title}\n{description}"
    if not caption.strip():
        issues.append("Caption is empty.")
    if "https://www.florix.com.np" not in caption.lower():
        issues.append("Caption is missing CTA URL https://www.florix.com.np/.")
    for pattern, message in FORBIDDEN_PATTERNS:
        if re.search(pattern, combined, flags=re.IGNORECASE):
            issues.append(message)
    if len(caption) > 2200:
        issues.append(f"Caption length ({len(caption)}) exceeds Instagram 2200-char limit.")
    return issues


def audit_image_file(path: Path) -> list[str]:
    issues: list[str] = []
    if not path.exists():
        return [f"Image file missing: {path}"]
    size = path.stat().st_size
    if size > MAX_IMAGE_BYTES:
        issues.append(f"Image size {size} bytes exceeds 4 MB Facebook limit.")
    with Image.open(path) as img:
        w, h = img.size
        if w < MIN_IMAGE_WIDTH:
            issues.append(f"Image width {w}px is below required >= {MIN_IMAGE_WIDTH}px HD standard.")
        if h < w:
            issues.append(f"Image aspect ratio ({w}x{h}) should be portrait or square for mobile feeds.")
    return issues


def audit_payload(payload: dict[str, Any], history: dict[str, Any], platform_label: str) -> list[str]:
    issues = audit_copy(
        str(payload.get("caption", "")),
        str(payload.get("title", "")),
        str(payload.get("description", "")),
    )
    img_url = str(payload.get("image_url", ""))
    if not img_url.startswith(ALLOWED_IMAGE_PREFIX):
        issues.append(f"Disallowed image_url prefix: {img_url}")
    date_str = str(payload.get("date", ""))
    if any(
        p.get("date") == date_str and p.get("platform") == platform_label and not p.get("is_test", False)
        for p in history.get("posts", [])
    ):
        issues.append(f"Duplicate non-test post already exists for {platform_label} on {date_str}.")
    return issues
