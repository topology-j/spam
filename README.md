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
