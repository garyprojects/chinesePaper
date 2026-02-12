# Plan: Local, browser-accessible Q&A generator with Ollama

**Description**: This plan outlines a clear architecture, a concrete set of libraries, and the necessary materials (models, prompts, style files, schemas) to implement a local, browser-based system with Ollama. This system will fit a Chinese passage to approximately 200 characters and generate 10–13 Q&A pairs matching a JSON-defined style.

## Goal and constraints

*   Run entirely on a local machine, no cloud dependencies.
*   Browser-based UI for ease of use and portability.

## Flow

1.  User inputs an original Chinese passage on the text box.
2.  System trims or lightly edits to ~200 Chinese characters suitable for a paper script.
3.  System generates 11–13 question–answer pairs following a style defined in an Excel file.
4.  Output should be well-structured and easy to export (JSON/CSV/Excel/Docx/PDF).
5.  Robust to LLM formatting issues; works offline; Chinese-first model support.

## High-level architecture (local only)

### Frontend (browser)

*   Single-page web app (React/Vue/Svelte or vanilla web) served from `localhost`.
*   Screens for: style upload and mapping, passage input/fit, generation, review, and export.

### Backend (local service)

*   Orchestration API that:
    *   Loads style rules from a “style profile” JSON called `style_rules.JSON`.
    *   Preprocesses passage (cleaning, sentence-aware crop, light edits).
    *   Crafts prompts and calls `Ollama` over HTTP for:
        *   Passage fitting to ~200 chars.
        *   Q&A generation with strict formatting constraints.
    *   Validates and repairs LLM outputs (schema check, auto-regenerate if needed).
    *   Caches sessions and outputs on disk.

### LLM runtime

*   `Ollama` daemon running a Chinese-capable instruction-tuned model.

### Local data

*   Style profiles: JSON derived from Excel (and few-shot examples).
*   User passages and generated artifacts stored locally.
*   Optional persistence (SQLite or flat JSON files) for sessions and history.

## Data flow

1.  **Startup**: Load or import style Excel → convert to JSON profile → cache for use in prompts.
2.  **User inputs passage** → passage fitting module produces a 200-char version (show diff/preview).
3.  **User confirms** → backend composes prompt using passage + style profile → calls `Ollama`.
4.  **Backend validates output** (schema + count 10–13) → repair loop if needed → returns to UI.
5.  **UI displays results** → user edits → export or save.

## Model selection (Ollama)

*   Using Chinese-capable instruction models:
    *   `qwen3:8b` from `Ollama` (Can be changed later)

### Generation parameters (tunable by the users)

*   **Temperature**: 0.3–0.7 (lower for strict formats, higher for creativity).
*   **Top_p, top_k**: defaults usually fine; can lower for consistency.
*   **Max tokens**: restrict to avoid overly long outputs; enforce exact N QAs.
*   **Repetition penalty** to reduce redundancy.

## Passage fitting (~200 Chinese characters)

### Goals

*   Preserve coherence, avoid cutting mid-sentence.
*   Minor edits only: trimming, slight paraphrase, compress redundancies, unify punctuation.
*   Maintain topical coverage for diverse questions.

### Pipeline

1.  Normalize punctuation (full-width Chinese punctuation), remove excessive spaces/line breaks.
2.  Sentence segmentation (Chinese punctuation-based).
3.  Heuristic crop:
    *   If ~200–240 chars: trim to nearest sentence boundary near 200.
    *   If >240 chars: LLM “compress to ~200 chars maintaining key facts and flow”; include constraints like “no new facts.”
    *   If <160 chars: allow minimal paraphrase/expansion to reach ~180–200 only if necessary for balance; else accept shorter with a note.
4.  Character count precisely measured by Unicode code points, not tokens.

### Quality check

*   No dangling sentences.
*   No invented facts.
*   Consistent register/style with the original.

### Libraries/tools

*   Chinese sentence splitting: `regex` + punctuation list or NLP libs (e.g., `jieba` for segmentation; optional).
*   Simplified/Traditional normalization (optional): `OpenCC`.
*   Text linting rules you define (illegal chars, duplicated punctuation).

## Style ingestion from Excel

### Expected Excel content (assumed; adapt to your file)

