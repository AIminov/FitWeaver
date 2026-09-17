"""Full baseline run of the v2 fine-tuned (label-masking-fixed) merged model
against all 44 VALID golden groups, using the exact training-time prompt
format ("User: ...\\n\\nAssistant: ```yaml\\n") and the same structural
semantic-exact-match comparator as run_baseline.py (compare_workouts),
instead of the old loose line-overlap heuristic in test_finetuned_unsloth.py.

Runs locally via transformers on CPU (270M model, no need for LM Studio here).
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import torch
import yaml
from transformers import AutoModelForCausalLM, AutoTokenizer

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
GOLDEN_FILE = PROJECT_ROOT / "docs" / "llm_finetune" / "golden_examples_v1.yaml"
MERGED_MODEL = PROJECT_ROOT / "Build_artifacts" / "functiongemma-270m-finetuned-v2-merged"
OUTPUT_FILE = PROJECT_ROOT / "Build_artifacts" / "llm_finetune_baseline.finetuned-v2-100epochs.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from run_baseline import compare_workouts  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def extract_yaml_block(generated: str) -> str:
    """Pull out just the model's completion after the prompt's ```yaml\\n marker,
    stopping at the closing ``` fence or the next User:/Assistant: turn."""
    text = generated
    if "```yaml" in text:
        text = text.split("```yaml", 1)[1]
        # drop the leading newline right after the fence marker
        if text.startswith("\n"):
            text = text[1:]
    if "```" in text:
        text = text.split("```", 1)[0]
    for marker in ("\nUser:", "\nAssistant:"):
        if marker in text:
            text = text.split(marker, 1)[0]
    return text.strip()


def main() -> int:
    logger.info(f"Loading merged model from {MERGED_MODEL} ...")
    model = AutoModelForCausalLM.from_pretrained(str(MERGED_MODEL), dtype=torch.float32).to("cpu")
    tokenizer = AutoTokenizer.from_pretrained(str(MERGED_MODEL))
    model.eval()

    data = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))
    valid_groups = [g for g in data["groups"] if g.get("status") == "VALID"]
    logger.info(f"Testing {len(valid_groups)} VALID groups (first variant each)\n")

    n = len(valid_groups)
    schema_valid = 0
    exact_match = 0
    per_group: dict[str, dict] = {}

    for idx, group in enumerate(valid_groups, 1):
        group_id = group["group_id"]
        variants = group.get("variants", [])
        if not variants:
            continue
        variant = variants[0]
        user_text = variant["text"]

        prompt = f"User: {user_text}\n\nAssistant: ```yaml\n"
        inputs = tokenizer(prompt, return_tensors="pt")

        with torch.no_grad():
            out = model.generate(
                **inputs,
                max_new_tokens=400,
                do_sample=False,
            )
        full_text = tokenizer.decode(out[0], skip_special_tokens=True)
        gen_yaml_text = extract_yaml_block(full_text)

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
    }

    logger.info("\n" + "=" * 60)
    logger.info(f"Schema valid: {schema_valid}/{n} ({summary['schema_valid_pct']})")
    logger.info(f"Exact match:  {exact_match}/{n} ({summary['exact_match_pct']})")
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
