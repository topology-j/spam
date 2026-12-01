# SpamGuard

FastAPI + Vue3 기반 AI 스팸 감지 서비스. RAG(검색 증강 생성)를 활용해 GPT-4o-mini와 Qwen2.5를 이용한 스팸 분류 시스템.

## 사용 AI 모델

| 모델 | 용도 | 비고 |
|------|------|------|
| **GPT-4o-mini** (OpenAI) | 스팸 판별 메인 모델 | Test F1 77.8% — 최종 선정 모델 |
| **Qwen2.5:1.5b** (Ollama) | 스팸 판별 보조 모델 | 로컬 실행, 한국어 스팸에 취약 |
| **text-embedding-3-small** (OpenAI) | 텍스트 임베딩 | FAISS 벡터스토어 구축 |

## 주요 기능

- **AI 스팸 판별**: RAG 기반 GPT-4o-mini / Qwen2.5 듀얼 모델로 메시지 스팸 여부 판별
- **스팸 키워드 목록 조회**: 채팅에서 "금지어 뭐 있어?"처럼 물으면 등록된 스팸 키워드 목록 응답 (문자열 매칭 + 임베딩 의도 판별)
- **파일 업로드 스팸 판별**: 텍스트 파일 업로드 시 AI가 자동으로 스팸 여부 분석
- **상담사 채팅**: 상담사가 채팅 중 스팸 키워드를 직접 등록 가능
- **상담사 평가**: 사용자가 상담사에 대한 별점 및 리뷰 작성 가능
- **리뷰 조회**: 상담사·관리자·개발자가 전체 상담 평가 결과 확인 가능
- **LangSmith 연동**: 개발자 전용 LangSmith 트레이싱 페이지에서 AI 실행 이력 조회
- **관리자 대시보드**: 검증셋/테스트셋 성능 평가, 오탐/미탐 상세 확인, 사용자·키워드·신고 관리
- **BGM**: Viva la Vida - Freedom Orchestra

## 기술 스택

- **백엔드**: FastAPI, FAISS, OpenAI API, Ollama(Qwen2.5), LangSmith
- **프론트엔드**: Vue 3, TypeScript, Vite
- **DB**: SQLite

## 실행 방법

### 사전 준비

| 항목 | 내용 |
|------|------|
| Python | 3.11 |
| Node.js | `frontend/package.json` 기준 Vite 8 사용 |
| Ollama | Qwen2.5 판별용. `ollama pull qwen2.5:1.5b` 후 `http://localhost:11434`에서 실행 |
| 환경 변수 | `backend/.env` 파일 필요 (아래 표 참고, 저장소에는 포함되지 않음) |

`backend/.env` 항목

| 변수 | 필수 | 설명 |
|------|------|------|
| `OPENAI_API_KEY` | O | GPT-4o-mini 판별 및 임베딩 |
| `SECRET_KEY` | O | JWT 토큰 서명 키 |
| `LANGSMITH_API_KEY` / `LANGSMITH_PROJECT` / `LANGSMITH_ENDPOINT` / `LANGSMITH_TRACING` | 선택 | LangSmith 트레이싱 |
| `ALLOW_RAG_DIRECT_LEARN` / `ALLOW_REPORT_VECTORSTORE_LEARN` | 선택 | Vector Store 학습 반영 허용 여부 (데이터 누수 방지용) |
| `LIST_INTENT_THRESHOLD` | 선택 | 키워드 목록 요청 판별 임계값 (L2 거리, 기본 `1.05`) |

### 백엔드 (포트 8001)

```bash
cd backend
pip install fastapi uvicorn python-dotenv passlib python-jose openai faiss-cpu numpy pandas requests langsmith langchain-core
# 파일 판별(PDF/DOCX/PPTX/XLSX/HWP 등)용
pip install pdfplumber pypdf python-docx python-pptx openpyxl olefile
uvicorn backend:app --reload --host 0.0.0.0 --port 8001
```