*   Question types (e.g., literal comprehension, inference, vocabulary-in-context, main idea, true/false, multiple-choice, short answer).
*   Distribution and counts (e.g., 3 literal, 3 inference, 2 vocabulary…).
*   Difficulty levels and cognitive skills (e.g., Bloom levels).
*   Formatting rules (e.g., answer explanation required or not; option labeling A/B/C/D; Chinese punctuation; no English letters).
*   Example Q&A pairs showing the exact style.

### Ingestion process

1.  Parse Excel and map columns to a normalized “style profile” JSON:
    *   `question_type` taxonomy and allowed fields per type.
    *   per-type prompts/templates (from examples).
    *   global constraints: count range (10–13), formatting, language, length/conciseness of answers, explanation policy.
2.  Extract 3–5 best examples per question type for few-shot prompting.
3.  Validate the style profile (required fields present).
4.  Store locally; allow users to edit/override rules in the UI.

### Libraries for Excel parsing

*   **Python backend**: `pandas` with `openpyxl`.
*   **Node backend**: `xlsx` (SheetJS).

**Tip**: If examples are heterogeneous, first have a one-time LLM pass (offline) to summarize style rules from examples into succinct bullet rules for prompt inclusion.

## Prompting and generation strategy

### Two-stage prompting

#### Passage Fitter

*   **Input**: Original passage.
*   **Instructions**: “Produce a coherent version at ~200 Chinese characters; preserve facts; avoid new content; keep Chinese punctuation; output only the final passage.”
*   **Optional**: ask for a brief list of preserved key points for internal validation (not displayed to user).

#### Q&A Generator

*   **Inputs**:
    *   The fitted passage (~200 chars).
    *   The style profile (rules + per-type distributions + examples).
    *   Output schema and count requirement (exactly N in [10, 13]).
*   **Instructions**:
    *   Generate exactly N items.
    *   Follow style, difficulty distribution.
    *   For each question, include fields:
        *   `id` (1..N)
        *   `type` (must be one of allowed types)
        *   `question` (Chinese)
        *   `options` (if multiple choice) with labels specified by style (e.g., A/B/C/D)
        *   `answer` (e.g., “B” or textual)
        *   `explanation`/解析 (if required by style)
        *   `difficulty` (if applicable)
    *   Language constraints: Chinese; no hallucinated content beyond passage if required.
*   **Output format**:
    *   JSON array or NDJSON, strictly formatted.
    *   If using `Ollama`’s JSON mode, enforce with “return only valid JSON” instruction.

### Validation and repair loop

*   Parse JSON; verify:
    *   Count is 10–13 and matches requested N.
    *   All required fields present; types and labels correct.
    *   Answers consistent with question type.
*   If invalid:
    *   Auto “re-ask” with a concise error summary and request only corrected items or full re-output.
    *   Optionally implement a “critic” pass: ask the LLM to check its own output for schema/style violations before returning.

### Determinism vs creativity

*   For consistent format, lower temperature and add few-shot examples.
*   For varied question phrasings, allow mild randomness.

## Backend stack and libraries (choose one primary stack)

### Python backend

*   **Framework**: `FastAPI`
*   **Excel**: `pandas`, `openpyxl`.
*   **Validation**: `pydantic` for strict JSON schema validation.
*   **Chinese text processing**: `regex`; `jieba` (optional); `opencc` (optional).
*   **HTTP client for Ollama**: `httpx`/`requests`.
*   **Storage**: local JSON files or SQLite (`sqlite3` + `SQLModel`/`SQLAlchemy`).
*   **Logging**: `loguru`.
*   **Caching**: `diskcache` or simple file cache.

## Frontend (browser) features and libraries

*   **Framework**: React/Vue/Svelte (or vanilla JS if minimal).

### Key UI blocks

#### Style manager

*   Select style profile.
*   Map columns to known fields.
*   Preview normalized style profile.
*   Persist locally (IndexedDB or backend).

#### Passage editor

*   Text area for original passage.
*   Character counter (Chinese-aware).
*   Fitted passage preview with diff highlighting.
*   Controls: target length (e.g., 180–220), “compress minimally,” “strict cropping.”

#### Generation panel

*   Choose number of Q&As (10–13).
*   Select style profile.
*   Show generation progress; stream tokens if supported.

#### Results viewer/editor

