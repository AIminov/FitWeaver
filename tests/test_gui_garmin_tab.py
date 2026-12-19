"""GUI-level test for the Garmin tab date dialog.

The dialog's first version passed `pady=(10, 4)` to a tk.Label config — the
label widget option accepts a single screen distance only, so the Label
creation raised TclError("bad screen distance") and the dialog opened empty
("перенести на дату" showed nothing, 2026-12-19 user report). This test
builds the real dialog and asserts it contains its widgets.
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
    app.withdraw()
    return app, stubs


def test_gc_ask_date_builds_a_filled_dialog(tmp_path):
    app, stubs = _make_app(tmp_path)
    try:
        event = {
            "name": "W01_01-06_Mon_Easy_5km", "date": "2026-12-24",
            "workout_id": "1", "schedule_id": "2",
        }
        app._gc_selected_event = event
        children_seen: list[int] = []

        def fake_wait(dialog):
            # The real wait_window blocks until the dialog closes; here we
            # just inspect what got built and close it (cancel path).
            children_seen.append(len(dialog.winfo_children()))
            dialog.destroy()

        app.wait_window = fake_wait
        result = app._gc_ask_date("Перенос на дату", event)

        assert result is None  # closed without OK
        # Label + Entry + button frame must all exist; the old bug produced
        # an empty dialog (TclError during Label construction).
        assert children_seen and children_seen[0] >= 3
    finally:
        app.destroy()
        for stub in reversed(stubs):
            stub.stop()