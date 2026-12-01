"""
"스팸 키워드 목록 요청" 의도 판별 임계값 확인 스크립트

실행: cd backend && python check_list_intent.py

- 그룹 A: 목록 요청 문장 (LIST_INTENT_EXAMPLES에 없는 새 표현)
- 그룹 B: 일반 스팸/정상 메시지 (train_split.csv 무작위 20개 + 한국어 스팸/정상 문장)
각 문장과 LIST_INTENT_EXAMPLES 사이의 최소 L2 거리를 출력하고,
그룹 A 최댓값과 그룹 B 최솟값 사이에서 임계값을 고른다.
벡터스토어(spam.index, metadata.pkl)는 읽지도 쓰지도 않는다.
"""
import os
import sys
import random

import pandas as pd
from dotenv import load_dotenv

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)  # rag_engine.py와 동일한 방식

import rag_engine  # noqa: E402  (.env 로드 후 import)

LIST_REQUESTS = [
    "스팸 키워드 뭐 뭐 등록돼있는지 알려줄래?",
    "금지 단어 목록 좀 볼 수 있을까",
    "차단어 리스트 보여줘",
    "지금 필터링되는 단어들이 뭐야?",
    "스팸으로 분류되는 키워드 전체 알려줘",
    "등록된 차단 키워드 확인",
    "어떤 말 쓰면 스팸으로 걸려?",
    "블랙리스트 단어 뭐 있는지 보여줘",
    "금칙어 목록 알려줘",
    "스팸 필터 단어 뭐뭐 있어",
]

KOREAN_MESSAGES = [
    "결제수단 인증 실패로 서비스가 중단될 예정입니다. 재인증 바랍니다.",
    "[KB국민은행] 결제수단 인증 실패가 발생했습니다. 보안 인증을 다시 진행해주세요.",
    "고객님 택배가 주소 불일치로 보류되었습니다. 아래 링크에서 주소를 수정하세요.",
    "무료 쿠폰 지급 이벤트! 지금 바로 확인하세요",
    "오늘 회의 3시로 변경됐어요",
    "엄마 나 폰 고장나서 친구 폰으로 연락해",
    "내일 점심 같이 먹을래?",
]

# 경계 사례: '스팸 단어' 문구는 있지만 목록 요청이 아닌 문장 (참고용, 임계값 계산에서 제외)
# 이런 문장은 어차피 기존 SPAM_LIST_KEYWORDS 문자열 매칭에 먼저 걸린다.
EDGE_CASES = [
    "스팸 단어 말해줘는 아니고 그냥 안녕",
]


def main():
    df = pd.read_csv(os.path.join(os.path.dirname(BASE_DIR), "train_split.csv"))
    random.seed(42)
    sampled = df.sample(n=20, random_state=42)["text"].astype(str).tolist()
    others = sampled + KOREAN_MESSAGES

    rows = []
    for t in LIST_REQUESTS:
        rows.append(("A:목록요청", rag_engine.list_intent_min_distance(t), t))
    for t in others:
        rows.append(("B:일반메시지", rag_engine.list_intent_min_distance(t), t))
    for t in EDGE_CASES:
        rows.append(("C:경계사례", rag_engine.list_intent_min_distance(t), t))

    print(f"{'그룹':<10} {'최소거리':>8}  문장")
    print("-" * 90)
    for g, d, t in sorted(rows, key=lambda r: r[1]):
        print(f"{g:<10} {d:8.4f}  {t[:70]}")

    a = [d for g, d, _ in rows if g.startswith("A")]
    b = [d for g, d, _ in rows if g.startswith("B")]
    print("-" * 90)
    print(f"A(목록요청)  min={min(a):.4f} max={max(a):.4f}")
    print(f"B(일반메시지) min={min(b):.4f} max={max(b):.4f}")
    print(f"분리 구간: {max(a):.4f} ~ {min(b):.4f} (A max < B min 이면 완전 분리)")
    print(f"현재 임계값 LIST_INTENT_THRESHOLD={rag_engine.LIST_INTENT_THRESHOLD}")


if __name__ == "__main__":
    main()
