"""
Role 6: Performance Analyst & Growth Optimizer.

Reads state/post-history.json (and optional analytics/metrics.json when
engagement insights are logged from Facebook/Instagram/LinkedIn/TikTok) to:
  - Generate analytics/weekly-report.md
  - Update analytics/insights.json so Strategist & Copywriter favor winning
    categories, hook styles, and visual palettes automatically.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
STATE_FILE = REPO_ROOT / "state" / "post-history.json"
ANALYTICS_DIR = REPO_ROOT / "analytics"
METRICS_FILE = ANALYTICS_DIR / "metrics.json"
INSIGHTS_FILE = ANALYTICS_DIR / "insights.json"
REPORT_FILE = ANALYTICS_DIR / "weekly-report.md"


def load_insights() -> dict[str, Any]:
    if INSIGHTS_FILE.exists():
        try:
            return json.loads(INSIGHTS_FILE.read_text(encoding="utf-8-sig"))
        except ValueError:
            pass
    return {"top_categories": [], "top_hook_style": None, "updated_at": None}


def generate_report() -> dict[str, Any]:
    history = json.loads(STATE_FILE.read_text(encoding="utf-8-sig"))
    live_posts = [p for p in history.get("posts", []) if not p.get("is_test", False)]

    by_platform = collections.Counter(p.get("platform", "Unknown") for p in live_posts)
    by_category = collections.Counter(p.get("category", "Unknown") for p in live_posts)
    by_brand = collections.Counter(p.get("brand", "Unknown") for p in live_posts)
    by_date = collections.defaultdict(set)
    for p in live_posts:
        by_date[p.get("date", "Unknown")].add(p.get("platform", "Unknown"))

    # Under-represented categories help Strategist keep feed balanced
    all_cats = ["Skin Care", "Make Up", "Hair Care", "Bath & Body", "Tools & Accessories"]
    under_rep = sorted(all_cats, key=lambda c: by_category.get(c, 0))[:2]

    # Incorporate real engagement metrics if present in analytics/metrics.json
    top_hook = None
    top_cats = under_rep
    if METRICS_FILE.exists():
        try:
            metrics = json.loads(METRICS_FILE.read_text(encoding="utf-8-sig")).get("entries", [])
            if metrics:
                hook_scores: dict[str, list[float]] = collections.defaultdict(list)
                cat_scores: dict[str, list[float]] = collections.defaultdict(list)
                for m in metrics:
                    eng = float(m.get("likes", 0)) + 2 * float(m.get("comments", 0)) + 3 * float(m.get("shares", 0)) + 3 * float(m.get("saves", 0))
                    if m.get("hook_style"):
                        hook_scores[m["hook_style"]].append(eng)
                    if m.get("category"):
                        cat_scores[m["category"]].append(eng)
                if hook_scores:
                    top_hook = max(hook_scores, key=lambda k: sum(hook_scores[k]) / len(hook_scores[k]))
                if cat_scores:
                    top_cats = [k for k, _ in sorted(cat_scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]), reverse=True)[:2]]
        except ValueError:
            pass

    now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    insights = {
        "updated_at": now_str,
        "total_live_posts": len(live_posts),
        "unique_campaign_days": len(by_date),
        "top_categories": top_cats,
        "top_hook_style": top_hook,
        "underrepresented_categories": under_rep,
    }
    ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)
    INSIGHTS_FILE.write_text(json.dumps(insights, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Florix Marketing Team — Weekly Performance Report",
        f"_Generated: {now_str}_",
        "",
        f"- **Total Live Posts:** {len(live_posts)}",
        f"- **Unique Campaign Days:** {len(by_date)}",
        f"- **Recommended Focus Categories:** {', '.join(top_cats)}",
        f"- **Top Hook Style:** {top_hook or 'Auto-rotating (add metrics.json to optimize by engagement)'}",
        "",
        "## Posts by Platform",
        "| Platform | Live Posts |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in by_platform.most_common()],
        "",
        "## Category Balance",
        "| Category | Live Posts |",
        "| --- | ---: |",
        *[f"| {c} | {by_category.get(c, 0)} |" for c in all_cats],
        "",
        "## Brand Coverage",
        "| Brand | Live Posts |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in by_brand.most_common()],
        "",
        "## Recent Campaign Days (Platform Coverage)",
        "| Date | Platforms Posted |",
        "| --- | --- |",
        *[f"| {d} | {', '.join(sorted(plats))} |" for d, plats in sorted(by_date.items(), reverse=True)[:10]],
        "",
    ]
    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")
    return insights


if __name__ == "__main__":
    out = generate_report()
    print(json.dumps(out, indent=2))
