from pydantic import BaseModel, Field, validator
from typing import List, Optional
from pydantic import field_validator
import re

class OcrRequest(BaseModel):
    request_id: str = Field(..., description="Unique identifier for the request")
    target_fields: List[str] = Field(
        default_factory=list,
        max_length=25,
        description="List of fields to extract from the document"
    )
    instructions: Optional[str] = None

    @field_validator("target_fields", mode="before")
    @classmethod
    def validate_target_fields(cls, v: List[str]) -> List[str]:
        if not isinstance(v, list):
            raise ValueError("target_fields must be a list of strings")
        
        pattern = re.compile(r"^[a-zA-Z0-9_]{1,40}$")
        for item in v:
            if not pattern.match(str(item)):
                raise ValueError(f"Invalid field name: {item}. Must match ^[a-zA-Z0-9_]{1,40}$")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "request_id": "req_123",
                "target_fields": ["invoice_number", "total_amount"]
            }
        }
