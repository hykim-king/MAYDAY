"""비행 DTO (TB_FLIGHT, TB_FLIGHT_DATA)"""
from datetime import datetime
from pydantic import BaseModel, Field


class FlightCreate(BaseModel):
    drone_id: int
    flight_name: str | None = Field(None, max_length=200)
    start_dt: datetime | None = None
    end_dt: datetime | None = None
    duration_sec: float | None = None
    total_dist_m: float | None = None
    max_alt_m: float | None = None
    avg_speed_ms: float | None = None
    max_speed_ms: float | None = None
    home_lat: float | None = None
    home_lon: float | None = None
    anomaly_cnt: int = 0
    fault_start_sec: int | None = None


class FlightDTO(BaseModel):
    flight_id : int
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
