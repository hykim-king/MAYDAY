"""TB_FLIGHT / TB_FLIGHT_DATA 에 대응하는 DTO."""
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class FlightDataDTO:
    """TB_FLIGHT_DATA 한 행 (1초)."""
    flight_id: int | None
    time_sec: int
    pos_lat: float | None = None
    pos_lng: float | None = None
    pos_relhomealt: float | None = None
    gps_alt: float | None = None
    gps_spd: float | None = None
    gps_vz: float | None = None
    att_roll: float | None = None
    att_pitch: float | None = None
    att_yaw: float | None = None
    gps_nsats: float | None = None
    hdop: float | None = None
    imu0_acc: str | None = None
    imu1_acc: str | None = None
    imu0_gyr: str | None = None
    imu1_gyr: str | None = None
    mag0_mag: str | None = None
    mag1_mag: str | None = None
    mag2_mag: str | None = None
    baro0_alt: float | None = None
    baro1_alt: float | None = None
    baro0_press: float | None = None
    baro1_press: float | None = None
    cum_dist: float | None = None


@dataclass
class FlightDTO:
    """비행 객체: TB_FLIGHT 한 행 + 시간순 비행 데이터."""
    drone_id: int
    flight_id: int | None = None  # 저장 시 FLIGHT_ID_SEQ 로 생성
    flight_name: str | None = None
    start_dt: datetime | None = None
    end_dt: datetime | None = None
    duration_sec: float | None = None
    total_dist_m: float | None = None
    max_alt_m: float | None = None
    avg_speed_ms: float | None = None
    max_speed_ms: float | None = None
    home_lat: float | None = None
    home_lon: float | None = None
    anomaly_yn: str = "0"  # 분석 완료 여부
    fault_start_sec: int | None = None
    data: list[FlightDataDTO] = field(default_factory=list)

    drone_name: str | None = None      # TB_DRONE
    model_name: str | None = None      # TB_DRONE
    anomaly_cnt: int = 0               # TB_ANOMALY_EVENT
    max_score: float | None = None     # TB_ANOMALY_EVENT
