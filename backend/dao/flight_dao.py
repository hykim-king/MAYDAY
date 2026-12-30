"""비행 및 비행별 센서 데이터(TB_FLIGHT, TB_FLIGHT_DATA) 저장/조회."""

import oracledb
from backend.flight_dto import FlightDTO


class FlightDAO:

    def __init__(self, conn):
        self.conn = conn

    @staticmethod
    def flight_data_params(flight: FlightDTO) -> dict:
        return {"flight_id": flight.flight_id,
                "time_sec": flight.time_sec,
                "pos_lat": flight.pos_lat,
                "pos_lng": flight.pos_lng,
                "pos_relhomealt": flight.pos_relhomealt,
                "gps_alt": flight.gps_alt,
                "gps_spd": flight.gps_spd,
                "gps_vz": flight.gps_vz,
                "att_roll": flight.att_roll,
                "att_pitch": flight.att_pitch,
                "att_yaw": flight.att_yaw,
                "gps_nsats": flight.gps_nsats,
                "hdop": flight.hdop,
                "imu0_acc": flight.imu0_acc,
                "imu1_acc": flight.imu1_acc,
                "imu0_gyr": flight.imu0_gyr,
                "imu1_gyr": flight.imu1_gyr,
                "mag0_mag": flight.mag0_mag,
                "mag1_mag": flight.mag1_mag,
                "mag2_mag": flight.mag2_mag,
                "baro0_alt": flight.baro0_alt,
                "baro1_alt": flight.baro1_alt,
                "baro0_press": flight.baro0_press,
                "baro1_press": flight.baro1_press,
                "cum_dist": flight.cum_dist}

    def do_save(self, conn:oracledb.Connection, flight:FlightDTO)-> int:
        """저장"""
        sql = """
            insert into tb_flight_data (
            flight_id,
            time_sec,
            pos_lat,
            pos_lng,
            pos_relhomealt,
            gps_alt,
            gps_spd,
            gps_vz,
            att_roll,
            att_pitch,
            att_yaw,
            gps_nsats,
            hdop,
            imu0_acc,
            imu1_acc,
            imu0_gyr,
            imu1_gyr,
            mag0_mag,
            mag1_mag,
            mag2_mag,
            baro0_alt,
            baro1_alt,
            baro0_press,
            baro1_press,
            cum_dist,
            reg_dt
            ) values
                (:flight_id,
                :time_sec,
                :pos_lat,
                :pos_lng,
                :pos_relhomealt,
                :gps_alt,
                :gps_spd,
                :gps_vz,
                :att_roll,
                :att_pitch,
                :att_yaw,
                :gps_nsats,
                :hdop,
                :imu0_acc,
                :imu1_acc,
                :imu0_gyr,
                :imu1_gyr,
                :mag0_mag,
                :mag1_mag,
                :mag2_mag,
                :baro0_alt,
                :baro1_alt,
                :baro0_press,
                :baro1_press,
                :cum_dist,
                SYSDATE);
            """

        row_count = 0
        with conn.cursor() as cursor:
            print("# 3. SQL: ", sql)

            # 3. SQL 실행
            cursor.execute(sql, self.flight_data_params(flight))
            row_count = cursor.rowcount
            print("# 3. 처리 건수 cursor.rowcount:", row_count)

            return row_count
        
    def do_select(self, conn: oracledb.Connection, flight_id) -> list[FlightDTO]:
        """비행 ID로 데이터 로드 (시간순)"""
        sql = """
            select
                flight_id,
                time_sec,
                pos_lat,
                pos_lng,
                pos_relhomealt,
                gps_alt,
                gps_spd,
                gps_vz,
                att_roll,
                att_pitch,
                att_yaw,
                gps_nsats,
                hdop,
                imu0_acc,
                imu1_acc,
                imu0_gyr,
                imu1_gyr,
                mag0_mag,
                mag1_mag,
                mag2_mag,
                baro0_alt,
                baro1_alt,
                baro0_press,
                baro1_press,
                cum_dist
            from tb_flight_data
            where flight_id = :flight_id
            order by time_sec
        """

        with conn.cursor() as cursor:
            # 대량 조회 시 DB 왕복 횟수 감소
            cursor.arraysize = 1000
            cursor.prefetchrows = 1001

            cursor.execute(sql, {"flight_id": flight_id})

            # Oracle은 컬럼명을 대문자로 반환하므로 소문자로 변환
            columns = [col[0].lower() for col in cursor.description]
            flights = [FlightDTO(**dict(zip(columns, row))) for row in cursor]

        print("# 조회 건수:", len(flights))
        return flights
