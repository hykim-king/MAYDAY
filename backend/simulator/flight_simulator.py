"""모의 비행 데이터를 1초에 1행씩 보낸다 (실제 드론 역할).

실행 확인: python -m backend.simulator.flight_simulator
"""
import asyncio

import pandas as pd

SEND_INTERVAL_SEC = 1


async def send_rows(csv_path):
    """비행 1개가 담긴 CSV를 읽어 1초마다 1행(딕셔너리)씩 내보낸다."""
    rows = pd.read_csv(csv_path).to_dict("records")
    for row in rows:
        yield row
        await asyncio.sleep(SEND_INTERVAL_SEC)


async def main():
    async for row in send_rows("tests/backend/sample_flight.csv"):
        print(row["Time"], row["GPS_NSats"], row["GPS_Lat"], row["GPS_Lng"], flush=True)


if __name__ == "__main__":
    asyncio.run(main())
