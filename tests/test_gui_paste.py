"""Regression tests for paste in the desktop GUI text areas.

The old paste handler generated a <<Paste>> virtual event that Tk 8.6 on
Windows has no handler for, so Ctrl+V silently did nothing in every tk.Text
area (2026-12-19 bug). The fix inserts the clipboard directly via
App._paste_from_clipboard.

The test drives that method directly instead of a synthetic key event:
synthetic KeyPress dispatch proved unreliable in this environment (events
are dropped unless the window is active), which made event-driven tests
flaky. The Ctrl+V binding wiring itself is asserted to be in place.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _make_app(tmp_path):
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "src"))
    import fitweaver_gui
    from garmin_fit import config, logging_utils, profile_store

    stubs = [
        patch.object(fitweaver_gui, "SESSION_FILE", tmp_path / ".gui_session.json"),
        patch.object(fitweaver_gui, "PROJECT_ROOT", tmp_path),
        patch.object(profile_store, "PROFILES_ROOT", tmp_path / "profiles"),
        patch.object(config, "ARTIFACTS_DIR", tmp_path / "artifacts"),
        patch.object(logging_utils, "setup_file_logging", lambda *a, **k: None),
        patch("urllib.request.urlopen", side_effect=OSError("offline in tests")),
    ]
    for stub in stubs:
        stub.start()
    try:
        app = fitweaver_gui.App()
    except fitweaver_gui.tk.TclError as exc:
        for stub in stubs:
            stub.stop()
        pytest.skip(f"Tk is not usable here: {exc}")
    app.withdraw()  # the handler is driven directly; no mapped window needed
    return app, stubs


def test_ctrl_v_binding_is_wired(tmp_path):
    app, stubs = _make_app(tmp_path)
    try:
        for widget in (app._plan_text, app._yaml_out, app._log_w):
            assert widget.bind("<Control-v>"), (
                "Ctrl+V is not bound on a tk.Text area")
    finally:
        app.destroy()
        for stub in reversed(stubs):
            stub.stop()


def test_paste_from_clipboard_behaviour(tmp_path):
    app, stubs = _make_app(tmp_path)
    try:
        widget = app._plan_text

        # 1. Plain paste inserts the clipboard content.
        app.clipboard_clear()
        app.clipboard_append("ПРИВЕТ-123")
        app.update()
        app._paste_from_clipboard(widget)
        assert widget.get("1.0", "end-1c") == "ПРИВЕТ-123"

        # 2. Paste replaces the current selection.
        widget.delete("1.0", "end")
        widget.insert("1.0", "OLD-TEXT")
        widget.tag_add("sel", "1.0", "end-1c")
        app.clipboard_clear()
        app.clipboard_append("NEW")
        app.update()
        app._paste_from_clipboard(widget)
        assert widget.get("1.0", "end-1c") == "NEW"

        # 3. Empty clipboard is a no-op: existing content stays untouched.
        app.clipboard_clear()
        app.update()
        app._paste_from_clipboard(widget)
        assert widget.get("1.0", "end-1c") == "NEW"

        # 4. Disabled widgets are never written to.
        widget.config(state="disabled")
        app.clipboard_clear()
        app.clipboard_append("SHOULD-NOT-APPEAR")
        app.update()
        app._paste_from_clipboard(widget)
        assert widget.get("1.0", "end-1c") == "NEW"
    finally:
        app.destroy()
        for stub in reversed(stubs):
            stub.stop()