"""CSV -> 비행 객체 -> DB 저장 / DB -> 비행 객체."""
import oracledb
import pandas as pd

from dao.flight_dao import FlightDAO
from dao.flight_data_dao import COLUMNS, FlightDataDAO
from dto.flight_dto import FlightDataDTO, FlightDTO


class FlightService:

    def __init__(self, conn: oracledb.Connection):
        self.conn = conn
        self.flight_dao = FlightDAO(conn)
        self.data_dao = FlightDataDAO(conn)

    @staticmethod
    def read_csv(path: str, drone_id: int,
                 names: dict[int, str] | None = None) -> list[FlightDTO]:
        """CSV 의 FLIGHT_ID 별로 비행 객체 생성.

        names 로 {CSV 비행번호: 비행명} 을 주면 그 이름을 사용.
        """
        df = pd.read_csv(path, encoding="utf-8-sig")
        df.columns = df.columns.str.lower()
        flights = []
        for csv_id, g in df.groupby("flight_id"):
            g = g.sort_values("time_sec")
            rows = g[COLUMNS].astype(object)
            rows = rows.where(rows.notna(), None)  # NaN -> NULL
            data = [FlightDataDTO(**r) for r in rows.to_dict("records")]
            home = g.dropna(subset=["pos_lat", "pos_lng"]).head(1)
            fault = g.loc[g["anomaly_label"] == 1, "time_sec"]
            flights.append(FlightDTO(
                drone_id=drone_id,
                flight_name=(names or {}).get(csv_id)
                            or f"site{int(g['site_id'].iat[0]):02d} 비행 {int(csv_id):02d}",
                duration_sec=_num(g["time_sec"].max() - g["time_sec"].min()),
                total_dist_m=_num(g["cum_dist"].max(), 1),
                max_alt_m=_num(g["pos_relhomealt"].max(), 1),
                avg_speed_ms=_num(g["gps_spd"].mean(), 2),
                max_speed_ms=_num(g["gps_spd"].max(), 2),
                home_lat=_num(home["pos_lat"].squeeze(), 7) if len(home) else None,
                home_lon=_num(home["pos_lng"].squeeze(), 7) if len(home) else None,
                fault_start_sec=int(fault.min()) if len(fault) else None,
                data=data,
            ))
        return flights

    def import_csv(self, path: str, drone_id: int,
                   names: dict[int, str] | None = None) -> list[int]:
        """전체를 한 트랜잭션으로 저장. 이미 저장한 비행은 건너뜀."""
        flight_ids = []
        try:
            for flight in self.read_csv(path, drone_id, names):
                if self.flight_dao.exists(drone_id, flight.flight_name):
                    continue
                flight.flight_id = self.flight_dao.insert(flight)
                for row in flight.data:
                    row.flight_id = flight.flight_id  # CSV 번호 -> DB ID
                self.data_dao.insert_many(flight.data)
                flight_ids.append(flight.flight_id)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise
        return flight_ids

    def load_flight(self, flight_id: int) -> FlightDTO | None:
        flight = self.flight_dao.select(flight_id)
        if flight:
            flight.data = self.data_dao.select_by_flight(flight_id)
        return flight


def _num(value, digits: int = 1) -> float | None:
    return None if pd.isna(value) else round(float(value), digits)