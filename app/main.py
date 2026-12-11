from fastapi import FastAPI

from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.exceptions import CustomExceptionA, CustomExceptionB
from app.handlers import custom_handler, global_handler, validation_handler
from app.logging_config import setup_logging
from app.routers import test_router, users_router

setup_logging()
app = FastAPI(title=settings.app_name)
app.add_exception_handler(Exception, global_handler)
app.add_exception_handler(RequestValidationError, validation_handler)
app.include_router(test_router)
app.include_router(users_router)
app.add_exception_handler(CustomExceptionA, custom_handler)
app.add_exception_handler(CustomExceptionB, custom_handler)


@app.get("/")
async def root():
    return {"message": "Hello, Error Handling Lab!"}
