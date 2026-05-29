import json
import os
from pathlib import Path
from datetime import datetime

SCHEMAS_DIR = Path(__file__).parent.parent / "data" / "schemas"


def list_schemas() -> list[dict]:
    """Return all saved schemas as list of {name, path, created_at}."""
    schemas = []
    for f in SCHEMAS_DIR.glob("*.json"):
        try:
            with open(f, encoding="utf-8") as fp:
                data = json.load(fp)
            schemas.append({
                "name": data.get("name", f.stem),
                "path": str(f),
                "created_at": data.get("created_at", ""),
                "field_count": len(data.get("fields", [])),
            })
        except Exception:
            continue
    return schemas


def load_schema(schema_path: str) -> dict:
    with open(schema_path, encoding="utf-8") as f:
        return json.load(f)


def save_schema(schema: dict, schema_path: str | None = None) -> str:
    """Save schema to file. Returns the path saved."""
    if schema_path is None:
        safe_name = schema["name"].replace(" ", "_").replace("/", "-")
        schema_path = str(SCHEMAS_DIR / f"{safe_name}.json")

    schema["updated_at"] = datetime.now().isoformat()
    if "created_at" not in schema:
        schema["created_at"] = schema["updated_at"]

    os.makedirs(SCHEMAS_DIR, exist_ok=True)
    with open(schema_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    return schema_path


def add_field(schema: dict, field: dict) -> dict:
    """Add a new field to schema. field = {name, cell, description, unit}."""
    existing_names = {f["name"] for f in schema.get("fields", [])}
    if field["name"] not in existing_names:
        schema.setdefault("fields", []).append(field)
    return schema


def update_field(schema: dict, field_name: str, updates: dict) -> dict:
    """Update an existing field by name."""
    for f in schema.get("fields", []):
        if f["name"] == field_name:
            f.update(updates)
            break
    return schema


def delete_field(schema: dict, field_name: str) -> dict:
    schema["fields"] = [f for f in schema.get("fields", []) if f["name"] != field_name]
    return schema


def delete_schema(schema_path: str) -> None:
    os.remove(schema_path)
