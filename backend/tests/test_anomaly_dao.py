"""AnomalyDao 단위 테스트. 서비스와 모델 없이 DAO 함수만 확인한다.

setup에서 넣은 데이터는 커밋하지 않고, teardown에서 롤백해 모두 지운다.
"""
import logging

import pytest
from sqlalchemy import text

from backend.core.log_config import setup_logging
from backend.dao.anomaly_dao import AnomalyDao
from backend.dto.search_dto import EventSearchDTO
from database.connection import engine

setup_logging()
logger = logging.getLogger(__name__)


# 비행데이터 10초 분량. 키는 TB_FLIGHT_DATA 컬럼명의 소문자이다.
SENSOR_DATA = [
    # 1~2초: 정상
    {"time_sec": 1, "pos_lat": 33.6200000, "pos_lng": 72.9500000, "gps_nsats": 14, "hdop": 0.70, "imu0_acc": "0.02,-0.01,-9.81", "imu1_acc": "0.03,-0.02,-9.80"},
    {"time_sec": 2, "pos_lat": 33.6200500, "pos_lng": 72.9500500, "gps_nsats": 14, "hdop": 0.71, "imu0_acc": "0.03,-0.02,-9.80", "imu1_acc": "0.02,-0.01,-9.82"},
    # 3초: GPS 경고
    {"time_sec": 3, "pos_lat": 33.6201000, "pos_lng": 72.9501000, "gps_nsats": 8, "hdop": 1.80, "imu0_acc": "0.01,-0.01,-9.82", "imu1_acc": "0.02,-0.02,-9.81"},
    # 4~6초: GPS 이상
    {"time_sec": 4, "pos_lat": 33.6203500, "pos_lng": 72.9504000, "gps_nsats": 5, "hdop": 3.50, "imu0_acc": "0.02,-0.02,-9.81", "imu1_acc": "0.03,-0.01,-9.80"},
    {"time_sec": 5, "pos_lat": 33.6207000, "pos_lng": 72.9509000, "gps_nsats": 4, "hdop": 6.20, "imu0_acc": "0.03,-0.01,-9.80", "imu1_acc": "0.02,-0.02,-9.81"},
    {"time_sec": 6, "pos_lat": 33.6211000, "pos_lng": 72.9515000, "gps_nsats": 3, "hdop": 8.90, "imu0_acc": "0.02,-0.01,-9.82", "imu1_acc": "0.01,-0.01,-9.80"},
    # 7초: 정상
    {"time_sec": 7, "pos_lat": 33.6203000, "pos_lng": 72.9503000, "gps_nsats": 13, "hdop": 0.75, "imu0_acc": "0.01,-0.02,-9.81", "imu1_acc": "0.02,-0.01,-9.81"},
    # 8~9초: 가속도계 이상
    {"time_sec": 8, "pos_lat": 33.6203500, "pos_lng": 72.9503500, "gps_nsats": 14, "hdop": 0.72, "imu0_acc": "7.80,-6.40,-18.50", "imu1_acc": "0.05,-0.03,-9.79"},
    {"time_sec": 9, "pos_lat": 33.6204000, "pos_lng": 72.9504000, "gps_nsats": 14, "hdop": 0.70, "imu0_acc": "9.60,-8.20,-21.30", "imu1_acc": "8.90,-7.50,-20.10"},
    # 10초: 정상
    {"time_sec": 10, "pos_lat": 33.6204500, "pos_lng": 72.9504500, "gps_nsats": 14, "hdop": 0.70, "imu0_acc": "0.02,-0.01,-9.81", "imu1_acc": "0.03,-0.02,-9.80"},
]


