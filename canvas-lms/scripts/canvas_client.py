from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote, urljoin, urlparse

import requests

DEFAULT_TIMEOUT = 30


class CanvasError(RuntimeError):
    """Raised when Canvas returns an unexpected response."""


@dataclass(frozen=True)
class CanvasCourse:
    id: int
    name: str
    code: str | None = None
    workflow_state: str | None = None


@dataclass(frozen=True)
class CanvasAssignment:
    id: int
    name: str
    html_url: str | None = None
    due_at: str | None = None
    unlock_at: str | None = None
    lock_at: str | None = None
    points_possible: float | None = None
    submission_types: tuple[str, ...] = ()


class CanvasClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        base_url = base_url or os.environ.get("CANVAS_BASE_URL", "").strip()
        token = token or os.environ.get("CANVAS_AUTH_TOKEN", "").strip()
        if not base_url:
            raise CanvasError("Missing Canvas base URL. Set CANVAS_BASE_URL.")
        if not token:
            raise CanvasError("Missing Canvas auth token. Set CANVAS_AUTH_TOKEN.")
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }
        )

    def api_url(self, path: str) -> str:
        path = path.lstrip("/")
        if not path.startswith("api/"):
            path = f"api/v1/{path}"
        return urljoin(self.base_url, path)

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        response = self.session.get(
            self.api_url(path), params=params, timeout=self.timeout
        )
        self._raise_for_status(response)
        return response.json()

    def paginated(
        self, path: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        next_url = self.api_url(path)
        request_params = {"per_page": 100}
        if params:
            request_params.update(params)

        items: list[dict[str, Any]] = []
        while next_url:
            response = self.session.get(
                next_url, params=request_params, timeout=self.timeout
            )
            self._raise_for_status(response)
            payload = response.json()
            if not isinstance(payload, list):
                raise CanvasError(f"Expected a list from {path}, got {type(payload)}")
            items.extend(payload)
            next_url = response.links.get("next", {}).get("url")
            request_params = None
        return items

    def courses(self, include_past: bool = False) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "include[]": ["term", "total_students"],
        }
        if include_past:
            params["state[]"] = ["available", "completed"]
        else:
            params["state[]"] = ["available"]
            params["enrollment_state"] = "active"
        return self.paginated("courses", params=params)

    def assignments(self, course_id: int) -> list[dict[str, Any]]:
        return self.paginated(
            f"courses/{course_id}/assignments",
            params={"include[]": ["submission", "rubric"]},
        )

    def modules(self, course_id: int) -> list[dict[str, Any]]:
        return self.paginated(
            f"courses/{course_id}/modules",
            params={"include[]": ["items"]},
        )

    def files(self, course_id: int, folder_id: int | None = None) -> list[dict[str, Any]]:
        if folder_id is None:
            return self.paginated(f"courses/{course_id}/files")
        return self.paginated(f"folders/{folder_id}/files")

    def folders(self, course_id: int) -> list[dict[str, Any]]:
        return self.paginated(f"courses/{course_id}/folders")

    def folder_files_recursive(self, course_id: int) -> list[dict[str, Any]]:
        folders = self.folders(course_id)
        files: list[dict[str, Any]] = []
        for folder in folders:
            folder_id = folder.get("id")
            if folder_id is None:
                continue
            for item in self.files(course_id, folder_id=int(folder_id)):
                item.setdefault("folder_path", folder.get("full_name"))
                files.append(item)
        return files

    def assignment(self, course_id: int, assignment_id: int) -> dict[str, Any]:
        return self.get(f"courses/{course_id}/assignments/{assignment_id}")

    def download_file(
        self,
        file_info: dict[str, Any],
        target_dir: Path,
        overwrite: bool = False,
    ) -> Path:
        url = file_info.get("url")
        if not url:
            raise CanvasError(f"File has no download URL: {file_info}")

        filename = safe_filename(file_info.get("display_name") or file_info.get("filename") or "file")
        target_dir.mkdir(parents=True, exist_ok=True)
        target = unique_path(target_dir / filename, overwrite=overwrite)

        with self.session.get(url, stream=True, timeout=self.timeout) as response:
            self._raise_for_status(response)
            with target.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        handle.write(chunk)
        return target

    def download_url(
        self,
        url: str,
        target_dir: Path,
        filename: str | None = None,
        overwrite: bool = False,
    ) -> Path:
        url = urljoin(self.base_url, url)
        target_dir.mkdir(parents=True, exist_ok=True)
        with self.session.get(url, stream=True, timeout=self.timeout) as response:
            self._raise_for_status(response)
            name = filename or filename_from_response(response) or filename_from_url(url)
            target = unique_path(target_dir / safe_filename(name), overwrite=overwrite)
            with target.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        handle.write(chunk)
        return target

    def _raise_for_status(self, response: requests.Response) -> None:
        if response.ok:
            return
        try:
            detail = response.json()
        except ValueError:
            detail = response.text[:500]
        raise CanvasError(
            f"Canvas request failed: {response.status_code} {response.reason} "
            f"for {response.url}\n{detail}"
        )


def safe_filename(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", "_", value).strip()
    value = re.sub(r"\s+", " ", value)
    return value or "untitled"


def unique_path(path: Path, overwrite: bool = False) -> Path:
    if overwrite or not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    index = 1
    while True:
        candidate = parent / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    tail = parsed.path.rstrip("/").rsplit("/", maxsplit=1)[-1]
    return unquote(tail) if tail else "download"


def filename_from_response(response: requests.Response) -> str | None:
    disposition = response.headers.get("Content-Disposition", "")
    match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', disposition)
    if not match:
        return None
    return requests.utils.unquote(match.group(1))


def filter_by_text(items: Iterable[dict[str, Any]], keyword: str | None) -> list[dict[str, Any]]:
    if not keyword:
        return list(items)
    lowered = keyword.lower()
    return [
        item
        for item in items
        if lowered
        in " ".join(str(item.get(key, "")) for key in ("name", "display_name", "filename", "folder_path")).lower()
    ]
