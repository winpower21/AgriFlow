from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(from_attributes=True)

    message: Optional[str] = None
    type: Optional[str] = None
    data: Optional[T]


def success_response(data, message: str = None, type: str = "success"):
    return ApiResponse(data=data, message=message, type=type)
