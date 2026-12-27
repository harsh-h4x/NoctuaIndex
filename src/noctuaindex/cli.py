"""CLI; everything runs locally, no external lookup or downloads."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from .core import ArchiveError, add, connect, search, verify


def main(argv=None):
    p = argparse.ArgumentParser(description="Index authorized offline public-record text.")
    p.add_argument("--db", required=True, help="local SQLite archive path")
    commands = p.add_subparsers(dest="command", required=True)
    a = commands.add_parser("add")
    a.add_argument("path")
    a.add_argument("--title", required=True)
    a.add_argument("--source", required=True)
    a.add_argument("--retrieved", required=True)
    a.add_argument("--category", choices=("public-record","advisory","court-record","fictional-demo"), default="public-record")
    a.add_argument("--authorized", action="store_true", required=True,
                   help="confirm this is authorized material safe to store")
    s = commands.add_parser("search")
    s.add_argument("phrase")
    s.add_argument("--limit", type=int, default=20)
    commands.add_parser("verify")
    ns = p.parse_args(argv)
    try:
        with closing(connect(ns.db)) as conn:
            if ns.command == "add":
                result = add(conn, ns.path, title=ns.title, source=ns.source,
                             retrieved=ns.retrieved, category=ns.category)
            elif ns.command == "search":
                result = {"query": ns.phrase, "results": search(conn, ns.phrase, limit=ns.limit)}
            else:
                result = verify(conn)
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 1 if ns.command == "verify" and not result["ok"] else 0
    except (ArchiveError, sqlite3.Error, OSError) as exc:
        print(f"noctuaindex: {exc}", file=sys.stderr)
        return 2
