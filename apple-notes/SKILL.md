---
name: apple-notes
description: Use the memo CLI on macOS to list, search, create, edit, move, delete, or export Apple Notes.
---

# Apple Notes

Use `memo notes` when the user explicitly wants to manage Apple Notes on macOS.

## Prerequisites

- Install with `brew tap antoniorodr/memo && brew install antoniorodr/memo/memo`.
- Grant Automation access to Notes.app if macOS prompts.
- Some operations are interactive and require a terminal.

## Commands

```bash
memo notes
memo notes -f "Folder Name"
memo notes -s "search query"
memo notes -a
memo notes -a "Note title"
memo notes -e
memo notes -d
memo notes -m
memo notes -ex
```

## Agent Rules

- Use search or folder filtering before opening interactive edit/delete/move flows.
- Do not use this skill for plain files, Markdown documents, or a note that should live outside Notes.app.
- Mention that notes with images or attachments may not be editable through the CLI.
