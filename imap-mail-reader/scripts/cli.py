from __future__ import annotations

import argparse
import sys
from typing import Any

try:
    from .client import MailError, list_emails, read_email, search_emails
except ImportError:  # pragma: no cover - supports direct script execution.
    from client import MailError, list_emails, read_email, search_emails


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except MailError as exc:
        print(f"Mail error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="imap-mail", description="Read-only IMAP mail command-line helper.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List latest emails in a folder.")
    add_folder_arg(list_parser)
    add_date_range_args(list_parser)
    list_parser.add_argument("--limit", type=int, default=10, help="Maximum number of emails to return.")
    list_parser.add_argument("--unread-only", action="store_true", help="Only show unread emails.")
    list_parser.add_argument("--with-body", action="store_true", help="Include email body in results.")
    list_parser.set_defaults(func=cmd_list)

    read_parser = subparsers.add_parser("read", help="Read one email by IMAP UID.")
    read_parser.add_argument("uid", help="IMAP UID returned by list/search.")
    add_folder_arg(read_parser)
    read_parser.set_defaults(func=cmd_read)

    search_parser = subparsers.add_parser("search", help="Search emails by subject, sender, or content.")
    search_parser.add_argument("keyword", help="Search keyword.")
    add_folder_arg(search_parser)
    add_date_range_args(search_parser)
    search_parser.add_argument(
        "--search-in",
        default="SUBJECT",
        choices=["SUBJECT", "FROM", "TEXT", "TO", "BODY", "subject", "from", "text", "to", "body"],
        help="Where to search.",
    )
    search_parser.add_argument("--limit", type=int, default=10, help="Maximum number of emails to return.")
    search_parser.add_argument("--with-body", action="store_true", help="Include email body in results.")
    search_parser.set_defaults(func=cmd_search)

    return parser


def add_folder_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--folder", default="INBOX", help="Mailbox folder name, e.g. INBOX, Sent, 收件箱.")


def add_date_range_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--since", help="Only include emails on or after this date (YYYY-MM-DD or YYYY/MM/DD).")
    parser.add_argument("--before", help="Only include emails before this date (YYYY-MM-DD or YYYY/MM/DD).")


def cmd_list(args: argparse.Namespace) -> int:
    result = list_emails(
        folder=args.folder,
        limit=args.limit,
        unread_only=args.unread_only,
        with_body=args.with_body,
        since=args.since,
        before=args.before,
    )
    filters = format_date_filters(args.since, args.before)
    print(f"Folder: {result['folder']} | Returned: {result['returned']}{filters}")
    print_email_list(result["emails"], with_body=args.with_body)
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    result = read_email(uid=args.uid, folder=args.folder)
    print_email(result, with_body=True)
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    result = search_emails(
        keyword=args.keyword,
        folder=args.folder,
        search_in=args.search_in,
        limit=args.limit,
        with_body=args.with_body,
        since=args.since,
        before=args.before,
    )
    filters = format_date_filters(args.since, args.before)
    print(f"Folder: {result['folder']} | Search: {result['search_in']}={result['keyword']} | Returned: {result['returned']}{filters}")
    print_email_list(result["emails"], with_body=args.with_body)
    return 0


def format_date_filters(since: str | None, before: str | None) -> str:
    parts: list[str] = []
    if since:
        parts.append(f"since={since}")
    if before:
        parts.append(f"before={before}")
    return " | " + " ".join(parts) if parts else ""


def print_email_list(emails: list[dict[str, Any]], with_body: bool) -> None:
    if not emails:
        print("No emails found.")
        return
    for item in emails:
        print_email(item, with_body=with_body)
        print("-" * 60)


def print_email(item: dict[str, Any], with_body: bool) -> None:
    print(f"UID: {item.get('uid', '')}")
    print(f"Date: {item.get('date', '')}")
    print(f"From: {item.get('from', '')}")
    print(f"To: {item.get('to', '')}")
    print(f"Subject: {item.get('subject', '')}")
    if with_body:
        print()
        print(item.get("body", ""))


if __name__ == "__main__":
    raise SystemExit(main())
