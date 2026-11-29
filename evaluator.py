"""Deterministic sandbox runner and row-by-row Pydantic validator."""

import datetime
import math
import re
import traceback
from typing import Any

import pandas as pd
from pydantic import BaseModel, ValidationError

from schema import OrderRecord

ALLOWED_IMPORTS = {"pandas": pd, "re": re, "datetime": datetime, "math": math}


def _safe_import(name: str, globals=None, locals=None, fromlist=(), level=0):
    if name in ALLOWED_IMPORTS:
        return ALLOWED_IMPORTS[name]
    raise ImportError(f"Import of '{name}' is blocked in the SchemaMedic sandbox")


SAFE_BUILTINS: dict[str, Any] = {
    "__import__": _safe_import,
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "filter": filter, "float": float, "int": int,
    "isinstance": isinstance, "len": len, "list": list, "map": map,
    "max": max, "min": min, "range": range, "round": round, "set": set,
    "sorted": sorted, "str": str, "sum": sum, "tuple": tuple, "zip": zip,
    "Exception": Exception, "KeyError": KeyError, "TypeError": TypeError,
    "ValueError": ValueError,
}


def _strip_fences(code_str: str) -> str:
    text = code_str.strip()
    match = re.match(r"^```(?:[a-zA-Z0-9_+-]+)?\s*\n(.*?)\n?```$", text, re.DOTALL)
    return match.group(1).strip() if match else text


def _fail(errors: list[str], total: int = 0, valid: int = 0, df: pd.DataFrame | None = None) -> dict[str, Any]:
    rate = round((valid / total) * 100, 2) if total > 0 else 0.0
    return {"passed": False, "pass_rate": rate, "total_rows": total, "valid_rows": valid, "errors": errors[:5], "cleaned_df": df}


def evaluate_script(code_str: str, raw_df: pd.DataFrame, model_cls: type[BaseModel] = OrderRecord) -> dict[str, Any]:
    """Execute generated clean_data(df) safely and validate every row against model_cls."""
    namespace: dict[str, Any] = {"__builtins__": SAFE_BUILTINS, "pd": pd, "re": re, "datetime": datetime, "math": math}
    try:
        exec(_strip_fences(code_str), namespace)
        clean_fn = namespace.get("clean_data")
        if not callable(clean_fn):
            return _fail(["Generated code did not define a callable clean_data(df) function."])
        result_df = clean_fn(raw_df.copy())
    except Exception as exc:
        return _fail([f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}"])

    if not isinstance(result_df, pd.DataFrame) or result_df.empty:
        return _fail(["clean_data(df) must return a non-empty pandas DataFrame."])

    expected_cols = list(model_cls.model_fields)
    if set(result_df.columns) != set(expected_cols):
        return _fail([f"Column mismatch. Expected {expected_cols}, got {list(result_df.columns)}"], len(result_df), 0, result_df)

    valid_rows, errors = 0, []
    for idx, row in enumerate(result_df.to_dict(orient="records"), start=1):
        try:
            model_cls(**row)
            valid_rows += 1
        except ValidationError as exc:
            if len(errors) < 5:
                err = exc.errors()[0]
                col = err["loc"][0] if err.get("loc") else "row"
                errors.append(f"Row {idx}: {col}={row.get(col)!r} -> {err['msg']}")

    total_rows = len(result_df)
    if valid_rows == total_rows:
        return {"passed": True, "pass_rate": 100.0, "total_rows": total_rows, "valid_rows": valid_rows, "errors": [], "cleaned_df": result_df}
    return _fail(errors, total_rows, valid_rows, result_df)
