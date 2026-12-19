# AGENTS.md

This file is the single source of project rules and architecture for **all AI coding agents**
(Claude Code, Codex, and others) when working with code in this repository.

See `version.txt` for project version history. See `TODO.md` for the full task backlog.

---

## ⚡ Правило для агентов: обновляй этот файл и TODO.md в конце каждой сессии

В конце каждой рабочей сессии (перед финальным коммитом):
1. Обнови раздел **«Last session summary»** и «Журнал сессий» внизу — что сделано, какие решения приняты, что отложено и почему.
2. Обнови раздел **«Next tasks»** (выше, в «Session continuity») — следующие приоритеты.
3. Обнови `TODO.md` — удали выполненные пункты (они уходят в `docs/CHANGELOG.md`), добавь новые.
4. Закоммити эти файлы вместе с остальными изменениями.

---

## Last session summary

**As of 2026-09-27** — Marked plans compile to YAML without an LLM; conservative rules cover 29/59 valid golden variants. An experimental compact LLM output format and Garmin duplicate-replacement mode are implemented, pending live quality/account checks. Builder and Garmin Connect GUI tabs have separate modules. Product direction: small LLMs on a laptop CPU; the Telegram bot is deprioritized. Suite: 490 passed, 36 subtests (with the API extra). The per-session log lives in `AGENTS.md`; `version.txt` keeps version history.

---

## Session continuity

**This file is the primary context source across machines.** The user (Amir / GitHub: AIminov) works on multiple PCs. Always read this file and `TODO.md` at the start of a session.

**Current version:** v10.5.0 (2026-09-02)  
**Repo:** https://github.com/AIminov/FitWeaver.git  
**Git identity:** `git config --global user.email "iminov@gmail.com" && git config --global user.name "AIminov"`  
**Auth:** user uses `gh` CLI — already authenticated as AIminov. No need to configure tokens.

**Next tasks (updated 2026-11-21, start here):**
0. Manually exercise generation progress/cancellation and sidebar actions in the rebuilt GUI.
   The source GUI smoke test covers cancellation and late responses using a stub model.
   Both executables passed clean-runtime startup and plan validation. Local plan edits now share
   the plan_edits service. Garmin and LLM workers capture inputs before starting.
   Generation results are checked against the current source and settings before display.
   Optional workout dates now take precedence over legacy filename dates.
   Selected-plan archiving now verifies FIT provenance against the build report.
   The generator now defaults to a readable plan with review notes.
   Garmin Connect upload now has a per-workout preview before confirmation.
   Calendar moves and copies now support undo/redo.
   Builder undo/redo is available for changes to the workout draft.
   Desktop drafts now autosave and restore per profile. The seven reliability fixes
   from `docs/UX_CODE_AUDIT_2026-11-19.md` have offline regression coverage.
1. Finish the running 59-case Unsloth IQ4_XS baseline; compare the same 12-case pilot using
   the reordered YAML prompt and compact `W/S/R/E/B` output. Record strict pass, token count,
   cold/warm latency and CPU thread settings before changing defaults.
2. Validate the GBNF grammar with the installed `llama-server`; check OpenAI `auto` live,
   rebuild both exes and click through LLM progress/cancel and sidebar commands.
3. Live Garmin checks requiring account/device action: duplicate replacement and rollback on
   a disposable occurrence, cadence edit/MFA, and the 60–N alert on a watch. The 2026-09-27
   read-only calendar lookup confirmed one exact name/date match.
4. Refine target-to-step scoring for complex source text, add precise free-text patterns,
   then choose an embedded llama-server/GGUF runtime only if model quality is acceptable.
5. Code quality: move the LLM GUI tab into a module and consolidate shared state.
   The YAML Calendar, Builder, and Garmin tabs have already moved.
6. Expand the offline decision pilot with independently labeled cases. Compare local
   decision models against the existing candidate rules before considering integration.
5. `TODO.md` lists every open task (only open ones). The Telegram bot is deprioritized.

**Working style preferences:**
- Start every session with `git pull` (work on several PCs diverged into two 22-commit lines once)
- Communicate in Russian, code/commits in English
- No trailing summaries of what was just done — user can see the diff
- Commit and push after each logical unit of work
- When skipping a TODO item, explain why in one sentence
- Default language for bot strings and SBU drill labels: Russian (`language="ru"`)

---

## Development Setup

```bash
pip install -e ".[dev]"          # editable install with test/lint deps
pip install -e ".[garmin-calendar]"  # add Garmin Connect upload support
pip install -e ".[api]"          # add the Plan API (FastAPI+uvicorn) -- needed to run garmin-fit-api
pip install -e ".[build]"        # add PyInstaller -- needed to package the desktop GUI as .exe
pip install -e ".[gui]"          # add customtkinter -- optional GUI theming (GUI falls back to plain Tkinter without it)
```

## Common Commands

```bash
# Run all tests (517 passed plus 36 subtests with the api extra, as of 2026-12-19)
python3 -m pytest tests/

# Run a single test file
python3 -m pytest tests/test_build_from_plan.py

# Run a single test by name
python3 -m pytest tests/test_plan_validator.py -k test_repeat_back_to_offset

# Lint (tabs are the project style — E501/W19x are intentionally ignored)
ruff check src/

# Desktop GUI (recommended for local users) — Calendar / LLM Generator / Конструктор / Garmin Connect
python fitweaver_gui.py

# Full workflow
python -m garmin_fit.cli run

# Validate YAML plan
python -m garmin_fit.cli validate-yaml --plan Plan/plan.yaml

# Marked plan text → YAML without an LLM
python -m garmin_fit.cli parse-marked plan.txt --output Plan/plan.yaml --profile user_profile.yaml
python -m garmin_fit.cli to-marked Plan/plan.yaml --output plan.txt   # YAML → marked text

# LLM generation (LM Studio or Ollama)
python -m garmin_fit.llm.request_cli --api openai --url http://127.0.0.1:1234/v1

# Interactive menu (loop-based)
python -m garmin_fit.runner

# Telegram bot
python -m garmin_fit.bot
# or from Scripts/ (shim, also works):
python3 Scripts/telegram_bot.py
```

---

## Pipeline

```
marked text  → marked_plan.py (deterministic, no LLM) ─┐
free text/md → LLM ─────────────────────────────────────┴→ YAML (Plan/) → direct FIT build → validation → archive
                                                                                           ↘ Garmin Calendar upload (optional)
                                                                                           ↘ ZIP via Telegram bot (optional, deprioritized)
```

Routing lives in `plan_service.build_plan_draft()`: any text containing a `**** ШАГ ****` line is
compiled by `marked_plan.compile_marked_text()`; only free text reaches the LLM.

---

## LLM model compatibility

- **Target:** small models that run locally on a laptop CPU without GPU (Qwen3 8B IQ4_XS class
  via Ollama / llama.cpp). Golden-suite strict pass (2026-09-25): Unsloth Qwen3 8B IQ4_XS 8/10,
  `qwen3:8b` 6/10; ~45–200 s per workout, ~80% of it generating output tokens.
- **Marked text needs no LLM at all** — see `docs/MARKED_PLAN_FORMAT.md` / `marked_plan.py`.
- Qwen3 natively supports `enable_thinking: false`.
- **Broken:** `google/gemma-4-e4b` — ignores `enable_thinking: false`, enters thinking mode on retry, hangs 3000+ sec.
- Config: `bot_config.yaml` → `llm_model`; the GUI keeps its own LLM settings.

