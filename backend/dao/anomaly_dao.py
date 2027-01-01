"""이상 점수(TB_ANOMALY_SCORE)와 이상 이벤트(TB_ANOMALY_EVENT) 저장/조회.
conn은 service가 engine.begin()으로 만들어 넘긴다(commit/rollback 자동). DAO는 SQL만 실행.
DB의 LATITUDE, LONGITUDE는 코드에서 원본 데이터 이름(GPS_Lat, GPS_Lng)으로 다룬다.
"""
import logging
from sqlalchemy import text, bindparam
from backend.dto.search_dto import EventSearchDTO

logger = logging.getLogger(__name__)

# 평균을 낼 수 있는 숫자 컬럼.
# ATT_ROLL, ATT_PITCH, ATT_YAW는 0~360 범위라 평균이 의미가 없으므로 일단 제외.
AVG_COLUMNS = {"GPS_NSATS", "HDOP", "GPS_ALT", "GPS_SPD", "GPS_VZ",
               "BARO0_ALT", "BARO1_ALT", "BARO0_PRESS", "BARO1_PRESS", "POS_RELHOMEALT"}

# "x,y,z" 문자열이라 나눠서 평균을 내는 컬럼
XYZ_COLUMNS = {
    f"{sensor}_{axis}_{kind}": (f"{sensor}_{kind}", i)
    for sensor, kind in [("IMU0", "ACC"), ("IMU1", "ACC"), ("IMU0", "GYR"), ("IMU1", "GYR"),
                         ("MAG0", "MAG"), ("MAG1", "MAG"), ("MAG2", "MAG")]
    for i, axis in enumerate("XYZ", start=1)
}

