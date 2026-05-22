---
name: intelli-gallery
description: Search a local image index before using online image search, including semantic image search, OCR text, EXIF metadata, source-specific queries, and date ranges.
---

# Local Image Search

Use this skill when the user asks to find local photos, screenshots, or images by visual content, OCR text, metadata, date, device, or place.

## Public Wrapper

This public version includes a generic HTTP wrapper:

```bash
python3 scripts/local_image_search.py "query" --top-k 5 --json
python3 scripts/local_image_search.py "receipt text@ocr" "beach@vision" --date-from YYYY-MM-DD --date-to YYYY-MM-DD --json
```

The wrapper reads:

- `INTELLI_GALLERY_ENDPOINT`, default `http://localhost:6123`
- `INTELLI_GALLERY_API_KEY`, optional API key sent as `x-api-key`
- `INTELLI_GALLERY_ROOT`, optional root used to resolve relative result paths

## Query Conventions

Use `text@source` when the backend supports source routing. Common source names are examples only:

- `exif` for time, camera, location, or device metadata
- `ocr` for screenshots, document text, and chat text
- `vision` for visual or semantic image content

## Agent Rules

- Search local images first when the user asks for local photos or screenshots.
- Ask before falling back to online image search if local search returns no useful result.
- Do not send or upload images to a third party unless the user explicitly asks for that action.
- If the backend is unavailable, report that the local image search service is not running and include the endpoint used.
