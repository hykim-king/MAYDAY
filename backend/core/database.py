from contextlib import contextmanager
import oracledb
from backend.core import config

@contextmanager
def get_connection():
    """기본 연결 헬퍼. 쓰기 작업은 호출자가 commit한다."""
    with oracledb.connect(user=config.DB_USER, password=config.DB_PASSWORD,
                          dsn=config.DB_DSN) as conn:
        yield conn
