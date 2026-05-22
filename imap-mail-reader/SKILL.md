---
name: imap-mail-reader
description: Use a local read-only IMAP CLI to list, search, and read email from a configured mailbox without sending, deleting, or modifying messages.
---

# IMAP Mail Reader

Use this skill when the user asks to inspect recent mail, unread mail, a date range, a specific UID, or messages matching a subject/sender/body query.

## Public Wrapper

```bash
python3 scripts/imap-mail --help
python3 scripts/imap-mail list --limit 10
python3 scripts/imap-mail list --folder INBOX --unread-only
python3 scripts/imap-mail list --since YYYY-MM-DD --before YYYY-MM-DD
python3 scripts/imap-mail read UID
python3 scripts/imap-mail search "keyword" --search-in SUBJECT --limit 10
python3 scripts/imap-mail search "sender name" --search-in FROM --with-body
```

## Configuration

Set credentials outside the repository:

- `IMAP_HOST`
- `IMAP_PORT`, default `993`
- `IMAP_USERNAME`
- `IMAP_PASSWORD`
- `IMAP_CREDENTIAL_ENV`, optional path to a local env file
- `IMAP_USERNAME_SUFFIX`, optional suffix appended when the username lacks `@`

The optional env file may contain `KEY=VALUE` or `export KEY=VALUE` lines. Do not commit that file.

## Behavior

- `list` supports `--limit`, `--folder`, `--unread-only`, `--with-body`, `--since`, and `--before`.
- `read` fetches one message by IMAP UID.
- `search` supports `SUBJECT`, `FROM`, `TO`, `BODY`, or `TEXT`.
- `--since` and `--before` accept `YYYY-MM-DD` or `YYYY/MM/DD`.
- The CLI is read-only and does not send, delete, archive, or mark messages.

## Agent Rules

- Use `list --limit N` for a quick recent-mail view.
- Use date filters for date-bounded requests.
- Use `--unread-only` when the user asks for unread mail.
- Avoid `--with-body` unless the user asks for content or the header summary is insufficient.
- Never show credentials or put passwords in commands.
