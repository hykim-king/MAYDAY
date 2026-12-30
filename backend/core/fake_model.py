"""가짜 ML 모델. 점수와 이벤트가 규칙대로 저장되는지 확인하는 용도이다.

입력: 센서값 딕셔너리 목록. 키는 TB_FLIGHT_DATA 컬럼명의 소문자이다(time_sec 필수).
출력: AnomalyScoreDTO에 그대로 넣을 수 있는 딕셔너리.
     anomaly_level은 DTO가 점수로 계산하므로 반환하지 않는다.

tests/backend/test_anomaly.py의 모의 데이터(1~10초)를 넣으면 아래처럼 판정한다.

    1~2초  정상
    3초    GPS 경고(65)
    4~6초  GPS 이상(91, 95, 97)
    7초    정상
    8~9초  가속도계 이상(88, 92)
    10초   정상

TODO: ML 추론 함수(ml/inference.py)가 완성되면 이 파일을 삭제한다.
"""

# 초: (점수, 유형 코드, 원인 컬럼). 여기에 없는 초는 정상이다.
SCENARIO = {
    3: (65.0, 1, ["GPS_NSATS"]),
    4: (91.0, 1, ["GPS_NSATS"]),
    5: (95.0, 1, ["GPS_NSATS", "HDOP"]),
    6: (97.0, 1, ["GPS_NSATS"]),
    8: (88.0, 2, ["IMU0_ACC"]),
    9: (92.0, 2, ["IMU0_ACC", "IMU1_ACC"]),
}


def predict(window: list[dict]) -> dict:
    """최근 센서값 목록을 받아 마지막 시점의 판정 결과를 반환한다 (ML 출력 형식 가정)."""
    time_sec = window[-1]["time_sec"]
    score, type_cd, columns = SCENARIO.get(time_sec, (5.0, 0, []))
    return {"anomaly_score": score,
            "type_cd": type_cd, "sensor_column": list(columns)}
