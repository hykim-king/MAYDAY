import os
import logging

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from backend.core.log_config import setup_logging

load_dotenv()

logger = logging.getLogger(__name__)

# 데이터베이스 접속 정보 생성
DATABASE_URL = URL.create(
    drivername="oracle+oracledb",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    query={"service_name": os.environ["DB_SERVICE_NAME"]},
)

engine = create_engine(
    DATABASE_URL,
    pool_size=int(os.environ["POOL_SIZE"]),
    max_overflow=int(os.environ["MAX_OVERFLOW"]),
    pool_timeout=int(os.environ["POOL_TIMEOUT"]),
    pool_pre_ping=True,
    echo=False,
    hide_parameters=True,
)


if __name__ == "__main__":
    setup_logging()
    logger.debug("sqlalchemy DB Connection 테스트")
    logger.debug("DB_USER:" + os.environ["DB_USER"])
    logger.debug("Connection Pool:%s",engine.pool.status())
