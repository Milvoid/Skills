from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime
from email import message_from_bytes
from email.header import decode_header
from typing import Any

import ssl
import imaplib


DEFAULT_IMAP_PORT = 993
FOLDER_MAP = {
    "收件箱": "INBOX",
    "已发送": "Sent",
    "发件箱": "Sent",
    "垃圾邮件": "Junk",
    "已删除": "Trash",
    "草稿": "Drafts",
    "草稿箱": "Drafts",
}
SEARCH_FIELDS = {"SUBJECT", "FROM", "TEXT", "TO", "BODY"}


class MailError(RuntimeError):
    """Raised when a mail operation cannot be completed."""


@dataclass(frozen=True)
class MailCredentials:
    username: str
    password: str


def load_env_file(path: str) -> None:
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if not key:
                continue
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
                value = value[1:-1]
            os.environ.setdefault(key, value)


def get_email_creds() -> MailCredentials:
    env_path = os.environ.get("IMAP_CREDENTIAL_ENV", "").strip()
    if env_path:
        load_env_file(os.path.expanduser(env_path))
    username = os.environ.get("IMAP_USERNAME", "").strip()
    password = os.environ.get("IMAP_PASSWORD", "").strip()
    suffix = os.environ.get("IMAP_USERNAME_SUFFIX", "").strip()
    if username and suffix and "@" not in username:
        username = username + suffix
    if not username or not password:
        raise MailError(
            "Missing IMAP credentials. Set IMAP_USERNAME and IMAP_PASSWORD."
        )
    return MailCredentials(username=username, password=password)


def normalize_folder(folder: str) -> str:
    return FOLDER_MAP.get(folder, folder)


def imap_connect() -> tuple[imaplib.IMAP4_SSL, MailCredentials]:
    creds = get_email_creds()
    host = os.environ.get("IMAP_HOST", "").strip()
    if not host:
        raise MailError("Missing IMAP host. Set IMAP_HOST.")
    try:
        port = int(os.environ.get("IMAP_PORT", DEFAULT_IMAP_PORT))
    except ValueError as exc:
        raise MailError("IMAP_PORT must be an integer.") from exc
    ctx = ssl.create_default_context()
    client = imaplib.IMAP4_SSL(host, port, ssl_context=ctx)
    client.login(creds.username, creds.password)
    return client, creds


def parse_email_headers(raw_bytes: bytes) -> dict[str, str]:
    msg = message_from_bytes(raw_bytes)

    def decode_value(value: str | None) -> str:
        if not value:
            return ""
        parts = decode_header(value)
        result: list[str] = []
        for text, charset in parts:
            if isinstance(text, bytes):
                try:
                    result.append(text.decode(charset or "utf-8", errors="replace"))
                except LookupError:
                    result.append(text.decode("utf-8", errors="replace"))
            else:
                result.append(text)
        return "".join(result)

    return {
        "subject": decode_value(msg.get("Subject")),
        "from": decode_value(msg.get("From")),
        "to": decode_value(msg.get("To")),
        "date": decode_value(msg.get("Date")),
        "message_id": (msg.get("Message-ID") or "").strip(),
    }


def parse_email_body(raw_bytes: bytes, max_chars: int = 3000) -> str:
    msg = message_from_bytes(raw_bytes)

    def render_part(part: Any) -> str:
        content_type = part.get_content_type()
        if content_type == "text/plain":
            try:
                charset = part.get_content_charset() or "utf-8"
                payload = part.get_payload(decode=True) or b""
                return payload.decode(charset, errors="replace")
            except Exception:
                return ""
        if content_type == "text/html":
            try:
                charset = part.get_content_charset() or "utf-8"
                payload = part.get_payload(decode=True) or b""
                html = payload.decode(charset, errors="replace")
                text = re.sub(r"<[^>]+>", "", html)
                text = re.sub(r"&nbsp;", " ", text)
                text = re.sub(r"&lt;", "<", text)
                text = re.sub(r"&gt;", ">", text)
                text = re.sub(r"&amp;", "&", text)
                text = re.sub(r"\s{3,}", "\n\n", text)
                return text.strip()
            except Exception:
                return ""
        return ""

    plain = ""
    html_fallback = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_maintype() == "multipart":
                continue
            content_type = part.get_content_type()
            if content_type == "text/plain" and not plain:
                plain = render_part(part)
            elif content_type == "text/html" and not html_fallback:
                html_fallback = render_part(part)
    else:
        body = render_part(msg)
        if msg.get_content_type() == "text/html":
            html_fallback = body
        else:
            plain = body

    content = (plain or html_fallback).strip()
    if len(content) > max_chars:
        return content[:max_chars] + "\n…(truncated)"
    return content


def select_folder(client: imaplib.IMAP4_SSL, folder: str) -> str:
    resolved = normalize_folder(folder)
    status, _ = client.select(resolved, readonly=True)
    if status != "OK":
        status, _ = client.select(f'"{resolved}"', readonly=True)
    if status != "OK":
        raise MailError(f"Cannot open folder {resolved!r}.")
    return resolved


def parse_imap_date(value: str | None, *, end_of_day: bool) -> str | None:
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.strftime("%d-%b-%Y")
        except ValueError:
            continue
    raise ValueError("Date must use YYYY-MM-DD or YYYY/MM/DD.")


def build_search_criteria(
    *,
    unread_only: bool = False,
    since: str | None = None,
    before: str | None = None,
    search_in: str | None = None,
    keyword: str | None = None,
) -> list[Any]:
    criteria: list[Any] = []
    if unread_only:
        criteria.append("UNSEEN")
    since_date = parse_imap_date(since, end_of_day=False)
    before_date = parse_imap_date(before, end_of_day=True)
    if since_date:
        criteria.extend(["SINCE", since_date])
    if before_date:
        criteria.extend(["BEFORE", before_date])
    if search_in and keyword:
        criteria.extend([search_in, keyword])
    if not criteria:
        criteria.append("ALL")
    return criteria


