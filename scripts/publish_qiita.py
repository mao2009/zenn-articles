#!/usr/bin/env python3
"""Publish independent Qiita Markdown articles.

Qiita articles live in articles-qiita/*.md and are intentionally separate from
Zenn's articles/*.md. Qiita item IDs are stored in .qiita-ids.json.

Only articles with `published: true` and `type: tech` are published.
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

API_BASE = "https://qiita.com/api/v2/items"
IDS_PATH = Path(".qiita-ids.json")
QIITA_ARTICLES_DIR = Path("articles-qiita")
REQUEST_INTERVAL_SECONDS = 2
MAX_RATE_LIMIT_RETRIES = 6
DEFAULT_RATE_LIMIT_WAIT_SECONDS = 60
POST_FREQUENCY_LIMIT_TYPE = "too_many_requests"


class QiitaApiError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"Qiita API returned HTTP {status}: {body}")
        self.status = status
        self.body = body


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


def parse_front_matter(front: str, path: Path) -> dict:
    meta: dict[str, object] = {}
    lines = front.strip().splitlines()
    index = 0

    while index < len(lines):
        raw_line = lines[index]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if raw_line[:1].isspace():
            raise ValueError(f"{path}: unsupported front matter line: {raw_line}")
        if ":" not in raw_line:
            raise ValueError(f"{path}: unsupported front matter line: {raw_line}")

        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()

        if value:
            meta[key] = parse_scalar(value)
            index += 1
            continue

        items: list[object] = []
        cursor = index + 1
        while cursor < len(lines):
            candidate = lines[cursor]
            candidate_stripped = candidate.strip()
            if not candidate_stripped or candidate_stripped.startswith("#"):
                cursor += 1
                continue
            if not candidate[:1].isspace():
                break
            if not candidate_stripped.startswith("-"):
                raise ValueError(f"{path}: unsupported nested front matter line: {candidate}")
            item = candidate_stripped[1:].strip()
            items.append(parse_scalar(item))
            cursor += 1

        meta[key] = items
        index = cursor

    return meta


def load_article(path: Path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML front matter")

    try:
        _, front, body = text.split("---", 2)
    except ValueError as exc:
        raise ValueError(f"{path}: malformed front matter") from exc

    meta = parse_front_matter(front, path)

    for required in ("title", "type", "topics", "published"):
        if required not in meta:
            raise ValueError(f"{path}: missing front matter field: {required}")

    if not isinstance(meta["topics"], list):
        raise ValueError(f"{path}: topics must be a list")

    return meta, body.lstrip("\n")


def load_ids() -> dict[str, str]:
    if not IDS_PATH.exists():
        return {}
    data = json.loads(IDS_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{IDS_PATH}: root must be an object")
    return {str(key): str(value) for key, value in data.items()}


def save_ids(ids: dict[str, str]) -> None:
    IDS_PATH.write_text(
        json.dumps(dict(sorted(ids.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def retry_delay(headers, attempt: int) -> int:
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        try:
            return max(1, int(float(retry_after)))
        except ValueError:
            pass
    return DEFAULT_RATE_LIMIT_WAIT_SECONDS * (attempt + 1)


def parse_qiita_error(body: str) -> tuple[str | None, str | None]:
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return None, None

    if not isinstance(payload, dict):
        return None, None

    error_type = payload.get("type")
    message = payload.get("message")
    return (
        str(error_type) if error_type is not None else None,
        str(message) if message is not None else None,
    )


def request_qiita(token: str, method: str, url: str, payload: dict):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        request = Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": "mao2009-qiita-publisher/2.1",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            error_type, message = parse_qiita_error(body)

            if exc.code == 429 and error_type == POST_FREQUENCY_LIMIT_TYPE:
                detail = message or "Qiita temporarily limited article publishing."
                print(
                    "Qiita article-posting frequency limit reached; "
                    "not retrying because this limit is not expected to clear within minutes.\n"
                    f"Qiita response: {detail}",
                    file=sys.stderr,
                    flush=True,
                )
                raise QiitaApiError(exc.code, body) from exc

            if exc.code == 429 and attempt < MAX_RATE_LIMIT_RETRIES:
                delay = retry_delay(exc.headers, attempt)
                print(
                    f"Qiita API rate limit reached; retrying in {delay}s "
                    f"({attempt + 1}/{MAX_RATE_LIMIT_RETRIES})...",
                    flush=True,
                )
                time.sleep(delay)
                continue

            raise QiitaApiError(exc.code, body) from exc

    raise RuntimeError("Qiita request failed after rate-limit retries")


def build_payload(path: Path, meta: dict, body: str) -> dict:
    topics = [str(topic).strip() for topic in meta["topics"] if str(topic).strip()]
    if not topics:
        raise ValueError(f"{path}: Qiita requires at least one tag")

    if len(topics) > 5:
        print(f"{path}: Qiita supports up to 5 tags; using the first 5", flush=True)
        topics = topics[:5]

    return {
        "title": str(meta["title"]),
        "body": body,
        "private": False,
        "tags": [{"name": topic, "versions": []} for topic in topics],
    }


def publish_file(path: Path, token: str, ids: dict[str, str]) -> None:
    meta, body = load_article(path)

    if not bool(meta["published"]):
        print(f"Skipped unpublished article: {path}")
        return
    if str(meta["type"]).lower() != "tech":
        print(f"Skipped non-tech article: {path}")
        return

    payload = build_payload(path, meta, body)
    key = path.as_posix()
    item_id = ids.get(key)

    if item_id:
        result = request_qiita(token, "PATCH", f"{API_BASE}/{item_id}", payload)
        print(f"Updated Qiita item {result.get('id', item_id)}: {path}")
        return

    result = request_qiita(token, "POST", API_BASE, payload)
    new_id = result.get("id")
    if not new_id:
        raise RuntimeError(f"Qiita create response did not contain an id: {result}")

    ids[key] = str(new_id)
    save_ids(ids)
    print(f"Created Qiita item {new_id}: {path}")


def main() -> int:
    token = os.getenv("QIITA_ACCESS_TOKEN")
    if not token:
        print("QIITA_ACCESS_TOKEN is not configured; skipping Qiita publish.")
        return 0

    ids = load_ids()
    paths = [Path(arg) for arg in sys.argv[1:]]
    if not paths:
        if not QIITA_ARTICLES_DIR.exists():
            print(f"{QIITA_ARTICLES_DIR} does not exist; nothing to publish.")
            return 0
        paths = sorted(
            path for path in QIITA_ARTICLES_DIR.glob("*.md") if path.name != ".keep"
        )

    first_request = True
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        if QIITA_ARTICLES_DIR not in path.parents:
            raise ValueError(f"Refusing to publish non-Qiita source: {path}")

        meta, _ = load_article(path)
        will_request = bool(meta["published"]) and str(meta["type"]).lower() == "tech"
        if will_request and not first_request:
            time.sleep(REQUEST_INTERVAL_SECONDS)
        publish_file(path, token, ids)
        if will_request:
            first_request = False

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
