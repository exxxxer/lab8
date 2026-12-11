import gzip
import json
import os
from datetime import datetime, timedelta

import pytest
from loguru import logger

from app.logging_config import MAX_LOG_BYTES, rotate_log


@pytest.mark.parametrize("reason", ["day", "size"])
def test_rotation_creates_archive(tmp_path, reason):
    path = tmp_path / "rotation.log"
    path.write_bytes(b"x" * (MAX_LOG_BYTES if reason == "size" else 1))
    if reason == "day":
        yesterday = (datetime.now() - timedelta(days=1)).timestamp()
        os.utime(path, (yesterday, yesterday))
    sink = logger.add(path, rotation=rotate_log, compression="gz", serialize=True)
    try:
        logger.info("new entry")
    finally:
        logger.remove(sink)
    archive, = tmp_path.glob("*.gz")
    with gzip.open(archive, "rb") as stream:
        assert stream.read(1) == b"x"
    assert json.loads(path.read_text(encoding="utf-8"))["record"]["message"] == "new entry"