---

## One build path

`src/garmin_fit/build_from_plan.py` builds FIT files directly from YAML domain objects; it is
used by the full workflow, the GUI and the bot. The legacy template path (`generate_from_yaml.py`
+ `build_fits.py`, which generated and exec'd Python code) and `garmin-fit-legacy` were removed
on 2026-09-26. `build_yaml_to_fit_index()` in `workout_utils.py` is the single YAML→FIT index
mapping.

The Garmin Connect payload (`garmin_step_mapper.py`) is the second consumer of the same YAML;
`tests/test_fit_garmin_equivalence.py` checks that both execute identically.

---

## back_to_offset — CRITICAL

`back_to_offset` in YAML is always a **YAML-level step index** (0-based position in the `steps` list).
The builder calls `build_yaml_to_fit_index()` to translate it to the correct FIT runtime index at build time, accounting for `sbu_block` expansion.

**Never** put FIT runtime indices directly in YAML — the validator will reject them (`back_to_offset >= s_idx`).

The desktop GUI's "🧱 Конструктор" tab (visual workout builder, `workout_builder.py` + `plan_store.py`) is the recommended way to avoid hand-computing this value: select a range of blocks and click "Повторить ×N" — `back_to_offset` is computed from the selection, never typed.

Example (SBU + accelerations):
```yaml
steps:
  - type: dist_hr        # YAML 0 → FIT 0
  - type: sbu_block      # YAML 1 → FIT 1–16  (4 drills × 2 reps × 2 steps)
  - type: time_hr        # YAML 2 → FIT 17
  - type: time_step      # YAML 3 → FIT 18
  - type: repeat
    back_to_offset: 2    # ← YAML index 2, system computes FIT 17 automatically
    count: 4
```

---

## Heart-rate caps

An upper-only cap ("пульс до 140", "не выше 140", "HR <= 140") is encoded as `hr_low: 60,
hr_high: 140` everywhere (`plan_domain.HR_CAP_FLOOR_BPM`, agreed with the user 2026-09-27):
60 is a fixed lower bound, not the user's measured resting HR. Both bounds are sent to FIT and
Garmin Connect; verify alert behaviour below 60 on a real watch before claiming the target acts
as an upper-only alert. Any other incomplete target (lower-only bound, single pace value except
the agreed ±10 s/km widening) is never completed.

## sbu_block expansion

Each drill expands to `reps × 2` FIT steps (active + open recovery).
- Default block (5 drills, 2 reps each) = 24 FIT steps
- 4 drills × 2 reps = 16 FIT steps
- 2 drills × 2 reps = 8 FIT steps (deload)

`DEFAULT_DRILLS` in `sbu_block.py` are in Russian. `garmin_step_mapper.py` uses `language="ru"` by default for recovery/fallback labels ("Отдых" / "Упражнение N"). The Telegram bot passes `_lang(user_id)` to `GarminCalendarExporter(language=...)`.

---

## Telegram bot

**State machine:** idle → generating → awaiting_sbu_choice → awaiting_clarification → awaiting_confirm → building → idle

**Session timeout:** `UserState.last_active`/`onboarded` fields; `_enforce_session()` resets via `reset_state()` and re-prompts `/start` if the user skipped onboarding or has been idle past `session_timeout_sec` (`bot_config.yaml`, default 1200s). Wired into `handle_text_message`; `handle_lang_choice` (the real `/start` flow) marks `onboarded=True`.

**Plan generation is now via the Plan API, not a direct LLM connection.** `_build_llm_client()` returns a `PlanApiClient` (`src/garmin_fit/api_client.py`) pointed at `bot_config.yaml`'s `plan_api_url`/`plan_api_token` — a running `garmin-fit-api` instance (see "Plan API" section below). The bot calls `llm.build_plan_draft(plan_text)` / `llm.apply_custom_sbu_choice(yaml_data, user_text)` directly on that client (not the module-level `plan_service` functions) so `plan_service.py`'s repair/validation logic runs exactly once, inside the API process — never duplicated in the bot. `PlanApiError` subclasses `RuntimeError`, so the bot's existing broad `except Exception` clauses catch it with no changes; a dedicated `api_unreachable` message covers the new "API process down/unreachable" failure mode distinct from `llm_no_connect` (which checks the LLM behind the API, not the API itself).

**Language:** stored in `UserState.language` ("ru" / "en"). Set via `/start` → inline keyboard. `_lang(user_id)` returns it. `_m(user_id, key)` looks up `MSG[lang][key]`.

**Running the bot:** `python -m garmin_fit.bot` from project root (needs a running `garmin-fit-api` instance — see below). The `Scripts/telegram_bot.py` shim also works (fixed — now calls `main()`).

---

## Plan API (`src/garmin_fit/api/`)

Thin FastAPI+uvicorn facade over `plan_service.py` — the one place `build_plan_draft`/
`apply_custom_sbu_choice` actually run. Both the Telegram bot and the GUI's "LLM автора" mode
are HTTP clients of this (`src/garmin_fit/api_client.py`'s `PlanApiClient`); the GUI's "Своя
LLM" mode still talks to `UnifiedLLMClient` directly and does not need this running.

**Setup:** `pip install -e ".[api]"`, `cp api_config.yaml.example api_config.yaml`, fill in
`api_token` (or set `FITWEAVER_API_TOKEN` env var instead) and `llm_url`/`llm_model`/
`llm_api_type`. Run with `garmin-fit-api` (or `python -m garmin_fit.api_cli` if the entry
point isn't on `PATH`).

**Endpoints:** `POST /v1/generate-draft`, `POST /v1/apply-sbu-choice`, `GET /v1/health` — all
require an `X-Api-Token` header matching `api_config.yaml`'s `api_token`. Rate-limited via an
in-memory token bucket (`rate_limit_per_minute`/`rate_limit_burst` in `api_config.yaml`),
keyed per token, state on `app.state` (not a module global — each `create_app()` call gets
isolated bucket state, this matters for tests).

**Security note:** never expose the raw LLM server (`llm_url`) directly to the internet —
always go through this API, which is what the auth token and rate limiter protect. This is
mandatory, not optional, if the API's port is ever reachable from outside localhost.

---

## Desktop packaging (.exe)

GUI-only (not the bot or Plan API — those stay Python-run services). `packaging/` has:
`cli_entry.py` (wraps `garmin_fit.cli:main` for a second exe), `fitweaver_gui.spec` /
`fitweaver_cli.spec` (two separate PyInstaller spec files — deliberately not two
`Analysis`/`PYZ` blocks in one spec, see the docstring in `fitweaver_gui.spec` for why that
silently corrupts one of the two onefile exes), and `build.ps1`.

**Build:** `powershell packaging/build.ps1` (or manually: `pip install -e
".[garmin-calendar,build]"`, then build from an isolated staging copy — see below — with
`pyinstaller packaging/fitweaver_gui.spec` and `pyinstaller packaging/fitweaver_cli.spec`).
Produces `dist/FitWeaver.exe` + `dist/garmin-fit-cli.exe`. Since 2026-09-26 the GUI runs every
sidebar action (build, Garmin upload/delete, the "ПРОДВИНУТЫЕ" section) **in-process** through
`garmin_fit.cli_runner.run_cli_captured()`, so `FitWeaver.exe` works on its own; the CLI exe is
optional. (It used to shell out to the sibling CLI exe, which cost ~4.5 s of onefile unpacking
per action and put the Garmin password on a command line.) Workflow steps likewise call each
module's `main(argv)` in-process (`workflow.run_step`) — `sys.executable -m module` does not
work inside a frozen exe, where `sys.executable` is the exe itself.

**Why two exes, and why the CLI one excludes the GUI toolkits:** the split exists because
the two have different Windows subsystems — the GUI is built `console=False` (windowed, no
console window on launch) and the CLI `console=True` (a real console app that blocks the
prompt and prints where you ran it). Merging them into one exe with a `--cli` flag would
save a file but force one subsystem on both: a windowed build returns the shell prompt
immediately and prints nothing visible when run directly from a terminal, which is exactly
how the CLI is used for smoke checks. The GUI's own shell-out is unaffected either way
(it reads a pipe), so the merge would trade a working standalone CLI for one less file.
Not worth it — see the 2026-09-07 journal entry in `AGENTS.md`.

What *was* worth fixing: `fitweaver_cli.spec` used to force-include every `garmin_fit`
submodule via `collect_submodules`, which reached `gui_theme` and its lazy
`import customtkinter` — PyInstaller follows that statically, so the console exe carried
all of customtkinter and tkinter despite `import garmin_fit.cli` pulling in zero tkinter
modules. The spec now filters the GUI-only modules out of that list and passes
`excludes=["tkinter", "_tkinter", "customtkinter", "PIL"]`, taking the CLI exe from 28.0 MB
to 24.7 MB. Don't restore the blanket `collect_submodules` there.

**Portable folder, not `%APPDATA%`:** writable state (`Plan/`, `profiles/`,
`.gui_session.json`, `Output_fit/`, `Archive/`) resolves from `sys.executable`'s parent
directory when frozen (`config.py`'s `PROJECT_ROOT`, `fitweaver_gui.py`'s own `PROJECT_ROOT`)
— stable across onefile's per-launch temp extraction, and matches the existing
"run-from-a-git-checkout" mental model users already have.

**Why the build must happen from an isolated staging copy, not the live source tree:** the
repo root also has a `garmin_fit/` compatibility bridge package (see Architecture below) that
contains only `__init__.py` + an empty `llm/` dir and extends its `__path__` to
`src/garmin_fit` via `__path__.append(...)` — but only at real runtime. PyInstaller
auto-adds the main script's own directory (the repo root, since `fitweaver_gui.py` lives
there) to its search path, and when resolving the *lazily* imported `garmin_fit` submodules
that make up almost all of `fitweaver_gui.py`'s own imports (inside method bodies, not at
module level), its static analysis doesn't execute `__init__.py` and so never sees the
appended path — it silently resolves against the near-empty bridge directory instead,
dropping modules like `plan_store`/`workout_builder` from the frozen build with **no
build-time error or warning**. `build.ps1` copies `src/`, `fitweaver_gui.py`, and
`packaging/` into `build/stage/` (no root-level `garmin_fit/` present there at all) and
builds from there instead, removing the ambiguity entirely.

Out of scope for now: packaging the bot/API as exes, a real installer (Inno
Setup/NSIS)/code signing, auto-update.

---

## Garmin Calendar localization

`GarminCalendarExporter(client, language="ru")` — language flows to `map_workout()` → `map_steps()` → `_map_sbu_block()`. Recovery step label and unnamed drill fallback are localized. Bot passes user language automatically.

---

## Week numbering

ISO weeks (Monday start): `date.isocalendar()[1]`  
Filename pattern: `W{iso_week}_{MM-DD}_{Day}_{Type}_{Details}`

---

## Architecture (src/garmin_fit is canonical)

```
src/garmin_fit/   ← canonical source — ALL edits go here
garmin_fit/       ← alias bridge layer — DO NOT edit directly
Scripts/          ← compatibility shims — DO NOT edit directly
```

Key modules:
- `config.py` — paths; `GARMIN_FIT_RUNTIME_DIR` env var overrides `RUNTIME_ROOT`
- `cli.py` / `validate_cli.py` / `runtime_cli.py` — CLI entry points
- `cli_runner.py` — runs `cli.main` in-process with captured output (the GUI's command runner)
- `_shared_cli.py` — `configure_logging()`, `generate_run_id()`
- `plan_schema.py` — Pydantic v2 schema; `_is_valid_pace()`, `_pace_to_seconds()`, `_check_pace_ordering()` are shared with `plan_validator.py`
- `plan_validator.py` — semantic validation (imports helpers from `plan_schema.py`)
- `plan_domain.py` — domain objects (`WorkoutStep`, `Workout`, `WorkoutPlan`, `Drill`); logs warnings on dropped non-Mapping items
- `plan_processing.py` — YAML repair, name normalization
- `plan_service.py` — service layer (LLM draft, SBU custom drills, preview); routes marked text to `marked_plan`
- `marked_plan.py` — deterministic parser/compiler for the marked text format (step tree → YAML, repeat offsets computed, `render_marked_plan()` back to text); `garmin-fit parse-marked` CLI
- `workout_utils.py` — FIT step builders + canonical `build_yaml_to_fit_index()`
- `build_from_plan.py` — direct YAML→FIT builder (default path)
- `sbu_block.py` — SBU FIT step generator; `DEFAULT_DRILLS` in Russian
- `garmin_step_mapper.py` — maps domain objects to Garmin Calendar API payloads; `map_workout(workout, language="ru")`
- `garmin_calendar_export.py` — `GarminCalendarExporter(client, language="ru")`; upload/schedule/delete
- `garmin_auth_manager.py` — token caching for Garmin Connect auth
- `logging_utils.py` — `setup_file_logging()` guards against duplicate FileHandler
- `pipeline_runner.py` — wrapper used by `telegram_bot.py`; do not remove (it's imported)
- `runner.py` — interactive menu, 14 options, loop-based
- `bot.py` / `telegram_bot.py` — Telegram bot entry point and async state machine
- `llm/request_cli.py` — LLM generation CLI; `--workouts N` overrides expected count
- `llm/client.py` — `UnifiedLLMClient`: transports (Ollama streaming, OpenAI-compatible), segmented generation, cache, retries
- `llm/source_facts.py` — source-text heuristics (dated headers, interval counts, HR caps) that repair or flag model answers
- `llm/yaml_cleanup.py` — cleanup of raw model answers before YAML parsing
- `free_text_rules.py` — deterministic rules for common workout lines (tried before the LLM per workout)
- `llm/golden.py` — golden-dataset suite builder and fact-level comparison
- `llm/benchmark.py` — LLM quality benchmark; `DEFAULT_SUITE` uses `PROJECT_ROOT`
- `check_fit.py` — FIT file validator; large file threshold in `_LARGE_FILE_BYTES`
- `plan_store.py` — SQLite staging layer for the desktop GUI only; YAML stays canonical everywhere else. `PlanStore` writes back to the loaded YAML file after every mutation
- `profile_store.py` — per-user (email-keyed) GUI state: plan session, personal HR profile, onboarding/legacy-migration; reuses the same email slug as `workflow._resolve_garmin_token_dir`
- `workout_builder.py` — pure-Python support for the GUI's visual workout builder (no Tkinter/SQLite): `BLOCK_DEFS`, `TEMPLATES`, `compute_repeat_step()`, `validate_draft()`
- `api/` — FastAPI facade over `plan_service.py` (`app.py`/`auth.py`/`rate_limit.py`/`schemas.py`/`config.py`); `api_cli.py` is the `garmin-fit-api` entry point
- `api_client.py` — `PlanApiClient`/`PlanApiError`, the shared HTTP client the bot and the GUI's "LLM автора" mode both use to reach `api/`

`packaging/` (repo root, not under `src/garmin_fit/`) — PyInstaller packaging for the desktop
GUI: `cli_entry.py`, `fitweaver_gui.spec`/`fitweaver_cli.spec`, `build.ps1`. See "Desktop
packaging (.exe)" above.

---

## JSON Schema (Pydantic)

`WorkoutPlanSchema.model_json_schema()` generates machine-readable schema for all step types.
Use `get_plan_json_schema()` from `garmin_fit.llm.prompt` for external tools.
Compact version injected into prompt with `get_system_prompt(include_json_schema=True)`.

---

## LLM workout count detection

`normalize_source_text()` auto-detects expected workout count:
1. Dated headers (`12.03`, `12.03.2026`) or numbered headers (`Тренировка N`)
2. Phase-structured plans (`## ФАЗА N (недели A–B)` + `### DayName` sections)
3. If both fail → interactive prompt or `--workouts N` CLI flag

---

## Docs

- `docs/PLAN_WRITING_GUIDE.md` — user guide (Russian): how to write a plan so it parses without an LLM; `tests/test_plan_writing_guide.py` checks every example in it
- `docs/YAML_GUIDE.md` — full YAML reference
- `docs/MARKED_PLAN_FORMAT.md` — marked plan text format (LLM-free input)
- `docs/CHANGELOG.md` — version history
- `docs/PROJECT_FLOW.md` — pipeline details
- `docs/TELEGRAM_SETUP.md` — bot setup and troubleshooting
- `docs/GARMIN_CALENDAR.md` — Garmin Connect Calendar upload guide
- `docs/golden_dataset/` — golden dataset (62 workout groups, 77 text variants, VALID / NEEDS_CLARIFICATION /
  UNSUPPORTED) for evaluating the marked parser and the local LLM. The FunctionGemma fine-tune
  experiment it was built for did not work and was removed on 2026-09-26.

---

## Журнал сессий

### 2026-12-19 — починка git-состояния и объединение документов

- На машине не было git; установлен Git 2.56.1 (winget). Найден брошенный `git pull --rebase`
  с конфликтами в старых коммитах эксперимента FunctionGemma (45664d9, aa62a42), который
  upstream удалил 2026-09-26.
- Коммиты эксперимента сохранены в ветку `backup/llm-finetune`; локальный test-фикс 2838392
  сброшен — upstream уже переписал эти тесты детерминированно через параметр `today=`
  в `extract_date_from_filename` (покрытие шире: leap year, день недели, невалидные даты).
- `main` перебазирован на `origin/main` (651f1f2); дерево совпадает с upstream.
- `CLAUDE.md` объединён в `AGENTS.md` (единый источник правил для всех агентов);
  `CLAUDE.md` теперь указатель. Исправлены живые ссылки на CLAUDE.md в
  `docs/golden_dataset/SCHEMA_V1.md` и `packaging/build.ps1`.
- Полный прогон тестов и ruff — зелёные: 517 passed, 9 skipped, 36 subtests; `ruff check .` — 0 ошибок.

### 2026-11-21 — генерация вариантов правилами
- Офлайн-пилот строит варианты из текста для темпа, длительности, границ пульса
  и области восстановления. Правила дали 10/10 на примерах разработки, включая
  три уточнения. Следом нужен независимый набор и сравнение с классификатором.

### 2026-11-21 — офлайн-пилот моделей выбора
- Добавлены десять синтетических задач с готовыми вариантами разбора и отдельным
  ответом clarify. Оценка читает сохранённые решения JSON и различает ошибки выбора
  и лишние уточнения. Построение вариантов и запуск модели остаются в TODO.
- Прошли 525 тестов и 36 подтестов.

### 2026-11-21 — модуль календаря и оценка Jev
- Локальный YAML-календарь перенесён в `gui_calendar_tab.py`. CLI-сборка исключает модуль.
  Полный прогон: 524 теста и 36 подтестов. Exe после переноса не пересобирались.
- Изучен API TypeSafe Jev. В TODO добавлен эксперимент выбора между допустимыми
  разборами. Запросы к модели не отправлялись. Следующий офлайн-шаг — вынести вкладку LLM.

### 2026-11-21 — проверка отмены и поздних ответов
- Tk smoke с управляемым ответом проверяет доступность отмены, статус отмены
  и отбрасывание ответа после отмены или изменения исходного текста.
- Прошли 524 теста и 36 подтестов. На проверенных локальных портах сервера модели
  не было. Проверка живой генерации в exe остаётся в TODO.

### 2026-11-21 — пересборка Windows exe
- Пересобраны оба exe. В чистом runtime CLI разобрал пример, проверил YAML, собрал
  три валидных FIT и создал архив. GUI загрузил план и подтвердил валидацию в журнале.
- Исправлено создание plan_done при отсутствии Plan. Прошли 524 теста и 36 подтестов.
  Ручная проверка прогресса и отмены с живой моделью остаётся в TODO.

### 2026-11-21 — общий сервис правок локального плана
- В `plan_edits.py` вынесены проверка и сохранение тренировки, перенос, копирование
  и воспроизведение истории. PlanStore отвечает за запись YAML и защиту от внешних изменений.
- Tk-тест ждёт завершения фоновой операции и перехватывает неожиданные диалоги.
  Прошли 523 теста и 36 подтестов. Дальше — проверка exe и сравнение форматов на модели.

### 2026-11-20 — актуальность результата генерации
- GUI проверяет исходный текст, профиль и настройки перед показом результата.
  После изменения входных данных предлагает повторить разбор. Прошли 523 теста и 36 подтестов.

### 2026-11-20 — контекст фоновых операций GUI
- Garmin и LLM читают настройки до запуска потока. При смене профиля очищаются
  библиотека и календарь Garmin. Регрессия проверяет параметры отложенного запуска.
- Прошли 523 теста и 36 подтестов. Общий сервис правок плана остаётся в TODO.

### 2026-11-20 — явная дата тренировки
- Необязательное поле date сохраняется при разборе размеченного текста и в PlanStore.
  Календарь и отправка Garmin используют явную дату с резервным чтением из имени.
- Перенос и копирование записывают выбранную дату. История календаря восстанавливает
  дату и имя. Добавлена проверка приоритета явной даты в фильтре и расписании Garmin.

### 2026-11-20 — происхождение архивируемых FIT
- Сборка использует снимок YAML и записывает ID запуска, путь и SHA-256 плана и новых FIT.
  Архив выбранного плана перемещает только файлы, подтверждённые отчётом сборки.
- Тесты покрывают подмену FIT, изменение YAML, одинаковые имена планов и отсутствие отчёта.
  Полный прогон: 521 тест и 36 подтестов.

### 2026-11-20 — читаемый результат разбора плана
- Генератор по умолчанию показывает шаги и вложенные повторы без маркеров парсера.
  Предупреждения, исправления и пропущенные фрагменты видны над планом и сохраняются с черновиком.
  YAML доступен отдельно, редактирование по-прежнему использует размеченный формат.
- Прошли 517 тестов и 36 подтестов, включая переключение представления в Tk.

### 2026-11-19 — предпросмотр отправки в Garmin
- GUI показывает строки плана после фильтрации с датой, действием и ошибкой.
  Календарь перечитывается перед отправкой. Предпросмотр не записывает тренировки.
- Прошли 517 тестов и 36 подтестов. Проверка живого Garmin остаётся в TODO.

### 2026-11-19 — отмена переноса и копирования в календаре
- Календарь отменяет и повторяет до 50 переносов и копирований через PlanStore.
  При смене плана или ревизии история сбрасывается. Неудачная запись не расходует действие.
- Tk smoke проверяет цепочку переноса и копирования, две отмены, два повтора и смену
  плана. Прошли 515 тестов и 36 подтестов. Следующий этап — предпросмотр Garmin.

### 2026-11-19 — отмена правок конструктора
- Добавлены отмена и повтор правок шагов, применения шаблона и очистки черновика.
  История хранит до 50 правок в текущем сеансе редактирования.
- Tk smoke проверяет отмену очистки, повтор и сброс повтора после новой правки.
  Полный прогон: 515 тестов и 36 подтестов. История календаря остаётся в TODO.

### 2026-11-19 — восстановление черновиков
- GUI сохраняет текст генератора, результат разбора и шаги конструктора по профилям,
  включая режим без аккаунта. Изменения пишутся атомарно каждые 1,5 секунды,
  перед переключением профиля и при закрытии.
- Восстановленный конструктор открывает отдельный черновик без привязки к YAML или Garmin.
  Tk smoke проверяет восстановление, изоляцию и очистку. Прошли 515 тестов и 36 подтестов.
- Следующий этап — Undo/Redo и предпросмотр отправки. Exe не пересобирались.

### 2026-11-19 — исправления по аудиту надёжности
- PlanStore сохраняет каденс и обновляет схему старого кэша. При ошибке записи
  YAML рабочая копия восстанавливается. Внешние изменения и дубли имён блокируют запись.
- Редактор проверяет исходный план, профиль и ревизию. Фоновая валидация сверяет
  путь, содержимое и профиль перед обновлением статуса.
- FIT собираются во временную папку и публикуются после проверки. GUI архивирует
  выбранный план и FIT с совпадающими именами. Следующий этап — восстановление черновиков.
- Полный прогон прошёл: 515 тестов и 36 subtests. Exe и живой Garmin не проверялись.

### 2026-11-19 — обзор UX и ошибок без изменения приложения
- Подготовлен `docs/UX_CODE_AUDIT_2026-11-19.md`: семь проблем сохранения/контекста,
  сборки и архивирования, предложения по интерфейсу и очередности работ.
- На временных данных подтверждены потеря каденса в PlanStore, запись старого черновика
  в другой план, удаление предыдущих FIT при ошибке сборки, рассинхронизация SQLite/YAML,
  неверная привязка результата валидации, добавление дубля; проверен вызов архивирования всех планов.
- 490 тестов и 36 subtests прошли; семь локальных audit probes подтвердили дефекты.
  Live Garmin/LLM/часы и ручной визуальный проход не выполнялись. Исправления отложены:
  запрос пользователя — обзор и предложения. Существующие правки harness не затронуты.

### 2026-09-27 (продолжение 3) — задачи из TODO, реализация и живая оценка
- Добавлен экспериментальный короткий протокол ответа LLM `W/S/R/E/B`, который компилируется
  через размеченный формат в Garmin YAML; YAML остаётся по умолчанию до парного сравнения.
  Harness измеряет KV-кэш, токены и время, поддерживает `--num-thread`, показывает отдельную
  неблокирующую сумму явно указанных дистанций. Полный live golden-прогон Unsloth IQ4_XS
  запущен на 59 вариантах; результаты будут внесены после завершения.
- Правила свободного текста расширены для простых числительных, явных вложенных серий,
  сокращений, одиночного темпа, часов/минут, пульсовой зоны профиля и СБУ. Покрытие golden:
  29/59 без LLM. Явная ссылка на прошлый день копирует только единственную предыдущую
  тренировку за 7 дней; отсутствующая ссылка требует уточнения.
- Загрузка Garmin получила три режима совпадений по дате/имени: пропустить, заменить одно
  назначение с откатом, создать копию. При нечитаемом календаре, неоднозначном совпадении
  или отсутствии даты замена останавливается. Календарь реального аккаунта проверен только
  чтением (2 события, одно совпадение локального плана); запись в аккаунт не выполнялась.
- Вкладки «Конструктор» и «Garmin Connect» вынесены из `fitweaver_gui.py` в mixin-модули;
  все 155 методов исходного класса сохранены. GUI smoke, полный набор 490 тестов и 36
  subtests, Ruff, compileall и diff-check прошли. Exe будут пересобраны после CPU-замера.

### 2026-09-27 (продолжение 2) — исправления после ревью
- Разделение шагов в свободном тексте больше не режет десятичную запятую: `1,5 км` остаётся
  1,5 км. Отрицания «не бежать/не бегать» уходят из правил в LLM; «без разминки» не назначает
  основному шагу intensity `warmup`. Добавлены регрессионные проверки.
- Golden-сравнение больше не принимает пропущенную числовую цель, явно указанную источником;
  эталон может повторять одну цель на нескольких шагах, поэтому проверяется число её упоминаний.
  Разные явные intensity теперь выявляются. Эквивалентность 60–N со старым диапазоном эталона
  действует только при исходной фразе «до N». Источник подключён и к offline harness.
- Решение пользователя о диапазоне 60–N сохранено. Руководство YAML и описание harness
  исправлены; живое поведение нижней границы на часах оставлено открытой проверкой.
- Полный набор: 470 passed, 34 subtests passed; Ruff и diff-check чистые.

### 2026-09-27 (продолжение) — инструкция «как записать план»
- Запрос пользователя: инструкция, в каком виде давать беговой план. Написан
  `docs/PLAN_WRITING_GUIDE.md` (три способа, общие правила, цели, повторы, СБУ, сокращения,
  что уходит в LLM, проверка результата, шпаргалка). Каждый пример проверяет
  `tests/test_plan_writing_guide.py`, поэтому инструкция не разойдётся с кодом.
- Проверка примеров нашла и исправила ошибки: каденс читался правилами как пульс; название после
  тире («— Восстановление», «— Ускорения») становилось типом шага; «Километровые»/«Минутки»
  считались единицей без числа; разминка после шага без метки проходила; название «Интервалы
  6x800м» без самой серии в строках терялось; день недели в заголовке побеждал дату (путь LLM);
  пример в GUI был с неверными днями недели. Golden: по-прежнему 26/59, 0/18 неясных.
- Тесты: 466 passed.

### 2026-09-27 — пульс 60–cap, правила, надёжность записи, снимок архива
- Решение пользователя: «пульс до 140» = диапазон 60–140 везде (`plan_domain.HR_CAP_FLOOR_BPM`):
  авто-правки YAML, парсер размеченного текста, правила, проверки LLM, промпт/контракт/примеры;
  выдуманная моделью нижняя граница при «до N» в источнике чинится на 60.
- `gui_messages.py` подключён в GUI: ошибки Garmin называют реальную операцию.
- Правила `free_text_rules.py`: день недели до даты, «Название: …», переносы строк, несколько
  шагов в строке через запятые/«затем»; защиты: единица без числа, разминка после работы.
  Golden: 26/59 valid, 0/18 неясных; одно расхождение — ошибка эталона (задокументировано).
- `llm/client.py` разделён: `source_facts.py`, `yaml_cleanup.py` (старые имена — алиасы).
- Атомарная запись пользовательских файлов (`fileio.atomic_write_text`).
- Найдена ошибка: после «Собрать FIT» автоархив переносил FIT из `Output_fit/` и сам файл плана
  в `Plan/plan_done/`. Теперь это снимок (копии); явный `archive` без изменений.
- Garmin payload: `estimatedDurationInSecs` считается из шагов, если все длительности известны.
- `tests/test_gui_smoke.py` — сценарии GUI под mainloop (на Windows CI выполняется).
- CI: экшены v7 (Node 24). Живой замер LLM на golden-наборе пользователь отложил.
- Конструктор: вставка повтора не сдвигала `back_to_offset` нижних групп (тихо искажала тренировку) —
  исправлено; разрешены вложенные серии (целые группы), разрез группы запрещён; тот же rule в PlanStore.
- `.workdb` перенесён из папки плана в `Build_artifacts/workdb/`; кэши ограничены (500/50 файлов).
- Plan API использует кэш сегментов; `garmin-fit to-marked` — YAML → размеченный текст.
- GUI-тест: без повторного создания Tk (нестабильный init.tcl на раннере), skip при TclError.
- Exe пересобраны и проверены (GUI 34 МБ, CLI 24.5 МБ). Тесты: 458 passed.

### 2026-09-26 (продолжение 3) — исправление всех замечаний второго прохода
- GUI выполняет команды CLI в своём процессе (`cli_runner.run_cli_captured`): проверка YAML
  0.22 с вместо ~4.5 с запуска onefile-exe; аргументы в логе редактируются; `FitWeaver.exe`
  больше не зависит от `garmin-fit-cli.exe`. Шаги workflow вызывают `main(argv)` модулей в
  процессе — `sys.executable -m` не работал в собранном CLI (validate-fit/archive/restore).
  `archive`/`restore` получили `--yes`, без stdin — отмена вместо падения; логи в UTF-8.
- LLM: сегментация всегда при заголовках тренировок, частичный результат (`failed_segments`),
  общие указания плана в каждом сегменте, кэш сегментов, стриминг Ollama с прогрессом и
  отменой, `keep_alive` 30m и прогрев модели при открытии вкладки LLM. Промпт не менялся:
  перестановку ради KV-кэша нельзя проверить без живой модели (серверы не запущены).
- Загрузка в Garmin пропускает тренировки, уже назначенные на ту же дату под тем же именем
  (`--allow-duplicates` — старое поведение). Режим «заменить» не сделан — требует выбора в UI.
- TODO.md переписан как список только открытых задач (88 → 6 КБ); AGENTS.md хранит свежий
  журнал и ссылается на CLAUDE.md (150 → 27 КБ); история — в `docs/history/`.
- GUI smoke под `mainloop`: разбор размеченного плана, проверка YAML в процессе, `***` вместо
  пароля в логе; сессия пользователя не изменена. Exe не пересобирались.

### 2026-09-26 (продолжение 2) — второй проход: пароль и год
Исправлена утечка пароля Garmin: GUI передавал его в CLI аргументом `--password`, а `_run`
логирует командную строку — пароль попадал в лог-панель и лог-файл (в существующих логах не
найден). Теперь только `GARMIN_PASSWORD` в окружении дочернего процесса. Исправлен зашитый 2025
год в `_extract_segment_header_info` (LLM-сегменты): дата без года получала день недели 2025
года, что вместе с новым выбором года по дню недели назначило бы тренировку в прошлое. Добавлена
общая `infer_date()`; парсер размеченного текста использует её же. Замер: запуск onefile
CLI-exe ~4.5 с на каждое действие GUI. Рекомендации второго прохода — в TODO.md. 408 passed.

### 2026-09-26 (продолжение) — исправления Garmin Connect и FIT
`garmin_step_mapper.map_steps` переписан: плоские YAML-повторы складываются в дерево стеком
(узел = диапазон YAML-индексов), вложенные группы содержат тело ровно один раз, пересекающиеся
диапазоны → `StepMappingError`; язык передаётся в СБУ внутри повторов. Непреобразуемый шаг
больше не выкидывается молча — `StepMappingError` с `steps[i]`, загрузка этой тренировки
помечается ошибкой (и в dry-run). `extract_date_from_filename` выбирает год из прошлый/текущий/
следующий по токену дня недели и близости к сегодня; невозможные даты → None. Найдено попутно:
`km_to_dist` обрезал float (`int(1.15*100)=114`) — 287 дистанций с шагом 10 м были на 10 м
короче на часах; теперь `round`. Добавлен `tests/test_fit_garmin_equivalence.py`: исполняет FIT
и Garmin payload одного YAML и сравнивает. Старые тесты, закреплявшие ошибки, переписаны.
Дедупликация загрузки отложена (нужен UI-выбор «пропустить/заменить»). 404 passed.

### 2026-09-26 — детерминированный парсер размеченного формата
Аудит проекта (тесты и ruff чистые) нашёл три ошибки Garmin Connect: вложенный repeat дублирует
тело внутренней группы в `garmin_step_mapper._map_repeat` (тест закрепляет это как норму);
`extract_date_from_filename` переносит прошедшие даты на следующий год (ломает `skip_past`,
падает на 29.02); маппер молча выкидывает шаги, которые не смог преобразовать. Исправления
отложены в Next tasks — пользователь выбрал начать с парсера. По eval-артефактам: на CPU ~80%
времени LLM уходит на генерацию ответа (~2.6 ток/с), поэтому вывод модели нужно сокращать.

Добавлен `src/garmin_fit/marked_plan.py`: размеченный текст → дерево шагов → Garmin YAML без
LLM. Repeat и offset (включая вложенные) вычисляет код; недостающее не додумывается (open_step,
неполная цель отбрасывается), каждое упрощение — предупреждение с номером строки, структурные
проблемы — ошибки. `render_marked_plan()` возвращает канонический текст (round-trip проверен).
`plan_service.build_plan_draft()` направляет размеченный текст в парсер (GUI, Plan API); GUI
разбирает его офлайн с HR-зонами профиля; CLI — `garmin-fit parse-marked`. Все 10 golden-входов
компилируются мгновенно. Решения: Telegram-бот вне приоритетов; цель — маленькие модели на CPU.
Слияние с `origin/main` (22 коммита параллельной линии 06–17.09): по решению пользователя главная
— локальная линия. Спорные места в LLM-ядре (`client.py`, промпт, контракт, примеры,
`LLM_VALIDATION_SYSTEM.md`) взяты локальными; из удалённой линии приняты CI-матрица 3.10/3.12/3.13,
исключение GUI-модулей из CLI-exe, общий `MAX_RETRIES` в `plan_service`, прочие неконфликтные
правки. `tests/test_llm_pipeline_regressions.py` удалён — он проверял удалённый вариант клиента
(30 из 37 тестов падали на локальном). Эксперимент FunctionGemma 270M не сработал и удалён
(скрипты `docs/llm_finetune/`, `run_finetune.bat`); golden-набор перенесён в `docs/golden_dataset/`.
Документация: `docs/MARKED_PLAN_FORMAT.md`, `examples/marked_plan_example.txt`, README, PROJECT_FLOW,
CHANGELOG. Тесты: 390 passed, ruff чистый. Exe не пересобирались.

### 2026-09-25 — режим локального LLM-клиента в GUI
Сохранённое изменение GUI переключает `UnifiedLLMClient` с принудительного
`openai_mode="completions"` на `openai_mode="auto"`. Это позволяет сначала использовать
`/v1/chat/completions`, который передаёт настройку отключения reasoning; если chat endpoint
недоступен или вернул непригодный ответ, клиент сохраняет fallback на completions. Изменение
относится к настройке запроса, генератор и формат Garmin YAML не менялись. Открытых окон,
созданных для этой работы, не осталось; Ollama оставлен запущенным: его GUI/server стартовали
24.09 и это пользовательский локальный сервис.

### 2026-09-25 — компиляция repeat и парная golden-оценка
Для явно размеченного ввода Garmin repeat теперь строится кодом из repeat-маркеров: все модельные
плоские/вложенные repeat строки заменяются требуемыми Garmin count/back_to_offset после тела
шага. Исправлена YAML-нормализация, которая сплющивала вложенный `steps:` в модели. Few-shot YAML
примеры отключены только для маркированного ввода; модель получает контракт «один шаг на маркер,
repeat соберёт приложение». Маркированная интенсивность нормализуется только из явного `Тип`,
неподдерживаемые значения сбрасываются, subjective target не восстанавливается как число.

Unsloth IQ4_XS live-tested на 10 золотых входах, ответы rescored вместе со старыми ответами
Unsloth и `qwen3:8b` тем же текущим pipeline. У всех 10 Unsloth итоговых YAML схема и структура
прошли после deterministic repair; strict pass 8/10. Два строгих отказа соответствуют двум
шагам без расстояния/длительности в самом источнике, где пользователь должен уточнить данные.
Старые IQ4_XS-ответы также дают 8/10, так что новый prompt пока не улучшил pass-rate, а новая
компиляция делает repeat надёжным независимо от генерации. `qwen3:8b` — 6/10. Проверки: 46 tests,
Ruff, py_compile, diff-check прошли. Локальные отчёты — `Build_artifacts/llm_eval_repeat_compiler_evidence_full/`.

### 2026-09-25 — план встроенного локального inference
Проверено текущее устройство: GUI создаёт `UnifiedLLMClient`, который уже поддерживает Ollama
и OpenAI-compatible endpoint; GUI и CLI собираются как PyInstaller onefile exe. Поэтому
локальная LLM без отдельной установки Ollama реализуема через управляемый приложением runtime
и отдельно хранимые/загружаемые модельные веса. Не встраивать много-гигабайтную GGUF-модель в
exe. Рекомендуемый первый прототип — `llama.cpp` server как дочерний процесс с OpenAI-compatible
API; модель скачать в пользовательскую папку, проверить digest, показать диск/RAM и прогресс.
Существующий API режим оставить дополнительным для экспертных настроек. Перед включением
конкретной модели провести harness-оценку качества, cold/warm latency и RAM: текущие 4/10
strict pass у Qwen3 8B и Unsloth IQ4_XS недостаточны для безопасной автогенерации. Подробный
план и ограничения добавлены в `TODO.md`; код runtime в этой сессии не менялся.

### 2026-09-24 — LLM evaluation harness
Добавлен `garmin-fit-llm-eval` для оценки сохранённых ответов без модели и live-запуска
suite через Ollama/OpenAI-compatible endpoint. Контракт оценки различает исходный ответ,
валидацию производственного pipeline и повторную проверку сериализованного YAML. Перед
генерацией проверяется размеченный ввод; trace пишется построчно и содержит hashes, raw
ответы, попытки и доступные latency/token metrics. По возможности в manifest добавляется
Ollama digest/size. Парное сравнение отказывается сопоставлять разные case/trial или source
hash и выводит Markdown/JSON по pass-rate, paired wins/ties и медиане времени. Добавлена
инструкция `docs/LLM_EVAL_HARNESS.md`; 37 целевых тестов, Ruff, py_compile и diff-check чистые.
Сохранённое GUI-изменение `fitweaver_gui.py` не включалось в работу. Offline scoring 10
сохранённых пар `qwen3:8b` / Unsloth IQ4_XS дал pipeline strict pass 4/10 у обеих; парные
исходы — 2 победы каждой модели и 6 ничьих. Медиана сохранённого Ollama `total_duration` —
93.6 / 95.3 секунды; это серверная метрика старых ответов, не повторный live wall-clock замер.
Сводка: `Build_artifacts/llm_eval/comparison-3f9f2bb8.md`.

### 2026-09-24 — запрет выдуманных целей и структурная проверка LLM
Промпт и контракт обновлены: субъективные слова вроде «быстро» не превращаются в темп/пульс;
неуказанные границы и общие сводки не выводятся моделью. Для размеченного ввода явные HR/темп/
каденс цели и дистанция/длительность сверяются с исходником; неполная цель снимается, а без
измерения шаг становится `open_step` с предупреждением пользователю. Добавлена блокирующая
проверка порядка шагов и размещения repeat по маркерам; расстояния намеренно не входят в её
критерий. YAML-описания с некавыченным двоеточием автоматически заключаются в кавычки при
восстановлении разбора.

Заново оценены сохранённые ответы 10 пар `qwen3:8b` и Unsloth IQ4_XS. После правил цели и
проверки схемы/структуры полностью допустимы 4/10 у каждой; порядок шагов и repeat совпал с
разметкой в 4/10 и 7/10 соответственно. IQ4_XS была быстрее по wall-clock в 8/10 пар, но
отдельных повторов cache miss/hit нет, поэтому скорость не считается установленным преимуществом.
Главные общие ошибки структуры — случаи 02, 08 и 09. Defaults модели не менялись. Проверены
36 точечных тестов, py_compile и diff-check; полный набор не запускался.

### 2026-09-24 — первичное сравнение Unsloth Qwen3 8B
Через Ollama загружены `hf.co/unsloth/Qwen3-8B-GGUF:UD-Q4_K_XL` (5.1 GB) и
`hf.co/unsloth/Qwen3-8B-GGUF:IQ4_XS` (4.6 GB). На том же marked threshold-вводе и
параметрах IQ4_XS заняла 133.86 с против 190.37 с у стандартной `qwen3:8b` (Q4_K_M);
у обеих моделей `prompt_eval_cached_count=0`. UD-Q4_K_XL заняла 137.77 с. Это пока один
пример, не общий вывод о скорости/качестве. У всех вариантов корректно собран repeat
`back_to_offset=1,count=4`, но сумма дистанции неверна (5.5, 8.0 и 7.0 км вместо
вычисляемых из исходных шагов 9.0 км). Raw-ответы Unsloth обозначили восстановление как
`time_open`, но pipeline нормализовал его в `time_step`. Значения duration также расходятся с
golden, но требуют отдельного решения: источник не задаёт темп для надёжного вычисления
длительности. Модели не менялись в defaults приложения. Сырые ответы и скрипт в
`Build_artifacts/ollama_golden_benchmark/input_format_270m/`. Тесты проекта не запускались.

### 2026-09-24 — сравнение Gemma 4B, Qwen 3B и JSON-вывода
По просьбе пользователя эксперимент с `gemma3:270m` остановлен; к нему не возвращались.
На одном размеченном threshold-примере сопоставлены Gemma 3 4B (natural/marked) и
Qwen2.5-Coder 3B, затем загружена `qwen3:8b` Q4_K_M (~5.9 ГБ; 31.4 ГБ RAM, CPU-only).
Все варианты прошли
YAML-валидацию, но ни один не совпал со всеми фактами golden YAML. Gemma 4B заняла ~128 с на
каждый ввод: natural потеряла repeat, дублировала рабочие шаги и выдумала дату/пульс;
marked сохранила один шаг работы и 120-секундное восстановление, но потеряла repeat=4
и выдумала дату. Qwen 3B заняла 117 с в YAML и 94 с в JSON: YAML сохранил count=4, но
поставил Garmin repeat до его тела (включив разминку) и превратил 2 минуты в 2 секунды;
JSON сохранил те же ошибки и дополнительно ухудшил тип/шаги. Qwen3 8B заняла 90 с на
natural, 190 с на marked и 206 с на marked+JSON Schema. Во всех трёх корректны шаги
разминки, HR-работы, 120-секундного восстановления, repeat `back_to_offset=1,count=4`
и заминки. Только natural выдумала дату/день; дистанция стала 6.5/5.5/7.5 км при golden
9 км, длительность 45/25/45 минут при golden 55. Маркеры убрали выдуманную дату, JSON
приблизил расчёт дистанции, но добавил задержку. Это один пример, не статистический вывод.
Артефакты в `Build_artifacts/ollama_golden_benchmark/input_format_270m/`; тесты проекта
не запускались.

### 2026-09-24 — пилот нового формата на Gemma 3 270M
Ollama `0.34.4` доступна, `gemma3:270m` уже установлена. В отдельные входные файлы вручную
преобразованы 10 golden-примеров; исходные пары не менялись. Пилот текущим FitWeaver pipeline
на простом свободном вводе вернул YAML без обязательного `workouts` за 178 секунд. Дальнейшие
пары не завершены: после отмены длительной генерации процесс модели оставался в `Stopping...`,
а `ollama ps` показывал контекст 32768 несмотря на меньший `num_ctx` в запросе. Поэтому эффект
маркеров в этом пилоте не оценён. Позже по просьбе пользователя тест с 270M остановлен;
Ollama восстановлена для сравнения моделей 3–4B. Пробный прогон сохранён в
`Build_artifacts/ollama_golden_benchmark/input_format_270m/`. `training_text_format.md`
уточнён полями метаданных и упражнений СБУ. Тесты не запускались.

### 2026-09-24 — формальный формат исходного плана для локальной LLM
Добавлен `src/garmin_fit/llm/training_text_format.md` с правилами границ тренировок,
шагов, повторов, целей, единиц и отсутствующих значений. Для планов с маркерами файл
подключается к системному промпту локальной модели; старые планы без маркеров остаются на
прежнем пути. Разделитель `==== ТРЕНИРОВКА ====` распознаётся как граница сегмента, в том
числе вместе с датой в заголовке. Файл добавлен в package-data и сборки PyInstaller GUI/CLI.
Автоматическая конвертация старых планов не добавлялась. Проверки и сборка в этой сессии не
запускались; пользовательское изменение `fitweaver_gui.py` не затрагивалось.

### 2026-09-24 — исправление равных границ темпа
`repair_plan_data` теперь расширяет одинаковые числовые `pace_fast`/`pace_slow` на ±10 сек/км:
например, `5:00–5:00` становится `4:50–5:10`. Нормализация работает для `dist_pace` и
`time_pace`, добавляет заметку о ремонте и не меняет неравные диапазоны или символические
константы. Проверка `tests/test_plan_processing.py`: 16 passed; `git diff --check` чистый.

### 2026-09-24 — Ollama: golden-набор и исправление промпта
Прочитаны 10 пар исходного текста и YAML из `C:\Users\Amir\Downloads\fitweaver_golden_dataset\fitweaver_golden_dataset`.
В Ollama проверены `qwen2.5-coder:3b`, `gemma3:4b` и `gemma3:270m`; общий лимит финального
сравнения — 800 токенов. Ни одна модель не прошла трудные примеры без потери фактов: Qwen
пропустил интервал/перепутал восстановление, Gemma 4B пропустила восстановления и выдумала HR,
Gemma 270M вернула пустой или некорректный YAML. Валидность схемы сама по себе недостаточна.
Промпт упрощён и согласован: время переводится в секунды, число рабочих интервалов сохраняется,
разные отрезки лесенки не дублируются, силовая не превращается в СБУ, примеры не подставляются
при отсутствии релевантных совпадений. Добавлен `time_step` в компактную схему и regression-тесты
подбора примеров/правил. Точечный unittest: 5 passed; полный набор тестов не запускался.
Подробный отчёт и генерации оставлены в `Build_artifacts/ollama_golden_benchmark/`.

### 2026-09-24 — упрощение HR-профиля и ввод пароля
Проверено использование HR-полей: максимальный пульс рассчитывает Z1–Z5 через `compute_hr_zones`,
зоны использует LLM и кнопка подстановки диапазона в Конструкторе. Пульс покоя только сохранялся
и нигде не использовался; он убран из onboarding, примера профиля, writer и новых YAML. Старые
профили могут содержать это поле; файлы автоматически не переписываются. Создание профиля
запрашивает email и пароль вместе; поле пароля также видно рядом с селектором профиля. Пароль
маскируется, применяется в операциях Garmin и не попадает в файл сессии/профиля. Compileall,
Ruff и `git diff --check` прошли. GUI и CLI собраны в отдельную папку
`dist/profile-password-20260924/`; `garmin-fit-cli.exe --help` работает. Полный набор тестов
не запускался; визуальный smoke GUI отложен, чтобы не открывать второй экземпляр приложения.

### 2026-09-24 — импорт pace.zone из Garmin Connect
Исправлено открытие Garmin-тренировок с целью `pace.zone`: значения `targetValueOne/Two`
читаются как м/с, нормализуются по величине (порядок Garmin может быть «быстрая, затем
медленная») и конвертируются в обычный диапазон темпа `мм:сс/км`. При сохранении диапазон
передаётся через поддерживаемый FitWeaver target `speed`; тип `pace.zone` отдельно в модели не
хранится. Обновлены спецификация payload, changelog и TODO; py_compile и Ruff прошли. Пара exe
собрана в `dist/pace-zone-fix-20260924`, CLI `--help` завершился успешно. GUI не запускался
повторно, чтобы не открывать второе окно рядом с активным; изменение аккаунта Garmin не
выполнялось.
