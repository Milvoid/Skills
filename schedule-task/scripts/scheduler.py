#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RECURRENCES = {"none", "hourly", "daily", "weekly"}


def db_path() -> Path:
    value = os.environ.get("SCHEDULE_TASK_DB", "~/.local/share/agent-scheduler/schedules.json")
    return Path(value).expanduser()


def load_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_records(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def find_record(records: list[dict[str, Any]], schedule_id: str) -> dict[str, Any]:
    for record in records:
        if record.get("id") == schedule_id:
            return record
    raise SystemExit(f"schedule not found: {schedule_id}")


def cmd_add(args: argparse.Namespace) -> int:
    path = db_path()
    records = load_records(path)
    recurrence = args.recurring or "none"
    record = {
        "id": str(uuid.uuid4()),
        "title": args.title,
        "description": args.description or "",
        "prompt": args.prompt,
        "run_at": args.run_at,
        "recurrence": recurrence,
        "enabled": True,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    records.append(record)
    save_records(path, records)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    records = load_records(db_path())
    if args.enabled_only:
        records = [record for record in records if record.get("enabled", True)]
    print(json.dumps(records, ensure_ascii=False, indent=2))
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    path = db_path()
    records = load_records(path)
    record = find_record(records, args.id)
    for field in ("title", "description", "prompt", "run_at"):
        value = getattr(args, field)
        if value is not None:
            record[field] = value
    if args.recurring is not None:
        record["recurrence"] = args.recurring
    if args.enabled is not None:
        record["enabled"] = args.enabled
    record["updated_at"] = now_iso()
    save_records(path, records)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    path = db_path()
    records = load_records(path)
    record = find_record(records, args.id)
    remaining = [item for item in records if item.get("id") != args.id]
    save_records(path, remaining)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage scheduled agent prompts in a local JSON store.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add = subparsers.add_parser("add", help="Add a scheduled prompt.")
    add.add_argument("--title", required=True)
    add.add_argument("--description", default="")
    add.add_argument("--prompt", required=True)
    add.add_argument("--run-at", required=True)
    add.add_argument("--recurring", choices=sorted(RECURRENCES - {"none"}))
    add.set_defaults(func=cmd_add)

    list_parser = subparsers.add_parser("list", help="List schedules.")
    list_parser.add_argument("--enabled-only", action="store_true")
    list_parser.set_defaults(func=cmd_list)

    update = subparsers.add_parser("update", help="Update a schedule.")
    update.add_argument("--id", required=True)
    update.add_argument("--title")
    update.add_argument("--description")
    update.add_argument("--prompt")
    update.add_argument("--run-at")
    update.add_argument("--recurring", choices=sorted(RECURRENCES))
    enabled = update.add_mutually_exclusive_group()
    enabled.add_argument("--enable", dest="enabled", action="store_true")
    enabled.add_argument("--disable", dest="enabled", action="store_false")
    update.set_defaults(func=cmd_update, enabled=None)

    delete = subparsers.add_parser("delete", help="Delete a schedule.")
    delete.add_argument("--id", required=True)
    delete.set_defaults(func=cmd_delete)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
