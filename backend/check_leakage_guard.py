# -*- coding: utf-8 -*-
"""
데이터 누수 방지 장치 점검 스크립트.

  python check_leakage_guard.py          # 기본(평소 점검): 코드 규칙 + 데이터 개수 + training_corrections
  python check_leakage_guard.py --reset  # 재생성 직전 초기화 상태 확인(벡터스토어 파일 없음, 테이블 비어 있음)

한글 문장을 통째로 비교하지 않고, 인코딩에 영향받지 않는 방식(AST + ASCII 토큰, 실제 동작 테스트)으로 검사한다.
"""
import argparse
import ast
import csv
import importlib
import os
import sqlite3
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
DB_PATH = os.path.join(BACKEND, "spam_chat.db")
TRAIN_SPLIT = os.path.join(ROOT, "train_split.csv")
TRAIN_SPLIT_TMP = TRAIN_SPLIT + ".leakcheck_tmp"
BACKEND_PY = os.path.join(BACKEND, "backend.py")
BUILD_VECTORSTORE_PY = os.path.join(BACKEND, "build_vectorstore.py")
VECTORSTORE_DIR = os.path.join(BACKEND, "vectorstore")
VECTOR_FILES = ["spam.index", "metadata.pkl", "embeddings_cache.npy", "cache_meta.pkl"]

EXPECTED_TRAIN_LINES = 3121  # 헤더 1줄 + 데이터 3120줄
EXPECTED_TRAIN_ROWS = 3120
EXPECTED_TRAIN_SPAM = 418


