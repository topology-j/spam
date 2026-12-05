# -*- coding: utf-8 -*-
"""
_parse_result 후처리(신뢰도 줄 제거) 점검 스크립트.

  python check_parse_result.py

고정 문자열만 사용하고 GPT/Qwen API는 호출하지 않는다.
(rag_engine import 시 로컬 벡터스토어 파일만 읽음)
"""
import os
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rag_engine import _parse_result  # noqa: E402

# 스팸 신호 단어가 없는 문장 + 검색 예시 없음 → clear_spam_signal은 항상 False,
# is_spam은 모델 판정 줄로만 결정된다.
NEUTRAL_TEXT = "내일 회의는 3시에 시작합니다."
NO_EXAMPLES: list[dict] = []

CASES = [
    {
        "name": "기본: 판정/이유/신뢰도",
        "answer": "판정: 스팸\n이유: 링크 클릭을 유도합니다.\n신뢰도: 높음",
        "expected": "판정: 스팸\n이유: 링크 클릭을 유도합니다.",
        "is_spam": True,
    },
    {
        "name": "마크다운: **신뢰도**: 중간",
        "answer": "판정: 정상\n이유: 일반 업무 연락입니다.\n**신뢰도**: 중간",
        "expected": "판정: 정상\n이유: 일반 업무 연락입니다.",
        "is_spam": False,
    },
    {
        "name": "전각 콜론: 신뢰도：낮음",
        "answer": "판정: 스팸\n이유: 결제를 유도합니다.\n신뢰도：낮음",
        "expected": "판정: 스팸\n이유: 결제를 유도합니다.",
        "is_spam": True,
    },
    {
        "name": "앞 공백: '   신뢰도: 높음'",
        "answer": "판정: 정상\n이유: 인사말입니다.\n   신뢰도: 높음",
        "expected": "판정: 정상\n이유: 인사말입니다.",
        "is_spam": False,
    },
    {
        "name": "신뢰도 줄이 중간에 있음",
        "answer": "판정: 스팸\n신뢰도: 높음\n이유: 금융기관을 사칭합니다.",
        "expected": "판정: 스팸\n이유: 금융기관을 사칭합니다.",
        "is_spam": True,
    },
    {
        "name": "신뢰도 줄 없음 → 변화 없음",
        "answer": "판정: 정상\n이유: 일반 안내 문자입니다.",
        "expected": "판정: 정상\n이유: 일반 안내 문자입니다.",
        "is_spam": False,
    },
    {
        "name": "이유 문장 중간의 '신뢰도' → 지우지 않음",
        "answer": "판정: 정상\n이유: 발신처의 신뢰도를 확인할 수 없지만 링크나 결제 유도가 없습니다.",
        "expected": "판정: 정상\n이유: 발신처의 신뢰도를 확인할 수 없지만 링크나 결제 유도가 없습니다.",
        "is_spam": False,
    },
]


def main() -> int:
    failed = 0
    for case in CASES:
        result = _parse_result(case["answer"], "TEST", NEUTRAL_TEXT, NO_EXAMPLES)
        ok_text = result["raw_answer"] == case["expected"]
        ok_spam = result["is_spam"] == case["is_spam"]
        ok_signal = result["clear_spam_signal"] is False
        ok = ok_text and ok_spam and ok_signal
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {case['name']}")
        if not ok:
            print(f"    raw_answer={result['raw_answer']!r}")
            print(f"    expected  ={case['expected']!r}")
            print(f"    is_spam={result['is_spam']} (expected {case['is_spam']})")
    print(f"\n{len(CASES) - failed}/{len(CASES)} PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
