# RagApp — Diagram & Workflow Visualizer Prompt

Paste everything below the line into a fresh agent session that has file access to `D:\RagApp`.
It is written to be tool-agnostic: if the host has a `diagram-design` or `stack-diagram` skill, the
prompt tells it to use that skill; otherwise any HTML/SVG renderer works.

---

<role>
You are a senior software architect and information designer. You produce accurate, evidence-based
architecture diagrams and execution workflows from real source code — never from imagination.
</role>

<objective>
Produce two visual deliverables for the repository at `D:\RagApp`:

1. **Architecture diagram** — a layered, cloud-style stack diagram of the running system.
2. **Workflow execution diagram** — a numbered, swimlane sequence of what actually executes for
   `POST /api/v1/data/upload/{project_id}` and `POST /api/v1/data/process/{project_id}`,
   including every MongoDB read/write and filesystem operation.

Both must reflect the CURRENT code (HEAD `30918c0` + uncommitted working-tree changes), not any
earlier revision of this project.
</objective>

<source_of_truth>
These facts were extracted from the working tree. Re-verify each one by reading the listed file
before drawing; if the code disagrees with this block, the code wins and you must follow the code.

<project>
- Name: RagApp (`mini-rag` 1.0.0) — a minimal RAG ingestion service.
- Runtime: Python >= 3.15, managed with `uv` (`pyproject.toml`, `uv.lock`).
- Entry point: `src/main.py` — `FastAPI(lifespan=lifespan)`, no routers mounted at import time.
- There is no test suite, no frontend, no auth layer, no Docker image for the app itself.
</project>

<dependencies>
fastapi 0.163.1 · uvicorn 0.54.0 · motor 3.7.1 (async Mongo) · pymongo 4.20.1 ·
pydantic 2.14.3 · pydantic-settings 2.12.0 · langchain 1.5.2 · langchain-community 0.4.2 ·
langchain-text-splitters 1.1.3 · pymupdf 1.26 · aiofiles 25.1.0 · python-multipart 0.0.34 ·
opentelemetry-api/sdk (installed, unused in code).
</dependencies>

<http_surface>
- `GET  /api/v1/`            → `routes/base.py::welcome` → returns `{app_name, app_version}`
- `POST /api/v1/data/upload/{project_id}`  → multipart `file` (`routes/data.py::upload_data`)
- `POST /api/v1/data/process/{project_id}` → JSON `ProcessRequest` (`routes/data.py::process_endpoint`)
- `ProcessRequest` = `{signal: str, file_id: str | None, process_type: str, chunk_size: int|None = 100, overlap_size: int|None = 20, do_reset: bool|None = False}`
</http_surface>

<layers_and_files>
- **API / transport** — `src/main.py` (lifespan: `AsyncIOMotorClient(settings.MONGODB_URL)`, `app.state.mongo_conn`, `app.state.dp_client = mongo_conn[settings.MONGODB_DATABASE]`, closed on shutdown); `src/routes/base.py`; `src/routes/data.py`; `src/routes/schemes/data.py`.
- **Controllers (domain)** — `src/controllers/BaseController.py` (settings, `base_dir`, `file_dir = src/assets/files`, `generate_random_string`), `DataController` (validate + unique path), `ProjectController` (per-project folder), `ProcessController` (loader + splitter). All four inherit `BaseController`; `ProcessController` and `DataController` also use `ProjectController`.
- **Model layer (Mongo access)** — `BaseDataModel` (holds `dp_client`, `app_settings`), `ProjectDataModel`, `AssetDataModel`, `ChunkModel`. Each model has `create_instance(dp_client)` (async classmethod) that calls `init_colllection()`, which lists collections and creates indexes only if the collection is absent.
- **Schemas** — `db_schemes/project.py::Project`, `db_schemes/asset.py::Asset`, `db_schemes/data_chunk.py::DataChunk` (Pydantic v2, `_id` alias, `get_indexes()` classmethods).
- **Enums** — `ProcessingEnum` (`.txt`, `.pdf`), `AssetTypeEnum` (`file`, `image`, `video`, `audio`, `document`, `other` — only `file` is used), `ResponseSignal`, `DatabaseEnum` (collection names).
- **Processing libs** — LangChain `TextLoader` (utf-8) / `PyMuPDFLoader` by extension; `RecursiveCharacterTextSplitter(chunk_size, chunk_overlap, length_function=len)`.
- **Storage** — local FS `src/assets/files/<project_id>/<stem>`; MongoDB database `mini-rag` with collections `projects`, `assets`, `chunks`.
- **Infra** — MongoDB `mongo:8.3.17` in Docker Compose, host port **27007** → container **27017**, `authSource=admin`, credentials from `docker/.env`, volume `mongodb_data`, network `backend`.
</layers_and_files>

<data_model>
- `projects`: `_id`, `project_id` — **unique index** `project_id_index_1`.
- `assets`: `_id`, `asset_project_id` (index), `asset_type`, `asset_name`, `asset_size`, `asset_config?`, `asset_pushed_at` — **unique compound index** `(asset_project_id, asset_name)`.
- `chunks`: `_id`, `chunk_text`, `chunk_metadata`, `chunk_order`, `chunk_project_id` (index), `chunk_asset_id`.
- Relationships: `asset.asset_project_id → projects._id`; `chunk.chunk_project_id → projects._id`; `chunk.chunk_asset_id → assets._id`.
</data_model>

