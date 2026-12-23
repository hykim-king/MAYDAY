"""데이터셋 요청/응답 데이터 구조."""
from datetime import datetime

from pydantic import BaseModel


class DatasetResponse(BaseModel):
    """등록된 데이터셋의 기본 정보 (FR-081)."""
    dataset_id: int
    dataset_name: str
    file_name: str
    file_size: int      # byte
    row_count: int
    column_count: int
    missing_count: int  # 필수 컬럼에서 비어 있는 값의 개수
    created_at: datetime
