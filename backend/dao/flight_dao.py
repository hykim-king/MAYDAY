"""TB_FLIGHT 저장/조회. commit/rollback 은 Service 에서 처리."""
from dataclasses import fields

import oracledb

from dao.flight_data_dao import FlightDataDAO
from dto.flight_dto import FlightDTO

# TB_FLIGHT 에 저장하지 않는 필드 (flight_id 는 시퀀스로 생성)
EXCLUDE = ("flight_id", "data", "drone_name", "model_name", "anomaly_cnt", "max_score")
COLUMNS = [f.name for f in fields(FlightDTO) if f.name not in EXCLUDE]


class FlightDAO:

    def __init__(self, conn: oracledb.Connection):
        self.conn = conn

    def insert(self, flight: FlightDTO) -> int:
        """저장 후 생성된 flight_id 반환."""
        sql = f"""
            insert into tb_flight ({", ".join(COLUMNS)})
            values ({", ".join(":" + c for c in COLUMNS)})
            returning flight_id into :new_id
        """
        with self.conn.cursor() as cursor:
            new_id = cursor.var(int)
            params = {c: getattr(flight, c) for c in COLUMNS}
            params["new_id"] = new_id
            cursor.execute(sql, params)
            return new_id.getvalue()[0]

    def exists(self, drone_id: int, flight_name: str) -> bool:
        sql = """
            select count(*) from tb_flight
            where drone_id = :drone_id and flight_name = :flight_name
        """
        with self.conn.cursor() as cursor:
            cursor.execute(sql, {"drone_id": drone_id, "flight_name": flight_name})
            return cursor.fetchone()[0] > 0

    def select(self, flight_id: int) -> FlightDTO | None:
        names = ["flight_id", *COLUMNS]
        sql = f"select {', '.join(names)} from tb_flight where flight_id = :flight_id"
        with self.conn.cursor() as cursor:
            cursor.execute(sql, {"flight_id": flight_id})
            row = cursor.fetchone()
        return FlightDTO(**dict(zip(names, row))) if row else None

    def select_flight_object(self, flight_id: int) -> FlightDTO | None:
        """1초 데이터로 요약값을 계산하고 드론·이상 이벤트를 합쳐 비행 객체 생성.

        비행 데이터가 없으면 TB_FLIGHT 에 저장된 값을 사용한다.
        """
        sql = """
            select
                f.flight_id, f.drone_id, f.flight_name, f.start_dt, f.end_dt,
                nvl(s.duration_sec, f.duration_sec) as duration_sec,
                nvl(s.total_dist_m, f.total_dist_m) as total_dist_m,
                nvl(s.max_alt_m, f.max_alt_m)       as max_alt_m,
                nvl(s.avg_speed_ms, f.avg_speed_ms) as avg_speed_ms,
                nvl(s.max_speed_ms, f.max_speed_ms) as max_speed_ms,
                nvl(s.home_lat, f.home_lat)         as home_lat,
                nvl(s.home_lon, f.home_lon)         as home_lon,
                f.anomaly_yn, f.fault_start_sec,
                d.drone_name, d.model_name,
                (select count(*) from tb_anomaly_event e
                  where e.flight_id = f.flight_id)  as anomaly_cnt,
                (select max(e.max_score) from tb_anomaly_event e
                  where e.flight_id = f.flight_id)  as max_score
            from tb_flight f
            join tb_drone d on d.drone_id = f.drone_id
            left join (
                select
                    flight_id,
                    max(time_sec) - min(time_sec) as duration_sec,
                    round(max(cum_dist), 1)       as total_dist_m,
                    round(max(pos_relhomealt), 1) as max_alt_m,
                    round(avg(gps_spd), 2)        as avg_speed_ms,
                    round(max(gps_spd), 2)        as max_speed_ms,
                    -- 좌표가 있는 가장 이른 행을 홈 위치로 사용
                    min(pos_lat) keep (dense_rank first order by
                        case when pos_lat is null or pos_lng is null then 1 else 0 end,
                        time_sec) as home_lat,
                    min(pos_lng) keep (dense_rank first order by
                        case when pos_lat is null or pos_lng is null then 1 else 0 end,
                        time_sec) as home_lon
                from tb_flight_data
                where flight_id = :flight_id
                group by flight_id
            ) s on s.flight_id = f.flight_id
            where f.flight_id = :flight_id
        """
        with self.conn.cursor() as cursor:
            cursor.execute(sql, {"flight_id": flight_id})
            names = [col[0].lower() for col in cursor.description]
            row = cursor.fetchone()
        if row is None:
            return None

        flight = FlightDTO(**dict(zip(names, row)))
        flight.data = FlightDataDAO(self.conn).select_by_flight(flight_id)
        return flight