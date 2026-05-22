---
name: apple-reminders
description: Use remindctl on macOS to inspect and manage Apple Reminders, including lists, due dates, alarms, recurrence, priority, completion, deletion, and permission checks. Use this for Apple Reminders, not for agent scheduled jobs or calendar events.
---

# Apple Reminders

Use `remindctl` when the user wants reminders that sync through Apple Reminders/iCloud.

## Prerequisites

- macOS with Reminders.app.
- Install with `brew install steipete/tap/remindctl`.
- The terminal app must have Reminders access.
- Run `remindctl status --json` before mutating data if permission state is uncertain.

## Read

```bash
remindctl show --json
remindctl today --json
remindctl open --json
remindctl list --json
remindctl list "List Name" --json
remindctl status --json
```

## Create

```bash
remindctl add "Reminder title" --list "List Name" --due YYYY-MM-DD --json
remindctl add "Reminder title" --due "YYYY-MM-DD HH:mm" --alarm "YYYY-MM-DD HH:mm" --json
remindctl add "Reminder title" --repeat weekly --priority medium --json
```

Useful options include `--list`, `--due`, `--alarm`, `--notes`, `--repeat`, `--priority`, `--location`, `--radius`, and `--leaving`.

## Edit, Complete, Delete

```bash
remindctl edit REMINDER-ID --title "New title" --json
remindctl edit REMINDER-ID --list "New List" --json
remindctl complete REMINDER-ID --json
remindctl delete REMINDER-ID --json
```

Do not delete and recreate a reminder just to move it between lists; `edit --list` supports that directly.

## Date Rules

- Date-only inputs create all-day reminders.
- Date-time inputs create timed reminders.
- Use the user's provided date granularity; do not invent a time for a date-only reminder.

## Agent Rules

- Confirm title, list, and due date before creating a reminder if any are ambiguous.
- Do not assume the default reminder list has a fixed name.
- Reject unsupported private Reminders.app features such as sections, smart lists, attachments, or private urgency toggles.
- For non-Reminders scheduled agent prompts, use a scheduler skill instead.
