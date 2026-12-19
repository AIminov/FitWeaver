"""Unit tests for the Garmin calendar occurrence operations.

Covers the service layer behind the Garmin tab actions: copy, reschedule,
unschedule, device push, in-place template update and the save-edited flow
(in-place first, replace with rollback as fallback). All client calls are
recorded by fakes — no network involved.
"""

import unittest

from garmin_fit.garmin_calendar_edit import (
    copy_workout_to_date,
    push_garmin_workout_to_device,
    reschedule_garmin_event,
    save_edited_garmin_event,
    unschedule_garmin_event,
    update_scheduled_workout_in_place,
)
from garmin_fit.plan_domain import Workout, WorkoutStep


def _make_workout(filename="W01_01-06_Mon_Easy_5km"):
    return Workout(
        filename=filename, name=filename, type_code="easy",
        steps=[WorkoutStep(step_type="dist_open", km=5.0, intensity="active")],
    )


class FakeGarminClient:
    """Records calls; models the garminconnect methods we use."""

    def __init__(self, *, copy_response=None, update_raises=None):
        self.calls: list[tuple] = []
        self._copy_response = (
            copy_response if copy_response is not None else {"workoutId": 999})
        self._update_raises = update_raises

    def copy_workout(self, workout_id, name):
        self.calls.append(("copy", workout_id, name))
        return dict(self._copy_response)

    def schedule_workout(self, workout_id, date):
        self.calls.append(("schedule", workout_id, date))
        return {"workoutScheduleId": 555}

    def reschedule_workout(self, schedule_id, cdate):
        self.calls.append(("reschedule", schedule_id, cdate))

    def unschedule_workout(self, schedule_id):
        self.calls.append(("unschedule", schedule_id))

    def push_workout_to_device(self, workout_id=None, device_id=None):
        self.calls.append(("push", workout_id, device_id))
        return {"success": True}

    def update_workout(self, workout_id, workout_json):
        self.calls.append(("update", workout_id, workout_json))
        if self._update_raises:
            raise self._update_raises
        return {"workoutId": workout_id}

    def upload_workout(self, payload):
        self.calls.append(("upload", payload))
        return {"workoutId": 777}

    def delete_workout(self, workout_id):
        self.calls.append(("delete", workout_id))


class LegacyClient:
    """A client generation without update_workout (forces the replace flow)."""

    def __init__(self):
        self.calls: list[tuple] = []

    def schedule_workout(self, workout_id, date):
        self.calls.append(("schedule", workout_id, date))
        return {"workoutScheduleId": 555}

    def unschedule_workout(self, schedule_id):
        self.calls.append(("unschedule", schedule_id))

    def upload_workout(self, payload):
        self.calls.append(("upload", payload))
        return {"workoutId": 777}

    def delete_workout(self, workout_id):
        self.calls.append(("delete", workout_id))


class CopyWorkoutToDateTests(unittest.TestCase):
    def test_copies_with_name_and_schedules_the_copy(self):
        client = FakeGarminClient()
        new_id = copy_workout_to_date(client, "123", name="W01", date="2026-12-24")
        self.assertEqual(new_id, "999")
        self.assertIn(("copy", "123", "W01"), client.calls)
        self.assertIn(("schedule", "999", "2026-12-24"), client.calls)

    def test_copy_without_workout_id_raises(self):
        client = FakeGarminClient(copy_response={"status": "ok"})
        with self.assertRaises(RuntimeError):
            copy_workout_to_date(client, "123", name="W01", date="2026-12-24")


class RescheduleUnscheduleTests(unittest.TestCase):
    def test_reschedule_passes_id_and_date(self):
        client = FakeGarminClient()
        reschedule_garmin_event(client, "55", date="2026-12-25")
        self.assertIn(("reschedule", "55", "2026-12-25"), client.calls)

    def test_unschedule_passes_id(self):
        client = FakeGarminClient()
        unschedule_garmin_event(client, "55")
        self.assertIn(("unschedule", "55"), client.calls)


class PushToDeviceTests(unittest.TestCase):
    def test_push_always_sends_the_explicit_workout_id(self):
        client = FakeGarminClient()
        result = push_garmin_workout_to_device(client, "123")
        self.assertIn(("push", "123", None), client.calls)
        self.assertEqual(result, {"success": True})

    def test_non_dict_result_becomes_empty_dict(self):
        client = FakeGarminClient()
        client.push_workout_to_device = lambda workout_id: "weird"
        self.assertEqual(push_garmin_workout_to_device(client, "123"), {})


class InPlaceUpdateTests(unittest.TestCase):
    def test_updates_template_with_mapped_payload(self):
        client = FakeGarminClient()
        returned = update_scheduled_workout_in_place(
            client, _make_workout(), workout_id="123")
        self.assertEqual(returned, "123")
        updates = [c for c in client.calls if c[0] == "update"]
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0][1], "123")
        payload = updates[0][2]
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload.get("workoutName"), "W01_01-06_Mon_Easy_5km")
        self.assertIn("workoutSegments", payload)


class SaveEditedGarminEventTests(unittest.TestCase):
    def _event(self, **overrides):
        event = {
            "workout_id": "123", "schedule_id": "55",
            "date": "2026-12-24", "name": "W01_01-06_Mon_Easy_5km",
        }
        event.update(overrides)
        return event

    def test_prefers_in_place_update(self):
        client = FakeGarminClient()
        message = save_edited_garmin_event(
            client, _make_workout(), event=self._event())
        self.assertIn("на месте", message)
        self.assertEqual([c[0] for c in client.calls], ["update"])

    def test_falls_back_to_replace_when_update_rejected(self):
        client = FakeGarminClient(update_raises=RuntimeError("400"))
        message = save_edited_garmin_event(
            client, _make_workout(), event=self._event())
        self.assertIn("новая версия", message)
        self.assertEqual(
            [c[0] for c in client.calls],
            ["update", "upload", "schedule", "unschedule"])

    def test_falls_back_when_client_lacks_update(self):
        client = LegacyClient()
        message = save_edited_garmin_event(
            client, _make_workout(), event=self._event())
        self.assertIn("новая версия", message)
        self.assertEqual(
            [c[0] for c in client.calls],
            ["upload", "schedule", "unschedule"])

    def test_replace_without_schedule_id_raises(self):
        client = LegacyClient()
        with self.assertRaises(RuntimeError):
            save_edited_garmin_event(
                client, _make_workout(),
                event=self._event(workout_id="", schedule_id=""))


if __name__ == "__main__":
    unittest.main()