"""이상 점수(TB_ANOMALY_SCORE)와 이상 이벤트(TB_ANOMALY_EVENT) 저장/조회.

conn 생성, commit, rollback은 service에서 한다. DAO는 SQL만 실행한다.
센서 컬럼명은 원본 데이터와 같은 이름(GPS_Lat, GPS_Lng)을 사용한다.
"""

# Oracle은 컬럼명을 대문자로 돌려주므로 Python에서 쓰는 이름으로 되돌린다.
# 여기에 없는 컬럼은 소문자로 바꾼다. 예: START_SEC → start_sec
_ORIGINAL_NAMES = {"GPS_LAT": "GPS_Lat", "GPS_LNG": "GPS_Lng"}


def _to_dicts(cursor) -> list[dict]:
    """조회 결과를 [{컬럼명: 값}, ...] 형태로 바꾼다."""
    names = [_ORIGINAL_NAMES.get(d[0], d[0].lower()) for d in cursor.description]
    rows = [dict(zip(names, row)) for row in cursor.fetchall()]
    for row in rows:
        if "sensor_column" in row:  # "GPS_NSats,GPS_Alt" → ["GPS_NSats", "GPS_Alt"]
            text = row.pop("sensor_column")
            row["sensor_columns"] = text.split(",") if text else []
    return rows


def _join_columns(columns: list[str]) -> str | None:
    """["GPS_NSats", "GPS_Alt"] → "GPS_NSats,GPS_Alt" (VARCHAR2 컬럼에 저장하기 위함)"""
    return ",".join(columns) or None


class AnomalyDao:
    """TB_ANOMALY_SCORE, TB_ANOMALY_EVENT 저장/조회."""

    def delete_results(self, conn, flight_id: str, model_id: int) -> None:
        """같은 비행을 다시 재생할 때 결과가 중복되지 않도록 이전 결과를 지운다."""
        params = {"flight_id": flight_id, "model_id": model_id}
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM TB_ANOMALY_EVENT
                 WHERE FLIGHT_ID = :flight_id AND MODEL_ID = :model_id""", params)
            cur.execute("""
                DELETE FROM TB_ANOMALY_SCORE
                 WHERE FLIGHT_ID = :flight_id AND MODEL_ID = :model_id""", params)

    def insert_score(self, conn, flight_id: str, model_id: int, score: dict) -> None:
        """1초 판정 결과를 저장한다. REG_DT는 DEFAULT SYSDATE로 채워진다."""
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO TB_ANOMALY_SCORE
                       (FLIGHT_ID, TIME_SEC, MODEL_ID, ANOMALY_SCORE, ANOMALY_LEVEL, TYPE_CD)
                VALUES (:flight_id, :time_sec, :model_id, :anomaly_score, :anomaly_level, :type_cd)
                """, {
                    "flight_id": flight_id,
                    "time_sec": score["time_sec"],
                    "model_id": model_id,
                    "anomaly_score": score["anomaly_score"],
                    "anomaly_level": score["anomaly_level"],
                    "type_cd": score["type_cd"],
                })

    def insert_event(self, conn, flight_id: str, model_id: int, event: dict) -> dict:
        """이벤트를 저장하고 시퀀스로 발급된 event_id가 포함된 결과를 반환한다."""
        with conn.cursor() as cur:
            event_id = cur.var(int)
            cur.execute("""
                INSERT INTO TB_ANOMALY_EVENT
                       (EVENT_ID, FLIGHT_ID, MODEL_ID, TYPE_CD, START_SEC, END_SEC,
                        SAMPLE_CNT, MAX_SCORE, GPS_Lat, GPS_Lng, SENSOR_COLUMN)
                VALUES (SEQ_TB_ANOMALY_EVENT.NEXTVAL, :flight_id, :model_id, :type_cd,
                        :start_sec, :end_sec, :sample_cnt, :max_score,
                        :gps_lat, :gps_lng, :sensor_column)
                RETURNING EVENT_ID INTO :event_id
                """, {
                    "flight_id": flight_id,
                    "model_id": model_id,
                    "type_cd": event["type_cd"],
                    "start_sec": event["start_sec"],
                    "end_sec": event["end_sec"],
                    "sample_cnt": event["sample_cnt"],
                    "max_score": event["max_score"],
                    "gps_lat": event["GPS_Lat"],
                    "gps_lng": event["GPS_Lng"],
                    "sensor_column": _join_columns(event["sensor_columns"]),
                    "event_id": event_id,
                })
            return {"event_id": event_id.getvalue()[0], "flight_id": flight_id,
                    "model_id": model_id, **event}

    def update_event(self, conn, event_id: int, event: dict) -> None:
        """진행 중인 이벤트의 종료 시각, 최고 점수 등을 갱신한다."""
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE TB_ANOMALY_EVENT
                   SET END_SEC = :end_sec,
                       SAMPLE_CNT = :sample_cnt,
                       MAX_SCORE = :max_score,
                       GPS_Lat = :gps_lat,
                       GPS_Lng = :gps_lng,
                       SENSOR_COLUMN = :sensor_column
                 WHERE EVENT_ID = :event_id
                """, {
                    "end_sec": event["end_sec"],
                    "sample_cnt": event["sample_cnt"],
                    "max_score": event["max_score"],
                    "gps_lat": event["GPS_Lat"],
                    "gps_lng": event["GPS_Lng"],
                    "sensor_column": _join_columns(event["sensor_columns"]),
                    "event_id": event_id,
                })

    def find_scores(self, conn, flight_id: str, model_id: int) -> list[dict]:
        """비행 1개의 1초 판정 결과를 시간순으로 조회한다."""
        with conn.cursor() as cur:
            cur.execute("""
                SELECT FLIGHT_ID, TIME_SEC, MODEL_ID, ANOMALY_SCORE, ANOMALY_LEVEL, TYPE_CD
                  FROM TB_ANOMALY_SCORE
                 WHERE FLIGHT_ID = :flight_id AND MODEL_ID = :model_id
                 ORDER BY TIME_SEC""", {"flight_id": flight_id, "model_id": model_id})
            return _to_dicts(cur)

    def find_events(self, conn, flight_id: str) -> list[dict]:
        """비행 1개에서 발생한 이벤트를 시간순으로 조회한다."""
        with conn.cursor() as cur:
            cur.execute("""
                SELECT EVENT_ID, FLIGHT_ID, MODEL_ID, TYPE_CD, START_SEC, END_SEC,
                       SAMPLE_CNT, MAX_SCORE, GPS_Lat, GPS_Lng, SENSOR_COLUMN
                  FROM TB_ANOMALY_EVENT
                 WHERE FLIGHT_ID = :flight_id
                 ORDER BY START_SEC""", {"flight_id": flight_id})
            return _to_dicts(cur)
