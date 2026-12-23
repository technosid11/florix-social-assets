"""
Role 2 (Social SEO Strategist) + Role 3 (Conversion Copywriter).

Crafts platform-native, search-optimized copy for:
  - LinkedIn (authority & formulation trust)
  - Facebook Pages (relatable hook, community question, routine education)
  - Instagram (curiosity gap above the fold, save-worthy bullets, clean hashtags)
  - TikTok (punchy hook + caption + matching 15s short-form video script)

Strictly uses "Florix" (never "Florix Store") and only verified product facts.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

FLORIX_SITE_URL = "https://www.florix.com.np/"

HOOK_STYLES = ["question", "contrast", "routine_tip", "ingredient_spotlight"]

PLATFORM_PROMPTS = {
    "facebook": "Which step in your daily routine do you never skip? Share below.",
    "instagram": "Save this post for your next routine refresh.",
    "linkedin": "How do you prioritize formulation clarity when choosing everyday essentials?",
    "tiktok": "Save this for your next beauty shelf upgrade.",
}


def sanitize_brand(text: str) -> str:
    return re.sub(r"\bFlorix\s+Store\b", "Florix", text, flags=re.IGNORECASE)


def pick_hook_style(date_str: str, insights: dict[str, Any] | None = None) -> str:
    preferred = (insights or {}).get("top_hook_style")
    if preferred in HOOK_STYLES:
        return preferred
    try:
        day_num = dt.date.fromisoformat(date_str).toordinal()
    except ValueError:
        day_num = 0
    return HOOK_STYLES[day_num % len(HOOK_STYLES)]


def _build_hook(campaign: dict[str, Any], platform: str, style: str) -> str:
    short_hook = campaign["topic"].split(" - ")[-1].strip()
    product = campaign["product_name"]
    category = campaign["category"].lower()

    if style == "question":
        return f"{short_hook} — here is a closer look at why {product} stands out in everyday {category} routines."
    if style == "contrast":
        return f"Simple beats complicated: {short_hook} with {product}."
    if style == "routine_tip":
        return f"Daily {category} tip: {short_hook}. Here is how {product} fits seamlessly into your routine."
    return f"Inside the formula: what makes {product} a thoughtful pick for everyday {category} care?"


def build_platform_package(
    campaign: dict[str, Any],
    queue_item: dict[str, Any] | None,
    platform: str,
    date_str: str,
    insights: dict[str, Any] | None = None,
) -> dict[str, str]:
    product = campaign["product_name"]
    category = campaign["category"]
    facts_list = [str(f).strip() for f in campaign.get("official_facts", []) if str(f).strip()][:4]
    facts_block = "\n".join(f"• {f}" for f in facts_list)

    tags_key = {
        "linkedin": "hashtags_li",
        "facebook": "hashtags_fb",
        "instagram": "hashtags_ig",
        "tiktok": "hashtags_tt",
    }[platform]
    default_tags = f"#Florix #FlorixNepal #{category.replace(' ', '').replace('&', 'And')}Nepal #BeautyRoutineNepal"
    tags = (queue_item or {}).get(tags_key, default_tags)

    style = pick_hook_style(date_str, insights)
    hook = _build_hook(campaign, platform, style)
    prompt_line = PLATFORM_PROMPTS[platform]

    if platform == "linkedin":
        caption = (
            f"{hook}\n\n"
            f"Featured today at Florix: {product}.\n\n"
            f"{facts_block}\n\n"
            f"{prompt_line}\n\n"
            f"Explore curated beauty and personal care essentials online at {FLORIX_SITE_URL}\n\n"
            f"{tags}"
        )
    elif platform == "facebook":
        caption = (
            f"{hook}\n\n"
            f"Meet {product}:\n\n"
            f"{facts_block}\n\n"
            f"{prompt_line}\n\n"
            f"Explore curated authentic brands online at Florix: {FLORIX_SITE_URL}\n\n"
            f"{tags}"
        )
    elif platform == "instagram":
        short_headline = campaign["topic"].split(" - ")[-1].strip()
        caption = (
            f"{short_headline} ✨\n"
            f"{product} — built for everyday {category.lower()} care.\n\n"
            f"{facts_block}\n\n"
            f"{prompt_line}\n"
            f"Shop curated beauty essentials at {FLORIX_SITE_URL}\n\n"
            f"{tags}"
        )
    else:
        short_headline = campaign["topic"].split(" - ")[-1].strip()
        caption = (
            f"{short_headline} — {product}\n\n"
            f"{facts_block}\n\n"
            f"{prompt_line}\n"
            f"Explore at Florix: {FLORIX_SITE_URL}\n\n"
            f"{tags}"
        )

    caption = sanitize_brand(caption)
    alt_text = sanitize_brand(f"{product} — Florix Nepal {category} routine guide with key ingredients and usage steps")
    return {
        "caption": caption,
        "title": sanitize_brand(f"{product} | Florix Nepal"),
        "description": sanitize_brand(facts_list[0] if facts_list else f"Explore curated {category.lower()} essentials at Florix."),
        "alt_text": alt_text,
        "hook_style": style,
    }


def build_tiktok_script(date_str: str, item: dict[str, Any]) -> str:
    facts = item.get("official_facts", [])
    fact1 = facts[0] if len(facts) > 0 else ""
    fact2 = facts[1] if len(facts) > 1 else ""
    return (
        f"# Florix TikTok Short-Form Script — {date_str}\n\n"
        f"- **Product:** {item['product_name']} ({item['brand']} — {item['category']})\n"
        f"- **Music Vibe (Commercial Library):** {item.get('tiktok_music_mood', 'Soft upbeat editorial beauty track (95–110 BPM)')}\n\n"
        f"## Storyboard (15 seconds)\n"
        f"1. **0–3s (Scroll-Stop Hook):** Close-up bottle reveal with on-screen text: *\"{item['headline_line1']} {item['headline_line2']}\"*\n"
        f"2. **3–8s (Key Facts):** Quick texture/label cut. VO/Text: *{fact1}*\n"
        f"3. **8–12s (How to Use):** Show routine steps cleanly on screen. VO/Text: *{fact2}*\n"
        f"4. **12–15s (CTA):** Show Florix website card — *\"Explore curated authentic beauty at {FLORIX_SITE_URL}\"*\n"
    )
