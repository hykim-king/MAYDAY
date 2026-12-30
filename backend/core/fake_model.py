"""가짜 ML 모델. 이상 이벤트가 규칙대로 저장되는지 확인하는 용도이다.

tests/backend/sample_flight.csv(1~20초)를 넣으면 아래 시나리오대로 판정한다.
1초 1행으로 판정하므로 1초부터 결과가 나온다.

    1~4초   NORMAL
    5~7초   GPS 이상(91, 95, 85)  -> 이벤트1 생성, 이어서 갱신(최대 95)
    8~9초   NORMAL                -> 이벤트1 종료
    10~11초 GPS 이상              -> 이벤트2 (NORMAL 뒤 새 이벤트)
    12~13초 ACCEL 이상            -> 이벤트3 (유형이 바뀌어 새 이벤트)
    14초    WARN                  -> 이벤트3 종료 (WARN은 이벤트가 아님)
    15~16초 GYRO 이상             -> 이벤트4
    17~20초 NORMAL

TODO: ML 추론 함수(ml/inference.py)가 완성되면 이 파일을 삭제한다.
"""

# 초: (등급, 점수, 유형 코드, 원인 컬럼). 여기에 없는 초는 NORMAL이다.
SCENARIO = {
    5: ("ANOMALY", 91.0, 1, ["GPS_NSats"]),
    6: ("ANOMALY", 95.0, 1, ["GPS_NSats", "GPS_HDop"]),
    7: ("ANOMALY", 85.0, 1, ["GPS_NSats"]),
    10: ("ANOMALY", 88.0, 1, ["GPS_NSats"]),
    11: ("ANOMALY", 90.0, 1, ["GPS_NSats"]),
    12: ("ANOMALY", 80.0, 2, ["IMU_AccX"]),
    13: ("ANOMALY", 92.0, 2, ["IMU_AccX", "IMU_AccZ"]),
    14: ("WARN", 60.0, 0, []),
    15: ("ANOMALY", 87.0, 3, ["IMU_GyrX"]),
    16: ("ANOMALY", 89.0, 3, ["IMU_GyrX"]),
}


def predict(window: list[dict]) -> dict:
    """최근 센서값 목록을 받아 판정 결과를 반환한다 (ML 출력 형식 가정)."""
    time_sec = window[-1]["TIME_SEC"]
    level, score, type_cd, columns = SCENARIO.get(time_sec, ("NORMAL", 5.0, 0, []))
    return {"time_sec": time_sec, "anomaly_score": score, "anomaly_level": level,
            "type_cd": type_cd, "sensor_column": columns}
