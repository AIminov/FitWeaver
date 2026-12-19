"""Calendar operations for one Garmin occurrence.

Safe replacement (upload new template + reschedule + unschedule old), plus the
lighter primitives built on the garminconnect client: copy, reschedule,
unschedule, device push and in-place template update.
"""

from __future__ import annotations

import logging
from datetime import date as parse_date
from typing import Any

from .garmin_step_mapper import map_workout
from .plan_domain import Workout

logger = logging.getLogger(__name__)


def replace_scheduled_workout(
    client: Any,
    workout: Workout,
    *,
    old_schedule_id: str,
    date: str,
) -> str:
    """Upload and schedule the edited copy, then remove the old calendar occurrence.

    The old workout template remains in the Garmin library. If replacement fails,
    the newly created calendar occurrence and template are rolled back when possible.
    """
    payload = map_workout(workout)
    uploaded_id: str | None = None
    scheduled_id: str | None = None
    schedule_created = False
    response = client.upload_workout(payload)
    uploaded_id = str(response.get("workoutId") or response.get("id") or "")
    if not uploaded_id:
        raise RuntimeError("Garmin загрузил тренировку без workoutId")
    try:
        scheduled = client.schedule_workout(uploaded_id, date)
        schedule_created = True
        scheduled_id = str(
            scheduled.get("workoutScheduleId") or scheduled.get("scheduledWorkoutId") or ""
        ) if isinstance(scheduled, dict) else ""
        if not scheduled_id:
            month = parse_date.fromisoformat(date)
            from .garmin_calendar_view import normalize_scheduled_workouts

            get_scheduled = getattr(client, "get_scheduled_workouts", None)
            if callable(get_scheduled):
                events = normalize_scheduled_workouts(
                    get_scheduled(month.year, month.month))
            else:
                events = []
            scheduled_id = next((
                event["schedule_id"] for event in events
                if event.get("workout_id") == uploaded_id and event.get("date") == date
                and event.get("schedule_id")
            ), "")
            if not scheduled_id:
                raise RuntimeError("Garmin не вернул ID нового назначения")
        client.unschedule_workout(old_schedule_id)
    except Exception as exc:
        rollback_errors: list[str] = []
        if schedule_created and not scheduled_id:
            rollback_errors.append(
                "не удалось определить ID нового назначения; проверьте календарь Garmin вручную"
            )
        if scheduled_id:
            try:
                client.unschedule_workout(scheduled_id)
            except Exception as rollback_exc:  # retain both API failures for recovery
                rollback_errors.append(f"снятие новой записи: {rollback_exc}")
        try:
            client.delete_workout(uploaded_id)
        except Exception as rollback_exc:
            rollback_errors.append(f"удаление новой тренировки: {rollback_exc}")
        suffix = f" Откат завершился не полностью: {'; '.join(rollback_errors)}" if rollback_errors else ""
        raise RuntimeError(f"Не удалось заменить тренировку Garmin: {exc}.{suffix}") from exc
    return uploaded_id


def copy_workout_to_date(client: Any, workout_id: str, *, name: str, date: str) -> str:
    """Duplicate a Garmin workout template and schedule the copy on `date`.

    Returns the workoutId of the new template. The original template and its
    calendar occurrences are left untouched.
    """
    response = client.copy_workout(str(workout_id), name)
    new_id = str(response.get("workoutId") or response.get("id") or "") if isinstance(response, dict) else ""
    if not new_id:
        raise RuntimeError("Garmin вернул копию тренировки без workoutId")
    client.schedule_workout(new_id, date)
    return new_id


def reschedule_garmin_event(client: Any, schedule_id: str, *, date: str) -> None:
    """Move a scheduled occurrence to another date; the template is untouched.

    The garminconnect client validates the YYYY-MM-DD format itself.
    """
    client.reschedule_workout(str(schedule_id), date)


def unschedule_garmin_event(client: Any, schedule_id: str) -> None:
    """Remove an occurrence from the calendar, keeping the template in the library."""
    client.unschedule_workout(str(schedule_id))


def push_garmin_workout_to_device(client: Any, workout_id: str) -> dict[str, Any]:
    """Send a workout to the last used device.

    The workout id is always passed explicitly: without one the library would
    push the last workout in the whole library, which is never what we want.
    """
    result = client.push_workout_to_device(workout_id=str(workout_id))
    return result if isinstance(result, dict) else {}


def update_scheduled_workout_in_place(
    client: Any, workout: Workout, *, workout_id: str,
) -> str:
    """Update the workout template in place, keeping its id.

    Calendar schedules pointing at the template stay valid. Note that every
    occurrence sharing the template sees the change — callers must confirm
    with the user before using this.
    """
    payload = map_workout(workout)
    client.update_workout(str(workout_id), payload)
    return str(workout_id)


def save_edited_garmin_event(
    client: Any, workout: Workout, *, event: dict[str, Any],
) -> str:
    """Save an edited workout back to Garmin Connect; returns a result message.

    Prefers an in-place template update (same workoutId, no library clutter)
    when the event carries a workout id and the client supports it. Falls back
    to the replace flow (new template + reschedule + unschedule old occurrence,
    with rollback) when that is impossible or Garmin rejects the update.
    """
    workout_id = str(event.get("workout_id") or "")
    if workout_id and hasattr(client, "update_workout"):
        try:
            update_scheduled_workout_in_place(client, workout, workout_id=workout_id)
        except Exception as exc:
            logger.warning("In-place workout update failed (%s); falling back to replace", exc)
        else:
            name = workout.name or str(event.get("name") or "")
            return (
                f"Шаблон «{name}» обновлён на месте, ID {workout_id} сохранён; "
                "записи календаря с этим шаблоном обновлены."
            )
    schedule_id = str(event.get("schedule_id") or "")
    if not schedule_id:
        raise RuntimeError(
            "Garmin не вернул ID записи календаря; обновите календарь и повторите сохранение")
    new_id = replace_scheduled_workout(
        client, workout,
        old_schedule_id=schedule_id,
        date=str(event.get("date") or ""),
    )
    return (
        f"Тренировка Garmin обновлена на {event.get('date')} · новая версия ID {new_id}. "
        "Исходный шаблон сохранён в библиотеке."
    )
