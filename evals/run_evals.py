"""本地规则评测脚本：不依赖 LLM，保证第一版可跑。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent.runner import _rule_extract  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def eval_intent(path: Path) -> float:
    rows = load_jsonl(path)
    ok = 0
    for row in rows:
        pred = _rule_extract(row["text"])["intent"]
        if pred == row["intent"]:
            ok += 1
        else:
            print(f"[intent miss] {row['text']} -> {pred} (expect {row['intent']})")
    return ok / max(len(rows), 1)


def eval_slots(path: Path) -> float:
    rows = load_jsonl(path)
    total = 0
    hit = 0
    for row in rows:
        pred = _rule_extract(row["text"])["slots"]
        for key, expected in row["slots"].items():
            total += 1
            if pred.get(key) == expected:
                hit += 1
            else:
                print(f"[slot miss] {row['text']} {key}={pred.get(key)} (expect {expected})")
    return hit / max(total, 1)


def main() -> None:
    base = Path(__file__).parent
    intent_acc = eval_intent(base / "intent_dataset.jsonl")
    slot_acc = eval_slots(base / "slot_dataset.jsonl")
    print(f"intent_accuracy={intent_acc:.2%}")
    print(f"slot_accuracy={slot_acc:.2%}")


if __name__ == "__main__":
    main()
