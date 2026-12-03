# RagApp Architecture & Flow Diagrams

Built from commit `6ff8fc3+dirty`. Open any `.html` file directly in a browser (offline, no external fonts or CDNs).

- `ragapp-architecture.html` — System architecture (FastAPI, controllers, LangChain loaders/splitter, Motor/MongoDB, local FS, config spine).
- `ragapp-data-model.html` — MongoDB collections (`projects`, `assets`, `chunks`), field types, indexes, and unenforced references.
- `ragapp-upload-flow.html` — Interactive sequence diagram for `POST /api/v1/data/upload/{project_id}` (9 execution steps).
- `ragapp-process-flow.html` — Interactive sequence diagram for `POST /api/v1/data/process/{project_id}` (12 execution steps).

**Regenerate & verify:** Re-run `diagram-design` (`self_check.py <file> --offline` and `verify_geometry.py <file>`). PNG export was skipped (Playwright not installed).
**Code discrepancies vs `diagram_v3.md`:** Routers mount at import time in `src/main.py` (lifespan only manages MongoDB); `pyproject.toml` declares `ragapp 0.1.0`; `generate_unique_filepath` returns `(path, random_key + "_" + cleaned_name)`; bare HTTP 400 `{"signal": ...}` error payloads.
