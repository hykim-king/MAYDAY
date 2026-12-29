"""비행 및 초당 비행 데이터 DTO."""

from datetime import datetime

from pydantic import BaseModel


class FlightBase(BaseModel):
    drone_id: int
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
    fault_start_sec: int | None = None


class FlightDataBase(BaseModel):
    time_sec: int

    # 위치, 속도
    pos_lat: float | None = None
    pos_lng: float | None = None
    pos_relhomealt: float | None = None
    gps_alt: float | None = None
    gps_spd: float | None = None
    gps_vz: float | None = None

    # 자세
    att_roll: float | None = None
    att_pitch: float | None = None
    att_yaw: float | None = None

    # GPS 품질
    gps_nsats: float | None = None
    hdop: float | None = None

    # 센서 XYZ 문자열
    imu0_acc: str | None = None
    imu1_acc: str | None = None
    imu0_gyr: str | None = None
    imu1_gyr: str | None = None
    mag0_mag: str | None = None
    mag1_mag: str | None = None
    mag2_mag: str | None = None

    # 기압, 거리
    baro0_alt: float | None = None
    baro1_alt: float | None = None
    baro0_press: float | None = None
    col: float | None = None
    cum_dist: float | None = None
