#!/usr/bin/env python3
"""Publish or update Markdown files in articles-en/ on DEV.to.

The file's front matter is the source of truth. On the first successful create,
DEV.to's article id is written back as `devto_id`, allowing later runs to
update the same article instead of creating duplicates.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

API_BASE = "https://dev.to/api/articles"
ACCEPT = "application/vnd.forem.api-v1+json"
REQUEST_INTERVAL_SECONDS = 10
MAX_RATE_LIMIT_RETRIES = 6
DEFAULT_RATE_LIMIT_WAIT_SECONDS = 60


def parse_scalar(value: str):
    value = value.strip()
    if value in {"true", "false"}:
        return value == "true"
    if value in {"null", "~"}:
        return None
    if re.fullmatch(r"\d+", value):
        return int(value)
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip('"\'') for item in inner.split(",")]
    return value.strip('"\'')


def load_article(path: Path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML front matter")

    try:
        _, front, body = text.split("---", 2)
    except ValueError as exc:
        raise ValueError(f"{path}: malformed front matter") from exc

    meta = {}
    for raw_line in front.strip().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"{path}: unsupported front matter line: {raw_line}")
        key, value = line.split(":", 1)
        meta[key.strip()] = parse_scalar(value)

    required = ("title", "published", "tags")
    missing = [key for key in required if key not in meta]
    if missing:
        raise ValueError(f"{path}: missing fields: {', '.join(missing)}")

    tags = meta["tags"]
    if not isinstance(tags, list) or len(tags) > 4:
        raise ValueError(f"{path}: tags must be a list with at most 4 entries")

    return meta, body.lstrip("\n"), text


def _retry_delay(headers, attempt: int) -> int:
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        try:
            return max(1, int(float(retry_after)))
        except ValueError:
            pass
    return DEFAULT_RATE_LIMIT_WAIT_SECONDS * (attempt + 1)


def request_devto(api_key: str, method: str, url: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        request = Request(
            url,
            data=data,
            method=method,
            headers={
                "api-key": api_key,
                "accept": ACCEPT,
                "content-type": "application/json",
                "user-agent": "mao2009-zenn-articles-devto-publisher/1.1",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code == 429 and attempt < MAX_RATE_LIMIT_RETRIES:
                delay = _retry_delay(exc.headers, attempt)
                print(
                    f"DEV.to rate limit reached; retrying in {delay}s "
                    f"({attempt + 1}/{MAX_RATE_LIMIT_RETRIES})...",
                    flush=True,
                )
                time.sleep(delay)
                continue
            raise RuntimeError(
                f"DEV.to API returned HTTP {exc.code}: {body}"
            ) from exc

    raise RuntimeError("DEV.to request failed after rate-limit retries")


def write_devto_id(path: Path, original: str, article_id: int):
    if re.search(r"^devto_id:\s*", original, flags=re.MULTILINE):
        updated = re.sub(
            r"^devto_id:\s*.*$",
            f"devto_id: {article_id}",
            original,
            count=1,
            flags=re.MULTILINE,
        )
    else:
        marker = "---\n"
        first = original.find(marker)
        second = original.find(marker, first + len(marker))
        updated = original[:second] + f"devto_id: {article_id}\n" + original[second:]
    path.write_text(updated, encoding="utf-8")


def publish_file(path: Path, api_key: str):
    meta, body, original = load_article(path)

    article = {
        "title": meta["title"],
        "body_markdown": body,
        "published": bool(meta["published"]),
        "tags": ",".join(meta["tags"]),
    }
    for optional in ("description", "canonical_url", "main_image", "series"):
        if meta.get(optional):
            article[optional] = meta[optional]

    article_id = meta.get("devto_id")
    if article_id:
        result = request_devto(
            api_key, "PUT", f"{API_BASE}/{article_id}", {"article": article}
        )
        print(f"Updated DEV.to article {result.get('id', article_id)}: {path}")
        return

    result = request_devto(api_key, "POST", API_BASE, {"article": article})
    new_id = result.get("id")
    if not new_id:
        raise RuntimeError(f"DEV.to create response did not contain an id: {result}")

    write_devto_id(path, original, int(new_id))
    print(f"Created DEV.to article {new_id}: {path}")


ARTICLE_ROOT = Path("articles-en")


def validate_article_path(raw: str) -> Path:
    path = Path(raw)
    # This publisher must never follow an arbitrary path or bulk-publish a tree.
    if path.parent != ARTICLE_ROOT or path.suffix != ".md" or path.is_symlink():
        raise ValueError(f"Unsupported DEV.to article path: {raw}")
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def main():
    if len(sys.argv) < 2:
        print(
            "No explicit articles-en/*.md paths supplied; refusing bulk publish.",
            file=sys.stderr,
        )
        return 2

    # Validate all targets before making the first external API call.
    paths = list(dict.fromkeys(validate_article_path(arg) for arg in sys.argv[1:]))
    api_key = os.getenv("DEVTO_API_KEY", "").strip()
    if not api_key:
        print("DEVTO_API_KEY is not configured; refusing publication.", file=sys.stderr)
        return 2

    for index, path in enumerate(paths):
        if index:
            time.sleep(REQUEST_INTERVAL_SECONDS)
        publish_file(path, api_key)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
