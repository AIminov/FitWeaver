"""LLM generator tab: connection settings, plan parsing and result preview.

Extracted from fitweaver_gui.py (mixin pattern, like gui_builder_tab /
gui_calendar_tab / gui_garmin_tab). All methods run on the App class, so
they may reference host attributes and methods defined there or in the
other mixins (self._log, self._begin_operation, self._builder_hr_zones,
self._reload_yaml, self._nb, ...).
"""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import yaml

from .config import PROJECT_ROOT
from .fileio import atomic_write_text
from .gui_messages import ru_count, ru_workouts
from .gui_palette import (
    ACCENT,
    BG,
    BG2,
    BG3,
    FG,
    GREEN,
    MUTED,
    RED,
    YELLOW,
)


class LlmTabMixin:
    def _build_llm_tab(self, parent):
        self._build_page_header(
            parent, "Генератор тренировок", "Текст плана → YAML → FIT или Garmin Connect")
        # ── Mode toggle ───────────────────────────────────────────────────────
        mode_bar = ttk.Frame(parent)
        mode_bar.pack(fill="x", pady=(0, 4))
        ttk.Radiobutton(mode_bar, text="Своя модель (локально)", variable=self.llm_conn_mode,
                       value="own", command=self._on_llm_mode_change).pack(side="left", padx=(0, 12))
        ttk.Radiobutton(mode_bar, text="Общий сервер (URL и токен)", variable=self.llm_conn_mode,
                       value="api", command=self._on_llm_mode_change).pack(side="left")

        # ── "Своя LLM" connection bar ─────────────────────────────────────────
        self._conn_own = ttk.Frame(parent)

        ttk.Label(self._conn_own, text="URL:", style="Muted.TLabel").pack(side="left")
        ttk.Entry(self._conn_own, textvariable=self.llm_url, width=30).pack(side="left", padx=(4, 10))
        ttk.Label(self._conn_own, text="Модель:", style="Muted.TLabel").pack(side="left")
        ttk.Entry(self._conn_own, textvariable=self.llm_model, width=22).pack(side="left", padx=(4, 10))
        ttk.Label(self._conn_own, text="Тип:", style="Muted.TLabel").pack(side="left")
        cb = ttk.Combobox(self._conn_own, textvariable=self.llm_type, width=8,
                          values=["openai", "ollama"], state="readonly")
        cb.pack(side="left", padx=(4, 10))
        ttk.Label(self._conn_own, text="Таймаут (с):", style="Muted.TLabel").pack(side="left")
        ttk.Entry(self._conn_own, textvariable=self.llm_timeout, width=6).pack(side="left", padx=(4, 10))
        ttk.Label(self._conn_own, text="Вывод:", style="Muted.TLabel").pack(side="left")
        ttk.Combobox(
            self._conn_own, textvariable=self.llm_output_format, width=8,
            values=("yaml", "compact"), state="readonly",
        ).pack(side="left", padx=(4, 0))

        # ── "LLM автора" connection bar ───────────────────────────────────────
        self._conn_api = ttk.Frame(parent)

        ttk.Label(self._conn_api, text="API URL:", style="Muted.TLabel").pack(side="left")
        ttk.Entry(self._conn_api, textvariable=self.api_url, width=30).pack(side="left", padx=(4, 10))
        ttk.Label(self._conn_api, text="Токен:", style="Muted.TLabel").pack(side="left")
        ttk.Entry(self._conn_api, textvariable=self.api_token, width=22, show="*").pack(
            side="left", padx=(4, 10))

        # ── Shared "check connection" row (created before _on_llm_mode_change
        #    so conn frames can always be re-inserted right before it via
        #    before=self._llm_check_row, regardless of pack_forget/pack order) ──
        self._llm_check_row = ttk.Frame(parent)
        self._llm_check_row.pack(fill="x", pady=(0, 8))
        self._conn_check_btn = ttk.Button(self._llm_check_row, text="Проверить связь", command=self._llm_check)
        self._conn_check_btn.pack(side="left", padx=4)
        self._llm_status = tk.Label(self._llm_check_row, text="●", bg=BG, fg=MUTED, font=("Segoe UI", 14))
        self._llm_status.pack(side="left", padx=4)
        self._llm_conn_toggle_btn = ttk.Button(self._llm_check_row, text="Настроить подключение",
                                               command=self._toggle_llm_conn_expanded)
        self._llm_conn_toggle_btn.pack(side="left", padx=4)

        self._on_llm_mode_change()  # pack whichever connection sub-frame is active

        ttk.Separator(parent).pack(fill="x", pady=(0, 8))

        # ── Text areas ────────────────────────────────────────────────────────
        panes = ttk.Frame(parent)
        panes.pack(fill="both", expand=True)
        panes.columnconfigure(0, weight=1)
        panes.columnconfigure(1, weight=1)
        panes.rowconfigure(1, weight=1)

        # Input
        tk.Label(panes, text="Текст плана тренировок", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 9, "bold"), anchor="w").grid(
            row=0, column=0, sticky="w", pady=(0, 4))
        self._plan_text = tk.Text(panes, bg=BG3, fg=FG, font=("Segoe UI", 10),
                                  insertbackground=FG, relief="flat",
                                  wrap="word", undo=True)
        self._plan_text.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        sb1 = ttk.Scrollbar(panes, command=self._plan_text.yview)
        sb1.grid(row=1, column=0, sticky="nse")
        self._plan_text.config(yscrollcommand=sb1.set)

        # Output
        out_hdr = ttk.Frame(panes)
        out_hdr.grid(row=0, column=1, sticky="ew", pady=(0, 4))
        self._out_title = tk.Label(out_hdr, text="Сгенерированный YAML", bg=BG, fg=ACCENT,
                                   font=("Segoe UI", 9, "bold"), anchor="w")
        self._out_title.pack(side="left")
        ttk.Button(out_hdr, text="Копировать YAML", command=self._copy_yaml,
                   width=12).pack(side="right")
        # Generated YAML is kept here; the panel shows it either as YAML or as
        # marked text, which is easier to check and can be edited and re-run
        # without the LLM.
        self._generated_yaml = ""
        self._out_view = "text"
        self._generated_notes = []
        self._to_editor_btn = ttk.Button(out_hdr, text="Править как текст",
                                         command=self._generated_to_editor, state="disabled")
        self._to_editor_btn.pack(side="right", padx=(0, 4))
        self._view_btn = ttk.Button(out_hdr, text="Показать как текст",
                                    command=self._toggle_out_view, state="disabled")
        self._view_btn.pack(side="right", padx=(0, 4))

        self._yaml_out = tk.Text(panes, bg=BG2, fg=GREEN, font=("Consolas", 9),
                                 insertbackground=FG, relief="flat",
                                 wrap="none", state="disabled")
        self._yaml_out.grid(row=1, column=1, sticky="nsew")
        sb2 = ttk.Scrollbar(panes, command=self._yaml_out.yview)
        sb2.grid(row=1, column=1, sticky="nse")
        self._yaml_out.config(yscrollcommand=sb2.set)

        # ── Action bar ────────────────────────────────────────────────────────
        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=(8, 0))

        ttk.Button(actions, text="Пример плана", command=self._insert_example).pack(side="left", padx=2)
        ttk.Button(actions, text="Очистить",     command=self._clear_plan).pack(side="left", padx=2)

        self._gen_btn = ttk.Button(actions, text="Разобрать план",
                                   style="Primary.TButton", command=self._llm_generate)
        self._gen_btn.pack(side="left", padx=(16, 2))
        self._cancel_btn = ttk.Button(actions, text="Отменить", command=self._llm_cancel,
                                      state="disabled")
        self._cancel_btn.pack(side="left", padx=2)

        self._llm_progress = tk.Label(actions, text="", bg=BG, fg=YELLOW,
                                      font=("Segoe UI", 9))
        self._llm_progress.pack(side="left", padx=8)

        ttk.Button(actions, text="💾  Сохранить как текущий план",
                   command=self._save_yaml).pack(side="right", padx=2)

    def _on_llm_mode_change(self):
        self._conn_own.pack_forget()
        self._conn_api.pack_forget()
        show_conn = self.ui_mode.get() == "expert" or self._llm_conn_expanded
        if show_conn:
            target = self._conn_api if self.llm_conn_mode.get() == "api" else self._conn_own
            target.pack(fill="x", pady=(0, 4), before=self._llm_check_row)
        if hasattr(self, "_llm_conn_toggle_btn"):
            self._llm_conn_toggle_btn.config(
                text="Скрыть настройки подключения" if show_conn else "Настроить подключение")
        if hasattr(self, "_llm_status"):
            self._llm_status.config(text="●", fg=MUTED)

    def _toggle_llm_conn_expanded(self):
        self._llm_conn_expanded = not self._llm_conn_expanded
        self._on_llm_mode_change()

    def _make_llm_client(self, *, for_generation: bool = False):
        """Return either a direct UnifiedLLMClient ("own" mode) or a
        PlanApiClient talking to a hosted FitWeaver Plan API ("api" mode)."""
        if self.llm_conn_mode.get() == "api":
            from garmin_fit.api_client import PlanApiClient
            timeout = max(60, self.llm_timeout.get()) if for_generation else 300
            return PlanApiClient(self.api_url.get(), self.api_token.get(), timeout_sec=timeout)

        from garmin_fit.config import ARTIFACTS_DIR
        from garmin_fit.llm.client import UnifiedLLMClient

        # "auto" tries /v1/chat/completions first, which is the only path that
        # actually sends enable_thinking=False / thinking:disabled -- forcing
        # "completions" (the raw-text endpoint) skips that entirely, letting
        # reasoning models like Qwen3 leak "Wait, let me reconsider..." style
        # thinking text straight into the YAML output. auto still falls back
        # to raw completions if chat fails or returns unusable content.
        kwargs = {"model": self.llm_model.get(), "base_url": self.llm_url.get(),
                  "api_type": self.llm_type.get(), "openai_mode": "auto",
                  "output_format": self.llm_output_format.get(),
                  # Re-running an edited plan regenerates only the changed workouts.
                  "segment_cache_dir": ARTIFACTS_DIR / "llm_segment_cache"}
        if for_generation:
            kwargs["request_timeout_sec"] = max(60, self.llm_timeout.get())
        return UnifiedLLMClient(**kwargs)

    def _on_tab_changed(self, _event=None):
        try:
            is_llm_tab = self._nb.index(self._nb.select()) == 1
        except tk.TclError:
            return
        if is_llm_tab:
            self._warm_up_llm()

    def _warm_up_llm(self):
        """Load the local Ollama model in the background before the first request."""
        if self.llm_conn_mode.get() != "own" or self.llm_type.get() != "ollama":
            return
        key = (self.llm_url.get(), self.llm_model.get())
        if getattr(self, "_warmed_llm", None) == key:
            return
        try:
            client = self._make_llm_client()
        except Exception:
            return
        self._warmed_llm = key

        def worker():
            try:
                client.warm_up()
            except Exception:
                pass  # best effort: generation will load the model anyway

        threading.Thread(target=worker, daemon=True).start()

    def _llm_cancel(self):
        event = getattr(self, "_llm_cancel_event", None)
        if event is not None:
            event.set()
            self._cancel_btn.config(state="disabled")
            self._set_progress("⏳ Отменяю…")

    def _on_llm_progress(self, info):
        stage = info.get("stage")
        if stage == "segment" and info.get("total", 1) > 1:
            self._llm_segment_label = f"тренировка {info['segment']}/{info['total']}"
            self._set_progress(f"⏳ Генерирую YAML: {self._llm_segment_label}…")
        elif stage == "generating":
            label = getattr(self, "_llm_segment_label", "")
            prefix = f"{label}, " if label else ""
            self._set_progress(f"⏳ Генерирую YAML: {prefix}{info.get('tokens', 0)} фрагм. ответа…")
        elif stage == "cached":
            self._set_progress(f"⏳ Тренировка {info.get('segment')}: взята из кэша")

    def _llm_ui_idle(self):
        self._gen_btn.config(state="normal")
        self._cancel_btn.config(state="disabled")
        self._llm_cancel_event = None
        self._llm_segment_label = ""

    def _llm_check(self):
        if not self._begin_operation("Проверка подключения"):
            return
        self._llm_status.config(text="●", fg=YELLOW)
        try:
            client = self._make_llm_client()
        except Exception as exc:
            self._llm_status.config(text="●", fg=RED)
            self._set_progress(f"Ошибка: {exc}")
            self._end_operation(False)
            return

        def check():
            try:
                ok = client.check_connection()
                color = GREEN if ok else RED
                self.after(0, self._llm_status.config, {"text": "●", "fg": color})
                self.after(0, self._end_operation, ok)
            except Exception as exc:
                self.after(0, self._llm_status.config, {"text": "●", "fg": RED})
                self.after(0, self._set_progress, f"Ошибка: {exc}")
                self.after(0, self._end_operation, False)

        threading.Thread(target=check, daemon=True).start()

    def _set_progress(self, text, color=YELLOW):
        self._llm_progress.config(text=text, fg=color)

    def _llm_result_context(self, *, marked: bool) -> tuple:
        source = self._plan_text.get("1.0", "end").strip()
        profile = self._active_profile_email
        if marked:
            return source, profile
        mode = self.llm_conn_mode.get()
        settings = (
            (self.api_url.get(), self.api_token.get()) if mode == "api"
            else (self.llm_url.get(), self.llm_model.get(), self.llm_type.get(),
                  self.llm_output_format.get())
        )
        return source, profile, mode, settings, self.llm_timeout.get()

    def _llm_generate(self):
        plan_text = self._plan_text.get("1.0", "end").strip()
        if not plan_text:
            messagebox.showwarning("Пустой план", "Введите текст плана тренировок.")
            return

        if not self._begin_operation("Генерация YAML"):
            return

        self._gen_btn.config(state="disabled")
        self._llm_cancel_event = threading.Event()
        cancel_event = self._llm_cancel_event
        self._llm_segment_label = ""
        self._set_progress("⏳ Генерирую YAML…")
        self._show_generated("")

        from garmin_fit.marked_plan import is_marked_plan
        marked = is_marked_plan(plan_text)
        context = self._llm_result_context(marked=marked)
        hr_zones = self._builder_hr_zones()
        mode = self.llm_conn_mode.get()
        try:
            client = None if marked else self._make_llm_client(for_generation=True)
        except Exception as exc:
            self._set_progress(f"❌ {exc}", RED)
            self._llm_ui_idle()
            self._end_operation(False)
            return
        if marked:
            self._set_progress("⏳ Разбираю размеченный план (без LLM)…")
        else:
            self._cancel_btn.config(state="normal")

        def worker():
            from garmin_fit.api_client import PlanApiError
            from garmin_fit.llm.client import GenerationCancelled
            try:
                if marked:
                    # Marked text is compiled deterministically: no LLM, no network.
                    from garmin_fit.plan_service import build_marked_plan_draft
                    result = build_marked_plan_draft(plan_text, hr_zones=hr_zones)
                elif mode == "api":
                    result = client.build_plan_draft(plan_text, max_retries=1)
                else:
                    from garmin_fit.plan_service import build_plan_draft
                    client.cancel_event = cancel_event
                    client.progress_callback = lambda info: self.after(0, self._on_llm_progress, info)
                    result = build_plan_draft(
                        client, plan_text, max_retries=1, hr_zones=hr_zones,
                    )
                if cancel_event.is_set():
                    raise GenerationCancelled("cancelled")  # API mode cannot abort mid-request

                yaml_text = result.yaml_text or ""
                warnings  = result.warnings or []
                repairs   = result.repairs or []
                errors = result.validation_errors or []
                failed_segments = getattr(result, "failed_segments", None) or []

                # Count workouts from yaml_text
                try:
                    n = len((yaml.safe_load(yaml_text) or {}).get("workouts", []))
                except Exception:
                    n = 0

                def finish():
                    try:
                        current = self._llm_result_context(marked=marked)
                    except tk.TclError:
                        current = None
                    if cancel_event.is_set() or current != context:
                        message = ("Разбор отменён" if cancel_event.is_set() else
                                   "Текст или настройки изменились. Нажмите «Разобрать план» ещё раз.")
                        self._set_progress(message, YELLOW)
                        self._llm_ui_idle()
                        self._end_operation(False)
                        return
                    if errors:
                        self._show_generated("")
                        self._set_progress(f"❌ YAML не создан: {errors[0]}", RED)
                        self._llm_ui_idle()
                        self._end_operation(False)
                        self._log("\n[Ошибки генерации]")
                        for error in errors:
                            self._log(f"  {error}")
                        return

                    notes = [f"Не разобрано · {item.get('header', '')}: {item.get('error', '')}"
                             for item in failed_segments]
                    notes.extend(f"Исправление · {item}" for item in repairs)
                    notes.extend(f"Предупреждение · {item}" for item in warnings)
                    self._show_generated(yaml_text, notes=notes)

                    status = f"✅ {'Разобрано без LLM' if marked else 'Готово'} — {ru_workouts(n)}"
                    color = GREEN
                    if failed_segments:
                        status = (f"⚠ Готово {n} из {ru_workouts(n + len(failed_segments))}; "
                                  "остальные не распознаны — см. замечания")
                        color = YELLOW
                    if repairs:
                        status += ", " + ru_count(len(repairs), "правка", "правки", "правок")
                    if warnings:
                        status += ", " + ru_count(len(warnings), "предупреждение", "предупреждения", "предупреждений")
                    self._set_progress(status, color)
                    self._llm_ui_idle()
                    self._end_operation(True)

                    if failed_segments:
                        self._log("\n[Не удалось сгенерировать — исправьте текст или впишите вручную]")
                        for item in failed_segments:
                            self._log(f"  {item.get('header', '')}: {item.get('error', '')}")

                    if repairs:
                        self._log("\n[Авто-правки]")
                        for r in repairs:
                            self._log(f"  {r}")
                    if warnings:
                        self._log("\n[Предупреждения]")
                        for w in warnings:
                            self._log(f"  {w}")

                self.after(0, finish)

            except PlanApiError as exc:
                messages = {
                    401: "Неверный токен доступа к API",
                    429: "Превышен лимит запросов, попробуйте позже",
                }
                msg = messages.get(exc.status_code, f"Ошибка API: {exc}")

                def on_api_err():
                    self._set_progress(f"❌ {msg}", RED)
                    self._llm_ui_idle()
                    self._end_operation(False)
                self.after(0, on_api_err)

            except GenerationCancelled:
                def on_cancel():
                    self._set_progress("⏹ Генерация отменена", MUTED)
                    self._llm_ui_idle()
                    self._end_operation(False)
                self.after(0, on_cancel)

            except Exception as exc:
                msg = str(exc)  # capture before Python clears exc at end of except block
                def on_err():
                    self._set_progress(f"❌ Ошибка: {msg}", RED)
                    self._llm_ui_idle()
                    self._end_operation(False)
                self.after(0, on_err)

        threading.Thread(target=worker, daemon=True).start()

    def _copy_yaml(self):
        text = self._generated_yaml.strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)

    def _marked_view_text(self) -> str:
        from garmin_fit.marked_plan import plan_data_to_marked_text
        try:
            return plan_data_to_marked_text(yaml.safe_load(self._generated_yaml) or {})
        except Exception as exc:  # show YAML rather than nothing
            self._log(f"[WARN] Не удалось показать план как текст: {exc}")
            return ""

    def _show_generated(self, yaml_text: str, *, notes=()) -> None:
        self._generated_yaml = yaml_text or ""
        self._generated_notes = list(notes)
        if not self._generated_yaml:
            self._out_view = "text"
        shown = self._generated_yaml
        if self._out_view == "text" and self._generated_yaml:
            from garmin_fit.gui_plan_preview import render_plan_preview

            marked = self._marked_view_text()
            shown = render_plan_preview(marked) if marked else self._generated_yaml
            if self._generated_notes:
                shown = "Проверьте перед сохранением\n\n" + "\n".join(self._generated_notes) + "\n\n" + shown
        self._yaml_out.config(wrap="word" if self._out_view == "text" else "none")
        self._yaml_out.config(state="normal")
        self._yaml_out.delete("1.0", "end")
        self._yaml_out.insert("end", shown)
        self._yaml_out.config(state="disabled")
        has_plan = bool(self._generated_yaml)
        self._view_btn.config(state="normal" if has_plan else "disabled",
                              text="Показать YAML" if self._out_view == "text" else "Показать как текст")
        self._to_editor_btn.config(state="normal" if has_plan else "disabled")
        self._out_title.config(text="План тренировок" if self._out_view == "text"
                               else "Сгенерированный YAML")

    def _toggle_out_view(self):
        self._out_view = "yaml" if self._out_view == "text" else "text"
        self._show_generated(self._generated_yaml, notes=self._generated_notes)

    def _generated_to_editor(self):
        """Put the generated plan into the input as marked text: fix it there and
        press Generate again -- marked text compiles instantly without the LLM."""
        text = self._marked_view_text()
        if not text:
            return
        current = self._plan_text.get("1.0", "end").strip()
        if current and not messagebox.askyesno(
            "Заменить текст плана",
            "Заменить текст плана размеченной версией результата? Её можно поправить и "
            "сгенерировать заново — без LLM и мгновенно.",
            parent=self,
        ):
            return
        self._plan_text.delete("1.0", "end")
        self._plan_text.insert("1.0", text)
        self._set_progress("Правьте текст и нажмите «Разобрать план»", ACCENT)

    def _clear_plan(self):
        self._plan_text.delete("1.0", "end")
        self._show_generated("")
        self._set_progress("")

    def _save_yaml(self):
        text = self._generated_yaml.strip()
        if not text:
            messagebox.showwarning("Нет YAML", "Сначала сгенерируйте YAML.")
            return
        path = filedialog.asksaveasfilename(
            title="Сохранить YAML план",
            defaultextension=".yaml",
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")],
            initialdir=PROJECT_ROOT / "Plan",
        )
        if path:
            atomic_write_text(path, text)
            self.yaml_path.set(path)
            self._reload_yaml()
            self._set_progress(f"Сохранено: {Path(path).name}", GREEN)
            self._nb.select(0)

    # ── LLM example ───────────────────────────────────────────────────────────
    def _insert_example(self):
        example = (
            "01.10.2026 (Чт) — Длинный бег\n"
            "20 км, пульс 125–140 уд/мин\n\n"
            "03.10.2026 (Сб) — Интервалы\n"
            "Разминка 2 км, 6×800 м пульс 160–170 / 400 м пульс 120–130, заминка 1.5 км\n\n"
            "05.10.2026 (Пн) — Темповый бег\n"
            "Разминка 2 км, основная часть 5 км пульс 155–165, заминка 1 км\n"
        )
        self._plan_text.delete("1.0", "end")
        self._plan_text.insert("1.0", example)