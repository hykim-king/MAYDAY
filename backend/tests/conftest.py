import pytest

import logging
from sqlalchemy.engine import Connection
from database.connection import engine


logger = logging.getLogger(__name__)


@pytest.fixture(scope="function")
def conn():
    """테스트용 데이터베이스 Connection"""

    with engine.connect() as connnection:
        #logger.debug("[SETUP] Connection 획득")

        transaction = connnection.begin()  # 트랜잭션 시작
        logger.debug("[SETUP] 트랜잭션 시작")
        try:
            yield connnection  # 테스트 함수에 Connection 제공

        finally:
            if transaction.is_active:
                transaction.rollback()  # 트랜잭션 롤백
                logger.debug("[TEARDOWN] 트랜잭션 롤백")

    #logger.debug("[TEARDOWN] Connection 반환")
