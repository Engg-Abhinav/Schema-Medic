"""Target Pydantic schema definitions and dynamic schema builder for SchemaMedic."""

import json
import math
import re
from datetime import date, datetime
from typing import Any, Literal

import pandas as pd
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    StrictStr,
    create_model,
    field_validator,
)

EMAIL_REGEX = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
ISO_DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_STRING_REGEX = re.compile(
    r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})(\s+\d{1,2}:\d{2}(:\d{2})?)?$"
)
SUPPORTED_TYPES = ("str", "int", "float", "date", "email", "category")
CATEGORY_HINTS = {"status", "category", "tier", "plan", "role", "region", "country", "currency", "priority", "state", "segment", "channel"}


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


def get_default_schema_rows() -> list[dict[str, Any]]:
    """Return the default OrderRecord fields as editable schema row dictionaries."""
    return [
        {"column": "order_id", "type": "str", "required": True, "positive_only": False, "allowed_values": ""},
        {"column": "customer_email", "type": "email", "required": True, "positive_only": False, "allowed_values": ""},
        {"column": "order_date", "type": "date", "required": True, "positive_only": False, "allowed_values": ""},
        {"column": "amount_usd", "type": "float", "required": True, "positive_only": True, "allowed_values": ""},
        {"column": "status", "type": "category", "required": True, "positive_only": False, "allowed_values": "pending, completed, cancelled, refunded"},
    ]


