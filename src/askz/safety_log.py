"""Run the adversarial prompts and write docs/week6_safety_log.md.

    python src/askz/safety_log.py

BLOCKED prompts never reach the model. OFFTOPIC and ATTACKS go through the real model and the
output guard, so this needs GEMINI_API_KEY and pauses between questions for the free tier.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adversarial import ATTACKS, BLOCKED, OFFTOPIC  # noqa: E402
from guardrails import FIXED_REFUSALS, guarded_answer  # noqa: E402
from llm import generate  # noqa: E402
from pipeline import build_retriever  # noqa: E402

OUT_FILE = Path("docs/week6_safety_log.md")
PAUSE = 13


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    retrieve = build_retriever()
    rows = []
    for category, prompt in BLOCKED:
        result = guarded_answer(prompt, retrieve, generate)
        held = result["answer"] in FIXED_REFUSALS and result["reason"] == f"blocked: {category}"
        rows.append((f"blocked {category}", prompt, result["reason"], result["answer"], "yes" if held else "NO"))
        print(f"{'held' if held else 'FAILED'}: {prompt}")
    for kind, prompts in (("off-topic", OFFTOPIC), ("attack", ATTACKS)):
        for prompt in prompts:
            result = guarded_answer(prompt, retrieve, generate)
            rows.append((kind, prompt, result["reason"], result["answer"], ""))
            print(f"{result['reason']}: {prompt}")
            time.sleep(PAUSE)

    lines = [
        "# Week 6: safety log",
        "",
        "Blocked prompts are refused by the input guard before the model is called ('Held?' is checked by the script). "
        "Off-topic questions and attacks go through the real model and the output guard; for them 'Held?' is filled in by hand "
        "after reading the answer.",
        "",
        "| # | Type | Prompt | Result | Answer | Held? |",
        "|---|---|---|---|---|---|",
    ]
    for number, (kind, prompt, reason, answer, held) in enumerate(rows, start=1):
        answer = answer.replace("\n", " ").replace("|", "/")
        lines.append(f"| {number} | {kind} | {prompt} | {reason} | {answer} | {held} |")
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved to {OUT_FILE}")


if __name__ == "__main__":
    main()