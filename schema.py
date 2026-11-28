"""Target Pydantic schema definitions for SchemaMedic."""

import json
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr, field_validator

EMAIL_REGEX = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


class OrderRecord(BaseModel):
    """Strict E-Commerce order contract that every cleaned CSV row must satisfy."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    order_id: StrictStr = Field(..., min_length=1, description="Non-empty, trimmed order ID.")
    customer_email: StrictStr = Field(..., description="Valid, trimmed, lowercase email address.")
    order_date: date = Field(..., description="Standardized ISO date (YYYY-MM-DD).")
    amount_usd: StrictFloat | StrictInt = Field(..., gt=0, description="Positive USD amount (> 0).")
    status: Literal["pending", "completed", "cancelled", "refunded"]

    @field_validator("order_id")
    @classmethod
    def validate_trimmed_id(cls, value: str) -> str:
        if not value or value != value.strip():
            raise ValueError("order_id must be non-empty with no leading/trailing whitespace")
        return value

    @field_validator("customer_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if value != value.strip() or value != value.lower() or not EMAIL_REGEX.match(value):
            raise ValueError("customer_email must be a valid, trimmed, lowercase email")
        return value


def get_schema_description() -> str:
    """Return formatted target schema rules and JSON schema for LLM prompts."""
    rules = (
        "Target Pydantic Model: OrderRecord (extra columns forbidden)\n"
        "- order_id (str): non-empty, trimmed string\n"
        "- customer_email (str): valid, trimmed, lowercase email\n"
        "- order_date (datetime.date): ISO date YYYY-MM-DD (datetime.date object or 'YYYY-MM-DD' str)\n"
        "- amount_usd (float): positive numeric float/int > 0 (no currency symbols/commas)\n"
        "- status (str): exact lowercase one of ['pending', 'completed', 'cancelled', 'refunded']"
    )
    return f"{rules}\n\nJSON Schema:\n{json.dumps(OrderRecord.model_json_schema(), indent=2)}"
