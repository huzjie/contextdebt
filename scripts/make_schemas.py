"""生成 schemas/*.json（JSON Schema 草案 2020-12）。"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "schemas")
os.makedirs(BASE, exist_ok=True)


def dump(name, data):
    with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)


SCHEMA = "https://json-schema.org/draft/2020-12/schema"

dump("skill.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/skill.json",
    "title": "Skill",
    "type": "object",
    "required": ["name", "version", "steps"],
    "properties": {
        "name": {"type": "string", "minLength": 1},
        "version": {"type": "string"},
        "summary": {"type": "string"},
        "skills": {"type": "array", "items": {"type": "string"}},
        "tags": {"type": "array", "items": {"type": "string"}},
        "steps": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["goto", "click", "fill", "press", "select",
                                 "check", "uncheck", "hover", "scroll", "waitFor",
                                 "extract", "assert", "snapshot", "restore",
                                 "screenshot"],
                    },
                    "target": {"type": "string"},
                    "value": {"type": "string"},
                    "assertion": {"type": "string"},
                    "expect": {"type": "string"},
                    "description": {"type": "string"},
                    "timeout_ms": {"type": "integer", "minimum": 0},
                    "destructive": {"type": "boolean"},
                    "selectors": {
                        "type": "array",
                        "items": {"oneOf": [
                            {"type": "string"},
                            {"type": "object",
                             "required": ["kind", "value"],
                             "properties": {
                                 "kind": {"type": "string",
                                          "enum": ["css", "role", "label", "text",
                                                   "testid", "nth"]},
                                 "value": {"type": "string"},
                                 "priority": {"type": "integer"},
                                 "name": {"type": "string"}}},
                        ]},
                    },
                },
            },
        },
    },
})

dump("step.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/step.json",
    "title": "Step",
    "type": "object",
    "required": ["action"],
    "properties": {
        "action": {"type": "string"},
        "target": {"type": "string"},
        "value": {"type": "string"},
        "assertion": {"type": "string"},
        "expect": {"type": "string"},
        "description": {"type": "string"},
        "timeout_ms": {"type": "integer", "minimum": 0},
        "destructive": {"type": "boolean"},
        "selectors": {"type": "array"},
    },
})

dump("selector.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/selector.json",
    "title": "Selector",
    "type": "object",
    "required": ["kind", "value"],
    "properties": {
        "kind": {"type": "string",
                 "enum": ["css", "role", "label", "text", "testid", "nth"]},
        "value": {"type": "string", "minLength": 1},
        "priority": {"type": "integer", "minimum": 0, "maximum": 100},
        "name": {"type": "string"},
    },
})

dump("policy.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/policy.json",
    "title": "Policy",
    "type": "object",
    "properties": {
        "allow_hosts": {"type": "array", "items": {"type": "string"}},
        "deny_hosts": {"type": "array", "items": {"type": "string"}},
        "block_actions": {"type": "array", "items": {"type": "string"}},
        "confirm_actions": {"type": "array", "items": {"type": "string"}},
        "confirm": {"type": "boolean"},
        "max_steps": {"type": "integer", "minimum": 1},
        "max_tokens": {"type": "integer", "minimum": 1},
        "block_on_poison": {"type": "boolean"},
        "fail_closed": {"type": "boolean"},
        "allow_schemes": {"type": "array", "items": {"type": "string"}},
    },
})

dump("verdict.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/verdict.json",
    "title": "Decision",
    "type": "object",
    "required": ["verdict", "allowed"],
    "properties": {
        "verdict": {"type": "string",
                    "enum": ["allow", "ask", "deny", "error"]},
        "allowed": {"type": "boolean"},
        "rule": {"type": "string"},
        "reasons": {"type": "array", "items": {"type": "string"}},
        "detail": {"type": "string"},
    },
})

dump("report.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/report.json",
    "title": "RunReport",
    "type": "object",
    "required": ["skill", "plan_digest", "ok", "steps"],
    "properties": {
        "skill": {"type": "string"},
        "plan_digest": {"type": "string"},
        "ok": {"type": "boolean"},
        "started_at": {"type": "number"},
        "finished_at": {"type": "number"},
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["sid", "action", "status"],
                "properties": {
                    "sid": {"type": "string"},
                    "action": {"type": "string"},
                    "status": {"type": "string",
                               "enum": ["ok", "blocked", "failed", "skipped"]},
                    "verdict": {"type": "string"},
                    "selector_used": {"type": "string"},
                    "detail": {"type": "string"},
                    "value": {"type": "string"},
                    "elapsed_ms": {"type": "integer"},
                },
            },
        },
    },
})

dump("ledger.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/ledger.json",
    "title": "LedgerEntry",
    "type": "object",
    "required": ["seq", "kind", "subject", "prev_hash", "entry_hash"],
    "properties": {
        "seq": {"type": "integer", "minimum": 0},
        "ts": {"type": "number"},
        "kind": {"type": "string"},
        "subject": {"type": "string"},
        "digest": {"type": "string"},
        "verdict": {"type": "string"},
        "tokens": {"type": "integer", "minimum": 0},
        "prev_hash": {"type": "string", "minLength": 64, "maxLength": 64},
        "entry_hash": {"type": "string", "minLength": 64, "maxLength": 64},
        "extra": {"type": ["object", "null"]},
    },
})

dump("site.json", {
    "$schema": SCHEMA,
    "$id": "https://contextdebt.dev/schemas/site.json",
    "title": "Site",
    "type": "object",
    "required": ["pages"],
    "properties": {
        "name": {"type": "string"},
        "pages": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["title"],
                "properties": {
                    "title": {"type": "string"},
                    "text": {"type": "string"},
                    "nodes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "tag": {"type": "string"},
                                "text": {"type": "string"},
                                "role": {"type": "string"},
                                "to": {"type": "string"},
                                "value": {"type": "string"},
                                "checked": {"type": "boolean"},
                                "attrs": {"type": "object"},
                                "sel": {"type": "array",
                                        "items": {"type": "string"}},
                            },
                        },
                    },
                },
            },
        },
    },
})

print("8 schemas written")
