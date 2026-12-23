"""이상탐지 요청/응답 데이터 구조."""
from typing import Literal

from pydantic import BaseModel, Field


class DetectionResult(BaseModel):
    """한 시점의 판정 결과. TB_ANOMALY_SCORE의 1행에 해당한다 (FR-096)."""
    time_sec: float                         # 비행 시작 후 경과 시간(초)
    anomaly_score: float = Field(ge=0, le=100)
    anomaly_level: Literal["NORMAL", "WARN", "ANOMALY"]
    type_cd: int = Field(ge=0, le=6)        # 정상이면 0
    sensor_columns: list[str] = []          # 이상이 나타난 컬럼. 예: ["GPS_NSats"]


class AnomalyEvent(BaseModel):
    """연속된 이상을 묶은 구간. TB_ANOMALY_EVENT의 1행에 해당한다 (FR-046)."""
    type_cd: int
    start_sec: float
    end_sec: float
    sample_cnt: int
    max_score: float
    sensor_columns: list[str]
    GPS_Lat: float | None  # 최고 점수 시점의 위치. 이름은 원본 데이터와 동일하다.
    GPS_Lng: float | None
