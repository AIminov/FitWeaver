"""Ctrl+V regression test for the desktop GUI text areas.

The old paste handler generated a <<Paste>> virtual event that Tk 8.6 on
Windows has no handler for, so Ctrl+V silently did nothing in the LLM tab
(and every other tk.Text area). This test drives the real App widget the
same way a key press does and asserts the clipboard content lands exactly
once, replacing any selection.

All three scenarios share one App instance: creating and destroying several
Tk roots in one process is flaky, and the system clipboard is a shared
resource that needs settling updates between operations.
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
    # NOTE: the window must stay mapped — Tk does not dispatch synthetic key
    # events (event_generate("<Control-v>")) to widgets of unmapped windows,
    # which is exactly how this bug hid in withdrawn-window smoke tests.
    # The same applies to widgets on a non-selected notebook tab, so select
    # the LLM tab (index 1) and let the layout map before sending events.
    app._nb.select(1)
    app.update()
    return app, stubs


def _paste(app, widget):
    """Send one synthetic Ctrl+V and let the event queue drain."""
    widget.focus_force()
    app.update()
    widget.event_generate("<Control-v>")
    app.update_idletasks()
    app.update()


def test_ctrl_v_paste_behaviour(tmp_path):
    app, stubs = _make_app(tmp_path)
    try:
        widget = app._plan_text

        # 1. Plain paste inserts the clipboard content exactly once.
        app.clipboard_clear()
        app.clipboard_append("ПРИВЕТ-123")
        app.update()
        _paste(app, widget)
        assert widget.get("1.0", "end-1c") == "ПРИВЕТ-123"

        # 2. Paste replaces the current selection.
        widget.delete("1.0", "end")
        widget.insert("1.0", "OLD-TEXT")
        widget.tag_add("sel", "1.0", "end-1c")
        app.clipboard_clear()
        app.clipboard_append("NEW")
        app.update()
        _paste(app, widget)
        assert widget.get("1.0", "end-1c") == "NEW"

        # 3. Empty clipboard is a no-op: existing content stays untouched.
        app.clipboard_clear()
        app.update()
        _paste(app, widget)
        assert widget.get("1.0", "end-1c") == "NEW"
    finally:
        app.destroy()
        for stub in reversed(stubs):
            stub.stop()