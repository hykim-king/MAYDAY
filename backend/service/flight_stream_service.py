"""실시간 비행 데이터 처리 흐름.

TODO: FlightService의 함수(preprocess, insert_flight, insert_flight_data)는 아직 구현 전이다.
"""
from backend.service.anomaly_service import FlightDetector
from backend.service.flight_service import FlightService
from ml.preprocessing import preprocess

flight_service = FlightService()


class FlightStream:
    """비행 1개의 데이터 처리. 비행이 시작될 때마다 새로 만든다."""

    def __init__(self, drone_id):
        self.drone_id = drone_id
        self.flight_id = None  # 첫 데이터가 들어오면 발급받는다.
        self.detector = None
        self.flight_data = []

    def receive(self, rows):
        """데이터가 계속 들어오고 1초 묶음으로 전처리 호출"""
        # 1. 전처리 data => 데이터 묶음을 평균낸 flight_data 하나의 행
        data = preprocess(rows)

        # 2. 첫 데이터이면 flight_id를 시퀀스로 발급받는다.
        if self.flight_id is None:
            self.flight_id = flight_service.save_flight(self.drone_id)
            self.detector = FlightDetector(self.flight_id)

        # 3. TB_FLIGHT_DATA에 1행 저장
        # 이때 data는 ml모델에 들어갈 데이터라 관련없는 칼럼들도 많으니 flight_data에 들어갈 칼럼들 추출하자
        flight_service.save_flight_data(self.flight_id, data)

        # 4. 이상탐지 처리
        result, event = self.detector.process(data)

        # 5. 처리 결과. event는 이상이 시작된 순간에만 있다.
        return data, result, event

    def make_rows(self, row):
        """들어온 row시간단위 체크해서 flight_data에 추가 후 초 단위 바뀌면 recieve에 rows넣어주기
            마지막 초 처리할 때는 다음 데이터가 없어서 안넘겨줄 수 있으니 따로 잘 처리하자
        """
        pass