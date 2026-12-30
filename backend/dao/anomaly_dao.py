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
            FLIGHT_ID, TIME_SEC, TYPE_CD, ANOMALY_SCORE, ANOMALY_LEVEL, REG_DT
        )
        VALUES(
        :flight_id, :time_sec, :type_cd, :anomaly_score, :anomaly_level, SYSDATE
        )
        """)
        logger.debug("[1] score삽입 시작")
        result = conn.execute(sql, {**score, "flight_id":flight_id})
        logger.debug("[2] score삽입 완료")

        result_count = result.rowcount
        logger.debug("[3] 처리된 행의 수:%s", result_count)

    def save_event(self, conn, flight_id:int, event:dict):
        event_id = conn.execute(text("SELECT EVENT_ID_SEQ.NEXTVAL FROM DUAL")).scalar()
        sql=text("""
        INSERT INTO TB_ANOMALY_EVENT(
            FLIGHT_ID, TYPE_CD, SENSOR_COLUMN, START_SEC, END_SEC,
            SAMPLE_CNT, MAX_SCORE, LATITUDE, LONGITUDE, REG_DT
        )
        VALUES(
        :flight_id, :type_cd, :sensor_column, :start_sec, :end_sec,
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
