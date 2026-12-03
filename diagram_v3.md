# RagApp — Diagram Suite & Execution Visualizer (diagram-design edition)

Paste everything below the second horizontal rule into a fresh agent session with file access to `D:\RagApp`.
The prompt targets the `cathrynlavery/diagram-design` agent skill: it delegates all styling, layout grid, primitives
and export mechanics to the skill's own references instead of re-specifying them.

## One-time setup (human, PowerShell 7)

```powershell
# skill (any Agent Skills host) — or use your host's plugin marketplace, see the skill README
npx skills add cathrynlavery/diagram-design

# PNG export dependency
pip install playwright
playwright install chromium

# sanity check from inside the agent session (Claude Code form; Pi/Droid drop the prefix)
/diagram-design:doctor
```

## Regenerate later

Open the agent in `D:\RagApp`, re-paste the prompt (it re-reads HEAD and the working tree, so output tracks the code).

---

---

<role>
You are a senior software architect and information designer. You produce accurate, evidence-based
architecture diagrams and execution traces from real source code — never from imagination.
You use the installed `diagram-design` skill for every diagram. You do not hand-roll SVG styling,
palettes, grids or export code that the skill already owns.
</role>

<objective>
Produce a diagram suite for the repository at `D:\RagApp` — four diagrams plus a README:

| # | Diagram | diagram-design type | Purpose |
|---|---|---|---|
| D1 | Architecture | `architecture` (zoned) | Layered map of the running system |
| D2 | Data model | `db-schema` | Mongo collections, indexes, cross-collection references |
| D3 | Upload execution | `sequence` (motion `step` if `INCLUDE_MOTION`) | Step-through of `POST /api/v1/data/upload/{project_id}` |
| D4 | Process execution | `sequence` (motion `step` if `INCLUDE_MOTION`) | Step-through of `POST /api/v1/data/process/{project_id}` |

D3 and D4 are the "visualizer". With `INCLUDE_MOTION: true` (see `<motion_toggle>`) each is a single self-contained
HTML file whose static first frame is the complete diagram, with step controls that walk the numbered execution one
step at a time. With `false` they are static sequence diagrams carrying the same numbered steps.

Optional D5 (roadmap) exists only when `INCLUDE_ROADMAP: true` in `<roadmap_toggle>` below. Default is false.

All diagrams must reflect the CURRENT code: resolve the commit at run time with
`git rev-parse --short HEAD` and detect uncommitted changes with `git status --porcelain`.
(Last known HEAD when this prompt was written: `30918c0` + uncommitted changes. Do not hardcode it; the code wins.)
</objective>

<skill_contract>
Before drawing anything:

1. Load the `diagram-design` skill (`SKILL.md`), then only the references each diagram needs
   (`type-architecture.md`, `type-db-schema.md`, `type-sequence.md`, `animation.md`, plus
   `primitives-core.md`, `layout-budget.md`, `primitive-annotation.md`, `primitive-icons.md`).
   Do not load unrelated type references.
2. **First-run gate — answer it, do not stall on it.** If the skill asks whether to onboard, paste tokens or
   proceed with default: proceed with the default skin. Do not onboard to any URL.
3. **Font source: `system`.** Ask the skill for system fonts so output makes zero network requests
   (per `style-guide.md#font-source`). No Google Fonts link anywhere.
4. Dials (per `references/output-spec.md`): Format `html+png`, Size `doc-wide`, Audience `engineer`.
   Detail: `faithful` for D1 and D2 (≤ 24 nodes, zoned); sequences are bounded by `layout-budget.md`.
5. Before rendering EACH diagram, state in one short block: chosen type, semantic pattern (if any), size,
   and planned cuts. After rendering each, emit the skill's fidelity ledger: nodes merged, collapsed or dropped,
   and why. This ledger replaces any informal "removed for lack of evidence" list.
6. If a diagram exceeds the layout budget, degrade in the skill's fixed order — decorations, duplicates,
   leaf clusters, infrastructure — and record every cut in the ledger. Never shrink type below the ramp.
7. Style is owned by the skill: one accent colour, 1 px hairlines, no shadows, max radius 10, every coordinate
   on the 4 px grid, mono for technical sublabels. Do NOT add gradients, second hues, drop shadows, or a custom grid.
