"""flight dto: 명세 확정 후 구현."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class FlightBase(BaseModel):
    drone_id: int
    flight_name: str 
    start_dt: datetime 
    end_dt: datetime 
    duration_sec: float 
    total_dist_m: float 
    max_alt_m: float 
    avg_speed_ms: float 
    max_speed_ms: float 
    home_lat: float 
    home_lon: float 
    fault_start_sec: int 

class FlightDataBase(BaseModel):
    time_sec: int

    # 위치, 속도
    pos_lat: float 
    pos_lng: float 
    pos_relhomealt: float 
    gps_alt: float 
    gps_spd: float 
    gps_vz: float 

    # 자세
    att_roll: float 
    att_pitch: float 
    att_yaw: float 

    # GPS 품질
    gps_nsats: float 
    hdop: float 

    # 센서 (XYZ 문자열)
    imu0_acc: str 
    imu1_acc: str 
    imu0_gyr: str 
    imu1_gyr: str 
    mag0_mag: str 
    mag1_mag: str 
    mag2_mag: str 

    # 기압, 거리
    baro0_alt: float 
    baro1_alt: float 
    baro0_press: float 
    col: float 
    cum_dist: float 
