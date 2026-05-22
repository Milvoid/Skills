---
name: canvas-lms
description: Use a local Canvas LMS CLI to list courses, inspect assignments, download course files, and download assignment attachments from a configured Canvas instance.
---

# Canvas LMS

Use this skill when the user needs Canvas LMS course, assignment, courseware, or attachment data.

This public version is generic. It does not include any institution-specific URL, token, cache, or course names.

## Public Wrapper

```bash
python3 scripts/canvas --help
python3 scripts/canvas update-courses
python3 scripts/canvas list-courses
python3 scripts/canvas update-assignments "Course Name"
python3 scripts/canvas list-assignments "Course Name"
```

Download course files:

```bash
python3 scripts/canvas download-course-files "Course Name" --keyword "Chapter" --dry-run
python3 scripts/canvas download-course-files "Course Name" --keyword "Chapter" --dest ./courseware
```

Download assignment attachments or linked files:

```bash
python3 scripts/canvas download-assignment-files "Course Name" "Assignment Name" --dry-run
python3 scripts/canvas download-assignment-files "Course Name" "Assignment Name" --dest ./assignment-files
```

## Configuration

Set credentials outside the repository:

- `CANVAS_BASE_URL`, for example `https://canvas.example.edu/`
- `CANVAS_AUTH_TOKEN`
- `CANVAS_CACHE_DIR`, optional cache directory; default `~/.cache/canvas-lms-cli`
- `CANVAS_DOWNLOAD_DIR`, optional default download directory; default `./canvas-downloads`

## Agent Rules

- List cached courses before using a fuzzy course name unless the course ID is known.
- Run `update-courses` if the course cache is missing or stale.
- Run `update-assignments` before listing or downloading assignment files for a course whose cache may be stale.
- Use `--dry-run` before downloads when the match could be broad or ambiguous.
- Do not print or store Canvas tokens in commands, notes, or output.
- Prefer user-provided destination directories; otherwise use a local non-private working directory.
