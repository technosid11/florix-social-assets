# Florix Automated Marketing Team Playbook

Every daily cloud run executes a **6-role automated marketing pipeline** inside GitHub Actions before sending a post to **Zapier (`Florix Cloud Daily Publisher`)**.

## Team Roster & Responsibilities

| # | Role | Module | What It Optimizes |
| --- | --- | --- | --- |
| 1 | **Product Strategist & Catalog Curator** | `scripts/team/strategist.py` | Checks `florix.com.np/api/products` first, prevents repeats, rotates categories & Florix's 29 listed brands, prioritizes under-represented or top-performing categories from `analytics/insights.json`. |
| 2 | **Social SEO Strategist** | `scripts/team/seo_copywriter.py` | Adds searchable beauty keywords, rotating hook formulas (`question`, `contrast`, `routine_tip`, `ingredient_spotlight`), descriptive `alt_text`, and long-tail Nepal hashtags. |
| 3 | **Conversion Copywriter** | `scripts/team/seo_copywriter.py` | Writes distinct, platform-native copy for LinkedIn, Facebook, Instagram, and TikTok + generates a matching 15-second TikTok video storyboard (`tiktok-scripts/`). |
| 4 | **Art Director & Creative Engineer** | `scripts/team/art_director.py` | Rotates 5 sunlit editorial studio palettes (`sage`, `blush`, `ivory`, `lavender`, `peach`) so no two consecutive days repeat the same visual mood, while enforcing official `florix-logo.jpg`, `florix-app-header.png` (product-only 3D iPhone screen), and mobile-first typography. |
| 5 | **QA, Compliance & Brand Guardian** | `scripts/team/qa_guardian.py` | **Hard gatekeeper before publishing:** blocks `"Florix Store"`, unverified prices/discounts/promo codes/medical claims, missing `https://www.florix.com.np/` CTA, images `< 1344px` wide or `> 4MB`, and duplicate posts for the same date + platform. |
| 6 | **Performance Analyst & Growth Optimizer** | `scripts/team/analyst.py` | Runs weekly via `.github/workflows/florix-weekly-analytics.yml` (Sunday `8:00 PM NPT`). Generates `analytics/weekly-report.md` and updates `analytics/insights.json` to steer Strategist & Copywriter toward winning categories and hooks. |

## Daily Cloud Flow
```text
Strategist -> Art Director -> SEO & Copywriter -> QA Guardian (Gate) -> Zapier Publisher -> Post Log & Analyst
```

## Feeding Real Engagement Metrics Back In
To let the Analyst rank winning hook styles and categories by real performance, add rows to `analytics/metrics.json`:
```json
{
  "entries": [
    {
      "date": "2026-12-24",
      "platform": "Facebook Pages",
      "category": "Hair Care",
      "hook_style": "question",
      "likes": 42,
      "comments": 8,
      "shares": 5,
      "saves": 14
    }
  ]
}
```
The Analyst weights engagement as `likes + 2*comments + 3*shares + 3*saves` and automatically updates `analytics/insights.json` for future daily runs.