# 초: (점수, 등급, 유형, 센서). 여기에 없는 초는 정상(5점)이다.
ABNORMAL = {
    3: (65, "WARN", 1, ["GPS_NSATS"]),
    4: (91, "ANOMALY", 1, ["GPS_NSATS"]),
    5: (95, "ANOMALY", 1, ["GPS_NSATS"]),
    6: (97, "ANOMALY", 1, ["GPS_NSATS"]),
    8: (70, "WARN", 2, ["IMU0_ACC"]),
    9: (75, "WARN", 2, ["IMU0_ACC"]),
}

GPS_EVENT = {"type_cd": 1, "sensor_column": ["GPS_NSATS"], "start_sec": 3, "end_sec": 6,
             "sample_cnt": 4, "max_score": 97, "latitude": 33.6211, "longitude": 72.9515}
ACC_EVENT = {"type_cd": 2, "sensor_column": ["IMU0_ACC"], "start_sec": 8, "end_sec": 9,
             "sample_cnt": 2, "max_score": 75, "latitude": 33.6204, "longitude": 72.9504}


class TestAnomalyDAO:

    def setup_method(self):
        """각 테스트 실행 전: 드론, 비행, 비행데이터, 점수 10개, 이벤트 2개를 넣는다."""
        logger.debug("----------setup_method----------")
        self.dao = AnomalyDao()
        self.conn = engine.connect()
        self.summary_before = self.dao.retrieve_event_summary(self.conn)

        # 외래키 때문에 드론 -> 비행 -> 비행데이터 순서로 넣는다.
        self.drone_id = self.conn.execute(text("SELECT DRONE_ID_SEQ.NEXTVAL FROM DUAL")).scalar()
        self.flight_id = self.conn.execute(text("SELECT FLIGHT_ID_SEQ.NEXTVAL FROM DUAL")).scalar()
        self.flight_name = f"TEST_FLIGHT_{self.flight_id}"
        self.conn.execute(text("INSERT INTO TB_DRONE(DRONE_ID, DRONE_NAME) VALUES(:drone_id, 'TEST')"),
                          {"drone_id": self.drone_id})
        self.conn.execute(text("""
            INSERT INTO TB_FLIGHT(FLIGHT_ID, DRONE_ID, FLIGHT_NAME)
            VALUES(:flight_id, :drone_id, :flight_name)
            """), {"flight_id": self.flight_id, "drone_id": self.drone_id, "flight_name": self.flight_name})
        self.conn.execute(text("""
            INSERT INTO TB_FLIGHT_DATA(
                FLIGHT_ID, TIME_SEC, POS_LAT, POS_LNG, GPS_NSATS, HDOP, IMU0_ACC, IMU1_ACC
            )
            VALUES(
            :flight_id, :time_sec, :pos_lat, :pos_lng, :gps_nsats, :hdop, :imu0_acc, :imu1_acc
            )
            """), [{**sensor, "flight_id": self.flight_id} for sensor in SENSOR_DATA])

        for sensor in SENSOR_DATA:
            score, level, type_cd, columns = ABNORMAL.get(sensor["time_sec"], (5, "NORMAL", 0, []))
            self.dao.save_score(self.conn, self.flight_id, {
                "time_sec": sensor["time_sec"], "anomaly_score": score, "anomaly_level": level,
                "type_cd": type_cd, "sensor_column": columns})
        self.gps_id = self.dao.save_event(self.conn, self.flight_id, GPS_EVENT)
        self.acc_id = self.dao.save_event(self.conn, self.flight_id, ACC_EVENT)

    def teardown_method(self):
        """각 테스트 실행 후: 커밋하지 않았으므로 롤백하면 넣은 데이터가 모두 지워진다."""
        self.conn.rollback()
        self.conn.close()
        logger.debug("----------teardown_method----------")

    def count(self, table):
        """테스트 비행의 행 개수."""
        return self.conn.execute(text(f"SELECT COUNT(*) FROM {table} WHERE FLIGHT_ID = :flight_id"),
                                 {"flight_id": self.flight_id}).scalar()

    def search_ids(self, **condition):
        """테스트 비행 안에서 검색한 이벤트 ID 목록."""
        search = EventSearchDTO(keyword=self.flight_name, **condition)
        return [row["event_id"] for row in self.dao.retrieve_events(self.conn, search)]

    # ----- 저장, 수정, 삭제 -----
    @pytest.mark.skip()
    def test_save_score(self):
        row = self.conn.execute(text("""
            SELECT * FROM TB_ANOMALY_SCORE WHERE FLIGHT_ID = :flight_id AND TIME_SEC = 5
            """), {"flight_id": self.flight_id}).mappings().one()
        # 5: (95, "ANOMALY", 1, ["GPS_NSATS"])
        assert self.count("TB_ANOMALY_SCORE") == 10
        assert row["anomaly_score"] == 95
        assert row["anomaly_level"] == "ANOMALY"
        assert row["type_cd"] == 1
        assert row["sensor_column"] == "GPS_NSATS"
    
    @pytest.mark.skip()
    def test_save_event(self):
        event = self.dao.retrieve_event(self.conn, self.gps_id)
        
        # GPS_EVENT = {"type_cd": 1, "sensor_column": ["GPS_NSATS"], "start_sec": 3, "end_sec": 6,
        #  "sample_cnt": 4, "max_score": 97, "latitude": 33.6211, "longitude": 72.9515}
        assert self.count("TB_ANOMALY_EVENT") == 2
        assert event["type_cd"] == 1
        assert event["sensor_column"] == "GPS_NSATS"
        assert (event["start_sec"], event["end_sec"]) == (3, 6)
        assert event["sample_cnt"] == 4
        assert event["max_score"] == 97
        assert float(event["latitude"]) == pytest.approx(33.6211)
        assert float(event["longitude"]) == pytest.approx(72.9515)

    @pytest.mark.skip()
    def test_update_event(self):
        self.dao.update_event(self.conn, self.acc_id, {
            **ACC_EVENT, "end_sec": 10, "sample_cnt": 3, "max_score": 88})

        event = self.dao.retrieve_event(self.conn, self.acc_id)
        assert (event["start_sec"], event["end_sec"]) == (8, 10)
        assert event["sample_cnt"] == 3
        assert event["max_score"] == 88
        # 다른 이벤트는 그ㅐㄷ로
        assert self.dao.retrieve_event(self.conn, self.gps_id)["max_score"] == 97

    @pytest.mark.skip()
    def test_delete_scores(self):
        self.dao.delete_scores(self.conn, self.flight_id)

        assert self.count("TB_ANOMALY_SCORE") == 0
        assert self.count("TB_ANOMALY_EVENT") == 0
        # 비행 데이터 그대로
        assert self.count("TB_FLIGHT_DATA") == 10   

    # ----- 목록 조회 -----
    @pytest.mark.skip()
    def test_retrieve_events_no_condition(self):
        """조건이 없으면 전체가 최신순으로 나온다."""
        rows = self.dao.retrieve_events(self.conn, EventSearchDTO())

        assert [row["event_id"] for row in rows[:2]] == [self.acc_id, self.gps_id]

    @pytest.mark.skip()
    def test_retrieve_events_keyword(self):
        rows = self.dao.retrieve_events(self.conn, EventSearchDTO(keyword=self.flight_name))

        assert [row["event_id"] for row in rows] == [self.acc_id, self.gps_id]
        assert rows[0]["flight_name"] == self.flight_name
        assert rows[0]["drone_id"] == self.drone_id

    @pytest.mark.skip()
    def test_retrieve_events_condition(self):
        assert self.search_ids(drone_id=self.drone_id) == [self.acc_id, self.gps_id]
        assert self.search_ids(drone_id=-1) == []
        assert self.search_ids(type_cd=1) == [self.gps_id]
        assert self.search_ids(level="ANOMALY") == [self.gps_id]
        assert self.search_ids(level="WARN") == [self.acc_id]
        assert self.search_ids(sensor_column="GPS_NSATS") == [self.gps_id]

    @pytest.mark.skip()
    def test_retrieve_events_all_conditions(self):
        """조건을 여러 개 주면 모두 만족하는 것만 나온다."""
        assert self.search_ids(drone_id=self.drone_id, type_cd=1, level="ANOMALY",
                               sensor_column="GPS_NSATS") == [self.gps_id]
        assert self.search_ids(type_cd=1, level="WARN") == []

    @pytest.mark.skip()
    def test_retrieve_events_paging(self):
        assert self.search_ids(page_no=1, page_size=1) == [self.acc_id]
        assert self.search_ids(page_no=2, page_size=1) == [self.gps_id]
        assert self.search_ids(page_no=3, page_size=1) == []

    # ----- 상세, 통계 조회 -----
    @pytest.mark.skip()
    def test_retrieve_event(self):
        event = self.dao.retrieve_event(self.conn, self.gps_id)

        assert event["event_id"] == self.gps_id
        assert event["flight_id"] == self.flight_id
        assert event["flight_name"] == self.flight_name
        assert event["drone_id"] == self.drone_id
        assert self.dao.retrieve_event(self.conn, -1) is None

    @pytest.mark.skip()
    def test_retrieve_check_items(self):
        # 실제 점검 데이터와 겹치지 않게 테스트용 이름을 쓴다.
        self.conn.execute(text("""
            INSERT INTO TB_CHECK_TYPE(SENSOR_COLUMN, TYPE_CD, CHECK_ITEM) VALUES(:name, 1, :item)
            """), [{"name": "TEST_A", "item": "A 점검"}, {"name": "TEST_B", "item": "B 점검"}])

        rows = self.dao.retrieve_check_items(self.conn, ["TEST_A", "TEST_B"])
        assert {row["sensor_column"]: row["check_item"] for row in rows} == {
            "TEST_A": "A 점검", "TEST_B": "B 점검"}
        result = self.dao.retrieve_check_items(self.conn, ["TEST_A"])
        assert result[0]["check_item"] == "A 점검"
        assert self.dao.retrieve_check_items(self.conn, []) == []

    @pytest.mark.skip()
    def test_retrieve_event_summary(self):
        """다른 비행의 이벤트가 이미 있을 수 있으므로, 늘어난 개수를 확인한다."""
        after = self.dao.retrieve_event_summary(self.conn)
        increase = {key: after[key] - self.summary_before[key] for key in after}

        assert increase == {"total_count": 2, "anomaly_count": 1, "warn_count": 1, "flight_count": 1}

    # @pytest.mark.skip()
    def test_retrieve_sensor_compare(self):
        gps = self.dao.retrieve_sensor_compare(self.conn, "GPS_NSATS", self.flight_id, 3, 6)

        assert float(gps["normal_avg"]) == pytest.approx(13.75)    # 1, 2, 7, 10초
        assert float(gps["anomaly_avg"]) == pytest.approx(5)       # 3~6초
        # 숫자 컬럼이 아니면 None
        assert self.dao.retrieve_sensor_compare(self.conn, "IMU0_ACC", self.flight_id, 8, 9) is None
        # "x,y,z"로 저장된 컬럼은 축별 이름으로 조회한다.
        acc = self.dao.retrieve_sensor_compare(self.conn, "imu0_x_acc", self.flight_id, 8, 9)
        assert float(acc["normal_avg"]) == pytest.approx(0.02)
        assert float(acc["anomaly_avg"]) == pytest.approx(8.7)

    @pytest.mark.skip()
    def test_retrieve_scores(self):
        rows = self.dao.retrieve_scores(self.conn, self.gps_id)

        assert [row["time_sec"] for row in rows] == list(range(1, 11))
        assert [row["anomaly_score"] for row in rows] == [5, 5, 65, 91, 95, 97, 5, 70, 75, 5]
