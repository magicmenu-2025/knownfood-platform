"""Validate a JSON payload against its canonical Draft 2020-12 schema."""

import json
from functools import cache
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from pydantic import BaseModel

_CONTRACTS = frozenset({
    "knownfood/product", "knownfood/offer", "knownfood/traceability", "librekitchen/persona",
    "librekitchen/diet", "librekitchen/dag", "librekitchen/ops",
})


@cache
def schema_validator(contract: str) -> Draft202012Validator:
    """Return the reusable format-checking validator for a v1 contract."""
    if contract not in _CONTRACTS:
        raise KeyError(f"Unknown v1 contract {contract!r}")
    name = f"{contract}.v1.json"
    resource = files("openfood_schemas").joinpath("_contracts", *name.split("/"))
    if resource.is_file():
        source = resource.read_text(encoding="utf-8")
    else:
        source = (Path(__file__).resolve().parents[3] / "schemas" / name).read_text(encoding="utf-8")
    return Draft202012Validator(json.loads(source), format_checker=Draft202012Validator.FORMAT_CHECKER)


def validate_payload(contract: str, payload: object) -> None:
    """Raise jsonschema.ValidationError if the supplied wire payload is invalid."""
    schema_validator(contract).validate(payload)


def validate_model_input(contract: str, value: object) -> object:
    """Keep the generated root models subject to JSON Schema conditionals and formats."""
    payload = value
    if isinstance(value, BaseModel):
        payload = value.model_dump(mode="json", by_alias=True, exclude_unset=True)
    try:
        validate_payload(contract, payload)
    except ValidationError as error:
        raise ValueError(f"{error.json_path}: {error.message}") from error
    return payload
