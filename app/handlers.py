from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions import CustomExceptionA, CustomExceptionB
from app.logging_config import log_error
from app.schemas import ErrorResponse, ProblemDetails


def error_response(status, kind, message, details=None, headers=None):
    error = ErrorResponse(status_code=status, error_type=kind, message=message, details=details)
    return JSONResponse(error.model_dump(), status_code=status, headers=headers)


async def custom_handler(request: Request, exc: CustomExceptionA | CustomExceptionB):
    log_error(request, exc, exc.status_code)
    return error_response(exc.status_code, exc.error_type, exc.message)


async def global_handler(request: Request, exc: Exception):
    log_error(request, exc, 500)
    return error_response(500, "InternalServerError", "Internal Server Error",
                          headers={"X-Request-ID": request.state.request_id})


async def validation_handler(request: Request, exc):
    log_error(request, exc, 422)
    errors = [{"field": ".".join(map(str, err["loc"])), "message": err["msg"],
               "code": err["type"]} for err in exc.errors()]
    problem = ProblemDetails(instance=request.url.path, errors=errors)
    return JSONResponse(problem.model_dump(), status_code=422, media_type="application/problem+json")


async def http_handler(request: Request, exc):
    log_error(request, exc, exc.status_code)
    return error_response(exc.status_code, "HTTPException", str(exc.detail), headers=exc.headers)
