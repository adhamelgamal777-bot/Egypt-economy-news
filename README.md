# ALM · Egypt Economy & Banking News Monitor

A free, self-updating dashboard of the most important news about the Egyptian economy and banking sector, in Arabic and English, from reliable sources only.

## How it works

1. **Collect** (`collector/collect.py`, using Bing News search feeds and publishers' own RSS feeds, which give the real article link, runs twice an hour on GitHub Actions): searches Google News for ~44 English and Arabic queries (central bank, pound, IMF, inflation, banks, debt, Suez Canal, remittances, EGX…) covering the last 24 hours, plus a few direct RSS feeds.
2. **Filter**: keeps only stories from the whitelist of reliable sources in `collector/config.py` (official bodies, Reuters, Bloomberg, Enterprise, Al Mal, Al Borsa, Asharq Business, Ahram, …), that mention Egypt and an economic topic.
3. **Rank**: each story gets an importance score (0–100) from topic weight, big-event words, source trust, and how many outlets cover the same event (duplicates are grouped).
4. **Rumors & expectations**: unconfirmed reports from the last 3 days (social media posts from Reddit, social-media fact-checkers, insider leaks, analyst forecasts, plans under study, rumors and official denials) go to a separate page with a plausibility score (0–100) and the reasons behind it.
5. **Publish**: results are written to `docs/data/` and served by GitHub Pages at the dashboard (`docs/index.html`). A daily archive keeps the top 60 stories of each Cairo day.

6. **Presentations**: the Presentations tab builds two PowerPoint decks from the latest data at the press of a button: the ALCO pack and the Global economy presentation (see `alco/README.md`). World data comes from `collector/global_data.py`.

## Freshness guarantee

Every story is checked by `collector/verify.py` before it can appear: the date in its link and the publish date on the article page itself must be within the last 48 hours. Stories whose real date can't be confirmed are dropped. (Google News was dropped because it hides the real article link and sometimes labels old articles as new.)

## Sections

- **Egypt news** – main ranked list (Arabic + English), with daily archive.
- **US economy** and **Gulf economy** – the most important outside news for Egypt (`collector/regions.py`).
- **Rumors & expectations** – unconfirmed reports with a plausibility score.
- **Impact on Egypt** – a rule-based analysis sheet: for each channel (US rates, dollar and yields, US inflation, tariffs, oil prices, Gulf investment, Gulf jobs and remittances) it reads the last 3 days of headlines, decides whether the signal is supportive or a source of pressure for Egypt, and explains why.

Ranking: "Important + newest" (default) halves a story's importance every 24 hours, so a big story stays on top for a day while newer stories rise. You can also sort by newest or by importance only. Every story shows when it was published and when the automatic update added it.

## Customise

Everything is in `collector/config.py`: add or remove sources and their trust weight, search queries, topic keywords and weights, and excluded words. Commit the change and the next hourly run uses it.

## Manual refresh

GitHub → **Actions** → **Update news** → **Run workflow**.

## Cost

Free: public GitHub repository, GitHub Actions, and GitHub Pages. No API keys.
