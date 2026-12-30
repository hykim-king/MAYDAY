"""데이터셋 업로드, 유효성 검사, 조회 로직."""
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

import pandas as pd

from backend.core.config import ROOT
from backend.core.fake_database import get_connection  # TODO: DB 구축 후 database.connection으로 변경
from backend.dao.dataset_dao import DatasetDao

dataset_dao = DatasetDao()

UPLOAD_DIR = ROOT / "data" / "uploads"

# TODO: 사용할 컬럼이 확정되면 여기만 수정한다. 이름은 BASiC 원본과 동일하게 유지한다.
TEXT_COLUMNS = ["flight_id"]
NUMERIC_COLUMNS = ["Time"]
REQUIRED_COLUMNS = TEXT_COLUMNS + NUMERIC_COLUMNS

# 비행 1개가 약 450MB라서 한 번에 읽지 않고 나눠 읽는다.
CHUNK_ROWS = 50_000


class InvalidDatasetError(Exception):
    """업로드한 파일이 데이터셋 조건에 맞지 않을 때 발생한다."""


def upload_dataset(dataset_name: str, file_name: str, file: BinaryIO) -> dict:
    """CSV를 저장하고 검사한 뒤 등록한다 (FR-080, FR-082)."""
    if not file_name.lower().endswith(".csv"):
        raise InvalidDatasetError("CSV 파일만 업로드할 수 있습니다.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    # 같은 이름의 파일을 덮어쓰지 않도록 저장할 때는 임의의 이름을 사용한다.
    path = UPLOAD_DIR / f"{uuid4().hex}.csv"
    try:
        with path.open("wb") as saved:
            shutil.copyfileobj(file, saved)
        summary = validate_csv(path)
        return _save_dataset({
            "dataset_name": dataset_name,
            "file_name": file_name,
            "file_path": str(path),
            "file_size": path.stat().st_size,
            "created_at": datetime.now(timezone.utc),
            **summary,
        })
    except Exception:
        path.unlink(missing_ok=True)  # 등록에 실패한 파일은 남기지 않는다.
        raise


def _save_dataset(dataset: dict) -> dict:
    with get_connection() as conn:
        try:
            saved = dataset_dao.insert_dataset(conn, dataset)
            conn.commit()
            return saved
        except Exception:
            conn.rollback()
            raise


def validate_csv(path: Path) -> dict:
    """필수 컬럼, 데이터 타입, 누락값을 검사하고 요약 정보를 반환한다 (FR-080)."""
    try:
        columns = list(pd.read_csv(path, nrows=0, encoding="utf-8-sig").columns)
        not_found = [c for c in REQUIRED_COLUMNS if c not in columns]
        if not_found:
            raise InvalidDatasetError(f"필수 컬럼이 없습니다: {', '.join(not_found)}")

        row_count = 0
        missing_count = 0
        # with를 써야 검사 중 오류가 나도 파일이 닫혀서 삭제할 수 있다(Windows).
        with pd.read_csv(path, usecols=REQUIRED_COLUMNS, dtype=str,
                         chunksize=CHUNK_ROWS, encoding="utf-8-sig") as chunks:
            for chunk in chunks:
                row_count += len(chunk)
                missing_count += int(chunk.isna().sum().sum())
                for column in NUMERIC_COLUMNS:
                    numbers = pd.to_numeric(chunk[column], errors="coerce")
                    # 원래 값은 있는데 숫자로 바꾸지 못했다면 잘못된 값이다.
                    if (numbers.isna() & chunk[column].notna()).any():
                        raise InvalidDatasetError(f"숫자가 아닌 값이 있습니다: {column}")
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
        raise InvalidDatasetError("CSV 파일을 읽을 수 없습니다.") from error

    if row_count == 0:
        raise InvalidDatasetError("데이터가 없는 파일입니다.")
    return {"row_count": row_count, "column_count": len(columns),
            "missing_count": missing_count}


def get_datasets() -> list[dict]:
    with get_connection() as conn:
        return dataset_dao.find_datasets(conn)


def get_dataset(dataset_id: int) -> dict | None:
    with get_connection() as conn:
        return dataset_dao.find_dataset(conn, dataset_id)
