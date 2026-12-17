import re
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_FIELD_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{1,40}$")
_REQUEST_ID_PATTERN = r"^[a-zA-Z0-9_.:-]{1,128}$"


class OcrRequest(BaseModel):
    request_id: str = Field(
        ...,
        description="Unique identifier for the request",
        pattern=_REQUEST_ID_PATTERN,
    )
    target_fields: List[str] = Field(
        default_factory=list,
        max_length=25,
        description="List of fields to extract from the document",
    )
    instructions: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Optional extra instructions for the model",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "request_id": "req_123",
                "target_fields": ["invoice_number", "total_amount"],
                "instructions": "Amounts are in USD",
            }
        }
    )

    @field_validator("target_fields")
    @classmethod
    def validate_target_fields(cls, value: List[str]) -> List[str]:
        seen = set()
        cleaned: List[str] = []
        for item in value:
            if not isinstance(item, str) or not _FIELD_NAME_PATTERN.match(item):
                raise ValueError(
                    f"Invalid field name: {item!r}. Must match ^[a-zA-Z0-9_]{{1,40}}$"
                )
            if item not in seen:
                seen.add(item)
                cleaned.append(item)
        return cleaned
