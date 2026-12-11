import json
import sys
import traceback
from datetime import datetime
from os import fstat

from fastapi import Request
from loguru import logger

from app.config import settings

PRIVATE = {"authorization", "cookie", "set-cookie", "x-api-key", "x-auth-token",
           "password", "token", "access_token", "refresh_token", "secret",
           "old_password", "new_password"}


def mask(value):
    if isinstance(value, dict):
        return {k: "***" if k.lower() in PRIVATE else mask(v) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(item) for item in value]
    return value


MAX_LOG_BYTES = 10_000_000


def rotate_log(message, file):
    stat = fstat(file.fileno())
    previous_day = datetime.fromtimestamp(stat.st_mtime).date()
    today = message.record["time"].date()
    return (stat.st_size > 0 and
            (previous_day < today or stat.st_size + len(message.encode("utf-8")) >= MAX_LOG_BYTES))


def setup_logging():
    logger.remove()
    logger.add(sys.stdout, level=settings.log_level, format="{time} | {level} | {message} {extra}",
               diagnose=False)
    logger.add(settings.log_file, level="ERROR", serialize=True, encoding="utf-8",
               rotation=rotate_log, retention="7 days", compression="gz", diagnose=False)


def safe_body(data):
    if data is None:
        return None
    if isinstance(data, bytes):
        if len(data) > 2048:
            return "[TRUNCATED]"
        try:
            data = json.loads(data)
        except (ValueError, UnicodeError):
            return "[non-JSON body omitted]"
    if isinstance(data, str):
        return "[text body omitted]"
    result = json.dumps(mask(data), ensure_ascii=False)
    return result if len(result.encode()) <= 2048 else "[TRUNCATED]"


def context(request: Request, status, body=None):
    return dict(request_id=request.state.request_id,
                method=request.method, path=request.url.path,
                client_host=request.client.host if request.client else None,
                client_port=request.client.port if request.client else None,
                query_params=mask(dict(request.query_params)), path_params=mask(request.path_params),
                headers=mask(dict(request.headers)), cookies={k: "***" for k in request.cookies},
                content_type=request.headers.get("content-type"), body=safe_body(body),
                status_code=status)


def log_error(request, exc, status):
    # ValidationError может включать введённый пароль в str(exc).
    fields = context(request, status, getattr(exc, "body", None))
    fields["error_type"] = type(exc).__name__
    fields["error_message"] = ("Request validation failed" if hasattr(exc, "errors")
                               else str(exc))
    fields["traceback"] = "".join(traceback.format_tb(exc.__traceback__))
    logger.bind(**fields).error("Request error")
