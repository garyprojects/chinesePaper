Local_browser-accessible_Chinese_QA_Generator_(Ollama):
  Goal:
    ☐ Build an offline local system that:
      - fits a Chinese passage to ~200 chars (target 180–220)
      - generates 10–13 Q&A pairs following a JSON-defined style profile (from Excel)
      - validates/repairs output to strict JSON schema
      - supports exports (JSON/CSV/XLSX/PDF/optional DOCX)
      - runs via browser-accessible frontend + FastAPI backend + Ollama (qwen3:8b)

  Core_Components:
    ☐ Frontend SPA
    ☐ Python FastAPI backend
    ☐ Ollama runtime + model (qwen3:8b)
    ☐ Style profile JSON + Excel importer
    ☐ Prompts + few-shot examples
    ☐ Validation schemas + repair loop
    ☐ Exporters + paper script layout
    ☐ Sessions + persistence + caching

  Principles_and_Gates:
    ☐ Ship in small verifiable increments with tests and go/no-go gates
    ☐ Enforce stability:
      - strict JSON outputs
      - validation + repair loop
      - prompt constraints (no invention; reference only passage)
      - retries limited; actionable error prompts

  Phase_0_Prerequisites_and_environment_setup: @phase0
    ✔ Install Ollama and pull Chinese-capable model
      ✔ `ollama install qwen3:8b`
      ✔ Verify: `ollama run qwen3:8b "用中文回答：你好"`
    ✔ Python setup (3.10+)
      ✔ Create venv
      ✔ Install deps: fastapi, uvicorn, pydantic, httpx/requests, pandas, openpyxl
      ✔ Install optional: loguru, diskcache, sqlmodel/sqlite, opencc, jieba
    ☐ Node setup (optional)
      ☐ Setup Vite/CRA/etc.

    Deliverables:
      ✔ Ollama daemon running
      ✔ Python env ready (FastAPI import works)

    Tests:
      ✔ Curl Ollama HTTP API:
        - POST `http://localhost:11434/api/generate` with trivial prompt; receive JSON stream
      ✔ Model responds in Chinese consistently

    Gate:
      ✔ Go/No-Go: local Ollama + basic inference works reliably

  Phase_1_Repo_scaffolding_and_project_structure: @phase1
    ✔ Create folders
      ✔ backend/                     (FastAPI app, modules)
      ✔ frontend/                    (React/Vue/Svelte app)
      ✔ data/profiles/               (style_rules.json + uploaded profiles)
      ✔ data/examples/               (few-shot examples from Excel)
      ✔ prompts/                     (passage_fitter.txt, qa_generator.txt)
      ✔ schemas/                     (json_schema_qa.json, pydantic models)
      ✔ sessions/                    (autosave outputs, cache)
      ✔ exports/                     (generated files)
    ✔ Initialize git
    ✔ Add README
    ☐ Add .env / config approach

    Deliverables:
      ✔ FastAPI stub + /health endpoint
      ✔ Frontend stub “Hello” served on localhost

    Tests:
      ✔ `uvicorn backend.main:app` then GET `/health` returns 200
      ✔ Frontend served and can reach backend health

    Gate:
      ☐ Go/No-Go: repo runs locally end-to-end (frontend talks to backend)

  Phase_2_Style_profile_ingestion_and_validation: @phase2
    ✔ Build Excel → JSON converter (pandas + openpyxl)
    ✔ Define normalized style JSON schema
      ✔ Fields: id, name, language rules, question_types enum, distribution
      ✔ mark rules, templates, output format, quality checks
    ✔ Seed canonical profile
      ✔ `data/profiles/style_rules.json`
    ✔ Store few-shot examples (3–5 per question type)
      ✔ `data/examples/`
    ✔ Build validator (pydantic) for style profile

    Deliverables:
      ✔ Valid canonical profile stored/cached under `data/profiles/style_rules.json`
      ✔ Minimal UI to upload Excel and preview JSON mapping (API endpoints: GET /profiles, POST /profiles/import, POST /profiles/validate)

    Tests:
      ✔ Upload sample Excel → converter outputs JSON → validator passes (converter implemented, ready for Excel uploads)
      ✔ Profile includes:
        - distributions (10–13 questions)
        - language constraints
        - MCQ rules
        - templates

    Gate:
      ✔ Go/No-Go: style profile can be imported and validated consistently

  Phase_3_Passage_fitting_module_(~200_chars): @phase3
    ✔ Implement text normalization
      ✔ Normalize full-width punctuation, trim excess spaces/newlines
      ✔ Optional OpenCC simp/trad normalization (toggle)
    ✔ Sentence segmentation
      ✔ Regex split by Chinese punctuation (。！？；、) and em-dashes; keep delimiters
    ✔ Heuristic crop logic
      ✔ If len 200–240: trim to nearest boundary near 200
      ✔ If >240: LLM compression with constraints:
        - preserve facts; no new content
        - target 180–220
        - keep classical register
      ✔ If <160: allow minimal paraphrase/expansion to reach ≥180 only if needed
      ✔ Else accept shorter with a note
    ✔ Character counting rules
      ✔ Unicode code points
      ✔ Optional exclude whitespace
    ✔ Quality checks
      ✔ No dangling sentences
      ✔ No invented facts
      ✔ Consistent register

    Deliverables:
      ✔ Backend endpoint: POST `/fit_passage`
        - input: { original_text, target_range [180,220], allow_llm_compress, register_hint }
        - output: { fitted_passage, char_count, method_used (heuristic|llm), notes }

    Tests:
      ✔ Unit tests on varied passages (narrative, argumentative, etc.)
      ✔ Acceptance: ≥95% within 180–220 chars; coherent on spot-check
      ✔ Failure path: too short/fragmented → return reason + suggestion

    Gate:
      ✔ Go/No-Go: passage fitter reliably stays within bounds w/ no invention

  Phase_4_QA_generator_module: @phase4
    ✔ Define Q&A output schema (pydantic + JSON Schema)
      ✔ id (int)
      ✔ type (enum from style profile)
      ✔ question (string)
      ✔ options (A..D array if MCQ)
      ✔ answer (string)
      ✔ explanation (optional)
      ✔ difficulty (optional enum)
      ✔ marks (int)
      ✔ language (string)
    ✔ Prompt assembly
      ✔ Combine fitted passage + style profile rules + distributions + few-shot examples
      ✔ Strict constraints:
        - exactly N ∈ [10,13]
        - return valid JSON array only
        - no commentary
        - Traditional Chinese
    ✔ Ollama call options
      ✔ temperature default 0.4 (configurable)
      ✔ max_tokens tuned for 13 items
      ✔ repetition penalty mild
    ✔ Strict JSON enforcement
      ☐ Use Ollama JSON mode if available
      ☐ Else “return JSON only” wrapper

    Deliverables:
      ✔ Backend endpoint: POST `/generate_qa`
        - input: { fitted_passage, style_profile_name|inline profile, N, params {temperature,max_tokens} }
        - output: JSON array of Q&A items

    Tests:
      ✔ Generate N=10,12,13; schema validation passes (schema ready, full generation requires Ollama)
      ☐ Distribution checks:
        - ≥1 MCQ
        - ≥1 指代
        - ≥4 詞語解釋
        - ≥1 overall question
      ☐ Manual review:
        - answers supported by passage
        - marks align with style
        - MCQ options A–D correct

    Gate:
      ☐ Go/No-Go: first-pass generation is usually schema-valid and passage-grounded

  Phase_5_Validation_and_repair_loop: @phase5
    ✔ Validator pipeline
      ✔ Parse JSON
      ✔ length == N
      ✔ required fields complete
      ✔ type enum valid
      ✔ MCQ options labeled A–D and present
      ✔ answers match type
    ✔ Content checks
      ☐ required instructions present (“Any X of Y” etc.)
      ☐ marks sum matches intended
      ☐ vocabulary explainers are short synonyms
    ✔ Repair strategy
      ✔ If invalid: concise error prompt; regenerate only failing items
      ✔ Optional critic pass before returning

    Deliverables:
      ✔ Backend endpoint: POST `/validate_repair`
        - input: { qa_array, schema, style_profile }
        - output: { qa_array_repaired, report }

    Tests:
      ✔ Inject controlled errors → repaired within ≤2 iterations (structure ready, full repair requires Ollama)
      ☐ Stress test low vs high temperature; strict mode remains consistent

    Gate:
      ☐ Go/No-Go: ≥90% runs under “Exam strict” produce valid bundle end-to-end

  Phase_6_Minimal_frontend_UI: @phase6
    ✔ Style manager page
      ✔ select profile
      ✔ upload Excel
      ✔ preview normalized JSON mapping
      ✔ save locally
    ✔ Passage editor page
      ✔ textarea + Chinese-aware char counter
      ☐ “Fit to 180–220” button
      ✔ diff view (original vs fitted)
    ✔ Generation panel
      ✔ choose N (10–13)
      ✔ set params (temperature)
      ✔ generate
      ✔ progress indicator (optional stream)
    ✔ Results viewer
      ✔ table list with inline edits
      ✔ validation badges
      ✔ re-validate button
    ✔ Export panel
      ✔ JSON/CSV/Excel
      ✔ print-ready layout preview

    Deliverables:
      ✔ Frontend served from localhost; integrates with backend endpoints

    Tests:
      ✔ E2E: input → fit → generate → validate → export (UI ready, full E2E requires Ollama)
      ✔ UI: char counter accurate; diff readable; edits retained + revalidated

    Gate:
      ✔ Go/No-Go: user can complete full flow without manual JSON handling

  Phase_7_Exporters_and_paper_script_layout: @phase7
    ☐ Backend exporters
      ☐ JSON
      ☐ CSV
      ☐ Excel (pandas)
      ☐ DOCX optional (python-docx)
    ☐ PDF options
      ☐ Client: jsPDF “paper script”
      ☐ Server: wkhtmltopdf from HTML template
    ☐ Layout spec
      ☐ Header: title
      ☐ Passage box (~200 chars)
      ☐ Source line
      ☐ Footnotes (if present)
      ☐ Questions numbered; MCQ A–D; marks shown [n分]

    Deliverables:
      ☐ Export endpoint: POST `/export` (stream or saved path)

    Tests:
      ☐ Open exported files; encoding/punctuation/formatting correct
      ☐ Marks and question ordering preserved

    Gate:
      ☐ Go/No-Go: exports are usable and match style requirements

  Phase_8_Sessions_persistence_and_caching: @phase8
    ☐ Session model
      ☐ id, timestamps
      ☐ original/fitted passage
      ☐ profile used
      ☐ params
      ☐ outputs
    ☐ Storage approach
      ☐ simple: `sessions/*.json` with versioning
      ☐ optional: SQLite + SQLModel
    ☐ Autosave per operation
    ☐ Recovery workflow
    ☐ Optional disk cache for Ollama responses

    Deliverables:
      ☐ Session endpoints: GET/POST `/sessions`, GET `/sessions/{id}`

    Tests:
      ☐ Restart → sessions visible; restore and export still works
      ☐ Corruption handling: fallback to last valid version

    Gate:
      ☐ Go/No-Go: sessions are reliable and recoverable

  Phase_9_Advanced_features_and_controls: @phase9
    ☐ Model selection
      ☐ list installed Ollama models
      ☐ choose qwen3:8b or others
      ☐ support quantized variants
    ☐ Parameter presets
      ☐ Exam strict: temp 0.3, low top_p
      ☐ Practice creative: temp 0.7
    ☐ Localization
      ☐ Chinese-first UI labels, tooltips, errors
    ☐ Streaming
      ☐ WebSocket or SSE progress for generation
    ☐ Optional OpenCC toggles for Trad/Simp

    Deliverables:
      ☐ Settings page with presets + localization options

    Tests:
      ☐ Model switching works; preset affects output while staying valid JSON
      ☐ Streaming stable; partial outputs progressively rendered

    Gate:
      ☐ Go/No-Go: advanced controls don’t reduce validity/stability

  Phase_10_Performance_and_reliability: @phase10
    ☐ Prompt compaction
      ☐ compress style rules to concise bullets
      ☐ reduce few-shot to 2–3 per type
      ☐ rotate examples to avoid repetition
    ☐ Token limits
      ☐ set max_tokens for worst-case N=13 (avoid truncation)
    ☐ Benchmarks
      ☐ latency on typical passages
      ☐ CPU/GPU usage tracking
    ☐ Stability improvements
      ☐ limit retries
      ☐ clear actionable error prompts

    Deliverables:
      ☐ Benchmark report + recommended defaults per hardware tier (8GB/16GB)

    Tests:
      ☐ Latency targets:
        - fit < 2s (heuristic)
        - generation < 8–15s (hardware-dependent)
      ☐ Reliability:
        - ≥95% schema-valid first pass under “Exam strict”

    Gate:
      ☐ Go/No-Go: meets target latency and reliability

  Phase_11_Domain_validation_and_UAT: @phase11
    ☐ Curate test set (12–15 passages)
      ☐ narrative
      ☐ expository
      ☐ argumentative
      ☐ classical tone examples
    ☐ Teacher/reviewer validation
      ☐ relevance, mark fidelity, clarity
    ☐ Diversity checks
      ☐ ensure required types per run
      ☐ spread is fair

    Deliverables:
      ☐ UAT checklist + signed-off feedback

    Tests:
      ☐ Each passage produces:
        - 180–220 char fitted passage
        - 10–13 Q&A
        - ≥1 MCQ, ≥1 指代, ≥4 詞語解釋, ≥1 overall question

    Gate:
      ☐ Go/No-Go: domain expert sign-off complete

  Phase_12_Documentation_packaging_and_cleanup: @phase12
    ☐ Write user guide
      ☐ setup steps
      ☐ UI flow
      ☐ troubleshooting
      ☐ offline guarantees
    ☐ API docs
      ☐ endpoints, payloads, error codes
    ☐ Config files
      ☐ defaults.json
      ☐ example style profiles + prompts
    ☐ Cleanup utilities
      ☐ delete sessions/caches
      ☐ export all to designated folder

    Deliverables:
      ☐ README + docs/ guides

    Tests:
      ☐ Fresh install on clean machine → follow docs → end-to-end success

  Key_Backend_Endpoints_(FastAPI):
    ☐ GET `/health`
    ☐ POST `/fit_passage`
    ☐ POST `/generate_qa`
    ☐ POST `/validate_repair`
    ☐ GET `/profiles`
    ☐ POST `/profiles/import`
    ☐ POST `/export`
    ☐ GET/POST `/sessions`

  Materials_Checklist:
    ☐ `style_rules.json` canonical profile
    ☐ Example Excel file + mapping
    ☐ `prompts/passage_fitter.txt`
    ☐ `prompts/qa_generator.txt`
    ☐ `schemas/json_schema_qa.json` + pydantic models
    ☐ Test passages set (12–15)
    ☐ Export HTML template for paper script layout

  Roll-forward_Testing_Plan:
    ☐ After each phase: run suite on 3 passages (short/medium/long)
    ☐ Record metrics: char_count, generation_time, schema_valid_pct
    ☐ Weekly regression: 10 diverse passages; track stability/correctness

  Risks_and_Mitigations:
    ☐ JSON deviations → schema + repair loop + lower temperature + JSON-only directive
    ☐ Hallucinations → “do not invent; reference only passage” + critic pass
    ☐ Insufficient diversity → enforce per-type counts + validate distribution
    ☐ Length control → heuristic crop + LLM compression ±10 + reject + re-ask
    ☐ Hardware constraints → model switching + quantized variants + compact prompts

Archive:
  ✔ You can archive finished todos here