"""Check a tool call's arguments against a small part of JSON Schema."""

JSON_TYPES = {"string": str, "integer": int, "number": (int, float),
              "boolean": bool, "object": dict, "array": list}


def type_ok(value, json_type):
    if json_type in ("integer", "number") and isinstance(value, bool):
        return False                   # in Python, True counts as an int: refuse it
    expected = JSON_TYPES.get(json_type)
    if expected is None:
        return True                    # a type our small checker doesn't know: allow it
    return isinstance(value, expected)


def validate(args, schema):
    """Return a list of problems. An empty list means the arguments are fine."""
    if not isinstance(args, dict):
        return ["the arguments must be a JSON object, like {\"path\": \"shop/refunds.py\"}"]
    problems = []
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in args:
            problems.append(f"missing required field '{name}'")
    for name, value in args.items():
        if name not in properties:
            if schema.get("additionalProperties") is False:
                problems.append(f"unknown field '{name}'")
            continue
        json_type = properties[name].get("type")
        if json_type and not type_ok(value, json_type):
            problems.append(f"field '{name}' must be of type {json_type}")
    return problems