def check(condition: bool, label: str, detail: str = "") -> bool:
    status = "PASS" if condition else "FAIL"
    suffix = f" - {detail}" if detail else ""
    print(f"[{status}] {label}{suffix}")
    return bool(condition)


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def count_lines(path: str) -> int:
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def count_train_split():
    total = 0
    spam = 0
    with open(TRAIN_SPLIT, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            total += 1
            if (row.get("label") or "").strip().lower() == "spam":
                spam += 1
    return total, spam


def table_count(conn: sqlite3.Connection, table: str) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    return int(cur.fetchone()[0])


def function_source(source: str, name: str) -> str:
    """source 안에서 name 함수의 소스만 잘라 반환 (없으면 빈 문자열)."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return ast.get_source_segment(source, node) or ""
    return ""


# ---------------------------------------------------------------------------
# 기본 모드
# ---------------------------------------------------------------------------
def check_code_rules() -> bool:
    ok = True
    backend_text = read_text(BACKEND_PY)
    build_text = read_text(BUILD_VECTORSTORE_PY)

    ok &= check(
        '"train": os.path.join(base_dir, "..", "train_split.csv")' in backend_text,
        "load_dataset_rows uses train_split.csv for train",
    )
    ok &= check(
        '"val": os.path.join(base_dir, "..", "val_split.csv")' in backend_text,
        "load_dataset_rows uses val_split.csv for val",
    )

    # 한글 메시지 대신 rag_train 함수 안의 ASCII 토큰으로 검사
    rag_train_src = function_source(backend_text, "rag_train")
    ok &= check(
        bool(rag_train_src)
        and "raise HTTPException(status_code=400" in rag_train_src
        and "train_split.csv" in rag_train_src,
        "rag_train fails fast when train_split.csv is missing",
        "" if rag_train_src else "rag_train not found",
    )

    ok &= check(
        "training_corrections WHERE source='improve_train'" in backend_text,
        "rag_train reloads only improve_train corrections",
    )
    ok &= check(
        "VALUES (?, ?, 'improve_train')" in backend_text,
        "rag_improve stores only improve_train corrections",
    )
    ok &= check(
        'if not dry_run and split == "train":' in backend_text,
        "rag_improve write-back allowed only for train split",
    )
    ok &= check(
        'ALLOW_RAG_DIRECT_LEARN = os.getenv("ALLOW_RAG_DIRECT_LEARN", "false").strip().lower() == "true"' in backend_text,
        "direct learning is disabled by default",
    )
    ok &= check(
        'ALLOW_REPORT_VECTORSTORE_LEARN = os.getenv("ALLOW_REPORT_VECTORSTORE_LEARN", "false").strip().lower() == "true"' in backend_text,
        "report-based learning is disabled by default",
    )
    ok &= check(
        "_ensure_learning_enabled(" in backend_text and "ALLOW_RAG_DIRECT_LEARN" in backend_text,
        "rag_learn is guarded by an explicit allow flag",
    )
    ok &= check(
        "if ALLOW_REPORT_VECTORSTORE_LEARN:" in backend_text,
        "report-based vectorstore learning is guarded by an explicit allow flag",
    )
    ok &= check(
        'TRAIN_CSV = os.path.join(BASE, "..", "train_split.csv")' in build_text,
        "build_vectorstore.py points to train_split.csv",
    )
    ok &= check(
        'os.path.join(BASE, "..", "train.csv")' not in build_text,
        "build_vectorstore.py has no train.csv fallback",
    )
    return ok


def check_build_vectorstore_fails_fast() -> bool:
    """train_split.csv를 임시 이름으로 옮긴 상태에서만 main()을 호출해 FileNotFoundError를 확인한다.

    - train_split.csv가 있는 상태에서는 절대 main()을 호출하지 않는다(벡터스토어 재생성·임베딩 API 호출 방지).
    - finally에서 반드시 원래 이름으로 복구하고, 존재 여부와 줄 수를 확인한다.
    """
    label = "build_vectorstore.py fails fast without train_split.csv"

    if not os.path.exists(TRAIN_SPLIT):
        return check(False, label, "train_split.csv not found (cannot run behavior test)")
    if os.path.exists(TRAIN_SPLIT_TMP):
        return check(False, label, f"temp file already exists: {TRAIN_SPLIT_TMP}")

    if BACKEND not in sys.path:
        sys.path.insert(0, BACKEND)
    try:
        bv = importlib.import_module("build_vectorstore")
    except Exception as e:  # noqa: BLE001
        return check(False, label, f"import failed: {type(e).__name__}: {e}")

    if os.path.abspath(bv.TRAIN_CSV) != os.path.abspath(TRAIN_SPLIT):
        return check(False, label, f"unexpected TRAIN_CSV: {bv.TRAIN_CSV}")

    ok = True
    raised = None
    moved = False
    try:
        os.rename(TRAIN_SPLIT, TRAIN_SPLIT_TMP)
        moved = True
        # 안전장치: 파일이 정말 없어진 경우에만 main() 호출
        if os.path.exists(bv.TRAIN_CSV):
            ok &= check(False, label, "train_split.csv still present after rename; main() not called")
        else:
            try:
                bv.main()
                raised = None
            except FileNotFoundError as e:
                raised = e
            except Exception as e:  # noqa: BLE001
                raised = e
            ok &= check(
                isinstance(raised, FileNotFoundError),
                label,
                "raised FileNotFoundError" if isinstance(raised, FileNotFoundError)
                else f"got {type(raised).__name__ if raised else 'no exception'}",
            )
    finally:
        if moved:
            os.rename(TRAIN_SPLIT_TMP, TRAIN_SPLIT)

    restored = os.path.exists(TRAIN_SPLIT) and not os.path.exists(TRAIN_SPLIT_TMP)
    ok &= check(restored, "train_split.csv restored after behavior test")
    if restored:
        lines = count_lines(TRAIN_SPLIT)
        ok &= check(
            lines == EXPECTED_TRAIN_LINES,
            "train_split.csv line count after restore",
            f"expected {EXPECTED_TRAIN_LINES}, got {lines}",
        )
    return ok


def check_data_counts() -> bool:
    ok = check(os.path.exists(TRAIN_SPLIT), "train_split.csv exists")
    if os.path.exists(TRAIN_SPLIT):
        total, spam = count_train_split()
        ok &= check(total == EXPECTED_TRAIN_ROWS, "train_split total count", f"expected {EXPECTED_TRAIN_ROWS}, got {total}")
        ok &= check(spam == EXPECTED_TRAIN_SPAM, "train_split spam count", f"expected {EXPECTED_TRAIN_SPAM}, got {spam}")
    return ok


def check_training_corrections() -> bool:
    if not os.path.exists(DB_PATH):
        return check(False, "spam_chat.db exists")
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM training_corrections WHERE source != 'improve_train' OR source IS NULL")
        foreign = int(cur.fetchone()[0])
        total = table_count(conn, "training_corrections")
    finally:
        conn.close()
    return check(
        foreign == 0,
        "training_corrections holds only improve_train rows",
        f"total {total}, non-improve_train {foreign}",
    )


def run_default() -> bool:
    print("== mode: default (code rules + data counts + training_corrections) ==")
    ok = True
    ok &= check_code_rules()
    ok &= check_build_vectorstore_fails_fast()
    ok &= check_data_counts()
    ok &= check_training_corrections()
    return ok


# ---------------------------------------------------------------------------
# --reset 모드: 재생성 직전 초기화 상태 확인
# ---------------------------------------------------------------------------
def run_reset() -> bool:
    print("== mode: --reset (pre-rebuild cleared state) ==")
    ok = True
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        try:
            for table in ("training_corrections", "improvement_history"):
                n = table_count(conn, table)
                ok &= check(n == 0, f"{table} is empty", f"got {n}")
        finally:
            conn.close()
    else:
        ok &= check(False, "spam_chat.db exists")

    present = [name for name in VECTOR_FILES if os.path.exists(os.path.join(VECTORSTORE_DIR, name))]
    ok &= check(
        not present,
        "vectorstore artifacts are cleared before rebuild",
        "present: " + ", ".join(present) if present else "",
    )
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="data leakage guard checker")
    parser.add_argument("--reset", action="store_true", help="check pre-rebuild cleared state")
    args = parser.parse_args()

    ok = run_reset() if args.reset else run_default()
    print("RESULT:", "ALL PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
