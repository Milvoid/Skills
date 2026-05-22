---
name: schedule-task
description: Create, list, update, and delete scheduled agent prompts or tasks using a local JSON store. Use this when the user wants an agent task to run later or recur; do not use it for Apple Reminders or calendar events.
---

# Scheduled Agent Tasks

Use this skill when the user asks to schedule an agent prompt or task for future execution.

This public version stores schedule records only. A separate runner or message gateway must execute due prompts in the user's environment.

## Public Wrapper

```bash
python3 scripts/scheduler.py add \
  --title "Task title" \
  --prompt "Prompt to execute later" \
  --run-at "YYYY-MM-DD HH:MM"

python3 scripts/scheduler.py add \
  --title "Daily check" \
  --prompt "Check the configured background services." \
  --run-at "YYYY-MM-DD HH:MM" \
  --recurring daily
```

The wrapper reads `SCHEDULE_TASK_DB`; if unset, it uses `~/.local/share/agent-scheduler/schedules.json`.

## Manage Tasks

```bash
python3 scripts/scheduler.py list
python3 scripts/scheduler.py update --id SCHEDULE-ID --title "New title"
python3 scripts/scheduler.py update --id SCHEDULE-ID --run-at "YYYY-MM-DD HH:MM"
python3 scripts/scheduler.py update --id SCHEDULE-ID --recurring none
python3 scripts/scheduler.py delete --id SCHEDULE-ID
```

## Agent Rules

- Do not ask the user to provide a new task ID; the wrapper generates UUIDs.
- Confirm ambiguous title, prompt, run time, or recurrence before creating a task.
- Use `YYYY-MM-DD HH:MM` unless the user provides a more precise timestamp.
- After changes, report `id`, `title`, `run_at`, and recurrence.
- Make clear that storage and execution are separate if the user's environment has no runner configured.
