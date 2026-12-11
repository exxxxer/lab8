from fastapi import APIRouter

from app.schemas import ProblemDetails, UserCreate, ValidationErrorDetail

router = APIRouter(prefix="/users", tags=["users"])


example = ProblemDetails(instance="/users/register", errors=[
    ValidationErrorDetail(field="body.age", message="Input should be greater than 18",
                          code="greater_than")
])
schema = ProblemDetails.model_json_schema()
schema["properties"]["errors"]["items"] = schema.pop("$defs")["ValidationErrorDetail"]


@router.post("/register", responses={422: {
    "description": "Validation Error",
    "content": {"application/problem+json": {"schema": schema, "example": example.model_dump()}}
}})
async def register(user: UserCreate):
    return {"username": user.username, "email": user.email}
