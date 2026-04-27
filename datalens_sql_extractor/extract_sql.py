#!/usr/bin/env python3
"""Extract the underlying SQL query from a Yandex Cloud DataLens chart URL.

Usage:
    export DATALENS_TOKEN="t1.9eu..."         # IAM or OAuth token
    python extract_sql.py "https://datalens.yandex.cloud/wizard/abcd1234efgh"

Supports QL (SQL) charts and Wizard (dataset) charts. For QL charts the SQL is
read directly from the chart entry stored in US (United Storage). For Wizard
charts the SQL is extracted from the chart engine /api/run debug trace.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any
from urllib.parse import urlparse

import requests

DEFAULT_HOST = "https://datalens.yandex.cloud"
ENTRY_ID_RE = re.compile(r"^[A-Za-z0-9]{8,}$")
SQL_LIKE_RE = re.compile(r"^\s*(SELECT|WITH|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)


def parse_chart_url(url: str) -> str:
    """Return the entry id parsed from a DataLens chart URL.

    Raises ValueError on unsupported or malformed URLs.
    """
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"not a URL: {url!r}")

    host = parsed.netloc.lower()
    if host == "datalens.yandex" or host.endswith(".datalens.yandex"):
        raise ValueError(
            "public short links (datalens.yandex/<id>) hide the SQL by design; "
            "open the chart in the editor and use that URL instead"
        )

    segments = [s for s in parsed.path.split("/") if s]
    if not segments:
        raise ValueError(f"no path segments in URL: {url!r}")

    # /navigation/{workbookId}/chart/{entryId}
    if "chart" in segments:
        idx = segments.index("chart")
        if idx + 1 < len(segments):
            candidate = segments[idx + 1]
            if ENTRY_ID_RE.match(candidate):
                return candidate

    # /wizard/{id}, /ql/{id}, /preview/{id}, /editor/{id}, /{id}
    candidate = segments[-1]
    if ENTRY_ID_RE.match(candidate):
        return candidate

    raise ValueError(f"could not find entry id in URL: {url!r}")


def build_auth_headers(token: str, folder_id: str | None) -> dict[str, str]:
    """Build auth headers. OAuth tokens use `OAuth` scheme, IAM tokens use `Bearer`."""
    scheme = "OAuth" if token.startswith(("AQAA", "y0_")) else "Bearer"
    headers = {"Authorization": f"{scheme} {token}"}
    if folder_id:
        headers["x-folder-id"] = folder_id
    return headers


def fetch_entry(host: str, entry_id: str, headers: dict[str, str]) -> dict[str, Any]:
    """GET the chart entry from US."""
    url = f"{host}/api/us/v1/entries/{entry_id}"
    resp = requests.get(
        url,
        headers=headers,
        params={"includePermissionsInfo": "false", "includeLinks": "false"},
        timeout=30,
    )
    if resp.status_code == 401:
        raise PermissionError("401 Unauthorized — check DATALENS_TOKEN")
    if resp.status_code == 403:
        raise PermissionError(f"403 Forbidden — token has no access to entry {entry_id}")
    if resp.status_code == 404:
        raise FileNotFoundError(f"entry {entry_id} not found")
    resp.raise_for_status()
    return resp.json()


def run_chart(host: str, entry_id: str, headers: dict[str, str]) -> dict[str, Any]:
    """POST /api/run to render the chart and get the debug trace with generated SQL."""
    resp = requests.post(
        f"{host}/api/run",
        headers={**headers, "Content-Type": "application/json"},
        json={"id": entry_id, "params": {}},
        timeout=60,
    )
    if resp.status_code in (401, 403):
        raise PermissionError(f"{resp.status_code} from /api/run — check token/permissions")
    resp.raise_for_status()
    return resp.json()


def extract_ql_sql(entry: dict[str, Any]) -> list[str]:
    """Pull SQL strings from a QL/SQL-chart entry config."""
    data = entry.get("data") or {}
    shared = data.get("shared") if isinstance(data.get("shared"), dict) else data

    queries = shared.get("queries")
    if isinstance(queries, list):
        out = [q.get("value") for q in queries if isinstance(q, dict) and q.get("value")]
        if out:
            return out

    sql = shared.get("sql")
    if isinstance(sql, str) and sql.strip():
        return [sql]

    return []


def _walk_strings(node: Any):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _walk_strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_strings(v)


def extract_wizard_sql(run_response: dict[str, Any]) -> list[str]:
    """Extract generated SQL from a /api/run debug trace.

    Falls back to scanning every string in the response for SQL-like content.
    """
    found: list[str] = []
    seen: set[str] = set()

    def add(sql: str) -> None:
        s = sql.strip()
        if s and s not in seen and SQL_LIKE_RE.match(s):
            seen.add(s)
            found.append(s)

    logs = run_response.get("logs_v2") or run_response.get("logs") or []
    if isinstance(logs, list):
        for entry in logs:
            if not isinstance(entry, dict):
                continue
            body = entry.get("body")
            if isinstance(body, dict):
                for key in ("query", "sql", "raw_query"):
                    val = body.get(key)
                    if isinstance(val, str):
                        add(val)
            for key in ("query", "sql"):
                val = entry.get(key)
                if isinstance(val, str):
                    add(val)

    if not found:
        for s in _walk_strings(run_response):
            add(s)

    return found


def detect_kind(entry: dict[str, Any]) -> str:
    """Classify entry as 'ql', 'wizard', or 'other'."""
    type_ = (entry.get("type") or "").lower()
    if "ql" in type_ or "sql" in type_:
        return "ql"
    if "wizard" in type_:
        return "wizard"
    if extract_ql_sql(entry):
        return "ql"
    return "wizard"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url", help="DataLens chart URL")
    ap.add_argument("--host", default=os.environ.get("DATALENS_HOST", DEFAULT_HOST))
    ap.add_argument("--folder-id", default=os.environ.get("DATALENS_FOLDER_ID"))
    ap.add_argument("--raw", action="store_true", help="print raw API response as JSON")
    args = ap.parse_args()

    token = os.environ.get("DATALENS_TOKEN")
    if not token:
        print("error: DATALENS_TOKEN env var is not set", file=sys.stderr)
        return 2

    try:
        entry_id = parse_chart_url(args.url)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    headers = build_auth_headers(token, args.folder_id)

    try:
        entry = fetch_entry(args.host.rstrip("/"), entry_id, headers)
    except (PermissionError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except requests.RequestException as e:
        print(f"error: US request failed: {e}", file=sys.stderr)
        return 2

    kind = detect_kind(entry)
    title = entry.get("key") or (entry.get("meta") or {}).get("displayKey") or entry_id

    if args.raw and kind == "ql":
        json.dump(entry, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0

    if kind == "ql":
        queries = extract_ql_sql(entry)
        if not queries:
            print("error: QL chart has no SQL in config; rerun with --raw", file=sys.stderr)
            return 3
        print(f"-- entry: {entry_id}")
        print(f"-- title: {title}")
        print("-- type: ql")
        for i, q in enumerate(queries, 1):
            if len(queries) > 1:
                print(f"-- query {i}")
            print(q.rstrip())
        return 0

    try:
        run_resp = run_chart(args.host.rstrip("/"), entry_id, headers)
    except (PermissionError,) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except requests.RequestException as e:
        print(f"error: /api/run failed: {e}", file=sys.stderr)
        return 2

    if args.raw:
        json.dump(run_resp, sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0

    queries = extract_wizard_sql(run_resp)
    if not queries:
        print(
            "error: could not locate SQL in /api/run response; rerun with --raw to inspect",
            file=sys.stderr,
        )
        return 3

    print(f"-- entry: {entry_id}")
    print(f"-- title: {title}")
    print("-- type: wizard")
    for i, q in enumerate(queries, 1):
        if len(queries) > 1:
            print(f"-- query {i}")
        print(q.rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
