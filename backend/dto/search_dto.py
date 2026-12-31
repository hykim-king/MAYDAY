from pydantic import BaseModel
from typing import Literal

class EventSearchDTO(BaseModel):
    """검색 및 페이징 DTO"""

    page_no: int = 1  # 페이지 번호
    page_size: int = 10  # 페이지 크기
    keyword: str = ""  # 검색어 비행 이름
    # keyword: int | None = None      # 입력: 비행 또는 이벤트 ID
    drone_id: int | None = None     # 아래부터는 선택
    type_cd: int | None = None
    level: Literal["WARN", "ANOMALY"] | None = None
    sensor_column: str | None = None