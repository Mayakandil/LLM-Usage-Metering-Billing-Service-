from pydantic import BaseModel #enables automatic data validation
from typing import Literal # only accepts free or pro
from pydantic import Field


class CustomerCreate(BaseModel):
    name: str
    email: str
    plan: Literal["free", "pro"] = "free"

class UsageCreate(BaseModel):
    customer_id: int = Field(gt=0)
    event_id: str = Field(min_length=1)
    api_calls: int = Field(ge=0)
    ai_tokens: int = Field(ge=0)