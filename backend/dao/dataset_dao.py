"""데이터셋 등록 정보 저장/조회.

TODO: 아직 DB가 없어 메모리에 임시 저장한다(서버를 끄면 사라진다).
DB 구축 후 함수 안쪽만 conn을 사용하는 SQL로 교체한다.
conn 생성, commit, rollback은 service에서 한다.
"""


class DatasetDao:
    """데이터셋 등록 정보 저장/조회."""

    def __init__(self):
        self._datasets: dict[int, dict] = {}  # TODO: DB 구축 후 삭제

    def insert_dataset(self, conn, dataset: dict) -> dict:
        """데이터셋을 저장하고 dataset_id가 포함된 결과를 반환한다."""
        dataset_id = len(self._datasets) + 1
        self._datasets[dataset_id] = {"dataset_id": dataset_id, **dataset}
        return self._datasets[dataset_id]

    def find_datasets(self, conn) -> list[dict]:
        return list(self._datasets.values())

    def find_dataset(self, conn, dataset_id: int) -> dict | None:
        return self._datasets.get(dataset_id)