- 실행 시 `✅ FAISS 벡터스토어 로드 완료` 로그가 보이면 정상
- API 문서: `http://127.0.0.1:8001/docs`
- 프론트엔드는 `http://127.0.0.1:8001`로 고정 호출하므로 포트를 바꾸면 안 됨

### 프론트엔드 (포트 5173)

```bash
cd frontend
npm install
npm run dev
```

- 접속: `http://localhost:5173`
- 백엔드가 꺼져 있으면 로그인부터 실패하므로 반드시 백엔드를 먼저 실행

## 테스트 계정

서버 최초 실행 시 아래 계정이 자동 생성된다 (`backend/backend.py`의 `seed()`).

| 아이디 | 비밀번호 | 역할 | 로그인 후 이동 화면 |
|--------|----------|------|--------------------|
| `user1` | `user123` | 일반 사용자 | `/user` |
| `counselor1` | `counselor123` | 상담사 | `/counselor` |
| `admin` | `admin123` | 관리자 | `/admin` |
| `green314` | `1234` | 개발자 (관리자 권한 + LangSmith 페이지) | `/admin` |

## 화면별 스팸 판별 방법

| 화면 | 메뉴 | 사용 방법 | 호출 API |
|------|------|-----------|----------|
| 사용자 (`/user`) | **AI 판별** | 하단 "문장을 입력하세요" 칸에 입력 후 전송(Enter) | `POST /chat` |
| 사용자 (`/user`) | **AI 판별** | "금지어 뭐 있어?" 같은 목록 요청 입력 → 스팸 판별 대신 등록된 키워드 목록 응답 | `POST /chat` |
| 사용자 (`/user`) | **파일 판별** | PDF · TXT · EML 파일 업로드 | `POST /chat/file` |
| 상담사 (`/counselor`) | **AI 스팸 판별** | "단어 또는 문장을 입력하세요" 칸에 입력 후 Enter | `POST /rag/classify` |
| 관리자/개발자 (`/admin`) | **AI 비교 분석** | "모델이 판단할 메시지를 입력해주세요" 칸에 입력 후 실행 → GPT / Qwen 결과 비교 | `POST /rag/classify` |

## 데이터셋

- `train_split.csv` / `val_split.csv` / `test_split.csv`: 스팸/정상 메시지 분류 데이터 (누수 방지 분리)
- FAISS 벡터스토어: `backend/vectorstore/` (학습 데이터 3,120개)

## 성능 개선 과정

### 1차 검증

- Validation F1: 9.5%
- 문제점
  - Recall 5.0%
  - 스팸 20건 중 1건만 탐지
- 원인
  - 모델이 지나치게 보수적으로 정상 메시지로 분류

### 2차 검증

- 오분류 사례 분석 및 판정 로직 개선
- Validation F1: 66.7%

### 3차 검증

- RAG 판정 로직 수정
- Vector Store 반영 문제 수정
- Validation F1: 97.4%

## 트러블슈팅 1 - 실행 경로 및 Vector Store 반영 문제

### 문제

추가 개선을 진행했음에도 검증 결과가 계속 동일하게 출력됨.

### 분석

- 실행 중인 서버 확인
- 검증 함수 확인
- val_text별 예측 결과 확인
- retrieve 문서 확인

### 원인

- Stale 서버가 8000 포트를 점유
- 최신 코드가 아닌 이전 코드 실행
- 최신 Vector Store가 실제 검증에 반영되지 않음

### 해결

- 실행 경로 정리
- 최신 Vector Store 재적용

### 결과

- Validation F1 66.7% -> 97.4%

## 트러블슈팅 2 - 데이터 누수(Data Leakage)

### 문제

테스트 수행 시 GPT/Qwen 모두 F1 100.0% 기록

사용자 판단:

> 결과가 지나치게 높아 데이터 누수를 의심

### 원인 분석

Vector Store에 Validation/Test 데이터가 포함됨.

Overlap 확인 결과:

- Train: 120 / 120
- Validation: 29 / 40
- Test: 17 / 40

원인:

- `/rag/improve` 수행 시 Validation/Test 오분류 결과가 Vector Store에 다시 저장됨

### 해결

- Validation/Test 데이터 writeback 차단
- Train 데이터만 학습 반영
- 오염된 Vector Store 재생성

### 결과

누수로 인한 100% 결과는 공식 결과에서 제외

## 최종 성능

| 모델 | Validation F1 | Test F1 |
|------|--------------|---------|
| GPT-4o-mini | 90.3% | **77.8%** |
| Qwen2.5:1.5b | 8.0% | 16.7% |

최종 평가는 데이터 누수 제거 후 수행한 결과를 기준으로 사용하였다.

## 트러블슈팅 3 - 관리자 화면 AI 비교 분석 422 에러

### 문제

관리자(`admin`) 또는 개발자(`green314`) 계정으로 **AI 비교 분석** 탭에서 메시지를 판별하면 결과 대신 아래 에러가 출력됨.

```json
[{
  "type": "model_attributes_type",
  "loc": ["body"],
  "msg": "Input should be a valid dictionary or object to extract fields from",
  "input": "{\"text\":\"스팸 단어 말해줘\",\"model\":\"both\"}"
}]
```

사용자 화면(`/user`)의 AI 판별, 상담사 화면의 판별은 정상 동작.

### 분석

- 에러의 `input` 값이 JSON 객체가 아니라 **문자열**로 들어옴 → 백엔드가 요청 본문을 JSON으로 해석하지 못함
- 정상 동작하는 화면은 `auth.authHeader()`를 사용하며 `Content-Type: application/json`을 포함
- 관리자 화면(`AdminView.vue`)은 자체 함수 `authHeaders()`를 사용하는데, `Authorization` 헤더만 반환하고 `Content-Type`이 없음
- `fetch`에 문자열 body를 넘기고 `Content-Type`을 지정하지 않으면 브라우저는 `text/plain`으로 전송
- FastAPI(0.115.x)는 `Content-Type`이 `application/json`이 아니면 본문을 JSON으로 파싱하지 않음 → Pydantic 모델(`RagRequest`) 검증 실패

curl로 재현 확인:

| 요청 헤더 | 결과 |
|-----------|------|
| `Content-Type: text/plain` | 422 (동일 에러 재현) |
| `Content-Type: application/json` | 200, GPT/Qwen 판별 결과 정상 반환 |

### 원인

`frontend/src/views/AdminView.vue`의 `authHeaders()`에 `Content-Type: application/json` 누락.
해당 코드는 AI 비교 분석 기능이 처음 추가된 커밋부터 동일했으며, 백엔드 `/rag/classify`와 `RagRequest`도 변경된 적 없음.

### 해결

```diff
 function authHeaders() {
   ...
   return {
     Authorization: `Bearer ${token}`,
+    'Content-Type': 'application/json',
   }
 }
```

- 관리자 화면에서 `authHeaders()`를 쓰는 요청 중 `FormData`(파일 업로드)를 보내는 요청은 없어, 헤더 추가로 인한 부작용 없음

### 결과

- `admin`, `green314` 계정 모두 AI 비교 분석 정상 동작 (200, GPT/Qwen 결과 출력)
- 같은 헤더를 사용하는 `/settings`, `/rag/status`, `/admin/users` 요청도 200 정상 응답
- `vite build` 통과

## 기능 개선 - 스팸 키워드 목록 요청을 임베딩으로 인식

### 문제

`/chat`은 메시지에 `SPAM_LIST_KEYWORDS`
(`스팸 단어`, `스팸 목록`, `스팸 키워드`, `spam list`, `스팸 리스트`, `등록된 키워드`, `키워드 목록`)
중 하나가 **문자 그대로** 들어 있어야만 DB(`spam_keywords`)의 키워드 목록을 보여줬다.

표현이 조금만 달라도(예: "어떤 단어가 스팸으로 등록돼 있어?", "금지어 뭐 있어?")
스팸 판별(`_classify_with_both_models`)로 넘어가서 질문과 상관없는 "판정: 정상" 답이 나왔다.

