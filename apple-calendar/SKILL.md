---
name: apple-calendar
description: Use apple-calendar-cli on macOS to inspect and manage Apple Calendar events, including listing calendars/events, reading event details, and creating, updating, deleting, or searching events.
---

# Apple Calendar

Use `apple-calendar-cli` when the user wants to work with Apple Calendar data on macOS.

## Prerequisites

- macOS with Calendar access granted to the terminal app.
- Install the CLI with `brew install sichengchen/tap/apple-calendar-cli`.
- Prefer `--json` for agent calls so results can be parsed reliably.

## Common Commands

```bash
apple-calendar-cli list-calendars --json
apple-calendar-cli list-events --from YYYY-MM-DD --to YYYY-MM-DD --json
apple-calendar-cli list-events --from YYYY-MM-DD --to YYYY-MM-DD --calendar CALENDAR-ID --json
apple-calendar-cli get-event EVENT-ID --json
```

Create an event:

```bash
apple-calendar-cli create-event \
  --title "Event title" \
  --start "YYYY-MM-DDTHH:MM:SS" \
  --end "YYYY-MM-DDTHH:MM:SS" \
  --calendar CALENDAR-ID \
  --location "Location" \
  --notes "Notes" \
  --json
```

Update or delete an event:

```bash
apple-calendar-cli update-event EVENT-ID --title "New title" --json
apple-calendar-cli update-event EVENT-ID --start "YYYY-MM-DDTHH:MM:SS" --end "YYYY-MM-DDTHH:MM:SS" --json
apple-calendar-cli delete-event EVENT-ID --json
```

## Date Rules

- Use ISO 8601 dates.
- Date-only values resolve to local midnight, so use the next day as `--to` when covering a full day.
- Do not invent a time when the user asked for an all-day event.

## Agent Rules

- List calendars before creating an event on a named calendar unless the calendar ID is already known.
- Re-list events if an event ID may be stale.
- Confirm ambiguous title, calendar, start time, or end time before mutating calendar data.
- If access is denied, direct the user to System Settings > Privacy & Security > Calendars.
