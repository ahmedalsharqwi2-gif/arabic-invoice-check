#!/usr/bin/env python3
"""MCP server (JSON-RPC 2.0 over stdio) for arabic-invoice-check.

Tools:
  check_invoice  - check an Egyptian or Saudi invoice for missing fields, tax arithmetic,
                   seller/buyer identifiers and risk warnings.
  get_rules      - return the rule set and its official sources for one country.

No network, no upload, no API key, standard library only.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from checker import check  # noqa: E402
from rules import RULES, RULES_VERSION, DISCLAIMER_AR, DISCLAIMER_EN  # noqa: E402

SERVER_INFO = {"name": "arabic-invoice-check", "version": "1.0.0"}

TOOLS = [
    {
        "name": "check_invoice",
        "description": (
            "Local structural and arithmetic check of one Arabic invoice for Egypt (ETA) or Saudi Arabia "
            "(ZATCA): missing mandatory fields, VAT arithmetic, tax registration number shape, and risk "
            "warnings. Accepts an invoice object, a JSON string, or a path to a .json or .csv invoice. "
            "Returns findings, computed totals, the official rule source with its date, an explicit list of "
            "what was not verified, and a disclaimer that final review belongs to an accountant. It does not "
            "check any tax registry, does not query ETA or ZATCA, and never files, signs or submits anything."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "invoice": {
                    "type": ["object", "string"],
                    "description": "Invoice object, JSON string, or path to a .json/.csv invoice file.",
                },
                "country": {"type": "string", "enum": ["EG", "SA"], "description": "Used when the invoice has no country field."},
            },
            "required": ["invoice"],
        },
    },
    {
        "name": "get_rules",
        "description": (
            "Return the invoice rule set for Egypt (EG) or Saudi Arabia (SA): required fields, standard VAT "
            "rate, tax registration number shape, and the official sources with the date they were checked."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"country": {"type": "string", "enum": ["EG", "SA"]}},
            "required": ["country"],
        },
    },
]


def _text(payload):
    return [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}]


def call_tool(name, args):
    if name == "check_invoice":
        inv = args.get("invoice")
        if isinstance(inv, dict) and not inv.get("country") and args.get("country"):
            inv = dict(inv, country=args["country"])
        if isinstance(inv, str) and args.get("country"):
            try:
                parsed = json.loads(inv)
                if isinstance(parsed, dict) and not parsed.get("country"):
                    inv = json.dumps(dict(parsed, country=args["country"]))
            except Exception:
                pass
        try:
            return _text(check(inv))
        except FileNotFoundError as e:
            return _text({"ok": False, "error": "FILE_NOT_FOUND", "path": str(e),
                          "message_en": "The invoice file was not found.",
                          "message_ar": "ملف الفاتورة مش موجود."})
        except ValueError as e:
            return _text({"ok": False, "error": str(e),
                          "message_en": "Pass an invoice object, a JSON string, or a .json/.csv path.",
                          "message_ar": "ابعت الفاتورة كـobject أو JSON أو مسار ملف .json/.csv."})
    if name == "get_rules":
        c = (args.get("country") or "").upper()
        if c not in RULES:
            return _text({"ok": False, "error": "UNKNOWN_COUNTRY"})
        r = dict(RULES[c])
        r.update({"ok": True, "country": c, "rules_version": RULES_VERSION,
                  "disclaimer_ar": DISCLAIMER_AR, "disclaimer_en": DISCLAIMER_EN})
        return _text(r)
    raise KeyError(name)


def handle(req):
    method = req.get("method")
    rid = req.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        }}
    if method in ("notifications/initialized", "initialized"):
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            content = call_tool(name, args)
        except KeyError:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"Unknown tool: {name}"}}
        return {"jsonrpc": "2.0", "id": rid, "result": {"content": content, "isError": False}}
    if method in ("ping",):
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                         "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