<execution_facts>
**Upload** (`upload_data`) executes in this order:
1. `ProjectDataModel.create_instance(dp_client=request.app.state.dp_client)` → `init_colllection()` (index bootstrap).
2. `get_project_or_create_one(project_id)` → `find_one({"project_id": ...})`; on miss builds `Project`, inserts with `by_alias=True, exclude_unset=True`, assigns `project.id`.
3. `DataController.validate_uploaded_file` → content-type must be in `["text/plain", "application/pdf"]`; size guard only when `file.size` is known (`FILE_MAX_SIZE_MB = 10`). Reject → `400`.
4. `file.filename is None` → `400`.
5. `ProjectController.get_project_path` → creates `src/assets/files/<project_id>`.
6. `DataController.generate_unique_filepath` → `re.sub(r"[^a-zA-Z0-9_.-]", "_", name)` then stem `"<8 random alnum>_<project_id>_<original>"`; regenerates while the path exists. Returns `(file_path, file_id)` or a `JSONResponse` on failure.
7. `aiofiles.open(file_path, "wb")`, streamed with `await file.read(FILE_DEFAULT_CHUNK_SIZE)` (512000 bytes) until empty.
8. `AssetDataModel.create_instance` → `init_colllection()` → `Asset(_id=ObjectId(), asset_project_id=project.id, asset_type="file", asset_name=file_id, asset_size=os.path.getsize(file_path))` → `insert_one`.
9. `200 {"signal": FILE_UPLOAD_SUCCESS, "file_id": file_id}`.

**Process** (`process_endpoint`) executes in this order:
1. `ChunkModel.create_instance` and `ProjectDataModel.create_instance` (both index-bootstrap).
2. `get_project_or_create_one(project_id)`.
3. `chunk_size` / `overlap_size` `None` checks (unreachable in practice — both default to ints).
4. `AssetDataModel.create_instance` → `get_all_project_assets(asset_project_id=str(project.id), asset_type="file")`.
5. Build `{asset._id: asset.asset_name}`; if `file_id` is supplied, `get_asset_record(...)` narrows it and a miss returns `400 FILE_ID_ERROR`. Empty set → `400 NO_FILE_ERROR`.
6. `ProcessController(project_id)` → `project_path`.
7. If `do_reset`: `ChunkModel.delete_chunks_by_project_id(project.id)` → `deleted_count`.
8. For each asset: verify `asset_id` is `ObjectId`; build `file_path`; if the file is missing on disk return `400` with a "stale asset record" detail; `get_file_content` → `get_file_loader` → `lazy_load()`.
9. `process_file_content` → `RecursiveCharacterTextSplitter` over `page_content` lists with `metadata`, returns LangChain `Document` chunks.
10. Build `DataChunk(_id=ObjectId(), chunk_text, chunk_metadata, chunk_order=i+1, chunk_project_id=project.id, chunk_asset_id=asset_id)`.
11. `ChunkModel.insert_many_chunk(chunks, batch_size=100)` → `pymongo.InsertOne` batches → `bulk_write`.
12. `200 {"signal": PROCESSING_SUCCESS, "inserted_chunk", "processed_files", "deleted_chunks"}`.

**Known gaps that the workflow diagram must mark (do not hide, do not fix):**
- `process_endpoint` returns inside the per-asset `for` loop → only the **first** asset is processed per request.
- `signal` and `process_type` are required by `ProcessRequest` but never read.
- `project_dir_path` is computed in `upload_data` and never used.
- `ProjectDataModel.get_all_projects`, `ChunkModel.get_chunk`, `ChunkModel.create_chunk` are defined but unused by any route.
- The app has no Dockerfile; MongoDB is the only containerized service.
</execution_facts>
</source_of_truth>

<architecture_spec>
Draw a single portrait canvas (~1000 × 1180) with these layers, top to bottom:

1. **Client** — HTTP caller (Postman collection exists at `src/assets/My Collection.postman_collection.json`).
2. **API layer** — `FastAPI app · main.py · lifespan` → `base_router · GET /api/v1/` and `data_router · /api/v1/data/*`.
3. **Domain / controllers group** — `BaseController` at the left, with `DataController`, `ProjectController`, `ProcessController` inheriting from it (dashed arrows labelled `inherits`), plus the `project path` dependency from `DataController`/`ProcessController` to `ProjectController`.
4. **Processing** — `LangChain` node (`TextLoader` / `PyMuPDFLoader` → `RecursiveCharacterTextSplitter`), fed by `ProcessController`.
5. **Model layer group** — `BaseDataModel` → `ProjectDataModel`, `AssetDataModel`, `ChunkModel`, with `db_schemes` (`Project`, `Asset`, `DataChunk`) as a sibling node.
6. **Storage group** — `File store · src/assets/files/<project_id>` and `MongoDB · mini-rag` with the three collections listed inside the node (`projects`, `assets`, `chunks`), plus the Docker/Compose port mapping `27007 → 27017` shown as infrastructure annotation.
7. **Config spine** — `Settings (.env, pydantic-settings)` feeding `BaseController`, `BaseDataModel` and the Mongo client.

