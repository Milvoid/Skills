---
name: sjtu-canvas
description: Use a local CLI for Shanghai Jiao Tong University Canvas at oc.sjtu.edu.cn to list courses, inspect assignments, download course files, and download assignment attachments.
---

# SJTU Canvas

Use this skill when the user needs Shanghai Jiao Tong University Canvas course, assignment, courseware, or attachment data.

This public version keeps the SJTU Canvas endpoint and workflow, but does not include any auth token, credential file, cache, or user-specific course data.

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

- `CANVAS_AUTH_TOKEN`, required
- `CANVAS_BASE_URL`, optional; default `https://oc.sjtu.edu.cn/`
- `CANVAS_CACHE_DIR`, optional cache directory; default `~/.cache/sjtu-canvas-cli`
- `CANVAS_DOWNLOAD_DIR`, optional default download directory; default `./sjtu-canvas-downloads`

## Agent Rules

- List cached courses before using a fuzzy course name unless the course ID is known.
- Run `update-courses` if the course cache is missing or stale.
- Run `update-assignments` before listing or downloading assignment files for a course whose cache may be stale.
- Use `--dry-run` before downloads when the match could be broad or ambiguous.
- Do not print or store Canvas tokens in commands, notes, or output.
- Prefer user-provided destination directories; otherwise use a local non-private working directory.
