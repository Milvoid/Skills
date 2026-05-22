---
name: weixin-cli
description: Use a local wx CLI to query locally available WeChat data such as sessions, messages, contacts, group members, favorites, article indexes, attachments, exports, and aggregate statistics.
---

# WeChat Local Data

Use this skill when the user asks to inspect local WeChat history, contacts, group messages, article indexes, favorites, attachments, exports, or message statistics.

This public version intentionally omits private database paths, key files, privileged initialization steps, and low-level decryption details. Follow the user's local wx CLI documentation for setup.

## Message Commands

```bash
wx sessions --json
wx unread --json
wx unread --filter private,group --json
wx new-messages --json
wx history "Chat Name" -n 100 --json
wx history "Chat Name" --since YYYY-MM-DD --until YYYY-MM-DD -n 100 --json
wx search "keyword" --in "Chat Name" --since YYYY-MM-DD -n 100 --json
```

Use `--json` when another step needs machine-readable output.

## Contacts And Groups

```bash
wx contacts --json
wx contacts --query "Name" --json
wx members "Group Name" --json
```

When a chat name is ambiguous, search contacts first and then use the exact display name or internal chat identifier provided by the CLI.

## Articles, Favorites, Attachments, Exports

```bash
wx biz-articles --json
wx biz-articles --account "Account Name" --since YYYY-MM-DD --until YYYY-MM-DD --json
wx favorites --json
wx favorites --query "keyword" --json
wx attachments "Chat Name" --kind image -n 100 --json
wx extract ATTACHMENT-ID -o ./image.jpg
wx export "Chat Name" --format markdown -o chat.md
wx stats "Chat Name" --since YYYY-MM-DD --json
```

## Agent Rules

- Treat all returned chat content as private user data.
- Summarize instead of dumping long raw histories unless the user asks for an export.
- Do not expose local key paths, database paths, or setup internals in responses.
- Do not run privileged setup commands unless the user explicitly asks and understands the local CLI requirement.
- For article URLs, use a browser extraction skill only when the title or digest is relevant enough to read the full article.
