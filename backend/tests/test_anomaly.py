# fake_model.predict()에 넣을 모의 센서값 10초 분량. 키는 TB_FLIGHT_DATA 컬럼명의 소문자이다.
import logging
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from sqlalchemy import text
from backend.core.log_config import setup_logging
from database.connection import engine

setup_logging()
logger = logging.getLogger(__name__)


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

    
class TestAnomalyDAO:

    def test_save_score(self, conn, monkeypatch):
        """TB_ANOMALY_SCORE 저장 테스트"""
        from backend.service import anomaly_service
        # 서비스도 테스트의 conn을 쓰게 해서, 테스트가 끝나면 모두 롤백되게 한다.
        # monkeypatch.setattr(anomaly_service, "engine",
        #                     SimpleNamespace(begin=lambda: nullcontext(conn)))

        # 외래키 때문에 드론 -> 비행 -> 비행데이터가 먼저 있어야 한다.
        flight_id = 99999
        drone_id = conn.execute(text("SELECT DRONE_ID_SEQ.NEXTVAL FROM DUAL")).scalar()
        conn.execute(text("INSERT INTO TB_DRONE(DRONE_ID, DRONE_NAME) VALUES(:drone_id, 'TEST')"),
                     {"drone_id": drone_id})
        conn.execute(text("INSERT INTO TB_FLIGHT(FLIGHT_ID, DRONE_ID) VALUES(:flight_id, :drone_id)"),
                     {"flight_id": flight_id, "drone_id": drone_id})
        conn.execute(text("""
            INSERT INTO TB_FLIGHT_DATA(
                FLIGHT_ID, TIME_SEC, POS_LAT, POS_LNG, GPS_NSATS, HDOP, IMU0_ACC, IMU1_ACC
            )
            VALUES(
            :flight_id, :time_sec, :pos_lat, :pos_lng, :gps_nsats, :hdop, :imu0_acc, :imu1_acc
            )
            """), [{**sensor, "flight_id": flight_id} for sensor in SENSOR_DATA])
        conn.commit()
        flight_detector = anomaly_service.FlightDetector(flight_id)
        for sensor in SENSOR_DATA:
            flight_detector.process(sensor)

        # score_count = conn.execute(
        #     text("SELECT COUNT(*) FROM TB_ANOMALY_SCORE WHERE FLIGHT_ID = :flight_id"),
        #     {"flight_id": flight_id}).scalar()
        # assert score_count == len(SENSOR_DATA)

    def teardown_method(self):
         """각 테스트 실행 후 실행"""          
         logger.debug("\n----------teardown_method----------") 
         
         #이전 테스트 데이터 삭제
         #self.dao.delete_all(conn)
                 
    def setup_method(self):
        """각 테스트 실행 전 실행"""     
        logger.debug("\n----------setup_method----------")

        # 이전 테스트 데이터 삭제. 드론을 지우면 비행, 비행데이터, 점수, 이벤트도 함께 삭제된다(CASCADE).
        with engine.begin() as conn:
            conn.execute(text("""
                DELETE FROM TB_DRONE
                WHERE DRONE_NAME = 'TEST'
                  AND DRONE_ID IN (SELECT DRONE_ID FROM TB_FLIGHT WHERE FLIGHT_ID = 99999)
                """))
        