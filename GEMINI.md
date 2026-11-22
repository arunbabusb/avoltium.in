# Avoltium (avoltium.in): guide for AI assistants

Owner: Arun Babu (Hosur, India), mechanical engineer, non-coder. Explain in plain
English with short steps. He approves changes by merging pull requests.

## What this repo does
Python scripts, run by GitHub Actions, that write and maintain the WordPress site
avoltium.in (Newspaper theme) through the WordPress REST API:
- `generate_article.py` daily engineering/hydrogen/AI article (Gemini), topics in
  `pvw_topics.py`, `eng_topics.py`, `ai_topics.py`, `ai_courses.py`
- `publish_briefing.py` weekly news briefings (pumps/valves/water, AI)
- `publish_news.py` hydrogen news
- `image_audit.py`, `cover_cards.py`, `image_sourcing.py` featured pictures
  (free licensed photos with credit, else a cover card; never charts)
- `editorial_provenance.py`, `article_sources.py` sources box under each article
- `legal_pages.py` policy pages; `build_menu.py`, `recategorise.py` menu/categories

## Rules
1. Never put passwords, keys or tokens in code. Secrets live in GitHub secrets
   (WP_URL, WP_USERNAME, WP_APP_PASSWORD, GEMINI_API_KEY, PEXELS_API_KEY, PIXABAY_API_KEY).
2. Scripts that change the live site must default to a dry run; `--execute` applies.
   Save a backup of anything replaced.
3. Do not invent facts, figures, standards or quotes. Cite sources.
4. Free tools only (no paid plugins or services). No blue in documents.
5. Do not name the company Newtrace anywhere.
6. Keep Python 3.11 compatible; run the tests (`python -m pytest -q test_*.py`,
   and `python test_diagrams.py`) before proposing a change.
7. Small, focused pull requests with a plain-English description.
