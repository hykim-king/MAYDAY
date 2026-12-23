"""실시간 이상탐지: ML 연동, 이상 구간 통합, 저장 로직.

센서값(sensor)은 원본 컬럼명에 경과 시간 TIME_SEC을 더한 딕셔너리이다.
예: {"TIME_SEC": 117, "GPS_NSats": 3, "GPS_Lat": 33.62, "GPS_Lng": 72.95}
"""
from collections import deque

from backend.core import fake_model  # TODO: ML 완성 후 ml.inference로 변경
from backend.core.database import get_connection
from backend.dao.anomaly_dao import AnomalyDao
from backend.dto.anomaly_dto import AnomalyEvent, DetectionResult

anomaly_dao = AnomalyDao()

# TODO: ML 담당자와 확정한다. 한 번 판정할 때 사용하는 최근 데이터 개수(1초에 1개).
WINDOW_SIZE = 5
# 1초 간격 데이터 기준. 이보다 오래 끊기면 이어진 데이터로 보지 않는다.
MAX_GAP_SEC = 5


def detect(window: list[dict]) -> DetectionResult:
    """최근 센서값을 ML 모델에 넣고 결과를 DetectionResult로 받는다 (형식 검사 포함)."""
    return DetectionResult(**fake_model.predict(window))


class FlightDetector:
    """비행 1개의 실시간 이상탐지. 재생을 시작할 때마다 새로 만든다.

    최근 센서값과 진행 중인 이벤트를 비행마다 따로 기억한다.
    """

    def __init__(self, flight_id: str, model_id: int):
        self.flight_id = flight_id
        self.model_id = model_id
        self.window = deque(maxlen=WINDOW_SIZE)  # 가득 차면 가장 오래된 값이 빠진다.
        self.event: AnomalyEvent | None = None   # 진행 중인 이벤트
        self.event_id: int | None = None
        with get_connection() as conn:
            try:
                anomaly_dao.delete_results(conn, flight_id, model_id)
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def process(self, sensor: dict) -> tuple[DetectionResult | None, dict | None]:
        """1초마다 호출한다. (판정 결과, 새로 시작된 이벤트)를 반환한다.

        데이터가 아직 부족하면 판정 결과가 None이고,
        새 이벤트는 이상이 시작된 순간에만 반환한다(알림용).
        """
        if self.window and sensor["TIME_SEC"] - self.window[-1]["TIME_SEC"] > MAX_GAP_SEC:
            self.window.clear()
            self.event = None

        self.window.append(sensor)
        if len(self.window) < WINDOW_SIZE:
            return None, None

        # ml 모델에 서 스코어 계산
        # anomaly_score, anomaly_level, type_cd, sensor_columns
        result = detect(list(self.window))
        
        return result, self._save(sensor, result)

    def _save(self, sensor: dict, result: DetectionResult) -> dict | None:
        """점수와 이벤트를 함께 저장한다. 하나라도 실패하면 둘 다 취소한다 (FR-045)."""
        event_before = self.event.model_copy(deep=True) if self.event else None
        event_id_before = self.event_id
        with get_connection() as conn:
            try:
                anomaly_dao.insert_score(conn, self.flight_id, self.model_id,
                                        result.model_dump())
                new_event = self._update_event(conn, sensor, result)
                conn.commit()
                return new_event
            except Exception:
                conn.rollback()
                # 저장이 취소됐으므로 기억하던 이벤트도 저장 전으로 되돌린다.
                self.event, self.event_id = event_before, event_id_before
                raise

    def _update_event(self, conn, sensor: dict, result: DetectionResult) -> dict | None:
        """같은 유형의 ANOMALY가 이어지면 이벤트 하나로 묶는다 (FR-046).

        WARN은 점수에만 저장하고 이벤트로 만들지 않는다.
        """
        if result.anomaly_level != "ANOMALY":
            self.event = None
            return None

        if self.event is None or self.event.type_cd != result.type_cd:
            self.event = AnomalyEvent(
                type_cd=result.type_cd, start_sec=result.time_sec, end_sec=result.time_sec,
                sample_cnt=1, max_score=result.anomaly_score,
                sensor_columns=list(result.sensor_columns),
                GPS_Lat=sensor.get("GPS_Lat"), GPS_Lng=sensor.get("GPS_Lng"))
            saved = anomaly_dao.insert_event(conn, self.flight_id, self.model_id,
                                             self.event.model_dump())
            self.event_id = saved["event_id"]
            return saved

        event = self.event
        event.end_sec = result.time_sec
        event.sample_cnt += 1
        for column in result.sensor_columns:
            if column not in event.sensor_columns:
                event.sensor_columns.append(column)
        if result.anomaly_score > event.max_score:
            event.max_score = result.anomaly_score
            event.GPS_Lat = sensor.get("GPS_Lat")
            event.GPS_Lng = sensor.get("GPS_Lng")
        anomaly_dao.update_event(conn, self.event_id, event.model_dump())
        return None
