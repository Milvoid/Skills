---
name: daily-brief
description: Build a concise daily brief from configured local sources such as course tasks, email, reminders, calendar events, chat notifications, and feed or article indexes.
---

# Daily Brief

Use this skill when the user asks for a daily brief, daily digest, "today's priorities", or a short multi-source summary.

This public version is configuration-driven. Do not assume any specific school, employer, chat room, account, calendar, reminder list, or local path.

## Source Configuration

Read source choices from the user's request or environment-specific notes. If not configured, ask for the missing source names instead of inventing them.

Typical sources:

- SJTU Canvas: `python3 ../sjtu-canvas/scripts/canvas ...`
- IMAP mail: `python3 ../imap-mail-reader/scripts/imap-mail ...`
- Apple Reminders: `remindctl ... --json`
- Apple Calendar: `apple-calendar-cli ... --json`
- Local chat CLI: a user-provided command such as `wx ... --json`
- Article/feed index: a user-provided command that returns title, time, summary, and URL
- Browser extraction: `opencli browser <session> open <url>` followed by `extract` when a linked article must be read

## Workflow

1. Determine the local date and compute a recent window, usually from two days ago through tomorrow's open interval.
2. Refresh configured course/task caches if the user enabled a course source.
3. List recent unread or important email without fetching full bodies by default.
4. Read only the body of messages that look relevant, urgent, or explicitly requested.
5. List overdue, today, and upcoming reminders.
6. List calendar events for the next week.
7. Query configured chat rooms or notification sources for the recent window.
8. Query configured feed or article accounts, then open and extract only relevant linked articles.
9. Summarize; do not dump raw records.

## Example Commands

```bash
python3 ../sjtu-canvas/scripts/canvas update-courses
python3 ../sjtu-canvas/scripts/canvas list-courses
python3 ../sjtu-canvas/scripts/canvas update-assignments "Course Name"
python3 ../sjtu-canvas/scripts/canvas list-assignments "Course Name"
```

```bash
python3 ../imap-mail-reader/scripts/imap-mail list --since YYYY-MM-DD --before YYYY-MM-DD --limit 20
python3 ../imap-mail-reader/scripts/imap-mail read UID
```

```bash
remindctl open --json
remindctl today --json
apple-calendar-cli list-events --from YYYY-MM-DD --to YYYY-MM-DD --json
```

```bash
wx history "Chat Name" --since YYYY-MM-DD --until YYYY-MM-DD -n 100 --json
wx biz-articles --account "Account Name" --since YYYY-MM-DD --until YYYY-MM-DD -n 20 --json
```

## Output Shape

```text
Daily Brief

1. Tasks and Coursework
- ...

2. Recent Mail
- ...

3. Reminders and Calendar
- ...

4. Chat or Notification Updates
- ...

5. Relevant Articles or Feeds
- ...

6. Today's Priorities
- ...
```

## Agent Rules

- Keep the final brief short and action-oriented.
- Label missing or unavailable sources instead of hiding the failure.
- Use the user's configured source names; never hard-code private chat rooms, accounts, courses, or organizations.
- Do not include private raw messages, email bodies, or article text unless needed for the summary.
- If a source returns many records, keep only the most urgent or relevant items.