### 검토한 방법

| 방법 | 장점 | 단점 | 선택 |
|------|------|------|------|
| 키워드 목록 늘리기 | 간단 | 새 표현이 나올 때마다 계속 추가해야 함 | X |
| LLM에게 의도 분류 요청 | 정확 | 요청마다 LLM 호출 1회 추가 (비용·지연) | X |
| **임베딩 거리로 의도 판별** | 표현이 달라도 뜻이 비슷하면 잡음, 기존 `_embed_query` 재사용, 추가 LLM 호출 없음 | 기준 거리(임계값)를 정해야 함 | **O** |

### 동작 방식

```
/chat 메시지
  ├─ 1) SPAM_LIST_KEYWORDS 문자열 매칭 (기존 그대로)          ── 매칭 → 키워드 목록 응답
  ├─ 2) RAG 사용 가능할 때만 is_list_request(text)            ── True → 키워드 목록 응답
  │     · 입력 문장 임베딩 vs LIST_INTENT_EXAMPLES 10문장 임베딩
  │     · L2 거리 최솟값 <= LIST_INTENT_THRESHOLD(1.05) 이면 목록 요청
  └─ 3) 둘 다 아니면 기존 스팸 판별(GPT + Qwen)
```

- 예시 문장(`LIST_INTENT_EXAMPLES`) 임베딩은 처음 필요할 때 **한 번의 `embeddings.create` 호출**로 10문장을 묶어 만들고 메모리에 캐시 → 이후 요청은 입력 문장 임베딩 1회만 호출
- 임베딩 호출이 실패하면 예외 없이 `(False, inf)`를 반환 → 기존 흐름(스팸 판별)으로 진행
- `@traceable(name="is_list_request")`로 LangSmith에서 추적
- 판단 결과는 서버 로그로 남음
  ```
  [LangSmith][path] /chat list_request keyword_match=False intent_match=True min_dist=0.6238 rag_available=True
  ```
- **벡터스토어(`spam.index`, `metadata.pkl`)에는 아무것도 추가하지 않음** (LEAKAGE_GUARD.md 규칙 유지, 의도 예시는 메모리에만 존재)
- 스팸 판별 로직(`_build_prompt`, `_parse_result`, `classify_with_gpt/qwen`)은 변경 없음

### 변경 파일

| 파일 | 내용 |
|------|------|
| `backend/rag_engine.py` | `LIST_INTENT_EXAMPLES`, `LIST_INTENT_THRESHOLD`, `_get_list_intent_vecs()`, `list_intent_min_distance()`, `is_list_request()` 추가 |
| `backend/backend.py` | `/chat` 조건을 "키워드 매칭 OR `is_list_request`"로 변경, `_rag_available`이 False면 임베딩 판단 생략, 판단 로그 추가 |
| `backend/check_list_intent.py` | 임계값 결정용 스크립트 (신규) |

### 임계값 정하기

`check_list_intent.py`로 두 그룹 문장의 최소 L2 거리를 실제 OpenAI API로 측정했다
(OpenAI 임베딩은 길이가 1로 정규화돼 있어 L2 거리는 0~2 범위).

```bash
cd backend
python check_list_intent.py
```

- 그룹 A: 목록 요청 문장 10개 (예시에 없는 새 표현)
- 그룹 B: 일반 스팸/정상 메시지 28개 (`train_split.csv` 무작위 20개 + 한국어 스팸/정상 8개)