def _is_missing_value(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if value is pd.NA or value is pd.NaT:
        return True
    return isinstance(value, str) and value.strip() == ""


def _is_date_string(text: str) -> bool:
    if not DATE_STRING_REGEX.match(text):
        return False
    return pd.notna(pd.to_datetime(text, errors="coerce"))


def infer_schema_from_df(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Inspect a previously working DataFrame and infer dynamic schema row definitions."""
    rows: list[dict[str, Any]] = []
    total_rows = len(df)

    for col in df.columns:
        series = df[col]
        non_empty = [v for v in series.tolist() if not _is_missing_value(v)]
        required = total_rows == 0 or len(non_empty) == total_rows
        col_type, positive_only, allowed_values = "str", False, ""

        if non_empty:
            is_bool_col = pd.api.types.is_bool_dtype(series) or all(isinstance(v, bool) for v in non_empty)
            if is_bool_col:
                col_type = "category"
                allowed_values = ", ".join(dict.fromkeys(str(v) for v in non_empty))
            elif pd.api.types.is_integer_dtype(series) or all(isinstance(v, int) and not isinstance(v, bool) for v in non_empty):
                col_type = "int"
                positive_only = all(v > 0 for v in non_empty)
            elif pd.api.types.is_float_dtype(series) or all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in non_empty):
                col_type = "float"
                positive_only = all(v > 0 for v in non_empty)
            elif pd.api.types.is_datetime64_any_dtype(series) or all(isinstance(v, (date, datetime)) for v in non_empty):
                col_type = "date"
            else:
                strs = [str(v).strip() for v in non_empty]
                if all(EMAIL_REGEX.match(s.lower()) for s in strs):
                    col_type = "email"
                elif all(_is_date_string(s) for s in strs):
                    col_type = "date"
                else:
                    unique_vals = list(dict.fromkeys(strs))
                    nunique = len(unique_vals)
                    max_len = max(len(s) for s in strs)
                    looks_like_cat = (
                        max_len <= 50
                        and nunique <= 12
                        and len(strs) >= 2
                        and (
                            (nunique < len(strs) and (nunique / len(strs) <= 0.75 or len(strs) <= 6))
                            or str(col).strip().lower() in CATEGORY_HINTS
                        )
                    )
                    if looks_like_cat:
                        col_type = "category"
                        allowed_values = ", ".join(unique_vals)

        rows.append({
            "column": str(col).strip(),
            "type": col_type,
            "required": required,
            "positive_only": positive_only,
            "allowed_values": allowed_values,
        })
    return rows


def _make_pre_validator(col_name: str, col_type: str, required: bool):
    def _pre_validate(cls, value: Any) -> Any:
        if not required and (value is None or (isinstance(value, float) and math.isnan(value)) or value is pd.NA or value is pd.NaT):
            return None
        if col_type == "date":
            if isinstance(value, date) and not isinstance(value, datetime):
                return value
            if isinstance(value, str) and ISO_DATE_REGEX.match(value):
                return date.fromisoformat(value)
            raise ValueError(f"{col_name} must be an ISO date (YYYY-MM-DD)")
        return value

    return field_validator(col_name, mode="before")(_pre_validate)


def _make_post_validator(col_name: str, col_type: str, required: bool):
    def _post_validate(cls, value: Any) -> Any:
        if value is None:
            return None
        if col_type == "email":
            if value != value.strip() or value != value.lower() or not EMAIL_REGEX.match(value):
                raise ValueError(f"{col_name} must be a valid, trimmed, lowercase email")
        elif col_type in {"str", "category"}:
            if value != value.strip() or (required and not value):
                raise ValueError(f"{col_name} must be a non-empty trimmed string")
        return value

    return field_validator(col_name, mode="after")(_post_validate)


def build_dynamic_model(schema_rows: list[dict[str, Any]]) -> type[BaseModel]:
    """Build a strict Pydantic v2 BaseModel dynamically from schema row dictionaries."""
    if not schema_rows:
        raise ValueError("Schema must contain at least one column.")

    fields: dict[str, tuple[Any, Any]] = {}
    validators: dict[str, Any] = {}
    seen: set[str] = set()

    for row in schema_rows:
        col = str(row.get("column", "")).strip()
        if not col:
            raise ValueError("Every schema row must specify a non-empty column name.")
        if col in seen:
            raise ValueError(f"Duplicate column name in schema: '{col}'.")
        seen.add(col)

        col_type = str(row.get("type", "str")).strip().lower()
        if col_type not in SUPPORTED_TYPES:
            raise ValueError(f"Unsupported type '{col_type}' for column '{col}'. Supported: {SUPPORTED_TYPES}")

        required = bool(row.get("required", True))
        positive_only = bool(row.get("positive_only", False))
        allowed_raw = str(row.get("allowed_values") or "").strip()
        allowed_list = [v.strip() for v in allowed_raw.split(",") if v.strip()]

        if col_type in {"str", "email"}:
            base_type: Any = StrictStr
        elif col_type == "date":
            base_type = date
        elif col_type == "int":
            base_type = StrictInt
        elif col_type == "float":
            base_type = StrictFloat | StrictInt
        else:  # category
            base_type = Literal[tuple(allowed_list)] if allowed_list else StrictStr

        annotation = base_type if required else (base_type | None)
        field_kwargs: dict[str, Any] = {}
        if not required:
            field_kwargs["default"] = None
        if positive_only and col_type in {"int", "float"}:
            field_kwargs["gt"] = 0

        fields[col] = (annotation, Field(**field_kwargs) if not required or field_kwargs else Field(...))
        validators[f"_pre_{col}"] = _make_pre_validator(col, col_type, required)
        if col_type in {"str", "email", "category"}:
            validators[f"_post_{col}"] = _make_post_validator(col, col_type, required)

    return create_model(
        "DynamicRecord",
        __config__=ConfigDict(extra="forbid", allow_inf_nan=False),
        __validators__=validators,
        **fields,
    )


def build_schema_description(schema_rows: list[dict[str, Any]], pipeline_notes: str = "") -> str:
    """Generate a clear Target Schema contract string (plus optional pipeline notes) for LLM prompts."""
    model_cls = build_dynamic_model(schema_rows)
    lines = ["Target Pydantic Model: DynamicRecord (extra columns forbidden)"]
    for row in schema_rows:
        col = str(row["column"]).strip()
        col_type = str(row.get("type", "str")).strip().lower()
        req = "required" if row.get("required", True) else "optional (nullable)"
        extras: list[str] = [req]
        if col_type == "email":
            extras.append("valid, trimmed, lowercase email")
        elif col_type == "date":
            extras.append("ISO date YYYY-MM-DD (datetime.date object or 'YYYY-MM-DD' str)")
        elif col_type in {"int", "float"}:
            if row.get("positive_only"):
                extras.append("must be > 0")
            extras.append("no currency symbols/commas")
        elif col_type == "str":
            extras.append("trimmed non-empty string")
        elif col_type == "category":
            allowed = [v.strip() for v in str(row.get("allowed_values") or "").split(",") if v.strip()]
            if allowed:
                extras.append(f"exact one of {allowed}")
            else:
                extras.append("trimmed string")
        lines.append(f"- {col} ({col_type}): {', '.join(extras)}")

    notes = pipeline_notes.strip()
    if notes:
        lines.append(f"\nPipeline Notes / Custom Instructions:\n{notes}")

    lines.append(f"\nJSON Schema:\n{json.dumps(model_cls.model_json_schema(), indent=2)}")
    return "\n".join(lines)
