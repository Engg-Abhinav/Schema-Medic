"""Deterministic sandbox runner and row-by-row Pydantic validator.

Executes generated `clean_data(df)` functions safely and validates every
resulting row against the target Pydantic schema.
"""