*   Tabular display of Q&As with type, question, options, answer, explanation.
*   Inline edit and validation indicators.
*   Export options: JSON, CSV, Excel, and print-ready layout.

#### Export to document

*   Paper script formatting (header with 200-char passage, numbered questions).
*   Optional PDF generation via client-side library (e.g., `jsPDF`) or server-side (e.g., `wkhtmltopdf` via backend).

*   **State management**: lightweight (Context API/Pinia) or simple local state.
*   **Communication**: REST or WebSocket for streamed LLM outputs (if using `Ollama` streaming).

## Configuration and controls

### Model selection and parameters

*   Select installed `Ollama` model; set temperature, `top_p`, max tokens, repetition penalty.
*   Presets per style (e.g., “Exam strict,” “Practice creative”).

### Safety and constraints

*   Strict JSON output toggle (enforce or relaxed).
*   Max generation retries and fallback strategies.

### Localization

*   UI Chinese language support; export templates for Chinese typography.

## Materials required

### Software

*   `Ollama` installed and running locally with chosen model(s) e.g `qwen3:8b`.
*   Backend runtime (Python 3.10+ or Node.js 18+).
*   Frontend build toolchain (if using a framework).

### Data and assets

*   **The Excel file defining style**:
    *   Clear columns for: `question_type`, format specifics (options required?), sample questions, sample answers, explanations, difficulty, notes.
    *   At least 3–5 high-quality examples per type.
*   **Prompt templates**:
    *   Passage Fitter prompt.
    *   Q&A Generator prompt that embeds:
        *   Style rules and constraints derived from Excel.
        *   Few-shot examples per type.
        *   Output schema and exact count requirement.
*   **JSON Schema for output validation specifying**:
    *   Array length (11–13).
    *   Fields per item: `id`, `type` (enum), `question` (string), `options` (array of labeled strings if MCQ), `answer` (string), `explanation` (string/optional), `difficulty` (enum/optional).
*   **Export templates**:
    *   Paper script layout (title, passage box, numbered QAs, answer key).

## Quality and reliability measures

*   Schema-first validation with clear user feedback on any invalid items.
*   Regeneration/repair loop with concise error prompts to the LLM.
*   Few-shot examples from the Excel style to anchor formatting.
*   Character counting and sentence boundary logic to protect passage coherence.
*   Manual review/edit capability in the UI.
*   Session autosave and versioning to avoid losing work.
*   Test set of passages covering different genres (narrative, expository, argumentative) to validate question diversity and robustness.

## Performance notes

*   **Keep prompts compact**:
    *   Convert style rules to concise bullet points.
    *   Use only a small set of examples per type (rotate if needed).
    *   Increase temperature slightly if outputs become repetitive.
*   Batch generation in one shot to ensure balanced distribution; avoid per-question calls unless necessary.
*   Stream responses to improve perceived latency.

## Security and privacy

*   No external calls; all data local.
*   Clearly store files in a user-designated local folder.
*   Provide a cleanup function to delete sessions and caches.

## Rollout plan (no code, conceptual steps)

1.  Using `qwen3:8b` in `Ollama`.
2.  Set up backend environment and libraries (Excel parsing, validation, HTTP client).
3.  Build the minimal UI:
    *   Style upload/import and preview.
    *   Passage editor with length fitter.
    *   Generation and results display with export.
4.  Create initial prompt templates and JSON schema.
5.  Validate with sample Excel-defined style and diverse passages.
6.  Optimize parameters and add presets for different model sizes.
7.  Add polish: export to PDF/Word, session management, dark mode.

## Risks and mitigations

### LLM deviates from JSON format

*   Use strict schema, JSON-mode if available, and a repair loop.
*   Lower temperature and add clear “do not add commentary” instructions.

### Hallucinated content in questions

*   Instruct model to reference only the passage except where style allows inference.
*   Add a “consistency check” pass to flag questions unsupported by the passage.

### Insufficient diversity of questions

*   Enforce type distribution in prompt; include explicit per-type counts.
*   Use few-shot examples per type and rotate them.

### Chinese tokenization and length control

*   Measure by characters; set a hard rule in the fitter prompt with permitted ±10 chars band.

### Performance on low-end hardware

*   Use smaller quantized models; provide “compact prompts” and reduce example count.

Generate the plan to build this system step by step so that we test it by different phases.