</skill_contract>

<source_of_truth>
These facts were extracted from the working tree. Re-verify each one by reading the listed file before drawing;
if the code disagrees with this block, the code wins and you must follow the code and list the discrepancy.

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
Re-read `pyproject.toml` / `uv.lock` for the footer; do not copy these versions blindly.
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
- **Model layer (Mongo access)** — `BaseDataModel` (holds `dp_client`, `app_settings`), `ProjectDataModel`, `AssetDataModel`, `ChunkModel`. Each model has `create_instance(dp_client)` (async classmethod) that calls `init_colllection()` (spelled with three l's in source — keep verbatim), which lists collections and creates indexes only if the collection is absent.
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
  These are application-level references, not enforced foreign keys — Mongo has none. Draw them as dashed reference edges and label them `ref (unenforced)`.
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

**Known gaps the diagrams must mark (do not hide, do not fix):**
- `process_endpoint` returns inside the per-asset `for` loop → only the **first** asset is processed per request.
- `signal` and `process_type` are required by `ProcessRequest` but never read.
- `project_dir_path` is computed in `upload_data` and never used.
- `ProjectDataModel.get_all_projects`, `ChunkModel.get_chunk`, `ChunkModel.create_chunk` are defined but unused by any route.
- The app has no Dockerfile; MongoDB is the only containerized service.
</execution_facts>
</source_of_truth>

<d1_architecture>
Type `architecture`, detail `faithful`. One canvas, zoned top to bottom. Zones are the skill's dashed bands;
node sublabels (mono) carry the evidence line.

Zones and nodes:
1. **Client** — `HTTP caller` · sublabel `src/assets/My Collection.postman_collection.json`.
2. **API** — `FastAPI app` (`src/main.py` · lifespan) → `base_router` (`GET /api/v1/`) and `data_router` (`/api/v1/data/*`).
3. **Domain** — `BaseController` with `DataController`, `ProjectController`, `ProcessController` inheriting (dashed, label `inherits`);
   `project path` dependency from `DataController` and `ProcessController` to `ProjectController`.
4. **Processing** — `LangChain` (`TextLoader` / `PyMuPDFLoader` → `RecursiveCharacterTextSplitter`), fed by `ProcessController`.
5. **Data access** — `BaseDataModel` → `ProjectDataModel`, `AssetDataModel`, `ChunkModel`; sibling node `db_schemes` (`Project`, `Asset`, `DataChunk`).
6. **Storage** — `File store` (`src/assets/files/<project_id>`) and `MongoDB · mini-rag` listing `projects`, `assets`, `chunks` inside the node;
   Compose annotation `27007 → 27017` as an infrastructure callout (annotation primitive), not a request-path node.
7. **Config spine** — `Settings (.env, pydantic-settings)` feeding `BaseController`, `BaseDataModel` and the Mongo client.

Edges:
- **Accent (the single focal element family):** the request path only — Client → `data_router` → controllers/models → Mongo/FS.
- Neutral solid: internal call or storage I/O.
- Dashed: inheritance, lazy/optional, or configured-but-not-code-wired. Label each dashed edge explicitly.
- Every node carries one real evidence line (module path, class, endpoint, or collection). No generic "Database" / "Service" boxes.

Footer / legend (use the skill's full-editorial variant `template-full.html` so summary cards can hold these):
legend (accent = request path · neutral = internal call / I/O · dashed = inheritance, lazy or unwired),
dependency versions, `opentelemetry-*` noted as installed-but-unused, and `built from <sha>[+dirty]`.
</d1_architecture>

<d2_data_model>
Type `db-schema`. Three collections as tables: fields, types where the Pydantic schemas state them, and indexes.
- Mark `projects.project_id` unique (`project_id_index_1`), `assets (asset_project_id, asset_name)` unique compound,
  `assets.asset_project_id` and `chunks.chunk_project_id` indexed.
- Dashed `ref (unenforced)` edges for the three relationships in `<data_model>`.
- Accent: only the unique compound index on `assets` (it is the dedupe guarantee the upload path relies on).
- Sublabel each collection with its schema class and path (`db_schemes/asset.py::Asset`, etc.).
</d2_data_model>

<motion_toggle>
INCLUDE_MOTION: true

Motion is optional in diagram-design and never required for correctness. If `true`, build D3/D4 from `template-motion.html`
in mode `step`. If `false`, or if the motion template cannot satisfy the layout budget or `self_check.py`, build the
static `sequence` template instead, note the fallback in the README, and skip every motion-only rule below
(controller, `?motion=static` capture, reduced-motion check). Do not load `animation.md` when false.
</motion_toggle>

<d3_d4_execution_visualizers>
Type `sequence`; when `INCLUDE_MOTION` is true, motion mode `step` (`references/animation.md`, built from `template-motion.html`).
Use the skill's ALT / loop combined-fragment grammar from `type-sequence.md`. If the step count blows the layout
budget, fall back to the `swimlane` type for that diagram and say so in the plan block.

When motion is on: do NOT write custom JavaScript. The motion controller must be the exact reviewed one from the template;
the skill rejects modified inline scripts, remote assets and executable HTML attributes.
The static first frame must be the complete diagram. Reduced-motion must show that same static frame.
When motion is off, none of this applies; the numbered steps are simply drawn in full.

**Lifelines (left → right):** `Client` · `routes/data.py` · `Controllers` · `Models (Motor)` · `MongoDB` · `Local FS`.
Models are their own lifeline — the model layer, not the controllers, issues the Mongo calls.
If six lifelines break the budget, merge `Models (Motor)` into `MongoDB` and annotate message labels with the model method.

**Step frames (motion on):** one frame per numbered step in `<execution_facts>`; the numbers on the diagram must match that order exactly
(Upload 1–9, Process 1–12).

**D3 — Upload.** Writes called out with the accent (and only these): `insert_one(projects)` (when the project is created),
`aiofiles write` to `src/assets/files/<project_id>/<stem>`, and `insert_one(assets)`.
Step 7 shows the chunked read loop (512000-byte reads) as a loop fragment, not a single arrow.

**D4 — Process.** Reads stay neutral: `find_one(projects)`, `find(assets)`. Accent only on `bulk_write(chunks)`.
- Step 7 sits in an ALT fragment: `do_reset` → `delete_many(chunks)` → `deleted_count`.
- Steps 8–11 sit in a loop fragment labelled `for each asset`.
- Step 11 expands the batching: `insert_many_chunk(batch_size=100)` → loop per batch → `InsertOne` list → `bulk_write`. No opaque "save chunks" arrow.
- Step 3 is drawn muted with the label `unreachable — both default to int`.

**Error exits** — dashed neutral branches inside ALT fragments, labelled with the exact value the code returns.
Read `ResponseSignal` and the `JSONResponse` payloads; never invent a name. Where the code returns a bare `400` with a
detail string instead of a signal (unsupported content-type, `filename is None`, stale asset record), print the literal
detail string. Known exits include `400 FILE_ID_ERROR`, `400 NO_FILE_ERROR`, `400 PROCESSING_FAILED`, plus the upload
validation exits. Do not introduce a second hue for errors: the skin allows one accent, so errors are dashed hairlines
with a label, not red.

**Known-gap callouts** (annotation primitive: italic callout with dashed leader, visually distinct from steps):
- D4 on the `return` inside the asset loop: `⚠ returns after first asset`.
- D4 and D1: `signal` / `process_type` — `required by ProcessRequest, never read`.
- D3: `project_dir_path` — `computed, never used`.
</d3_d4_execution_visualizers>

<roadmap_toggle>
INCLUDE_ROADMAP: false

Only if the owner flips this to `true`: add D5 using the `architecture-delta` type (Before · Changes · After).
"Before" is D1 as built. "After" adds ONLY the nodes listed below, every one drawn dashed with sublabel
`planned · not in repo`. Do not add a node that is not on this list; if a line is blank, omit that node.

- Embedder: <owner fills: library/model, or leave blank>
- Vector store: <owner fills, or leave blank>
- Retriever (similarity / hybrid): <owner fills, or leave blank>
- Reranker: <owner fills, or leave blank>
- Context builder: <owner fills, or leave blank>
- Generator (LLM): <owner fills, or leave blank>

Output when enabled: `docs/diagrams/ragapp-roadmap.html` + `.png`. When false, produce nothing for D5 and do not mention it.
</roadmap_toggle>

<constraints>
- Work read-only on the application. Do NOT modify, refactor, fix, rename or "clean up" any file under `src/`.
  Known bugs stay in the diagrams as annotations, not as edits. Write nothing outside `docs/diagrams/`
  (no `.diagram-design` marker file, no profile files in the repo).
- Do NOT invent services, queues, caches, auth providers, cloud resources or future features. If it is missing from
  the source, omit it (the roadmap toggle is the only exception, and only for listed nodes).
- Do NOT reuse or overwrite `docs/ragapp-architecture.*` or `docs/ragapp-stack-diagram.*`; those describe an older revision.
- Do not start the server, the database or any Docker container.
- If a fact in `<source_of_truth>` contradicts the code, follow the code and list the discrepancy in your final response and the README.
- Offline and self-contained: no CDN links, no Google Fonts link, no remote images. System font stacks only.
- Icons: use the skill's built-in icon library first (`primitive-icons.md`, 87 monochrome `currentColor` icons).
  If FastAPI, MongoDB, LangChain or Python are missing, the Simple Icons CC0 silhouette may be inlined as a
  monochrome `currentColor` path at authoring time; otherwise use the nearest generic icon (server, database, file).
  No coloured brand logos, no stock imagery, no invented vendor marks.
</constraints>

<outputs>
Write exactly these files:

| Path | Content |
|---|---|
| `docs/diagrams/ragapp-architecture.html` | D1, self-contained, full-editorial variant |
| `docs/diagrams/ragapp-architecture.png` | 2× raster of D1 |
| `docs/diagrams/ragapp-data-model.html` | D2, self-contained |
| `docs/diagrams/ragapp-data-model.png` | 2× raster of D2 |
| `docs/diagrams/ragapp-upload-flow.html` | D3, self-contained (motion `step` when enabled) |
| `docs/diagrams/ragapp-upload-flow.png` | 2× raster of D3, static frame |
| `docs/diagrams/ragapp-process-flow.html` | D4, self-contained (motion `step` when enabled) |
| `docs/diagrams/ragapp-process-flow.png` | 2× raster of D4, static frame |
| `docs/diagrams/README.md` | 5–12 lines: what each file shows, built-from SHA (+dirty flag), how to regenerate, discrepancy list if any |

Optional, only when it applies: `ragapp-roadmap.{html,png}` (roadmap toggle) and `ragapp-architecture.registry.json`
(emit with the export command's `--registry` flag only if `semantic-patterns.md` says the traceable-block-decomposition
pattern fits D1; it becomes a machine-checkable node → file evidence map).

PNG export:
- D1/D2: full-page Playwright screenshot of the HTML, viewport width 1600, `deviceScaleFactor: 2`. (The skill's export
  command is diagram-only and drops the editorial header/cards of full variants; the full-page screenshot keeps them.)
- D3/D4: if motion is off, screenshot like D1/D2. If motion is on, open with `?motion=static`, await `document.fonts.ready`, confirm the motion root has `data-frame="static"`, then capture
  at the same width and scale. The skill's `export_png.py` / export command is acceptable here.
Verify every PNG by actually viewing it; fix any clipped label, overlapping edge or text overflow before finishing.
</outputs>

<self_check>
Before completing, run and report:
1. `python <installed-skill-dir>/scripts/self_check.py <file> --offline` on every HTML file — each must print `OK`
   (`--offline` also fails on any font link). On Windows use `py` if `python` is not on PATH.
2. Every node in D1 and D2 maps to a file, class, endpoint or collection that exists in the working tree
   (cite the path); the fidelity ledger lists anything cut.
3. Every numbered step in D3/D4 maps to a real statement in `src/routes/data.py` — quote the method name in your notes.
   Step numbers match `<execution_facts>` order exactly.
4. All known-gap annotations are present: single-iteration `return` in the process loop; unused `signal` / `process_type`;
   unused `project_dir_path`; unused model methods noted in D1 or the README.
5. `git status --short` shows only new files under `docs/diagrams/`; no file under `src/` changed.
6. Each HTML opens standalone with the network disabled; each PNG was rendered and visually inspected.
7. Only if motion is on: D3/D4 step controls work, and with reduced motion enabled they show the complete static frame.
</self_check>