class AnomalyDao:
    """TB_ANOMALY_SCORE, TB_ANOMALY_EVENT 저장/조회."""

    # flight_data 하나당 점수 하나 저장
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


    # 이벤트 하나 저장 (여러 센서 합쳐놓은 것)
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

    # 이벤트 수정 (비행 데이터 하나 들어올 때마다 갱신)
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

    # 조회 데이터가 많으므로, 검색 조건에 맞는 SQL을 만들기
    def make_sql(self, search: EventSearchDTO):
        """검색 조건에 맞는 SQL을 만든다."""
        conditions = []
        params ={
            "page_size": search.page_size,
            "page_no": search.page_no
        }
        if search.keyword:
            conditions.append("(f.flight_name = :keyword)")
            params["keyword"] = search.keyword

        if search.drone_id is not None:
            conditions.append("f.drone_id = :drone_id")
            params["drone_id"] = search.drone_id

        if search.type_cd is not None:
            conditions.append("e.type_cd = :type_cd")
            params["type_cd"] = search.type_cd

        if search.level == "ANOMALY":
            conditions.append("e.MAX_SCORE >= 80")
        elif search.level == "WARN":
            conditions.append("e.MAX_SCORE >= 60 and e.MAX_SCORE < 80")

        if search.sensor_column:
            conditions.append("INSTR(e.SENSOR_COLUMN, :sensor_column) > 0")
            params["sensor_column"] = search.sensor_column
        
        where_sql = "where " + " and ".join(conditions) if conditions else ""

        return where_sql, params

    # 전체 이벤트 조회 (페이징)
    def retrieve_events(self, conn, search: EventSearchDTO):
        """이벤트 목록을 조회한다."""
        where_sql, params = self.make_sql(search)

        sql = text(f"""
            select *
            from(
                select rownum as rnum, T1.*
                from(
                    select e.*, f.flight_name, f.drone_id
                    from TB_ANOMALY_EVENT e
                    join TB_FLIGHT f on e.flight_id = f.flight_id
                    {where_sql}
                    order by e.event_id desc
                )T1
                where rownum <= :page_size * :page_no
            )TT1
            where rnum > :page_size * (:page_no - 1)
        """)
        logger.debug("[1] event 조회 시작")
        result = conn.execute(sql, params).mappings().all() # [{}, {}, ... ]
        logger.debug("[2] event 조회 완료")
        logger.debug("[3] 처리된 행의 수:%s", len(result))

        return result

    # 이벤트 아이디로 1건 조회 (상세 조회 페이지)
    def retrieve_event(self, conn, event_id:int):
        """이벤트 1건을 비행, 드론, 유형명과 함께 조회한다."""
        sql = text("""
            select e.*, f.flight_name, f.drone_id
            from TB_ANOMALY_EVENT e
            join TB_FLIGHT f on e.flight_id = f.flight_id
            where e.event_id = :event_id
        """)
        logger.debug("[1] event 조회 시작")
        result = conn.execute(sql, {"event_id": event_id}).mappings().first()
        logger.debug("[2] event 조회 완료")
        logger.debug("[3] 처리된 행의 수:%s", 1 if result else 0)
        return result

    # 이상 센서 점검사항 조회
    def retrieve_check_items(self, conn, sensor_columns:list[str]):
        """센서 컬럼에 해당하는 권장 점검 사항을 조회한다 (TB_CHECK_TYPE)."""
        sql = text("""
            select sensor_column, check_item
            from TB_CHECK_TYPE
            where sensor_column in :sensor_columns
        """).bindparams(bindparam("sensor_columns", expanding=True))
        logger.debug("[1] 점검사항 조회 시작")
        result = conn.execute(sql, {"sensor_columns": sensor_columns}).mappings().all()
        logger.debug("[2] 점검사항 조회 완료")
        return result

    def retrieve_event_summary(self, conn):
        """전체, 위험, 주의 건수와 이상이 있는 비행 수를 조회한다."""
        sql = text("""
            select count(*) as total_count,
                count(case when max_score >= 80 then 1 end) as anomaly_count,
                count(case when max_score >= 60 and max_score < 80 then 1 end) as warn_count,
                count(distinct flight_id) as flight_count
            from TB_ANOMALY_EVENT     
        """)
        logger.debug("[1] 이벤트 요약 조회 시작")
        result = conn.execute(sql).mappings().first()
        logger.debug("[2] 이벤트 요약 조회 완료")
        return result

    def retrieve_sensor_compare(self, conn, column:str, flight_id:int, start_sec:int, end_sec:int):
        """센서 1개의 정상 구간 평균과 이상 구간 평균을 조회한다. 허용하지 않은 이름이면 None."""

        column = column.upper()
        if column in AVG_COLUMNS:
            value = f"d.{column}"
        elif column in XYZ_COLUMNS:
            db_column, order = XYZ_COLUMNS[column]
            value = f"to_number(regexp_substr(d.{db_column}, '[^,]+', 1, {order}))"
        else:
            return None

        sql = text(f"""
            select avg(case when s.anomaly_level = 'NORMAL' then {value} end) as normal_avg,
                avg(case when d.time_sec between :start_sec and :end_sec then {value} end) as anomaly_avg
            from TB_FLIGHT_DATA d
            join TB_ANOMALY_SCORE s on s.flight_id = d.flight_id and s.time_sec = d.time_sec
            where d.flight_id = :flight_id
        """)
        logger.debug("[1] 센서 비교 조회 시작")
        result = conn.execute(sql, {"flight_id": flight_id, "start_sec": start_sec, "end_sec": end_sec}).mappings().first()
        logger.debug("[2] 센서 비교 조회 완료")
        return result

    # def retrieve_time(self, conn, event_id:int):
    #     """이벤트 1건의 시작/끝 시각을 조회한다."""
    #     sql = text("""
    #         select start_sec, end_sec
    #         from TB_ANOMALY_EVENT
    #         where event_id = :event_id
    #     """)
    #     logger.debug("[1] 이벤트 시간 조회 시작")
    #     result = conn.execute(sql, {"event_id": event_id}).mappings().first()
    #     logger.debug("[2] 이벤트 시간 조회 완료")
    #     return result

    # 점수 그래프 (시간, 점수)
    def retrieve_scores(self, conn, event_id:int):
        """비행 1개의 1초별 점수를 시간순으로 조회한다 (점수 그래프)."""
        sql = text("""
            select s.time_sec, s.anomaly_score
            from TB_ANOMALY_EVENT e
            join TB_ANOMALY_SCORE s on e.flight_id = s.flight_id
            where e.event_id = :event_id
            order by s.time_sec
        """)
        logger.debug("[1] 점수 조회 시작")
        result = conn.execute(sql, {"event_id": event_id}).mappings().all()
        logger.debug("[2] 점수 조회 완료")
        return result

    # 판단 중 중간에 잘 못될 경우 전체 삭제하기위함
    def delete_scores(self, conn, flight_id:int):
        """비행 1개의 점수와 이벤트를 모두 삭제한다 (다시 판단할 때 사용)."""
        sql = text("""
            delete from TB_ANOMALY_SCORE where flight_id = :flight_id
        """)
        logger.debug("[1] 점수 삭제 시작")
        result = conn.execute(sql, {"flight_id": flight_id})
        logger.debug("[2] 점수 삭제 완료")
        sql = text("""
            delete from TB_ANOMALY_EVENT where flight_id = :flight_id
        """)
        logger.debug("[1] 이벤트 삭제 시작")
        result = conn.execute(sql, {"flight_id": flight_id})
        logger.debug("[2] 이벤트 삭제 완료")
        