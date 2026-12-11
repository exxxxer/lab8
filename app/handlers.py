from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions import CustomExceptionA, CustomExceptionB
from app.schemas import ErrorResponse


def error_response(status, kind, message, details=None, headers=None):
    error = ErrorResponse(status_code=status, error_type=kind, message=message, details=details)
    return JSONResponse(error.model_dump(), status_code=status, headers=headers)


async def custom_handler(request: Request, exc: CustomExceptionA | CustomExceptionB):
    return error_response(exc.status_code, exc.error_type, exc.message)
