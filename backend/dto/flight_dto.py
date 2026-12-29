"""flight dto: 명세 확정 후 구현."""
from datetime import datetime


class FlightDTO():
    flight_id : int
    drone_id : int
    flight_name : str
    start_dt : datetime
    end_dt : datetime
    duration_sec : int
    total_dist_m : int
    max
