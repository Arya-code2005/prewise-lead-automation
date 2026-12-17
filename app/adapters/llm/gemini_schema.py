"""Convert Qualification's Pydantic schema to Gemini's supported subset."""

from copy import deepcopy
from typing import Any


def to_gemini_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Inline local refs and convert nullable unions for Gemini REST."""
    definitions = schema.get("$defs", {})

    def convert(node: Any) -> Any:
        if isinstance(node, list):
            return [convert(item) for item in node]
        if not isinstance(node, dict):
            return node
        if node.get("type") == "null":
            return {"type": "null"}

        if "$ref" in node:
            ref = node["$ref"]
            prefix = "#/$defs/"
            if not ref.startswith(prefix) or ref[len(prefix) :] not in definitions:
                raise ValueError("Unsupported schema reference")
            resolved = convert(deepcopy(definitions[ref[len(prefix) :]]))
            return {
                **resolved,
                **{key: convert(value) for key, value in node.items() if key != "$ref"},
            }

        if node.get("title") == "Budget Amount":
            return {"type": ["string", "null"], "title": node["title"]}

        if "anyOf" in node:
            alternatives = [convert(item) for item in node["anyOf"]]
            null_members = [item for item in alternatives if item == {"type": "null"}]
            concrete = [item for item in alternatives if item != {"type": "null"}]
            if null_members and len(concrete) == 1:
                result = concrete[0]
                if "type" in result:
                    result["type"] = [result["type"], "null"]
                else:
                    raise ValueError("Nullable schema must have a concrete type")
                return {
                    **result,
                    **{key: convert(value) for key, value in node.items() if key != "anyOf"},
                }
            raise ValueError("Gemini schema does not support this union")

        result = {}
        for key, value in node.items():
            if key in {"$defs", "default"}:
                continue
            if key == "properties":
                result[key] = {name: convert(item) for name, item in value.items()}
            else:
                result[key] = convert(value)
        kind = result.get("type")
        if isinstance(kind, list):
            kind = next((value for value in kind if value != "null"), None)
        supported = {
            "object": {
                "type",
                "title",
                "description",
                "properties",
                "required",
                "additionalProperties",
            },
            "array": {
                "type",
                "title",
                "description",
                "items",
                "minItems",
                "maxItems",
                "prefixItems",
            },
            "string": {"type", "title", "description", "enum", "format"},
            "number": {"type", "title", "description", "enum", "minimum", "maximum"},
            "integer": {"type", "title", "description", "enum", "minimum", "maximum"},
            "boolean": {"type", "title", "description"},
        }.get(kind)
        if supported is None:
            raise ValueError("Unsupported Gemini schema type")
        return {key: value for key, value in result.items() if key in supported}

    converted = convert(schema)
    if converted.get("type") != "object":
        raise ValueError("Gemini response schema must have an object root")
    return converted