def _search_uids(client: imaplib.IMAP4_SSL, criteria: list[Any], *, utf8_search: bool = False) -> list[str]:
    try:
        if utf8_search:
            status, data = client.uid("SEARCH", "CHARSET", "UTF-8", *criteria)
        else:
            status, data = client.uid("SEARCH", *criteria)
    except imaplib.IMAP4.error:
        if not utf8_search:
            raise
        fallback: list[Any] = []
        for item in criteria:
            if isinstance(item, bytes):
                fallback.append(item.decode("ascii", errors="ignore"))
            else:
                fallback.append(item.encode("ascii", errors="ignore").decode() if isinstance(item, str) else item)
        status, data = client.uid("SEARCH", *fallback)
    if status != "OK":
        raise MailError("Email search failed.")
    return data[0].decode().split() if data and data[0] else []


def _fetch_message(client: imaplib.IMAP4_SSL, uid: str, with_body: bool) -> dict[str, Any] | None:
    fetch_spec = "(RFC822)" if with_body else "(RFC822.HEADER)"
    status, raw = client.uid("FETCH", uid, fetch_spec)
    if status != "OK" or not raw or not raw[0]:
        return None
    raw_bytes = raw[0][1]
    entry: dict[str, Any] = {"uid": uid, **parse_email_headers(raw_bytes)}
    if with_body:
        entry["body"] = parse_email_body(raw_bytes)
    return entry


def list_emails(
    folder: str = "INBOX",
    limit: int = 10,
    unread_only: bool = False,
    with_body: bool = False,
    since: str | None = None,
    before: str | None = None,
) -> dict[str, Any]:
    client, _ = imap_connect()
    try:
        resolved = select_folder(client, folder)
        uid_list = _search_uids(
            client,
            build_search_criteria(unread_only=unread_only, since=since, before=before),
        )
        matched_count = len(uid_list)
        uid_list = uid_list[-max(limit, 0):]
        emails: list[dict[str, Any]] = []
        for uid in reversed(uid_list):
            entry = _fetch_message(client, uid, with_body=with_body)
            if entry:
                emails.append(entry)
        return {
            "folder": resolved,
            "total_found": matched_count,
            "returned": len(emails),
            "emails": emails,
        }
    finally:
        try:
            client.close()
        except Exception:
            pass
        client.logout()


def read_email(uid: str, folder: str = "INBOX") -> dict[str, Any]:
    client, _ = imap_connect()
    try:
        select_folder(client, folder)
        status, raw = client.uid("FETCH", uid, "(RFC822)")
        if status != "OK" or not raw or not raw[0]:
            raise MailError(f"Email UID={uid} was not found.")
        raw_bytes = raw[0][1]
        return {"uid": uid, **parse_email_headers(raw_bytes), "body": parse_email_body(raw_bytes)}
    finally:
        try:
            client.close()
        except Exception:
            pass
        client.logout()


def _matches_keyword(entry: dict[str, Any], field: str, keyword: str) -> bool:
    needle = keyword.casefold()
    targets: list[str] = []
    if field == "SUBJECT":
        targets = [entry.get("subject", "")]
    elif field == "FROM":
        targets = [entry.get("from", "")]
    elif field == "TO":
        targets = [entry.get("to", "")]
    elif field == "BODY":
        targets = [entry.get("body", "")]
    elif field == "TEXT":
        targets = [
            entry.get("subject", ""),
            entry.get("from", ""),
            entry.get("to", ""),
            entry.get("body", ""),
        ]
    return any(needle in value.casefold() for value in targets)


def search_emails(
    keyword: str,
    folder: str = "INBOX",
    search_in: str = "SUBJECT",
    limit: int = 10,
    with_body: bool = False,
    since: str | None = None,
    before: str | None = None,
) -> dict[str, Any]:
    client, _ = imap_connect()
    try:
        resolved = select_folder(client, folder)
        field = search_in.upper()
        if field not in SEARCH_FIELDS:
            field = "SUBJECT"
        should_fallback_local = False
        uid_list: list[str] = []
        if keyword.isascii():
            try:
                uid_list = _search_uids(
                    client,
                    build_search_criteria(
                        since=since,
                        before=before,
                        search_in=field,
                        keyword=keyword,
                    ),
                    utf8_search=True,
                )
            except (imaplib.IMAP4.error, UnicodeEncodeError, MailError):
                should_fallback_local = True
        else:
            should_fallback_local = True

        emails: list[dict[str, Any]] = []
        matched_count = 0

        if should_fallback_local:
            candidate_uids = _search_uids(
                client,
                build_search_criteria(since=since, before=before),
            )
            for uid in reversed(candidate_uids):
                entry = _fetch_message(client, uid, with_body=True)
                if not entry or not _matches_keyword(entry, field, keyword):
                    continue
                matched_count += 1
                if len(emails) >= max(limit, 0):
                    continue
                if with_body:
                    emails.append(entry)
                else:
                    entry.pop("body", None)
                    emails.append(entry)
        else:
            matched_count = len(uid_list)
            uid_list = uid_list[-max(limit, 0):]
            for uid in reversed(uid_list):
                entry = _fetch_message(client, uid, with_body=with_body)
                if entry:
                    emails.append(entry)
        return {
            "keyword": keyword,
            "search_in": field,
            "folder": resolved,
            "total_found": matched_count,
            "returned": len(emails),
            "emails": emails,
        }
    finally:
        try:
            client.close()
        except Exception:
            pass
        client.logout()
