"""이상탐지 요청/응답 데이터 구조."""
from typing import Literal

from pydantic import BaseModel, Field, computed_field

WARN_SCORE = 60
ANOMALY_SCORE = 80

class AnomalyScoreDTO(BaseModel):
    """한 시점의 판정 결과. TB_ANOMALY_SCORE의 1행에 해당한다 (FR-096)."""

    time_sec: float                         # 비행 시작 후 경과 시간(초)
    anomaly_score: float = Field(default=0, ge=0, le=100)
    type_cd: int = Field(default=0, ge=0, le=5)        # 정상이면 0
    sensor_column: list[str] = []
    
    @computed_field
    @property
    def anomaly_level(self)->Literal["NORMAL", "WARN", "ANOMALY"]:
        if self.anomaly_score >= ANOMALY_SCORE:
            return "ANOMALY"
        if self.anomaly_score >= WARN_SCORE:
            return "WARN"
        return "NORMAL"

class AnomalyEventDTO(BaseModel):
    """연속된 이상을 묶은 구간. TB_ANOMALY_EVENT의 1행에 해당한다 (FR-046)."""
    type_cd: int
    start_sec: float
    end_sec: float
    sample_cnt: int
    max_score: float
    sensor_column: list[str]
    latitude: float | None  # 최고 점수 시점의 위치. 이름은 원본 데이터와 동일하다.
    longitude: float | None
