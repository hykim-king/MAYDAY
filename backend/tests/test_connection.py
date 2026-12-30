from database.connection import engine
from sqlalchemy import Connection, text
import logging
import pytest
from backend.core.log_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def test_connection99(conn: Connection):
    sql = text("SELECT 1 FROM dual")
    logger.debug("Executing SQL: %s", sql)
    result = conn.execute(sql)        
    logger.debug("result: %s", result)
    value = result.scalar_one()
    logger.debug("value: %s", value)

    assert value == 1
    logger.debug("Database connection test passed.")


@pytest.mark.skip()
def test_connection():

    with engine.connect() as conn:
        sql = text("SELECT 1 FROM dual")
        logger.debug("Executing SQL: %s", sql)
        result = conn.execute(sql)
        logger.debug("result: %s", result)
        value = result.scalar_one()
        logger.debug("value: %s", value)

        assert value == 1
        logger.debug("Database connection test passed.")
