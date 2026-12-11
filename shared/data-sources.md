# Data sources

Use the live connector first. Fall back to an export the person uploads only when the connector isn't available or doesn't cover the data. Always state the source and date range next to every number you report.

| Need | Live source (first choice) | Fallback |
|---|---|---|
| Keywords, volumes, difficulty, rankings | SE Ranking | SE Ranking CSV export |
| SERP features and top-ranking URLs | SE Ranking | Screenshot or pasted SERP |
| Competitors and backlinks | SE Ranking | SE Ranking export |
| AI search visibility (mentions, citations) | SE Ranking | Manual prompt checks, recorded with date and engine |
| Site audit / crawl issues | Siteguru, SE Ranking site audit | Crawl export (CSV) |
| Search Console clicks, impressions, queries, indexing | SEO Gets | GSC export |
| GA4 sessions, conversions, traffic sources | SEO Gets | GA4 export |
| Page speed and Core Web Vitals | GTmetrix | PageSpeed Insights result |
| Google Ads, Microsoft Clarity, other Google data | Composio | Platform export |
| Client profile, tasks | ClickUp | Ask the person |

## Rules

- **No source, no number.** If a figure isn't in a connector result or an upload, write `[DATA REQUIRED]` and say where it would come from.
- **Name the date range.** "Clicks fell 32%" is only useful as "Clicks fell 32% (SEO Gets, 1-30 Nov vs 1-31 Oct 2026)".
- **Say when a connector fails.** If a call errors or returns nothing, tell the person which one and continue with what you have; don't silently switch sources.
