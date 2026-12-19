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

**As of 2026-12-19** — Repository audit done and v10.6.0 released; GUI wired to the local
model endpoint; Ctrl+V paste fixed (direct clipboard insert); Garmin calendar gained
copy/move/unschedule/push-to-watch actions plus in-place template save from the Builder;
the Garmin Connect extra was missing on this machine and is now installed; the empty
date-dialog bug (Label `pady` tuple) is fixed with regression coverage. Suite: 532 passed,
9 skipped, 36 subtests. Live Garmin account/device checks remain pending.

---

## Session continuity

**This file is the primary context source across machines.** The user (Amir / GitHub: AIminov) works on multiple PCs. Always read this file and `TODO.md` at the start of a session.

**Current version:** v10.6.0 (2026-12-19)  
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
5. Code quality: consolidate shared state in `fitweaver_gui.py` and split out the profile
   and common actions. The YAML Calendar, Builder, Garmin and LLM tabs have already moved
   (LLM tab moved 2026-12-19; the file is 1583 lines).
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

Root-level bootstrap: `sitecustomize.py` is imported automatically by Python whenever the repo
root is on `sys.path`, and it redirects `TMP`/`TEMP` to `<repo>/.tmp_runtime` (a writability
probe guards OneDrive/network-share failures; `tests/test_000_temp_bootstrap.py` covers it).
Blast radius to know about: *any* Python process started from this tree (including tools and
venv scripts) gets its temp files redirected there — intentional, but don't add other global
side effects to this file.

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

### 2026-12-19 — доводка Garmin-действий по итогам ручной проверки

- Пользователь сообщил: диалоги «Перенести на дату» и «Копировать…» открываются пустыми.
  Причина нашлась в `.gui_stderr.log`: `tk.Label(..., pady=(10, 4))` — опция label
  принимает одно значение, TclError «bad screen distance», окно оставалось без
  содержимого. Отступы перенесены в `.pack()`; регрессия `tests/test_gui_garmin_tab.py`
  (диалог строится и содержит ≥3 виджетов). Прогон: 532 passed, ruff чист.
- В TODO записано: визуальное выделение выбранной тренировки в календаре Garmin
  (запрос пользователя: менять цвет чипа при нажатии) и живая проверка новых
  действий на аккаунте Garmin.
- Завершение дня по решению пользователя; GUI перезапущен с фиксом.

### 2026-12-19 — Garmin-календарь: копия, перенос, снятие, часы, on-place правка

- Во вкладке Garmin у выбранной тренировки новые действия: «📋 Копировать…»
  (copy_workout + schedule_workout на указанную дату), «→ Перенести…»
  (reschedule_workout), «⌀ Снять с календаря» (unschedule_workout — шаблон
  остаётся в библиотеке), «⌚ На часы» (push_workout_to_device с явным ID:
  без ID библиотека пушит последнюю тренировку из библиотеки — так нельзя).
  Общий каркас: профиль/MFA, журнал операций, автообновление календаря после
  операции, модальный диалог даты ГГГГ-ММ-ДД.
- Сохранение из Конструктора («Сохранить в Garmin Connect») теперь сначала
  пробует on-place обновление шаблона (update_workout: ID сохраняется,
  назначения остаются валидны); при отказе Garmin или отсутствии ID — откат
  на прежнюю схему замены (новый шаблон + назначение + снятие старого, с
  rollback). В подтверждении предупреждение, что шаблон общий: все записи
  календаря с ним изменятся.
- Сервисный слой — новые функции в `garmin_calendar_edit.py`
  (copy_workout_to_date, reschedule_garmin_event, unschedule_garmin_event,
  push_garmin_workout_to_device, update_scheduled_workout_in_place,
  save_edited_garmin_event); 11 новых тестов с фейковым клиентом
  (`tests/test_garmin_calendar_edit.py`).
