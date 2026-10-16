# Publishing repository

This repository keeps each publishing channel separate.

- `articles/` — Zenn articles (primary Japanese long-form technical writing)
- `articles-qiita/` — Qiita-only articles (search-oriented, practical Japanese technical posts)
- `articles-en/` — DEV.to / English articles
- `articles-hatena/` — Hatena Blog articles
- `books/` — Zenn books

## Qiita policy

Qiita is no longer a mirror of Zenn.

New Qiita posts must be written as independent articles under `articles-qiita/`. The Qiita workflow publishes only files from that directory. Existing Qiita posts created from Zenn articles are left untouched.

Use Qiita for concise, search-oriented and practical topics such as troubleshooting, implementation recipes, setup notes and focused how-to articles. Use Zenn for deeper design discussions, OSS development stories, architecture and longer technical explanations.

## DEV.to publishing policy

`articles-en/` is published to DEV.to by `.github/workflows/publish-devto.yml`.

- A push to `main` publishes **only added/modified `articles-en/*.md` files in that push's Git diff**. Changes to the publishing script or workflow alone do not re-publish existing articles; they only run the publisher regression tests.
- `workflow_dispatch` requires an explicit `article_path` (for example, `articles-en/example.md`). There is no "publish everything" mode.
- `scripts/publish_devto.py` also requires explicit article paths. Calling it without arguments refuses to publish. Paths outside the flat `articles-en/` directory, missing files, and symlinks are rejected.
- Existing articles are updated by their `devto_id`; new posts get their ID written back into the Markdown front matter and committed by the workflow. Avoid manually deleting or changing an existing `devto_id`, as that can create a duplicate post.
- If selected files exist but `DEVTO_API_KEY` is missing, publication fails rather than silently reporting success.

Regression tests: `python -m unittest discover -s tests -p 'test_publish_devto.py' -v`. Tests mock all DEV.to API calls and never publish real articles.
