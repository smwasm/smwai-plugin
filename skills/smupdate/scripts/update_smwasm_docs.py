#!/usr/bin/env python3
"""Incrementally synchronize smwasm usage documents."""

from __future__ import annotations

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import ssl
import sqlite3
import sys
import tempfile
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_CONFIG_PATH = "/opt/smw/smw-native.yml"
DEFAULT_REMOTE = "https://smwasm.com"


def _scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        if value[0] == "'":
            return value[1:-1].replace("''", "'")
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value[1:-1]
    return value.split(" #", 1)[0].rstrip()


def read_smw_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    in_smw = False
    parent_indent = 0
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        stripped = raw.strip()
        if not in_smw:
            if stripped == "smw:":
                in_smw, parent_indent = True, indent
            continue
        if indent <= parent_indent:
            break
        match = re.match(r"^(path|remote)\s*:\s*(.*?)\s*$", stripped)
        if match:
            value = _scalar(match.group(2))
            if value:
                values[match.group(1)] = value
    return values


def resolve_settings(args: argparse.Namespace) -> tuple[Path, str]:
    config_value = args.config or os.environ.get("SMW_NATIVE_CONFIG", "").strip()
    config_path = Path(config_value or DEFAULT_CONFIG_PATH).expanduser()
    if not config_path.is_file():
        raise ValueError(f"configuration file does not exist: {config_path}")
    config = read_smw_config(config_path)
    manager = args.path or config.get("path")
    if not manager or not manager.strip():
        raise ValueError(f"smw.path is missing or empty in {config_path}")
    remote = (args.remote or config.get("remote") or DEFAULT_REMOTE).rstrip("/")
    if not remote:
        raise ValueError("remote URL is empty")
    return Path(manager).expanduser().resolve(), remote


def fetch_bytes(url: str, timeout: float, insecure: bool = False) -> bytes:
    request = Request(url, headers={"User-Agent": "smwupdate/1"})
    context = ssl._create_unverified_context() if insecure else None
    with urlopen(request, timeout=timeout, context=context) as response:
        return response.read()


def parse_docs(payload: Any) -> list[tuple[str, str]]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), (list, dict)):
        payload = payload["data"]
    elif isinstance(payload, dict) and isinstance(payload.get("result"), (list, dict)):
        payload = payload["result"]
    if isinstance(payload, dict):
        return [(n, d) for n, d in payload.items() if isinstance(n, str) and n and isinstance(d, str) and d]
    if not isinstance(payload, list):
        raise ValueError("remote docs response is not an array or object")
    docs = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        name = item.get("NAME") or item.get("name") or item.get("method") or item.get("$usage")
        timestamp = item.get("DOC") or item.get("doc")
        if isinstance(name, str) and name and isinstance(timestamp, str) and timestamp:
            docs.append((name, timestamp))
    return docs


def valid_name(name: str) -> bool:
    return name not in {"", ".", ".."} and "/" not in name and "\\" not in name


def install_document(md_dir: Path, name: str, content: bytes) -> Path:
    md_dir.mkdir(parents=True, exist_ok=True)
    destination = md_dir / f"{name}.md"
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=md_dir, prefix=f".{name}.", suffix=".tmp", delete=False) as stream:
            stream.write(content)
            temporary = Path(stream.name)
        os.replace(temporary, destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return destination


def install_file(destination: Path, content: bytes) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            stream.write(content)
            temporary = Path(stream.name)
        os.replace(temporary, destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def read_last_query(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    return dict(parse_docs(payload))


def synchronize(manager: Path, remote: str, timeout: float, dry_run: bool, insecure: bool) -> dict[str, Any]:
    if not manager.is_dir():
        raise ValueError(f"smwasm manager directory does not exist: {manager}")
    md_dir = manager / "md"
    last_query_path = md_dir / "lastquery.txt"
    query_content = fetch_bytes(f"{remote}/query/docs", timeout, insecure)
    query_payload = json.loads(query_content.decode("utf-8-sig"))
    formatted_query = (json.dumps(query_payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    docs = parse_docs(query_payload)
    previous_docs = read_last_query(last_query_path)
    current_docs: dict[str, str] = {}
    downloaded, deleted, skipped, failures = [], [], [], []
    for name, remote_doc in docs:
        if valid_name(name):
            current_docs[name] = remote_doc
        else:
            failures.append({"name": name, "error": "invalid method name"})

    with closing(sqlite3.connect(manager / "smw.db")) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS smuse (NAME VARCHAR(64) NOT NULL, DOC DATETIME NOT NULL)")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS smuse_name_unique ON smuse (NAME)")

        for name in sorted(set(previous_docs) - set(current_docs)):
            if not valid_name(name):
                failures.append({"name": name, "error": "invalid method name in lastquery.txt"})
                continue
            destination = md_dir / f"{name}.md"
            if dry_run:
                if destination.is_file():
                    deleted.append(name)
                continue
            try:
                if destination.is_file():
                    destination.unlink()
                    deleted.append(name)
                connection.execute("DELETE FROM smuse WHERE NAME = ?", (name,))
            except Exception as error:
                failures.append({"name": name, "error": f"delete failed: {error}"})

        for name, remote_doc in current_docs.items():
            destination = md_dir / f"{name}.md"
            needs_download = not destination.is_file() or previous_docs.get(name) != remote_doc
            if not needs_download:
                skipped.append(name)
                if not dry_run:
                    connection.execute(
                        "INSERT INTO smuse (NAME, DOC) VALUES (?, ?) "
                        "ON CONFLICT(NAME) DO UPDATE SET DOC = excluded.DOC",
                        (name, remote_doc),
                    )
                continue
            if dry_run:
                downloaded.append(name)
                continue
            try:
                content = fetch_bytes(f"{remote}/usage/{quote(name, safe='.-_~')}.md", timeout, insecure)
                install_document(md_dir, name, content)
                connection.execute(
                    "INSERT INTO smuse (NAME, DOC) VALUES (?, ?) ON CONFLICT(NAME) DO UPDATE SET DOC = excluded.DOC",
                    (name, remote_doc),
                )
                downloaded.append(name)
            except Exception as error:
                failures.append({"name": name, "error": f"download failed: {error}"})
        connection.commit()

    if not dry_run and not failures:
        install_file(last_query_path, formatted_query)

    return {"manager_path": str(manager), "remote": remote, "md_path": str(md_dir), "dry_run": dry_run,
            "tls_verification": not insecure,
            "last_query_path": str(last_query_path), "checked": len(current_docs),
            "downloaded": downloaded, "deleted": deleted, "skipped": skipped, "failures": failures}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path")
    parser.add_argument("--remote")
    parser.add_argument("--config")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--dry-run", action="store_true")
    tls_group = parser.add_mutually_exclusive_group()
    tls_group.add_argument(
        "--insecure",
        dest="insecure",
        action="store_true",
        default=True,
        help="disable TLS certificate verification (default)",
    )
    tls_group.add_argument(
        "--secure",
        dest="insecure",
        action="store_false",
        help="enable TLS certificate verification",
    )
    args = parser.parse_args()
    try:
        result = synchronize(*resolve_settings(args), args.timeout, args.dry_run, args.insecure)
        print("deleted:")
        for name in result["deleted"]:
            print(f"{name}.md")
        print("downloaded:")
        for name in result["downloaded"]:
            print(f"{name}.md")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result["failures"] else 0
    except Exception as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
