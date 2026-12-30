
Flight data dao
 · PY
"""TB_FLIGHT_DATA 저장/조회. commit/rollback 은 Service 에서 처리."""
from dataclasses import asdict, fields
 
import oracledb
 
from dto.flight_dto import FlightDataDTO
 
COLUMNS = [f.name for f in fields(FlightDataDTO)]
 
 
class FlightDataDAO:
 
    def __init__(self, conn: oracledb.Connection):
        self.conn = conn
 
    def insert_many(self, rows: list[FlightDataDTO], batch: int = 1000) -> int:
        # reg_dt 는 테이블 기본값(SYSDATE) 사용
        sql = f"""
            insert into tb_flight_data ({", ".join(COLUMNS)})
            values ({", ".join(":" + c for c in COLUMNS)})
        """
        total = 0
        with self.conn.cursor() as cursor:
            for i in range(0, len(rows), batch):
                cursor.executemany(sql, [asdict(r) for r in rows[i:i + batch]])
                total += cursor.rowcount
        return total
 
    def select_by_flight(self, flight_id: int) -> list[FlightDataDTO]:
        sql = f"""
            select {", ".join(COLUMNS)} from tb_flight_data
            where flight_id = :flight_id
            order by time_sec
        """
        with self.conn.cursor() as cursor:
            cursor.arraysize = 1000
            cursor.prefetchrows = 1001
            cursor.execute(sql, {"flight_id": flight_id})
            return [FlightDataDTO(**dict(zip(COLUMNS, row))) for row in cursor]