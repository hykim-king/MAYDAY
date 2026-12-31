"""실시간 이상탐지: ML 연동, 이상 구간 통합, 저장 로직.

센서값(sensor)은 원본 컬럼명에 경과 시간 TIME_SEC을 더한 딕셔너리이다.
예: {"TIME_SEC": 117, "GPS_NSats": 3, "GPS_Lat": 33.62, "GPS_Lng": 72.95}
"""
from collections import deque
import logging
from backend.core import fake_model  # TODO: ML 완성 후 ml.inference로 변경
from backend.dao.anomaly_dao import AnomalyDao
from backend.dto.anomaly_dto import AnomalyEventDTO, AnomalyScoreDTO
from backend.dto.search_dto import EventSearchDTO
from sqlalchemy import text

from backend.core.log_config import setup_logging
from database.connection import engine
from backend.core.fake_model import predict

anomaly_dao = AnomalyDao()
logger = logging.getLogger(__name__)

# 한 번 판정할 때 사용하는 최근 데이터 개수. 1초로 압축된 1행만으로 판정한다.
WINDOW_SIZE = 1
# 1초 간격 데이터 기준. 이보다 오래 끊기면 이어진 데이터로 보지 않는다.
MAX_GAP_SEC = 5

class FlightDetector:
    """비행 1개의 실시간 이상탐지. 재생을 시작할 때마다 새로 만든다.

    최근 센서값과 진행 중인 이벤트를 비행마다 따로 기억한다.
    """

    def __init__(self, flight_id: str):
        self.flight_id = flight_id
        self.window = deque(maxlen=WINDOW_SIZE)  # 가득 차면 가장 오래된 값이 빠진다.
        self.event: AnomalyEventDTO | None = None   # 진행 중인 이벤트
        self.event_id: int | None = None

        with engine.begin() as conn:
            anomaly_dao.delete_scores(conn, self.flight_id)
    
    def detect_anomaly(self, sensor: dict) -> tuple[AnomalyScoreDTO | None, dict | None]:
        """1초마다 호출한다. (판정 결과, 새로 시작된 이벤트)를 반환한다.
        데이터가 아직 부족하면 판정 결과가 None이고,
        새 이벤트는 이상이 시작된 순간에만 반환한다(알림용).
        """
        if self.window and sensor["time_sec"] - self.window[-1]["time_sec"] > MAX_GAP_SEC:
            self.window.clear()
            self.event = None

        self.window.append(sensor)
        if len(self.window) < WINDOW_SIZE:
            self.score_save(sensor, AnomalyScoreDTO(time_sec=self.window[-1]["time_sec"]))
            return None, None

        # ml 모델에 서 스코어 계산
        # result = anomaly_socre, type_cd, sensor_column
        result = predict(self.window)
        result["time_sec"] = self.window[-1]["time_sec"]
        result = AnomalyScoreDTO(**result)

        return result, self.score_save(sensor, result)

    def score_save(self, sensor: dict, result: AnomalyScoreDTO) -> dict | None:
        """점수와 이벤트를 함께 저장한다. 하나라도 실패하면 둘 다 취소한다 (FR-045)."""
        event_before = self.event.model_copy(deep=True) if self.event else None
        event_id_before = self.event_id
        # commit은 with가 끝날 때 실행되므로, commit 실패도 잡도록 try를 with 바깥에 둔다.
        try:
            with engine.begin() as conn:
                anomaly_dao.save_score(conn, self.flight_id, result.model_dump())
                new_event = self.update_event(conn, sensor, result)
            return new_event
        except Exception:
            # 저장이 취소됐으므로 기억하던 이벤트도 저장 전으로 되돌린다.
            self.event, self.event_id = event_before, event_id_before
            raise

    def update_event(self, conn, sensor: dict, result: AnomalyScoreDTO) -> dict | None:
        """같은 유형의 ANOMALY가 이어지면 이벤트 하나로 묶는다 (FR-046).
        """
        if result.anomaly_level == "NORMAL" :
            self.event = None
            return None

        if self.event is None or self.event.type_cd != result.type_cd:
            self.event = AnomalyEventDTO(
                type_cd=result.type_cd, start_sec=result.time_sec, end_sec=result.time_sec,
                sample_cnt=1, max_score=result.anomaly_score,
                sensor_column=list(result.sensor_column),
                latitude=sensor["pos_lat"], longitude=sensor["pos_lng"])
            self.event_id = anomaly_dao.save_event(conn, self.flight_id, self.event.model_dump())
            return self.event

        event = self.event
        event.end_sec = result.time_sec
        event.sample_cnt += 1
        for column in result.sensor_column:
            if column not in event.sensor_column:
                event.sensor_column.append(column)

        if result.anomaly_score > event.max_score:
            event.max_score = result.anomaly_score
            if sensor["pos_lat"] is not None:
                event.latitude = sensor["pos_lat"]
            if sensor["pos_lng"] is not None:
                event.longitude= sensor["pos_lng"]
        anomaly_dao.update_event(conn, self.event_id, event.model_dump())
        return None

class AnomalyService:
    """이상탐지 관련 서비스. DAO와 DTO를 연결한다."""

    def get_events(self, search: EventSearchDTO):
        """검색 조건에 맞는 이벤트 목록을 조회한다 (이상 내역)."""
        # [{}, {}, ...] 형태로 나옴
        with engine.begin() as conn:
            return anomaly_dao.retrieve_events(conn, search)

    def get_event_summary(self):
        """전체, 위험, 주의 건수와 이상이 있는 비행 수를 조회한다 (이상 내역 상단)."""
        # 이상 건수, 위험 건수, 주의 건수, 이상이 있는 비행 수가 반환됨.
        with engine.begin() as conn:
            return anomaly_dao.retrieve_event_summary(conn)

    def get_event_detail(self, event_id: int):
        """이벤트 1건을 점검 사항, 센서 비교와 함께 조회한다 (이상 상세)."""
        # 하나의 이벤트 내용과 드론아이디 비행이름이 반환됨.
        with engine.begin() as conn:
            return anomaly_dao.retrieve_event_detail(conn, event_id)

    def get_scores(self, event_id: int):
        """비행 1개의 1초별 점수를 조회한다 (점수 그래프)."""
        # 각 초당 점수가 나온다 (시간, 점수)
        with engine.begin() as conn:
            return anomaly_dao.retrieve_scores(conn, event_id)


