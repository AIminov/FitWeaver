"""Full baseline run of the v2 fine-tuned model against all 44 VALID golden
groups via LM Studio's OpenAI-compatible /v1/completions endpoint (raw
completion, not chat) -- LM Studio does GPU inference, much faster than the
CPU transformers path in run_finetuned_v2_baseline.py.

Uses the exact training-time prompt format ("User: ...\\n\\nAssistant:
```yaml\\n") and the same structural semantic-exact-match comparator as
run_baseline.py (compare_workouts).

Prerequisite: load "functiongemma-270m-finetuned-v2" (or whatever id LM
Studio assigns the GGUF) in LM Studio first -- check with
`curl http://127.0.0.1:1234/v1/models`.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import urllib.request
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
GOLDEN_FILE = PROJECT_ROOT / "docs" / "llm_finetune" / "golden_examples_v1.yaml"
OUTPUT_FILE = PROJECT_ROOT / "Build_artifacts" / "llm_finetune_baseline.finetuned-v2-lmstudio.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from run_baseline import compare_workouts  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def extract_yaml_block(generated: str) -> str:
    text = generated
    if "```" in text:
        text = text.split("```", 1)[0]
    for marker in ("\nUser:", "\nAssistant:"):
        if marker in text:
            text = text.split(marker, 1)[0]
    return text.strip()


def call_lm_studio(url: str, model: str, prompt: str, timeout_sec: int) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "max_tokens": 400,
        "temperature": 0.1,
        "stop": ["```", "\nUser:"],
    }
    req = urllib.request.Request(
        f"{url}/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        result = json.load(resp)
    return result["choices"][0]["text"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:1234/v1")
    parser.add_argument("--model", default="functiongemma-270m-finetuned-v2")
    parser.add_argument("--timeout-sec", type=int, default=60)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    data = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))
    valid_groups = [g for g in data["groups"] if g.get("status") == "VALID"]
    if args.limit:
        valid_groups = valid_groups[: args.limit]
    logger.info(f"Testing {len(valid_groups)} VALID groups against {args.model} @ {args.url} (first variant each)\n")

    n = len(valid_groups)
    schema_valid = 0
    exact_match = 0
    generation_errors = 0
    per_group: dict[str, dict] = {}

    for idx, group in enumerate(valid_groups, 1):
        group_id = group["group_id"]
        variants = group.get("variants", [])
        if not variants:
            continue
        variant = variants[0]
        user_text = variant["text"]
        prompt = f"User: {user_text}\n\nAssistant: ```yaml\n"

        try:
            gen_text = call_lm_studio(args.url, args.model, prompt, args.timeout_sec)
        except Exception as exc:  # noqa: BLE001
            generation_errors += 1
            logger.info(f"[{idx:2d}/{n}] {group_id}: GENERATION ERROR - {exc}")
            per_group[group_id] = {"schema_valid": False, "exact_match": False, "diffs": [f"generation_error: {exc}"]}
            continue

        gen_yaml_text = extract_yaml_block(gen_text)

        schema_ok = False
        diffs = ["parse_error"]
        actual_workout = None
        try:
            parsed = yaml.safe_load(gen_yaml_text)
            if isinstance(parsed, dict) and isinstance(parsed.get("workouts"), list) and parsed["workouts"]:
                schema_ok = True
                actual_workout = parsed["workouts"][0]
        except Exception as exc:  # noqa: BLE001
            diffs = [f"yaml_parse_error: {exc}"]

        if schema_ok:
            expected_workout = group["canonical"]["workouts"][0]
            diff_objs = compare_workouts(expected_workout, actual_workout)
            diffs = [f"{d.path}: {d.detail}" for d in diff_objs]
            is_exact = not diff_objs
        else:
            is_exact = False

        if schema_ok:
            schema_valid += 1
        if is_exact:
            exact_match += 1

        status = "EXACT" if is_exact else ("schema-valid, mismatch" if schema_ok else "SCHEMA INVALID / parse error")
        logger.info(f"[{idx:2d}/{n}] {group_id}: {status}")
        if diffs and not is_exact:
            for d in diffs[:3]:
                logger.info(f"      {d}")

        per_group[group_id] = {
            "schema_valid": schema_ok,
            "exact_match": is_exact,
            "diffs": diffs,
            "generated_yaml": gen_yaml_text,
        }

    summary = {
        "total_groups": n,
        "schema_valid_count": schema_valid,
        "schema_valid_pct": f"{100 * schema_valid / n:.1f}%",
        "exact_match_count": exact_match,
        "exact_match_pct": f"{100 * exact_match / n:.1f}%",
        "generation_error_count": generation_errors,
    }

    logger.info("\n" + "=" * 60)
    logger.info(f"Schema valid: {schema_valid}/{n} ({summary['schema_valid_pct']})")
    logger.info(f"Exact match:  {exact_match}/{n} ({summary['exact_match_pct']})")
    logger.info(f"Generation errors: {generation_errors}")
    logger.info("=" * 60)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(
        json.dumps({"summary": summary, "groups": per_group}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info(f"\nSaved: {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
