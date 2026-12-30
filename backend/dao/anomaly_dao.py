"""이상 점수(TB_ANOMALY_SCORE)와 이상 이벤트(TB_ANOMALY_EVENT) 저장/조회.
conn은 service가 engine.begin()으로 만들어 넘긴다(commit/rollback 자동). DAO는 SQL만 실행.
DB의 LATITUDE, LONGITUDE는 코드에서 원본 데이터 이름(GPS_Lat, GPS_Lng)으로 다룬다.
"""
import logging
from sqlalchemy import text

logger = logging.getLogger(__name__)

class AnomalyDao:
    """TB_ANOMALY_SCORE, TB_ANOMALY_EVENT 저장/조회."""

    def save_score(self, conn, flight_id:int, score:dict):
        sql = text("""
        INSERT INTO TB_ANOMALY_SCORE(
            FLIGHT_ID, TIME_SEC, TYPE_CD, ANOMALY_SCORE, ANOMALY_LEVEL, SENSOR_COLUMN, REG_DT
        )
        VALUES(
        :flight_id, :time_sec, :type_cd, :anomaly_score, :anomaly_level, :sensor_column, SYSDATE
        )
        """)
        logger.debug("[1] score삽입 시작")
        result = conn.execute(sql, {**score, "flight_id":flight_id,
            "sensor_column": ",".join(score["sensor_column"])})
        logger.debug("[2] score삽입 완료")

        result_count = result.rowcount
        logger.debug("[3] 처리된 행의 수:%s", result_count)

    def save_event(self, conn, flight_id:int, event:dict):
        event_id = conn.execute(text("SELECT EVENT_ID_SEQ.NEXTVAL FROM DUAL")).scalar()
        sql=text("""
        INSERT INTO TB_ANOMALY_EVENT(
            EVENT_ID, FLIGHT_ID, TYPE_CD, SENSOR_COLUMN, START_SEC, END_SEC,
            SAMPLE_CNT, MAX_SCORE, LATITUDE, LONGITUDE, REG_DT
        )
        VALUES(
        :event_id, :flight_id, :type_cd, :sensor_column, :start_sec, :end_sec,
        :sample_cnt, :max_score, :latitude, :longitude, SYSDATE
        )
        """)
        logger.debug("[1] event 삽입 시작")
        result = conn.execute(sql, {**event, "event_id": event_id, "flight_id":flight_id,
            "sensor_column": ",".join(event["sensor_column"])})
        logger.debug("[2] event 삽입 완료")

        result_count = result.rowcount
        logger.debug("[3] 처리된 행의 수:%s", result_count)
        return event_id

    def update_event(self, conn, event_id:int, event:dict):
        sql = text("""
        UPDATE TB_ANOMALY_EVENT SET
            sensor_column = :sensor_column,
            end_sec = :end_sec,
            sample_cnt = :sample_cnt,
            max_score = :max_score,
            latitude = :latitude,
            longitude = :longitude
        WHERE event_id = :event_id
        """)
        logger.debug("[1] event 수정 시작")
        result = conn.execute(sql, {**event, "event_id":event_id, 
            "sensor_column": ",".join(event["sensor_column"])}
        )
        logger.debug("[2] event 수정 완료")
        result_count = result.rowcount
        logger.debug("[3] 처리된 행의 수:%s", result_count)

    def delete_by_flight(self, conn, flight_id:int):
        """비행 1개의 점수와 이벤트를 모두 삭제한다 (다시 판단할 때 사용)."""
        raise NotImplementedError

    def find_scores(self, conn, flight_id:int):
        """비행 1개의 1초별 점수를 시간순으로 조회한다 (점수 그래프)."""
        raise NotImplementedError

    def find_events(self, conn, filters:dict):
        """이벤트 목록을 조회한다. 조건: flight_id, drone_id, type_cd, 등급, sensor_column."""
        raise NotImplementedError

    def find_event(self, conn, event_id:int):
        """이벤트 1건을 비행, 드론, 유형명과 함께 조회한다."""
        raise NotImplementedError

    def get_event_summary(self, conn):
        """전체, 위험, 주의 건수와 이상이 있는 비행 수를 조회한다."""
        raise NotImplementedError

    def find_sensor_compare(self, conn, event_id:int):
        """이벤트의 정상 구간과 이상 구간 센서값을 조회한다."""
        raise NotImplementedError

    def find_check_items(self, conn, sensor_columns:list[str]):
        """센서 컬럼에 해당하는 권장 점검 사항을 조회한다 (TB_CHECK_TYPE)."""
        raise NotImplementedError
