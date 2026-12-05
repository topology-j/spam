# -*- coding: utf-8 -*-
"""
스팸 분류 회귀 테스트 스크립트 (test.csv 40건).

  python check_regression.py

- 기존 판별 경로 그대로 사용: _retrieve → classify_with_gpt / classify_with_qwen
- 모델별 TP/FP/FN/TN, Accuracy, Precision, Recall, F1과 틀린 문장(FP/FN) 목록을 출력
- 벡터스토어에 아무것도 추가하지 않음 (add_to_vectorstore 호출 없음, LEAKAGE_GUARD.md 규칙 유지)
- 주의: OpenAI API(임베딩 40회 + GPT 40회)를 호출해 비용이 들고, Qwen은 Ollama(localhost:11434)가 켜져 있어야 함
- 주의: test.csv는 최종 평가용이다. 결과를 보고 프롬프트를 튜닝하는 용도로 쓰지 말 것
"""
import csv
import os
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BACKEND = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BACKEND)
TEST_CSV = os.path.join(ROOT, "test.csv")

sys.path.insert(0, BACKEND)
from rag_engine import _retrieve, classify_with_gpt, classify_with_qwen  # noqa: E402

MODELS = [
    ("GPT-4o-mini", classify_with_gpt),
    ("Qwen2.5:1.5b", classify_with_qwen),
]


def load_rows() -> list[dict]:
    with open(TEST_CSV, encoding="utf-8-sig", newline="") as f:
        rows = [{"label": r["label"].strip(), "text": r["text"]} for r in csv.DictReader(f)]
    return rows


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def main() -> int:
    rows = load_rows()
    spam_count = sum(1 for r in rows if r["label"] == "spam")
    print(f"test.csv: {len(rows)}건 (spam {spam_count} / ham {len(rows) - spam_count})\n")

    stats = {name: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "errors": 0, "fp_list": [], "fn_list": []}
             for name, _ in MODELS}

    for i, row in enumerate(rows, 1):
        actual_spam = row["label"] == "spam"
        examples = _retrieve(row["text"])  # 두 모델이 같은 검색 예시를 사용
        marks = []
        for name, fn in MODELS:
            s = stats[name]
            try:
                result = fn(row["text"], examples)
                if "error" in result:
                    s["errors"] += 1
                predicted_spam = bool(result.get("is_spam", False))
            except Exception as e:
                print(f"  [{name}] 예외: {e}")
                s["errors"] += 1
                predicted_spam = False

            if actual_spam and predicted_spam:
                s["tp"] += 1
            elif not actual_spam and not predicted_spam:
                s["tn"] += 1
            elif not actual_spam and predicted_spam:
                s["fp"] += 1
                s["fp_list"].append(row["text"])
            else:
                s["fn"] += 1
                s["fn_list"].append(row["text"])
            marks.append(f"{name}={'O' if predicted_spam == actual_spam else 'X'}")
        print(f"[{i:2d}/{len(rows)}] {row['label']:4s} {' '.join(marks)}")

    print("\n| 모델 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | 오류 |")
    print("|------|----|----|----|----|----------|-----------|--------|----|------|")
    for name, _ in MODELS:
        s = stats[name]
        tp, fp, fn, tn = s["tp"], s["fp"], s["fn"], s["tn"]
        total = tp + fp + fn + tn
        accuracy = (tp + tn) / total if total else 0
        precision = tp / (tp + fp) if (tp + fp) else 0
        recall = tp / (tp + fn) if (tp + fn) else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
        print(f"| {name} | {tp} | {fp} | {fn} | {tn} | {pct(accuracy)} | {pct(precision)} | "
              f"{pct(recall)} | **{pct(f1)}** | {s['errors']} |")

    for name, _ in MODELS:
        s = stats[name]
        print(f"\n[{name}] 오탐(FP, 정상인데 스팸) {len(s['fp_list'])}건")
        for t in s["fp_list"]:
            print(f"  - {t}")
        print(f"[{name}] 미탐(FN, 스팸인데 정상) {len(s['fn_list'])}건")
        for t in s["fn_list"]:
            print(f"  - {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
