# Public Skills

Public, sanitized agent skills derived from a private local skill set.

Each top-level directory is a standalone skill directory. Copy a directory into your agent's skills path, then install and configure any CLI named in that skill's `SKILL.md`.

## Skills

| Skill | Purpose | Main dependency |
| --- | --- | --- |
| `apple-calendar` | Manage Apple Calendar events on macOS | `apple-calendar-cli` |
| `apple-notes` | Manage Apple Notes on macOS | `memo` |
| `apple-reminders` | Manage Apple Reminders on macOS | `remindctl` |
| `canvas-lms` | Query Canvas LMS courses, assignments, and files | included Python wrapper, Canvas API token |
| `daily-brief` | Build a concise multi-source daily digest | configured local sources |
| `imap-mail-reader` | Read-only IMAP mail listing, search, and reading | included Python wrapper |
| `intelli-gallery` | Query a local image search service | included HTTP wrapper |
| `opencli-browser` | Drive Chrome via OpenCLI | `opencli` |
| `schedule-task` | Store scheduled agent prompts in local JSON | included Python wrapper |
| `weixin-cli` | Query local WeChat data through a wx CLI | `wx` |

## Security Notes

- No private paths, account names, tokens, chat identifiers, caches, or credential files are included.
- Configure secrets through environment variables or local files ignored by git.
- Generated caches, downloads, databases, sockets, logs, and env files are ignored by default.
- The included wrappers are intentionally generic and may need local configuration before use.

## Wrapper Configuration

`canvas-lms`:

```bash
export CANVAS_BASE_URL="https://canvas.example.edu/"
export CANVAS_AUTH_TOKEN="..."
```

`imap-mail-reader`:

```bash
export IMAP_HOST="imap.example.com"
export IMAP_USERNAME="user@example.com"
export IMAP_PASSWORD="..."
```

`intelli-gallery`:

```bash
export INTELLI_GALLERY_ENDPOINT="http://localhost:6123"
export INTELLI_GALLERY_API_KEY="..."
```

`schedule-task`:

```bash
export SCHEDULE_TASK_DB="$HOME/.local/share/agent-scheduler/schedules.json"
```

## License

MIT.
