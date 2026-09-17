"""Augment golden_examples_v1.yaml deterministically.

Two things happen here, both designed to avoid the failure mode of the
earlier LLM-paraphrase approach (a small quantized local model silently
drifting numbers/meaning):

1. ~12 new original VALID groups (group_id + canonical only) covering step
   shapes not well represented yet (ladders without repeat, standalone
   time_pace tempo, hill sprints, run/walk beginner intervals, etc). These
   are original text, not copied from any real plan (copyright) -- written
   in the same domain-consistent style as the existing "web_inspired"
   entries per the file's own provenance header.

2. Every group (existing 44 + the new ones) is topped up to
   TARGET_VARIANTS_PER_GROUP text variants using a deterministic multi-style
   renderer that generates the text DIRECTLY FROM the canonical workout's
   own fields (km/pace/hr/seconds). Because the text is derived from the
   numbers rather than paraphrased around them, numeric fidelity is
   guaranteed by construction -- no LLM round-trip, no drift risk.

Every canonical (existing untouched + new) is re-validated against the real
production schema (plan_schema.WorkoutPlanSchema) and the repeat/back_to_offset
semantic rule (plan_validator.validate_plan_data_detailed) before anything
is written out, so a bug here fails loud instead of poisoning training data.

Usage:
    python docs/llm_finetune/build_augmented_dataset.py
    python docs/llm_finetune/build_augmented_dataset.py --dry-run
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
GOLDEN_FILE = Path(__file__).resolve().parent / "golden_examples_v1.yaml"

sys.path.insert(0, str(PROJECT_ROOT / "src"))

TARGET_VARIANTS_PER_GROUP = 5

# ---------------------------------------------------------------------------
# New original groups (canonical only -- variants are generated below)
# ---------------------------------------------------------------------------

NEW_GROUPS: list[dict[str, Any]] = [
    {
        "group_id": "progression_run_10km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W18_04-28_Tue_Progression_10km",
            "name": "W18_04-28_Tue_Progression_10km",
            "desc": "Progression run: easy start, building to fast finish over 10km",
            "type_code": "progression",
            "distance_km": 10.0,
            "estimated_duration_min": 58,
            "steps": [
                {"type": "dist_pace", "km": 3.0, "pace_fast": "6:00", "pace_slow": "6:15", "intensity": "warmup"},
                {"type": "dist_pace", "km": 4.0, "pace_fast": "5:15", "pace_slow": "5:30", "intensity": "active"},
                {"type": "dist_pace", "km": 3.0, "pace_fast": "4:40", "pace_slow": "4:55", "intensity": "active"},
            ],
        }]},
    },
    {
        "group_id": "track_ladder_400_800_1200_800_400",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W18_04-30_Thu_Ladder_400_800_1200_800_400",
            "name": "W18_04-30_Thu_Ladder_400_800_1200_800_400",
            "desc": "Track ladder: 400-800-1200-800-400 at descending-then-ascending pace with jog recovery",
            "type_code": "intervals",
            "distance_km": 8.4,
            "estimated_duration_min": 50,
            "steps": [
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "warmup"},
                {"type": "dist_pace", "km": 0.4, "pace_fast": "4:10", "pace_slow": "4:20", "intensity": "active"},
                {"type": "dist_open", "km": 0.2, "intensity": "recovery"},
                {"type": "dist_pace", "km": 0.8, "pace_fast": "4:20", "pace_slow": "4:30", "intensity": "active"},
                {"type": "dist_open", "km": 0.3, "intensity": "recovery"},
                {"type": "dist_pace", "km": 1.2, "pace_fast": "4:30", "pace_slow": "4:40", "intensity": "active"},
                {"type": "dist_open", "km": 0.3, "intensity": "recovery"},
                {"type": "dist_pace", "km": 0.8, "pace_fast": "4:20", "pace_slow": "4:30", "intensity": "active"},
                {"type": "dist_open", "km": 0.2, "intensity": "recovery"},
                {"type": "dist_pace", "km": 0.4, "pace_fast": "4:10", "pace_slow": "4:20", "intensity": "active"},
                {"type": "dist_pace", "km": 1.8, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "hill_sprints_8x10s",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W19_05-05_Tue_HillSprints_8x10s",
            "name": "W19_05-05_Tue_HillSprints_8x10s",
            "desc": "Hill sprints: 8x10s max-effort uphill with full jog-down recovery",
            "type_code": "intervals",
            "distance_km": 6.5,
            "estimated_duration_min": 40,
            "steps": [
                {"type": "dist_hr", "km": 2.5, "hr_low": 120, "hr_high": 140, "intensity": "warmup"},
                {"type": "dist_open", "km": 0.06, "intensity": "active"},
                {"type": "dist_open", "km": 0.1, "intensity": "recovery"},
                {"type": "repeat", "back_to_offset": 1, "count": 8},
                {"type": "dist_hr", "km": 2.5, "hr_low": 115, "hr_high": 135, "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "double_threshold_am_6km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W19_05-06_Wed_DoubleThreshold_AM_6km",
            "name": "W19_05-06_Wed_DoubleThreshold_AM_6km",
            "desc": "Morning threshold session: 6km continuous at LT pace",
            "type_code": "threshold",
            "distance_km": 9.0,
            "estimated_duration_min": 48,
            "steps": [
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "warmup"},
                {"type": "dist_pace", "km": 6.0, "pace_fast": "4:40", "pace_slow": "4:50", "intensity": "active"},
                {"type": "dist_pace", "km": 1.0, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "marathon_pace_based_12km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W20_05-12_Tue_MarathonPace_12km",
            "name": "W20_05-12_Tue_MarathonPace_12km",
            "desc": "Marathon-pace run: 12km at goal race pace, pace-based (not HR)",
            "type_code": "marathon_pace",
            "distance_km": 15.0,
            "estimated_duration_min": 78,
            "steps": [
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "warmup"},
                {"type": "dist_pace", "km": 12.0, "pace_fast": "5:00", "pace_slow": "5:10", "intensity": "active"},
                {"type": "dist_pace", "km": 1.0, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "cutdown_run_8km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W20_05-14_Thu_Cutdown_8km",
            "name": "W20_05-14_Thu_Cutdown_8km",
            "desc": "Cutdown run: 4x2km, each segment faster than the last",
            "type_code": "progression",
            "distance_km": 8.0,
            "estimated_duration_min": 42,
            "steps": [
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:30", "pace_slow": "5:45", "intensity": "active"},
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:10", "pace_slow": "5:25", "intensity": "active"},
                {"type": "dist_pace", "km": 2.0, "pace_fast": "4:55", "pace_slow": "5:05", "intensity": "active"},
                {"type": "dist_pace", "km": 2.0, "pace_fast": "4:35", "pace_slow": "4:50", "intensity": "active"},
            ],
        }]},
    },
    {
        "group_id": "recovery_jog_30min",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W20_05-15_Fri_Recovery_30min",
            "name": "W20_05-15_Fri_Recovery_30min",
            "desc": "Easy recovery jog, 30 minutes, heart rate capped low",
            "type_code": "recovery",
            "distance_km": None,
            "estimated_duration_min": 30,
            "steps": [
                {"type": "time_hr", "seconds": 1800, "hr_low": 100, "hr_high": 120, "intensity": "recovery"},
            ],
        }]},
    },
    {
        "group_id": "long_run_fast_finish_20km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W21_05-19_Sun_LongFastFinish_20km",
            "name": "W21_05-19_Sun_LongFastFinish_20km",
            "desc": "Long run with fast finish: 17km easy by HR, last 3km at pace",
            "type_code": "long",
            "distance_km": 20.0,
            "estimated_duration_min": 125,
            "steps": [
                {"type": "dist_hr", "km": 17.0, "hr_low": 130, "hr_high": 145, "intensity": "active"},
                {"type": "dist_pace", "km": 3.0, "pace_fast": "4:50", "pace_slow": "5:05", "intensity": "active"},
            ],
        }]},
    },
    {
        "group_id": "beginner_walk_run_8x2_2",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W12_03-10_Wed_WalkRun_8x2_2",
            "name": "W12_03-10_Wed_WalkRun_8x2_2",
            "desc": "Beginner run/walk intervals: 8x(2min run + 2min walk)",
            "type_code": "easy",
            "distance_km": None,
            "estimated_duration_min": 32,
            "steps": [
                {"type": "time_step", "seconds": 120, "intensity": "active"},
                {"type": "time_step", "seconds": 120, "intensity": "recovery"},
                {"type": "repeat", "back_to_offset": 0, "count": 8},
            ],
        }]},
    },
    {
        "group_id": "sbu_strides_combo_5km",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W13_03-17_Tue_SBU_Strides_5km",
            "name": "W13_03-17_Tue_SBU_Strides_5km",
            "desc": "Easy run with SBU block and 6 strides",
            "type_code": "easy_drills",
            "distance_km": 5.0,
            "estimated_duration_min": 40,
            "steps": [
                {"type": "dist_pace", "km": 2.0, "pace_fast": "5:50", "pace_slow": "6:05", "intensity": "warmup"},
                {"type": "sbu_block", "drills": [
                    {"name": "Высокое бедро", "seconds": 20, "reps": 2},
                    {"name": "Захлёст голени", "seconds": 20, "reps": 2},
                    {"name": "Олений бег", "seconds": 20, "reps": 2},
                ]},
                {"type": "dist_open", "km": 0.08, "intensity": "active"},
                {"type": "dist_open", "km": 0.12, "intensity": "recovery"},
                {"type": "repeat", "back_to_offset": 2, "count": 6},
                {"type": "dist_pace", "km": 1.8, "pace_fast": "5:50", "pace_slow": "6:05", "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "fartlek_pyramid_1_2_3_2_1",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W14_03-24_Thu_FartlekPyramid",
            "name": "W14_03-24_Thu_FartlekPyramid",
            "desc": "Pyramid fartlek: 1-2-3-2-1 min fast with equal easy jog between",
            "type_code": "mixed",
            "distance_km": 8.5,
            "estimated_duration_min": 46,
            "steps": [
                {"type": "time_pace", "seconds": 600, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "warmup"},
                {"type": "time_pace", "seconds": 60, "pace_fast": "4:10", "pace_slow": "4:30", "intensity": "active"},
                {"type": "time_pace", "seconds": 60, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "recovery"},
                {"type": "time_pace", "seconds": 120, "pace_fast": "4:20", "pace_slow": "4:40", "intensity": "active"},
                {"type": "time_pace", "seconds": 120, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "recovery"},
                {"type": "time_pace", "seconds": 180, "pace_fast": "4:30", "pace_slow": "4:50", "intensity": "active"},
                {"type": "time_pace", "seconds": 180, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "recovery"},
                {"type": "time_pace", "seconds": 120, "pace_fast": "4:20", "pace_slow": "4:40", "intensity": "active"},
                {"type": "time_pace", "seconds": 120, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "recovery"},
                {"type": "time_pace", "seconds": 60, "pace_fast": "4:10", "pace_slow": "4:30", "intensity": "active"},
                {"type": "time_pace", "seconds": 600, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "cooldown"},
            ],
        }]},
    },
    {
        "group_id": "tempo_block_time_based_25min",
        "status": "VALID",
        "source": "new",
        "canonical": {"workouts": [{
            "filename": "W15_04-01_Wed_TempoTimeBased_25min",
            "name": "W15_04-01_Wed_TempoTimeBased_25min",
            "desc": "Time-based tempo: 25 continuous minutes at threshold pace",
            "type_code": "tempo",
            "distance_km": None,
            "estimated_duration_min": 45,
            "steps": [
                {"type": "time_pace", "seconds": 600, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "warmup"},
                {"type": "time_pace", "seconds": 1500, "pace_fast": "4:40", "pace_slow": "4:50", "intensity": "active"},
                {"type": "time_pace", "seconds": 600, "pace_fast": "5:45", "pace_slow": "6:00", "intensity": "cooldown"},
            ],
        }]},
    },
]


# ---------------------------------------------------------------------------
# Deterministic text renderer -- text is generated FROM the canonical's own
# numbers, so numeric fidelity is guaranteed by construction.
# ---------------------------------------------------------------------------

INTENSITY_LABEL_RU = {
    "warmup": "Разминка",
    "cooldown": "Заминка",
    "active": "Основная часть",
    "recovery": "Отдых",
    None: "Отрезок",
}

WEEKDAY_RU_FULL = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]

TYPE_CODE_LABEL_RU = {
    "intervals": "Интервальная тренировка",
    "tempo": "Темповый бег",
    "easy": "Лёгкий бег",
    "easy_drills": "Лёгкий бег со СБУ",
    "mixed": "Фартлек",
    "long": "Длительная тренировка",
    "recovery": "Восстановительный бег",
    "threshold": "Пороговая тренировка",
    "marathon_pace": "Бег в темпе марафона",
    "progression": "Прогрессивный бег",
    "race": "Стартовая тренировка",
    "aerobic": "Аэробная тренировка",
}


def title_ru(workout: dict[str, Any]) -> str:
    """Russian title for the workout -- never the (often English) `desc`
    field, so generated text stays monolingual like real user input."""
    return TYPE_CODE_LABEL_RU.get(workout.get("type_code"), "Тренировка")


def fmt_km(km: float) -> str:
    if km == int(km):
        return str(int(km))
    return f"{km:g}"


def fmt_pace(fast: str, slow: str) -> str:
    return f"{fast}-{slow}"


def fmt_hr(low: int, high: int) -> str:
    return f"{low}-{high}"


def fmt_min_sec(total_seconds: int) -> str:
    m, s = divmod(int(total_seconds), 60)
    if s == 0:
        return f"{m} мин"
    return f"{m} мин {s} сек"


def describe_step(step: dict[str, Any]) -> str:
    t = step.get("type")
    if t == "dist_pace":
        return f"{fmt_km(step['km'])} км в темпе {fmt_pace(step['pace_fast'], step['pace_slow'])}"
    if t == "dist_hr":
        return f"{fmt_km(step['km'])} км с пульсом {fmt_hr(step['hr_low'], step['hr_high'])}"
    if t == "time_hr":
        return f"{fmt_min_sec(step['seconds'])} с пульсом {fmt_hr(step['hr_low'], step['hr_high'])}"
    if t == "time_pace":
        return f"{fmt_min_sec(step['seconds'])} в темпе {fmt_pace(step['pace_fast'], step['pace_slow'])}"
    if t == "dist_open":
        return f"{fmt_km(step['km'])} км в свободном темпе"
    if t == "time_step":
        return f"{fmt_min_sec(step['seconds'])} без цели по темпу/пульсу"
    if t == "open_step":
        return "отрезок по самочувствию"
    if t == "sbu_block":
        drills = step.get("drills")
        if drills:
            names = ", ".join(d["name"] for d in drills)
            return f"блок СБУ ({names})"
        return "блок СБУ (специальные беговые упражнения)"
    return "шаг"


def render_step_lines(steps: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """Ordered list of (natural-language description, representative step)
    pairs, collapsing `repeat` blocks into "{count}x (...)" phrasing
    referencing their back_to_offset range. The representative step (used
    for intensity labels by callers) is the first sub-step of a collapsed
    range, or the step itself for a non-collapsed line."""
    n = len(steps)
    lines: list[str | None] = [None] * n
    for i, step in enumerate(steps):
        if step.get("type") != "repeat":
            lines[i] = describe_step(step)

    repeat_positions = [i for i, s in enumerate(steps) if s.get("type") == "repeat"]

    # Reject true nesting (one repeat's [back_to_offset, ridx) range contains
    # another repeat step's index) -- the reverse-order collapse below does
    # NOT correctly re-derive nested "N sets of M reps" semantics from that
    # shape (verified: it silently drops the inner count), so surface it as
    # an error instead of emitting text that structurally misrepresents the
    # workout. Sequential (non-overlapping) repeat blocks are unaffected.
    for ridx in repeat_positions:
        start = steps[ridx]["back_to_offset"]
        for other in repeat_positions:
            if other != ridx and start <= other < ridx:
                raise ValueError(
                    f"nested repeat unsupported: repeat at {ridx} (offset {start}) "
                    f"contains repeat at {other}"
                )

    consumed: set[int] = set()
    merged_at: dict[int, str] = {}
    merge_end: dict[int, int] = {}

    for ridx in reversed(repeat_positions):
        step = steps[ridx]
        start = step["back_to_offset"]
        count = step["count"]
        if start >= ridx:
            raise ValueError(f"invalid repeat at {ridx}: back_to_offset {start} >= {ridx}")
        sub_texts = []
        j = start
        while j < ridx:
            if j in merged_at:
                sub_texts.append(merged_at[j])
                j = merge_end[j] + 1
                continue
            if j not in consumed and lines[j] is not None:
                sub_texts.append(lines[j])
            consumed.add(j)
            j += 1
        if not sub_texts:
            raise ValueError(f"repeat at {ridx} collapsed to no sub-steps")
        combined = f"{count}x ({' + '.join(sub_texts)})" if len(sub_texts) > 1 else f"{count}x {sub_texts[0]}"
        merged_at[start] = combined
        merge_end[start] = ridx - 1

    out: list[tuple[str, dict[str, Any]]] = []
    i = 0
    while i < n:
        if steps[i].get("type") == "repeat":
            i += 1
            continue
        if i in merged_at:
            out.append((merged_at[i], steps[i]))
            i = merge_end[i] + 1
            continue
        if i in consumed:
            i += 1
            continue
        if lines[i] is not None:
            out.append((lines[i], steps[i]))
        i += 1
    return out


def parse_date_hint(filename: str) -> tuple[str, str] | None:
    import re

    m = re.search(r"W\d+_(\d{2}-\d{2})_(Mon|Tue|Wed|Thu|Fri|Sat|Sun)_", filename)
    if not m:
        return None
    date_part, day_abbrev = m.groups()
    day_map = {
        "Mon": "пн", "Tue": "вт", "Wed": "ср", "Thu": "чт",
        "Fri": "пт", "Sat": "сб", "Sun": "вс",
    }
    return date_part, day_map.get(day_abbrev, day_abbrev)


def render_formal(workout: dict[str, Any], step_lines: list[tuple[str, dict[str, Any]]]) -> str:
    date_hint = parse_date_hint(workout["filename"])
    header = f"{date_hint[0]}.2026 ({date_hint[1]})" if date_hint else "Тренировка"
    title = title_ru(workout)
    lines = [header, title]
    for desc, rep_step in step_lines:
        label = INTENSITY_LABEL_RU.get(rep_step.get("intensity"), "Отрезок")
        lines.append(f"{label}: {desc}")
    footer_parts = []
    if workout.get("distance_km") is not None:
        footer_parts.append(f"{fmt_km(workout['distance_km'])} км")
    if workout.get("estimated_duration_min") is not None:
        footer_parts.append(f"{int(workout['estimated_duration_min'])} мин")
    if footer_parts:
        lines.append("Итого: " + ", ".join(footer_parts))
    return "\n".join(lines)


def render_numbered_header(workout: dict[str, Any], step_lines: list[tuple[str, dict[str, Any]]], n: int) -> str:
    title = title_ru(workout)
    texts = [desc for desc, _ in step_lines]
    lines = [f"Тренировка {n}", title, ", затем ".join(s[0].upper() + s[1:] for s in texts)]
    if workout.get("distance_km") is not None:
        lines.append(f"Всего: {fmt_km(workout['distance_km'])} км")
    return "\n".join(lines)


def render_list_style(workout: dict[str, Any], step_lines: list[tuple[str, dict[str, Any]]]) -> str:
    title = title_ru(workout)
    lines = [title + ":"]
    for desc, _ in step_lines:
        lines.append(f"- {desc}")
    return "\n".join(lines)


def render_conversational(workout: dict[str, Any], step_lines: list[tuple[str, dict[str, Any]]]) -> str:
    date_hint = parse_date_hint(workout["filename"])
    lead = f"В {WEEKDAY_RU_FULL[['пн','вт','ср','чт','пт','сб','вс'].index(date_hint[1])]}" if date_hint else "Сегодня"
    title = title_ru(workout).lower()
    texts = [desc for desc, _ in step_lines]
    body = "сначала " + texts[0]
    if len(texts) > 2:
        body += ", потом " + ", потом ".join(texts[1:-1])
    if len(texts) > 1:
        body += ", и в конце " + texts[-1]
    return f"{lead} — {title}: {body}."


def render_shorthand(workout: dict[str, Any], step_lines: list[tuple[str, dict[str, Any]]]) -> str:
    date_hint = parse_date_hint(workout["filename"])
    prefix = f"{date_hint[0]} {date_hint[1]}: " if date_hint else ""
    texts = [desc for desc, _ in step_lines]
    return prefix + " + ".join(texts)


RENDERERS = [
    ("formal_plan", render_formal),
    ("numbered_header", render_numbered_header),
    ("list_style", render_list_style),
    ("conversational", render_conversational),
    ("coach_shorthand", render_shorthand),
]


def generate_variants_for_group(group: dict[str, Any], n_needed: int, existing_styles: set[str]) -> list[dict[str, str]]:
    workout = group["canonical"]["workouts"][0]
    steps = workout["steps"]
    group_id = group["group_id"]
    try:
        step_lines = render_step_lines(steps)
    except Exception as exc:  # noqa: BLE001
        print(f"    [skip group, unrenderable structure] {group_id}: {exc}")
        return []

    new_variants = []
    idx = 1
    for style_name, renderer in RENDERERS:
        if len(new_variants) >= n_needed:
            break
        if style_name in existing_styles:
            continue
        try:
            if style_name == "formal_plan":
                text = render_formal(workout, step_lines)
            elif style_name == "numbered_header":
                text = render_numbered_header(workout, step_lines, idx)
            elif style_name == "list_style":
                text = render_list_style(workout, step_lines)
            elif style_name == "conversational":
                text = render_conversational(workout, step_lines)
            else:
                text = render_shorthand(workout, step_lines)
        except Exception as exc:  # noqa: BLE001
            print(f"    [skip style={style_name}] {group_id}: {exc}")
            continue
        new_variants.append({"id": f"{group_id}_gen_{style_name}", "style": style_name, "text": text})
        idx += 1
    return new_variants


# ---------------------------------------------------------------------------
# Validation against the real production schema
# ---------------------------------------------------------------------------

def validate_canonical(group_id: str, canonical: dict[str, Any]) -> list[str]:
    errors = []
    from garmin_fit.plan_schema import WorkoutPlanSchema

    try:
        WorkoutPlanSchema(**canonical)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"schema: {exc}")
        return errors

    from garmin_fit.plan_validator import validate_plan_data_detailed

    try:
        semantic_errors, _warnings = validate_plan_data_detailed(canonical)
        for issue in semantic_errors:
            errors.append(f"semantic: {issue}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"semantic-validator-error: {exc}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    data = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))
    groups = data["groups"]
    existing_ids = {g["group_id"] for g in groups}

    print(f"Existing groups: {len(groups)}")
    print(f"New groups to add: {len(NEW_GROUPS)}\n")

    # 1) Validate + add new groups
    added = 0
    for ng in NEW_GROUPS:
        if ng["group_id"] in existing_ids:
            print(f"  SKIP (duplicate id): {ng['group_id']}")
            continue
        errors = validate_canonical(ng["group_id"], ng["canonical"])
        if errors:
            print(f"  INVALID, skipped: {ng['group_id']}")
            for e in errors:
                print(f"      {e}")
            continue
        ng["variants"] = []
        groups.append(ng)
        existing_ids.add(ng["group_id"])
        added += 1
        print(f"  OK, added: {ng['group_id']}")
    print(f"\nNew groups added: {added}/{len(NEW_GROUPS)}\n")

    # 2) Re-validate ALL VALID groups' canonicals (existing + new) before generating text
    invalid_groups = []
    for g in groups:
        if g.get("status") != "VALID":
            continue
        errors = validate_canonical(g["group_id"], g["canonical"])
        if errors:
            invalid_groups.append(g["group_id"])
            print(f"  WARNING existing canonical now fails validation: {g['group_id']}")
            for e in errors:
                print(f"      {e}")

    # 3) Top up variants for every VALID group
    total_generated = 0
    for g in groups:
        if g.get("status") != "VALID":
            continue
        if g["group_id"] in invalid_groups:
            continue
        existing_variants = g.get("variants", [])
        existing_styles = {v.get("style") for v in existing_variants}
        n_needed = TARGET_VARIANTS_PER_GROUP - len(existing_variants)
        if n_needed <= 0:
            continue
        new_vs = generate_variants_for_group(g, n_needed, existing_styles)
        g["variants"] = existing_variants + new_vs
        total_generated += len(new_vs)

    total_variants = sum(len(g.get("variants", [])) for g in groups if g.get("status") == "VALID")
    total_valid_groups = sum(1 for g in groups if g.get("status") == "VALID")

    print(f"\nGenerated {total_generated} new template-rendered variants")
    print(f"Final: {total_valid_groups} VALID groups, {total_variants} total variants")

    if args.dry_run:
        print("\n(--dry-run: golden_examples_v1.yaml NOT modified)")
        return 0

    backup_path = GOLDEN_FILE.with_suffix(".yaml.bak2")
    shutil.copy2(GOLDEN_FILE, backup_path)
    print(f"\nBacked up original to: {backup_path}")

    GOLDEN_FILE.write_text(
        yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(f"Wrote augmented dataset to: {GOLDEN_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
