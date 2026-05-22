from __future__ import annotations

import argparse
import os
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

try:
    from .canvas_client import (
        CanvasClient,
        CanvasError,
        filter_by_text,
        read_json,
        safe_filename,
        write_json,
    )
except ImportError:  # pragma: no cover - supports direct script execution.
    from canvas_client import (
        CanvasClient,
        CanvasError,
        filter_by_text,
        read_json,
        safe_filename,
        write_json,
    )


CACHE_DIR = Path(os.environ.get("CANVAS_CACHE_DIR", "~/.cache/sjtu-canvas-cli")).expanduser()
COURSES_CACHE = CACHE_DIR / "courses.json"
ASSIGNMENT_DIR = CACHE_DIR / "assignments"
DEFAULT_DOWNLOAD_DIR = Path(os.environ.get("CANVAS_DOWNLOAD_DIR", "./sjtu-canvas-downloads")).expanduser()


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attr = dict(attrs)
        href = attr.get("href")
        if href:
            self.links.append((href, attr.get("title") or attr.get("download")))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    client = CanvasClient()
    try:
        return args.func(args, client)
    except CanvasError as exc:
        print(f"Canvas error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="canvas",
        description="SJTU Canvas course and assignment helper.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    courses = subparsers.add_parser("update-courses", help="Fetch and cache course list.")
    courses.add_argument("--all", action="store_true", help="Include completed/past courses.")
    courses.set_defaults(func=cmd_update_courses)

    assignments = subparsers.add_parser(
        "update-assignments", help="Fetch and cache assignments for a course."
    )
    add_course_arg(assignments)
    assignments.add_argument(
        "--output-md",
        type=Path,
        help="Optional path for a human-readable Markdown summary.",
    )
    assignments.set_defaults(func=cmd_update_assignments)

    course_files = subparsers.add_parser(
        "download-course-files", help="Download course files/courseware."
    )
    add_course_arg(course_files)
    course_files.add_argument("--keyword", help="Only download files matching this keyword.")
    course_files.add_argument(
        "--folder-keyword", help="Only download files under folders matching this keyword."
    )
    course_files.add_argument(
        "--dest",
        type=Path,
        help="Destination directory. Defaults to CANVAS_DOWNLOAD_DIR/<course>/course_files.",
    )
    course_files.add_argument("--dry-run", action="store_true", help="List matched files without downloading.")
    course_files.add_argument("--overwrite", action="store_true", help="Overwrite existing files.")
    course_files.set_defaults(func=cmd_download_course_files)

    assignment_files = subparsers.add_parser(
        "download-assignment-files", help="Download links/files attached to an assignment."
    )
    add_course_arg(assignment_files)
    assignment_files.add_argument("assignment", help="Assignment id or cached name keyword.")
    assignment_files.add_argument("--keyword", help="Only download links matching this keyword.")
    assignment_files.add_argument(
        "--dest",
        type=Path,
        help="Destination directory. Defaults to CANVAS_DOWNLOAD_DIR/<course>/<assignment>.",
    )
    assignment_files.add_argument("--dry-run", action="store_true", help="List matched links without downloading.")
    assignment_files.add_argument("--overwrite", action="store_true", help="Overwrite existing files.")
    assignment_files.set_defaults(func=cmd_download_assignment_files)

    list_courses = subparsers.add_parser("list-courses", help="List cached courses.")
    list_courses.set_defaults(func=cmd_list_courses)

    list_assignments = subparsers.add_parser("list-assignments", help="List cached assignments.")
    add_course_arg(list_assignments)
    list_assignments.set_defaults(func=cmd_list_assignments)

    return parser


def add_course_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("course", help="Course id, exact id string, or cached course name keyword.")


def cmd_update_courses(args: argparse.Namespace, client: CanvasClient) -> int:
    courses = client.courses(include_past=args.all)
    courses = sorted(courses, key=lambda item: (item.get("name") or "", item.get("id") or 0))
    write_json(COURSES_CACHE, courses)
    print(f"Saved {len(courses)} courses to {COURSES_CACHE}")
    print_courses(courses)
    return 0


def cmd_update_assignments(args: argparse.Namespace, client: CanvasClient) -> int:
    course = resolve_course(args.course)
    assignments = client.assignments(int(course["id"]))
    assignments = sorted(assignments, key=lambda item: item.get("due_at") or item.get("name") or "")
    cache_path = assignment_cache_path(course)
    write_json(cache_path, assignments)
    print(f"Saved {len(assignments)} assignments to {cache_path}")
    print_assignments(assignments)
    if args.output_md:
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.write_text(assignments_markdown(course, assignments), encoding="utf-8")
        print(f"Wrote Markdown summary to {args.output_md}")
    return 0


def cmd_download_course_files(args: argparse.Namespace, client: CanvasClient) -> int:
    course = resolve_course(args.course)
    files = client.folder_files_recursive(int(course["id"]))
    if args.folder_keyword:
        needle = args.folder_keyword.lower()
        files = [item for item in files if needle in str(item.get("folder_path", "")).lower()]
    files = filter_by_text(files, args.keyword)
    destination = args.dest or DEFAULT_DOWNLOAD_DIR / course_dir_name(course) / "course_files"
    if args.dry_run:
        print(f"Matched {len(files)} files. Destination would be {destination}")
        for item in files:
            folder = item.get("folder_path") or ""
            name = item.get("display_name") or item.get("filename") or item.get("name")
            print(f"{item.get('id')}: {name} | {folder}")
        return 0

    downloaded = []
    for item in files:
        folder_path = item.get("folder_path")
        target_dir = destination
        if folder_path:
            target_dir = destination / safe_filename(str(folder_path))
        downloaded.append(client.download_file(item, target_dir, overwrite=args.overwrite))
    print(f"Downloaded {len(downloaded)} files to {destination}")
    for path in downloaded:
        print(path)
    return 0


def cmd_download_assignment_files(args: argparse.Namespace, client: CanvasClient) -> int:
    course = resolve_course(args.course)
    assignment_ref = resolve_assignment(course, args.assignment)
    assignment = client.assignment(int(course["id"]), int(assignment_ref["id"]))
    links = assignment_download_links(assignment)
    if args.keyword:
        needle = args.keyword.lower()
        links = [
            link
            for link in links
            if needle in f"{link['url']} {link.get('filename') or ''}".lower()
        ]
    destination = args.dest or DEFAULT_DOWNLOAD_DIR / course_dir_name(course) / safe_filename(assignment_ref["name"])
    if args.dry_run:
        print(f"Matched {len(links)} links. Destination would be {destination}")
        for link in links:
            print(f"{link.get('filename') or 'attachment'} | {link['url']}")
        return 0

    downloaded = []
    for link in links:
        downloaded.append(
            client.download_url(
                link["url"],
                destination,
                filename=link.get("filename"),
                overwrite=args.overwrite,
            )
        )
    print(f"Downloaded {len(downloaded)} files to {destination}")
    if not downloaded:
        print("No downloadable links were found in the assignment description.")
    for path in downloaded:
        print(path)
    return 0


def cmd_list_courses(args: argparse.Namespace, client: CanvasClient) -> int:
    print_courses(load_courses())
    return 0


def cmd_list_assignments(args: argparse.Namespace, client: CanvasClient) -> int:
    course = resolve_course(args.course)
    print_assignments(load_assignments(course))
    return 0


def resolve_course(value: str) -> dict[str, Any]:
    courses = load_courses()
    return resolve_item(courses, value, label="course")


def resolve_assignment(course: dict[str, Any], value: str) -> dict[str, Any]:
    assignments = load_assignments(course)
    return resolve_item(assignments, value, label="assignment")


def resolve_item(items: list[dict[str, Any]], value: str, label: str) -> dict[str, Any]:
    if value.isdigit():
        matches = [item for item in items if str(item.get("id")) == value]
    else:
        lowered = value.lower()
        matches = [
            item
            for item in items
            if lowered in f"{item.get('name', '')} {item.get('course_code', '')}".lower()
        ]

    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ValueError(f"No cached {label} matches {value!r}. Run update first if needed.")

    lines = [f"Multiple cached {label}s match {value!r}:"]
    for item in matches[:20]:
        lines.append(f"  {item.get('id')}: {item.get('name')}")
    raise ValueError("\n".join(lines))


def load_courses() -> list[dict[str, Any]]:
    if not COURSES_CACHE.exists():
        raise ValueError(f"No course cache found at {COURSES_CACHE}. Run update-courses first.")
    return read_json(COURSES_CACHE)


def load_assignments(course: dict[str, Any]) -> list[dict[str, Any]]:
    path = assignment_cache_path(course)
    if not path.exists():
        raise ValueError(
            f"No assignment cache found at {path}. Run update-assignments {course['id']} first."
        )
    return read_json(path)


def assignment_cache_path(course: dict[str, Any]) -> Path:
    return ASSIGNMENT_DIR / f"{course['id']}-{safe_filename(course.get('name') or 'course')}.json"


def course_dir_name(course: dict[str, Any]) -> str:
    return safe_filename(f"{course.get('id')}-{course.get('name') or 'course'}")


def print_courses(courses: list[dict[str, Any]]) -> None:
    for course in courses:
        code = course.get("course_code") or course.get("course_code")
        suffix = f" [{code}]" if code else ""
        print(f"{course.get('id')}: {course.get('name')}{suffix}")


def print_assignments(assignments: list[dict[str, Any]]) -> None:
    for item in assignments:
        due = item.get("due_at") or "no due date"
        print(f"{item.get('id')}: {item.get('name')} | due: {due}")


def assignments_markdown(course: dict[str, Any], assignments: list[dict[str, Any]]) -> str:
    lines = [f"# {course.get('name')} Assignments", ""]
    for item in assignments:
        lines.append(f"## {item.get('name')}")
        lines.append("")
        lines.append(f"- ID: `{item.get('id')}`")
        lines.append(f"- Due: `{item.get('due_at') or 'none'}`")
        lines.append(f"- Points: `{item.get('points_possible') or 'none'}`")
        if item.get("html_url"):
            lines.append(f"- URL: {item.get('html_url')}")
        description = html_to_text(item.get("description") or "").strip()
        if description:
            lines.append("")
            lines.append(description)
        lines.append("")
    return "\n".join(lines)


def assignment_download_links(assignment: dict[str, Any]) -> list[dict[str, str]]:
    links: list[dict[str, str]] = []
    for item in assignment.get("attachments") or []:
        url = item.get("url")
        if url:
            links.append(
                {
                    "url": url,
                    "filename": item.get("display_name") or item.get("filename") or item.get("name"),
                }
            )

    parser = LinkParser()
    parser.feed(assignment.get("description") or "")
    for href, title in parser.links:
        if is_downloadable_url(href):
            links.append({"url": href, "filename": title or filename_guess(href)})

    seen: set[str] = set()
    unique = []
    for link in links:
        if link["url"] in seen:
            continue
        seen.add(link["url"])
        unique.append(link)
    return unique


def is_downloadable_url(url: str) -> bool:
    lowered = url.lower()
    if "/files/" in lowered or "download=" in lowered:
        return True
    return bool(
        re.search(
            r"\.(pdf|docx?|xlsx?|pptx?|zip|rar|7z|csv|txt|tex|png|jpe?g)(?:\?|$)",
            lowered,
        )
    )


def filename_guess(url: str) -> str:
    return safe_filename(url.rstrip("/").rsplit("/", maxsplit=1)[-1] or "attachment")


def html_to_text(html: str) -> str:
    text = re.sub(r"(?i)<br\s*/?>", "\n", html)
    text = re.sub(r"(?i)</p\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return unescape(text).strip()


if __name__ == "__main__":
    raise SystemExit(main())