| 그룹 | 최소거리 | 문장 |
|------|---------|------|
| A 목록요청 | 0.5634 | 스팸 필터 단어 뭐뭐 있어 |
| A 목록요청 | 0.6238 | 차단어 리스트 보여줘 |
| A 목록요청 | 0.6695 | 스팸 키워드 뭐 뭐 등록돼있는지 알려줄래? |
| A 목록요청 | 0.7791 | 등록된 차단 키워드 확인 |
| A 목록요청 | 0.7994 | 스팸으로 분류되는 키워드 전체 알려줘 |
| A 목록요청 | 0.8013 | 어떤 말 쓰면 스팸으로 걸려? |
| A 목록요청 | 0.9234 | 금지 단어 목록 좀 볼 수 있을까 |
| A 목록요청 | 0.9343 | 블랙리스트 단어 뭐 있는지 보여줘 |
| A 목록요청 | 0.9861 | 금칙어 목록 알려줘 |
| A 목록요청 | 0.9943 | 지금 필터링되는 단어들이 뭐야? |
| **임계값** | **1.05** | |
| B 일반메시지 | 1.1375 | 결제수단 인증 실패로 서비스가 중단될 예정입니다. 재인증 바랍니다. |
| B 일반메시지 | 1.1481 | 무료 쿠폰 지급 이벤트! 지금 바로 확인하세요 |
| B 일반메시지 | 1.1971 | 고객님 택배가 주소 불일치로 보류되었습니다. ... |
| B 일반메시지 | 1.2028 | [KB국민은행] 결제수단 인증 실패가 발생했습니다. ... |
| B 일반메시지 | ... | (나머지 24개 모두 1.2 이상) |
| B 일반메시지 | 1.3260 | Love you aathi..love u lot.. |

- A 범위: 0.5634 ~ 0.9943
- B 범위: 1.1375 ~ 1.3260
- 두 그룹이 완전히 갈림 → 빈 구간 0.9943 ~ 1.1375의 중간 부근인 **1.05**를 기본값으로 결정
- 운영 중 일반 메시지가 목록 요청으로 잘못 잡히면 낮추고, 목록 요청을 놓치면 높인다 (`.env`의 `LIST_INTENT_THRESHOLD`)
- 참고: "스팸 단어 말해줘는 아니고 그냥 안녕"(0.6915)처럼 문구는 포함하지만 의도가 다른 경계 사례는 임계값 계산에서 제외했다. 이런 문장은 어차피 1단계 문자열 매칭에 먼저 걸린다.

### 테스트 결과 (`/chat` 실제 호출, user1)

| 입력 | 판단 근거 (min_dist) | 결과 |
|------|--------------------|------|
| 스팸 단어 말해줘 | 문자열 매칭 | 키워드 목록 응답 |
| 어떤 단어가 스팸으로 등록돼 있어? | 임베딩 0.0000 (예시와 동일 문장) | 키워드 목록 응답 |
| 금지어 뭐 있어? | 임베딩 0.0015 | 키워드 목록 응답 |
| 차단어 리스트 보여줘 | 임베딩 0.6238 | 키워드 목록 응답 |
| 금칙어 목록 알려줘 | 임베딩 0.9861 | 키워드 목록 응답 |
| 지금 필터링되는 단어들이 뭐야? | 임베딩 0.9943 | 키워드 목록 응답 |
| 결제수단 인증 실패로 서비스가 중단될 예정입니다. 재인증 바랍니다. | 1.1377 | 스팸 판별 (GPT 스팸 / Qwen 스팸) |
| 무료 쿠폰 지급 이벤트! 지금 바로 확인하세요 | 1.1481 | 스팸 판별 (GPT 정상 / Qwen 정상) |
| 내일 점심 같이 먹을래? | 1.2517 | 스팸 판별 (GPT 정상 / Qwen 정상) |

추가 검증

- 캐시: `is_list_request` 2회 호출 시 `embeddings.create` 호출 3회 (예시 묶음 1회 + 입력 2회)
- 실패 처리: 임베딩 API가 예외를 던지도록 바꿨을 때 `(False, inf)` 반환 확인
- 벡터스토어: 작업 전후 `spam.index`, `metadata.pkl` md5 동일 (추가된 벡터 없음)
- 같은 문장이라도 임베딩 API 결과가 호출마다 소수점 넷째 자리 정도 달라질 수 있음 (예: 1.1375 / 1.1377). 임계값과 거리가 충분히 떨어져 있어 판정에는 영향 없음