- Тест Ctrl+V переведён на прямой вызов обработчика: логика вставки вынесена
  в `App._paste_from_clipboard` (поведение то же). Синтетические клавиш-события
  в этом окружении стали ненадёжно доставляться привязкам (даже в чистом окне
  Tk — события пропадают, если окно не активно), поэтому event-тест был
  флаковым. Реальный Ctrl+V работает штатным путём Windows→Tk.
- Прогон: 531 passed + 36 subtests, ruff чист. Живая проверка на аккаунте
  Garmin — за пользователем.

### 2026-12-19 — починка Ctrl+V в GUI и установка Garmin extras

- **Ctrl+V молча не вставлял текст**: обработчик `_paste` генерировал виртуальное
  событие `<<Paste>>`, но в этой сборке Tk 8.6 у него нет обработчика нигде
  (проверено: привязки Text-класса, виджета и `all` пусты). Заменено на прямую
  вставку из буфера (`clipboard_get()` + замена выделения): Unicode и undo
  сохраняются. Репрессия `tests/test_gui_paste.py` (один экземпляр App: вставка
  ровно один раз, замена выделения, пустой буфер — no-op). Важная деталь для
  тестов: Tk не доставляет синтетические клавиш-события в unmapped-окна и в
  виджеты невыбранной вкладки Notebook — тест держит окно видимым и switches на
  вкладку LLM.
- **Garmin-вход не работал**: на этой машине не было extra `[garmin-calendar]`
  (`garminconnect`/`garmin_auth` отсутствовали в venv). Установлено
  (garminconnect-0.3.22, garmin-auth-0.3.0); метаданные пакета обновились до
  10.6.0. Живая проверка входа в аккаунт — за пользователем.
- GUI подключён к локальному эндпоинту модели через `.gui_session.json`
  (машинно-локальный, gitignored); сквозная проверка «текст → YAML» пройдена.
- Прогон: 519 passed + 36 subtests, ruff чист.

### 2026-12-19 — аудит репозитория и правки (релиз v10.6.0)

- Версия поднята до v10.6.0 (`pyproject`, `garmin_fit.__version__`, GUI `APP_VERSION`,
  `version.txt`, тест пакета); в CHANGELOG добавлена секция релиза v10.6.0. Версия
  стояла на 10.5.0 с сентября, хотя с тех пор вышло много функциональности.
- `runner.py` больше не печатает пароль в эхо-строке команды (переиспользован
  `cli_runner.redact_args`). `garmin_fit_quick_start.md` перенесён в
  `docs/GARMIN_QUICK_START.md`; примеры с паролем в командной строке заменены на
  `GARMIN_EMAIL`/`GARMIN_PASSWORD`.
- `docs/ROADMAP.md` заархивирован в `docs/history/ROADMAP_2026.md` (все итерации завершены);
  сентябрьские записи журнала перенесены из AGENTS.md в
  `docs/history/AGENTS_JOURNAL_2026.md`; в раздел Architecture добавлено описание
  корнегового `sitecustomize.py` (перехват TMP/TEMP для всех процессов из этого дерева).
- Базовые зависимости получили пины-флоры (fit_tool, garmin-fit-sdk, PyYAML, requests)
  в `pyproject.toml` и `requirements.txt`; новый `tests/test_dependency_sync.py`
  падает при расхождении двух файлов.
- Тихие `except Exception` в `llm/prompt.py` заменены на логируемые fallback'и
  (схема промпта — warning, профиль — debug); в боте ошибки поштучного удаления Garmin
  пишутся в debug-лог.
- LLM-вкладка вынесена из `fitweaver_gui.py` (2097 строк) в
  `src/garmin_fit/gui_llm_tab.py` (`LlmTabMixin`, 21 метод, по образцу Builder/Garmin/
  Calendar); модуль добавлен в `_GUI_ONLY` CLI-спеки. Коллизий имён между миксинами нет.
- Прогон: 518 passed + 36 subtests, ruff чист, GUI smoke зелёный после переноса.
  Живые проверки (пересборка exe, Garmin-аккаунт, часы) не выполнялись.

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

