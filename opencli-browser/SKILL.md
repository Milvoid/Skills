---
name: opencli-browser
description: Use opencli browser to drive a real Chrome tab for page inspection, form filling, logged-in flows, ad-hoc extraction, screenshots, and network inspection when a site-specific adapter is unavailable.
---

# opencli-browser

Use `opencli browser` when the task needs a real browser session.

## Prerequisites

```bash
opencli doctor
```

Do not continue until `doctor` reports that Chrome, the extension, and the debug bridge are available.

## Session Model

Every browser command takes a session name:

```bash
opencli browser session-name open "https://example.com"
opencli browser session-name state
opencli browser session-name close
```

Use one stable session name for a multi-step flow. Bind an existing tab for logged-in pages:

```bash
opencli browser session-name bind
opencli browser session-name state
opencli browser session-name unbind
```

## Core Rules

- Inspect before acting: run `state` or `find` first.
- Prefer numeric refs from `state`/`find` over hand-written CSS selectors.
- After navigation or SPA route changes, wait and take a fresh `state`.
- Verify important writes with `get value`, `get text`, or another `state`.
- Use semantic locators such as `--role button --name Submit` when they are unique.
- Use `network` for JSON/API-backed data when it is more reliable than DOM scraping.
- Use `eval` only for read-only targeted extraction.

## Common Commands

```bash
opencli browser session-name state
opencli browser session-name state --source ax
opencli browser session-name find --css "button"
opencli browser session-name find --role button --name "Save"
opencli browser session-name screenshot /tmp/page.png
opencli browser session-name screenshot --annotate /tmp/page-refs.png
```

```bash
opencli browser session-name click 3
opencli browser session-name type 4 "user@example.com"
opencli browser session-name fill 5 "replacement text"
opencli browser session-name select 6 "United States"
opencli browser session-name get value 4
opencli browser session-name keys Enter
```

```bash
opencli browser session-name wait selector "[data-testid=account-menu]" --timeout 15000
opencli browser session-name extract --chunk-size 8000
opencli browser session-name network
opencli browser session-name network --detail CACHE-KEY
```

## Handling Forms

- Native `<select>` controls: use `select`.
- Custom React/Radix/Material UI dropdowns: `state`, click trigger, `state`, click option, verify.
- File inputs: use `upload` and respect `accept`/`multiple` metadata.
- Autocomplete fields may require `keys Enter` or clicking a suggestion after typing.

## Error Handling

Branch on structured error codes when available:

- `not_found` or `stale_ref`: take a fresh `state`.
- `selector_not_found`: use `find` or a looser selector.
- `selector_ambiguous`: narrow the selector or pass `--nth`.
- `option_not_found`: inspect the available options or use the exact live label.

## Cleanup

Close owned sessions when the task is done:

```bash
opencli browser session-name close
```
