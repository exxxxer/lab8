from fastapi import FastAPI

from app.config import settings
from app.exceptions import CustomExceptionA, CustomExceptionB
from app.handlers import custom_handler
from app.routers import test_router, users_router

app = FastAPI(title=settings.app_name)
app.include_router(test_router)
app.include_router(users_router)
app.add_exception_handler(CustomExceptionA, custom_handler)
app.add_exception_handler(CustomExceptionB, custom_handler)


@app.get("/")
async def root():
    return {"message": "Hello, Error Handling Lab!"}