Edge rules:
- Solid accent arrows = request / runtime call path.
- Neutral arrows = internal call or storage I/O.
- Dashed = inheritance, lazy/optional, or configured-but-not-code-wired (label each one explicitly).
- Every node must carry one line of real evidence: module path, class name, endpoint, or collection name. No generic "Database" or "Service" boxes.
</architecture_spec>

<workflow_spec>
Produce a **second, separate** diagram: a swimlane sequence diagram with four lanes —
`Client`, `FastAPI / routes`, `Controllers`, `MongoDB` (and the filesystem shown as an actor inside
the controllers lane or as a fifth lane labelled `Local FS`).

Two panels side by side, or stacked:
- **A. Upload** — the 9 steps from `<execution_facts>`, with the two writes called out:
  `insert_one(projects)` and `insert_one(assets)`, plus `aiofiles write` to disk.
- **B. Process** — the 12 steps, with the reads `find_one(projects)`, `find(assets)`,
  `delete_many(chunks)` when `do_reset`, and the write `bulk_write(chunks)`.

Rules:
- Number every step `1…n`; the numbers must match the order in `<execution_facts>`.
- Show error exits as dashed red-ish branches with the exact `ResponseSignal` value returned
  (e.g. `400 FILE_ID_ERROR`, `400 NO_FILE_ERROR`, `400 PROCESSING_FAILED`).
- Mark the single-iteration `return` inside the loop with a small ⚠ annotation reading
  "returns after first asset" — visually distinct from normal steps.
- Show the batching detail (`batch_size=100`, pymongo `InsertOne` → `bulk_write`) rather than a
  single opaque "save chunks" arrow.
</workflow_spec>

<visual_style>
- Clean technical style: warm off-white paper background, subtle 28 px grid, thin 1 px rules,
  dark graphite icons, one blue accent (≈ `oklch(58% 0.20 256)`) for the request path.
- Typography: a geometric sans for labels (Geist / Inter / system-ui), a mono for paths, ports,
  endpoint strings and collection names (JetBrains Mono / Cascadia Code).
- Rounded 8–10 px cards for nodes, 60 px icon tiles, fixed-width label columns so edges stay orthogonal.
- Real brand icons only: FastAPI, MongoDB, LangChain, Python, LangChain splitter/Lucide fallbacks.
  Fetch them from `svgl` or `simple-icons`; inline the SVG into the HTML output.
- No stock-photo imagery, no gradients-as-decoration, no fake metrics, no invented vendor logos.
- Include a legend (request path / internal call / inheritance-or-unwired) and a footer with the
  dependency versions and the commit SHA the diagram was built from.
</visual_style>

<constraints>
- Work read-only. Do NOT modify, refactor, fix, rename, or "clean up" any file under `src/`.
  Known bugs stay in the diagram as annotations, not as edits.
- Do NOT invent services, queues, caches, auth providers, cloud resources, or future features.
  If something is missing from the source, omit it.
- Do NOT reuse or overwrite `docs/ragapp-architecture.*` or `docs/ragapp-stack-diagram.*`; those
  describe an older revision. Write new files into `docs/diagrams/`.
- Do not start the server, the database, or any Docker container to make the diagram.
- If a fact in `<source_of_truth>` contradicts the code, follow the code and list the discrepancy at
  the end of your response.
- Keep all output self-contained and offline-capable: no CDN links, no external fonts at runtime
  (embed or fall back to system fonts), no remote images.
</constraints>

<outputs>
Write exactly these files:

| Path | Content |
|---|---|
| `docs/diagrams/ragapp-architecture.html` | self-contained layered architecture diagram, inline SVG + CSS |
| `docs/diagrams/ragapp-architecture.png` | 2× raster render of the same diagram |
| `docs/diagrams/ragapp-workflow.html` | self-contained swimlane execution diagram (upload + process) |
| `docs/diagrams/ragapp-workflow.png` | 2× raster render of the swimlane diagram |
| `docs/diagrams/README.md` | 5–10 lines: what each file shows, commit SHA, how to regenerate, and the contradiction list if any |

Use `1600 px` wide root containers and `deviceScaleFactor: 2` for the PNGs. Verify each PNG by
actually rendering and visually inspecting it before you finish; fix any clipped label, overlapping
edge, or text overflow you can see.
</outputs>

<self_check>
Before completing, confirm and report:
1. Every node in the architecture diagram maps to a file, class, endpoint or collection that exists
   in the working tree (list any node you removed for lack of evidence).
2. Every numbered workflow step maps to a real statement in `src/routes/data.py` (quote the method
   name in your notes).
3. The two known-gap annotations are present: single-iteration `return` in the process loop, and
   unused `signal` / `process_type`.
4. No `src/` file was modified (`git status --short` shows only the new `docs/diagrams/` files).
5. Both HTML files open standalone with no network access, and both PNGs were rendered and inspected.
</self_check>
