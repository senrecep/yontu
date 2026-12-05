"""A small JSON Schema checker for the contracts in this folder. Standard library only.

It knows the subset the contracts use: type (a name or a list of names), required,
properties, additionalProperties (true, false or a schema), items, enum and a local
$ref of the form "#/$defs/NAME". Anything else in a schema is an error, so a contract
cannot rely on a keyword this checker would silently skip.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = {"$schema", "$id", "$defs", "$ref", "title", "description", "type", "required",
         "properties", "additionalProperties", "items", "enum"}
TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def load(name):
    """A schema from this folder by file name."""
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)


def check_keywords(schema, path="$"):
    """Raise ValueError for a keyword, type name or $ref this checker does not handle,
    anywhere in the schema, not only where a value happens to reach."""
    unknown = set(schema) - KNOWN
    if unknown:
        raise ValueError("%s: unsupported schema keywords: %s" % (path, ", ".join(sorted(unknown))))
    if "$ref" in schema and set(schema) - {"$ref", "$schema", "$id", "$defs", "title", "description"}:
        raise ValueError("%s: keywords beside $ref are not supported" % path)
    names = schema.get("type", [])
    bad = [n for n in (names if isinstance(names, list) else [names]) if n not in TYPES]
    if bad:
        raise ValueError("%s: unknown type %s" % (path, ", ".join(bad)))
    subs = [("properties." + k, v) for k, v in schema.get("properties", {}).items()]
    subs += [("$defs." + k, v) for k, v in schema.get("$defs", {}).items()]
    subs += [(k, schema[k]) for k in ("items", "additionalProperties") if isinstance(schema.get(k), dict)]
    for where, sub in subs:
        check_keywords(sub, path + "." + where)


def validate(value, schema, root=None, path="$"):
    """Errors as 'path: reason' strings; an empty list means the value conforms."""
    if root is None:
        check_keywords(schema)
        root = schema
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/") or ref[len("#/$defs/"):] not in root.get("$defs", {}):
            raise ValueError("%s: unresolved $ref %s" % (path, ref))
        return validate(value, root["$defs"][ref[len("#/$defs/"):]], root, path)
    errors = []
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(TYPES[n](value) for n in names):
            return ["%s: expected %s" % (path, " or ".join(names))]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r is not one of %s" % (path, value, schema["enum"]))
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing %s" % (path, key))
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                errors += validate(item, props[key], root, "%s.%s" % (path, key))
            elif extra is False:
                errors.append("%s: unexpected %s" % (path, key))
            elif isinstance(extra, dict):
                errors += validate(item, extra, root, "%s.%s" % (path, key))
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += validate(item, schema["items"], root, "%s[%d]" % (path, i))
    return errors
