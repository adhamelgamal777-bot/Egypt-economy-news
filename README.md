# ALM · Egypt Economy & Banking News Monitor

A free, self-updating dashboard of the most important news about the Egyptian economy and banking sector, in Arabic and English, from reliable sources only.

## How it works

1. **Collect** (`collector/collect.py`, runs every hour on GitHub Actions): searches Google News for ~44 English and Arabic queries (central bank, pound, IMF, inflation, banks, debt, Suez Canal, remittances, EGX…) covering the last 24 hours, plus a few direct RSS feeds.
2. **Filter**: keeps only stories from the whitelist of reliable sources in `collector/config.py` (official bodies, Reuters, Bloomberg, Enterprise, Al Mal, Al Borsa, Asharq Business, Ahram, …), that mention Egypt and an economic topic.
3. **Rank**: each story gets an importance score (0–100) from topic weight, big-event words, source trust, and how many outlets cover the same event (duplicates are grouped).
4. **Rumors & expectations**: unconfirmed reports from the last 3 days (social media posts from Reddit, social-media fact-checkers, insider leaks, analyst forecasts, plans under study, rumors and official denials) go to a separate page with a plausibility score (0–100) and the reasons behind it.
5. **Publish**: results are written to `docs/data/` and served by GitHub Pages at the dashboard (`docs/index.html`). A daily archive keeps the top 60 stories of each Cairo day.

## Customise

Everything is in `collector/config.py`: add or remove sources and their trust weight, search queries, topic keywords and weights, and excluded words. Commit the change and the next hourly run uses it.

## Manual refresh

GitHub → **Actions** → **Update news** → **Run workflow**.

## Cost

Free: public GitHub repository, GitHub Actions, and GitHub Pages. No API keys.
