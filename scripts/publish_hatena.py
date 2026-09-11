#!/usr/bin/env python3
"""Publish explicitly selected Markdown files from articles-hatena/ to Hatena Blog.

Hatena-specific articles are intentionally separate from Zenn/Qiita content.
Remote entry metadata is stored in .hatena-ids.json so later runs update the
same entries instead of creating duplicates.

For safety, this script never publishes every article implicitly. One or more
article paths must be passed explicitly by the caller.
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

IDS_PATH = Path(".hatena-ids.json")
REQUEST_INTERVAL_SECONDS = 2
MAX_RETRIES = 5
DEFAULT_RETRY_WAIT_SECONDS = 30
ARTICLE_ROOT = Path("articles-hatena")

ATOM_NS = "http://www.w3.org/2005/Atom"
APP_NS = "http://www.w3.org/2007/app"
HATENABLOG_NS = "http://www.hatena.ne.jp/info/xmlns#hatenablog"

ET.register_namespace("", ATOM_NS)
ET.register_namespace("app", APP_NS)
ET.register_namespace("hatenablog", HATENABLOG_NS)


class HatenaApiError(RuntimeError):
    pass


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
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if raw[:1].isspace() or ":" not in raw:
            raise ValueError(f"{path}: unsupported front matter line: {raw}")

        key, value = raw.split(":", 1)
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
                raise ValueError(
                    f"{path}: unsupported nested front matter line: {candidate}"
                )
            items.append(parse_scalar(candidate_stripped[1:].strip()))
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
    for required in ("title", "published"):
        if required not in meta:
            raise ValueError(f"{path}: missing front matter field: {required}")

    categories = meta.get("categories", [])
    if categories is None:
        categories = []
    if not isinstance(categories, list):
        raise ValueError(f"{path}: categories must be a list")
    meta["categories"] = categories

    return meta, body.lstrip("\n")


def load_ids() -> dict:
    if not IDS_PATH.exists():
        return {}
    data = json.loads(IDS_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{IDS_PATH}: root must be an object")
    return data


def save_ids(ids: dict) -> None:
    IDS_PATH.write_text(
        json.dumps(dict(sorted(ids.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def basic_auth_header(hatena_id: str, api_key: str) -> str:
    token = base64.b64encode(f"{hatena_id}:{api_key}".encode("utf-8")).decode("ascii")
    return f"Basic {token}"


def retry_delay(headers, attempt: int) -> int:
    retry_after = headers.get("Retry-After") if headers else None
    if retry_after:
        try:
            return max(1, int(float(retry_after)))
        except ValueError:
            pass
    return DEFAULT_RETRY_WAIT_SECONDS * (attempt + 1)


def request_hatena(
    auth_header: str,
    method: str,
    url: str,
    payload: bytes | None = None,
):
    headers = {
        "Authorization": auth_header,
        "Accept": "application/atom+xml;type=entry",
        "User-Agent": "mao2009-zenn-articles-hatena-publisher/1.0",
    }
    if payload is not None:
        headers["Content-Type"] = "application/atom+xml; charset=utf-8; type=entry"

    for attempt in range(MAX_RETRIES + 1):
        request = Request(url, data=payload, method=method, headers=headers)
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, response.headers, response.read()
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code in {429, 500, 502, 503, 504} and attempt < MAX_RETRIES:
                delay = retry_delay(exc.headers, attempt)
                print(
                    f"Hatena API temporary error HTTP {exc.code}; retrying in {delay}s "
                    f"({attempt + 1}/{MAX_RETRIES})...",
                    flush=True,
                )
                time.sleep(delay)
                continue
            raise HatenaApiError(
                f"Hatena API returned HTTP {exc.code}: {body}"
            ) from exc
        except URLError as exc:
            if attempt < MAX_RETRIES:
                delay = DEFAULT_RETRY_WAIT_SECONDS * (attempt + 1)
                print(
                    f"Hatena API network error; retrying in {delay}s "
                    f"({attempt + 1}/{MAX_RETRIES})...",
                    flush=True,
                )
                time.sleep(delay)
                continue
            raise HatenaApiError(f"Hatena API network error: {exc}") from exc

    raise HatenaApiError("Hatena API request failed after retries")


def build_atom_entry(meta: dict, body: str, hatena_id: str) -> bytes:
    entry = ET.Element(f"{{{ATOM_NS}}}entry")

    ET.SubElement(entry, f"{{{ATOM_NS}}}title").text = str(meta["title"])
    author = ET.SubElement(entry, f"{{{ATOM_NS}}}author")
    ET.SubElement(author, f"{{{ATOM_NS}}}name").text = hatena_id
    ET.SubElement(entry, f"{{{ATOM_NS}}}content", {"type": "text/plain"}).text = body

    updated = meta.get("updated")
    if updated:
        ET.SubElement(entry, f"{{{ATOM_NS}}}updated").text = str(updated)

    for category in meta.get("categories", []):
        name = str(category).strip()
        if name:
            ET.SubElement(entry, f"{{{ATOM_NS}}}category", {"term": name})

    draft = bool(meta.get("draft", False))
    preview = bool(meta.get("preview", False))
    scheduled = bool(meta.get("scheduled", False))

    if preview and not draft:
        raise ValueError("preview: true requires draft: true")
    if scheduled:
        if not draft:
            raise ValueError("scheduled: true requires draft: true")
        if not updated:
            raise ValueError("scheduled: true requires updated with the scheduled datetime")

    control = ET.SubElement(entry, f"{{{APP_NS}}}control")
    ET.SubElement(control, f"{{{APP_NS}}}draft").text = "yes" if draft else "no"
    ET.SubElement(control, f"{{{APP_NS}}}preview").text = "yes" if preview else "no"
    if scheduled:
        ET.SubElement(control, f"{{{HATENABLOG_NS}}}scheduled").text = "yes"

    custom_url = meta.get("custom_url")
    if custom_url:
        ET.SubElement(entry, f"{{{HATENABLOG_NS}}}custom-url").text = str(custom_url)

    return ET.tostring(entry, encoding="utf-8", xml_declaration=True)


def parse_response_metadata(headers, body: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    location = headers.get("Location") if headers else None
    if location:
        result["edit_url"] = location
        result["entry_id"] = location.rstrip("/").rsplit("/", 1)[-1]

    if body:
        try:
            root = ET.fromstring(body)
            for link in root.findall(f"{{{ATOM_NS}}}link"):
                rel = link.attrib.get("rel")
                href = link.attrib.get("href")
                if not href:
                    continue
                if rel == "edit":
                    result["edit_url"] = href
                    result.setdefault("entry_id", href.rstrip("/").rsplit("/", 1)[-1])
                elif rel == "alternate":
                    result["url"] = href
        except ET.ParseError:
            pass

    return result


def validate_article_path(path: Path) -> Path:
    normalized = Path(os.path.normpath(path.as_posix()))
    try:
        normalized.relative_to(ARTICLE_ROOT)
    except ValueError as exc:
        raise ValueError(f"Refusing to publish path outside {ARTICLE_ROOT}: {path}") from exc

    if normalized.parent != ARTICLE_ROOT or normalized.suffix.lower() != ".md":
        raise ValueError(f"Unsupported Hatena article path: {path}")
    return normalized


def publish_file(
    path: Path,
    hatena_id: str,
    auth_header: str,
    collection_url: str,
    ids: dict,
) -> bool:
    meta, body = load_article(path)
    if not bool(meta["published"]):
        print(f"Skipped unpublished Hatena article: {path}")
        return False

    payload = build_atom_entry(meta, body, hatena_id)
    key = path.as_posix()
    existing = ids.get(key)

    if existing:
        if isinstance(existing, str):
            edit_url = f"{collection_url.rstrip('/')}/{existing}"
        elif isinstance(existing, dict):
            edit_url = existing.get("edit_url")
            if not edit_url and existing.get("entry_id"):
                edit_url = f"{collection_url.rstrip('/')}/{existing['entry_id']}"
        else:
            raise ValueError(f"{IDS_PATH}: invalid record for {key}")

        if not edit_url:
            raise ValueError(f"{IDS_PATH}: missing edit URL/entry ID for {key}")

        _, headers, response_body = request_hatena(
            auth_header, "PUT", edit_url, payload
        )
        remote = parse_response_metadata(headers, response_body)
        if isinstance(existing, dict):
            merged = dict(existing)
            merged.update(remote)
            ids[key] = merged
        print(f"Updated Hatena article: {path}")
        return True

    status, headers, response_body = request_hatena(
        auth_header, "POST", collection_url, payload
    )
    if status != 201:
        raise HatenaApiError(f"Unexpected Hatena create status: HTTP {status}")

    remote = parse_response_metadata(headers, response_body)
    if not remote.get("edit_url") and not remote.get("entry_id"):
        raise HatenaApiError("Hatena create response did not contain an edit URL or entry ID")

    ids[key] = remote
    save_ids(ids)
    print(
        f"Created Hatena article {remote.get('entry_id', '')}: {path}".rstrip(),
        flush=True,
    )
    return True


def main() -> int:
    hatena_id = os.getenv("HATENA_ID", "").strip()
    api_key = os.getenv("HATENA_API_KEY", "").strip()
    atompub_root = os.getenv("HATENA_ATOMPUB_ROOT", "").strip().rstrip("/")

    if not hatena_id or not api_key or not atompub_root:
        print(
            "Hatena credentials are not fully configured; skipping publish. "
            "Required: HATENA_ID, HATENA_API_KEY, HATENA_ATOMPUB_ROOT."
        )
        return 0

    if not atompub_root.startswith("https://"):
        raise ValueError("HATENA_ATOMPUB_ROOT must use https://")

    paths = [validate_article_path(Path(arg)) for arg in sys.argv[1:]]
    if not paths:
        print(
            "No Hatena article paths were supplied; refusing implicit full-directory publish."
        )
        return 0

    collection_url = f"{atompub_root}/entry"
    auth_header = basic_auth_header(hatena_id, api_key)
    ids = load_ids()

    first_request = True
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
        meta, _ = load_article(path)
        will_request = bool(meta["published"])
        if will_request and not first_request:
            time.sleep(REQUEST_INTERVAL_SECONDS)
        did_request = publish_file(
            path, hatena_id, auth_header, collection_url, ids
        )
        if did_request:
            first_request = False

    save_ids(ids)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
