"""
Role 1: Product Strategist & Catalog Curator.

Selects today's hero product with:
  - Live API check first (https://www.florix.com.np/api/products)
  - Zero repeats across state/post-history.json (including test posts)
  - Category rotation (avoids repeating yesterday's category when alternatives exist)
  - Brand diversity across Florix's 29 listed brands
  - Feedback loop from analytics/insights.json (prioritizes high-performing categories when available)
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

FLORIX_API_URL = "https://www.florix.com.np/api/products"

LISTED_BRANDS = {
    "Australis Cosmetics", "Bare Anatomy", "Bio Balance", "BPerfect Cosmetics",
    "CeraVe", "Cetaphil", "Cetaphil Baby", "Character Paris", "Chemist at Play",
    "Daily Life Forever52", "Deconstruct", "Dot & Key", "Fixderma",
    "Florix Botanicals", "Future Makeup", "Himalaya", "Lakme", "Livon",
    "Lotus Herbals", "Make Up Studio", "Mamaearth", "Minimalist",
    "Moira Cosmetics", "Olay", "Pilgrim", "Plum", "The Derma Co",
    "Urban Care", "UV Doux",
}

ALLOWED_CATEGORIES = {"Skin Care", "Make Up", "Hair Care", "Bath & Body", "Tools & Accessories"}


def fetch_live_api_products(timeout_s: int = 10) -> list[dict[str, Any]]:
    try:
        req = urllib.request.Request(FLORIX_API_URL, headers={"User-Agent": "florix-marketing-team/1.0"})
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and isinstance(data.get("products"), list):
                return data["products"]
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass
    return []


def select_next_product(
    queue: list[dict[str, Any]],
    history: dict[str, Any],
    insights: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    posts = history.get("posts", [])
    posted_topics = {str(p.get("topic", "")).strip().lower() for p in posts}
    posted_products = {str(p.get("topic", "")).split(" - ")[0].strip().lower() for p in posts}
    posted_brands_recent = [str(p.get("brand", "")).strip().lower() for p in posts[-6:]]
    last_category = str(posts[-1].get("category", "")).strip() if posts else ""

    candidates: list[dict[str, Any]] = []
    for item in queue:
        topic_l = str(item.get("topic", "")).strip().lower()
        name_l = str(item.get("product_name", "")).strip().lower()
        if topic_l in posted_topics or name_l in posted_products:
            continue
        if item.get("brand") not in LISTED_BRANDS:
            continue
        if item.get("category") not in ALLOWED_CATEGORIES:
            continue
        candidates.append(item)

    if not candidates:
        return None

    preferred_categories = set((insights or {}).get("top_categories", []))

    def score(item: dict[str, Any]) -> tuple[int, int, int]:
        cat_fresh = 1 if item.get("category") != last_category else 0
        brand_fresh = 1 if item.get("brand", "").strip().lower() not in posted_brands_recent else 0
        cat_perf = 1 if item.get("category") in preferred_categories else 0
        return (cat_fresh, brand_fresh, cat_perf)

    # Preserve queue order as tiebreaker
    ranked = sorted(enumerate(candidates), key=lambda pair: (score(pair[1]), -pair[0]), reverse=True)
    return ranked[0][1]
