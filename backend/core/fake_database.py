"""DB가 준비되기 전까지 사용하는 가짜 연결.

TODO: DB 구축 후 service의 import를 backend.core.database로 바꾸고 이 파일은 삭제한다.
메모리 저장은 되돌릴 수 없으므로 rollback을 호출해도 실제로 취소되지는 않는다.
"""
from contextlib import contextmanager


class FakeConnection:
    def commit(self):
        pass

    def rollback(self):
        pass


@contextmanager
def get_connection():
    yield FakeConnection()
