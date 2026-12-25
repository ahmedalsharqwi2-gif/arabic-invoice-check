#!/usr/bin/env python3
"""Speak real MCP to the server and check the three sample invoices.

Usage: python3 tests/test_client.py [sample ...]
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "server", "invoice_mcp.py")


def session(calls):
    proc = subprocess.Popen([sys.executable, SERVER], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True)
    out = []
    payloads = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}]
    payloads += [{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}]
    for i, (name, args) in enumerate(calls, 10):
        payloads.append({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                         "params": {"name": name, "arguments": args}})
    for p in payloads:
        proc.stdin.write(json.dumps(p) + "\n")
    proc.stdin.close()
    for line in proc.stdout:
        line = line.strip()
        if line:
            out.append(json.loads(line))
    proc.wait()
    return out


def main():
    samples = sys.argv[1:] or [
        os.path.join(ROOT, "tests", "samples", "eg_missing_fields.json"),
        os.path.join(ROOT, "tests", "samples", "sa_wrong_tax.json"),
        os.path.join(ROOT, "tests", "samples", "eg_clean.json"),
    ]
    calls = [("check_invoice", {"invoice": s}) for s in samples]
    calls.append(("get_rules", {"country": "EG"}))
    out = session(calls)
    print("server:", out[0]["result"]["serverInfo"])
    print("tools:", [t["name"] for t in out[1]["result"]["tools"]])
    for resp in out[2:]:
        res = json.loads(resp["result"]["content"][0]["text"])
        if "findings" not in res:
            print("rules:", res.get("authority_en"), res.get("rules_version"))
            continue
        print("\n---", res["country"], res["invoice_type"], "->", res["status"].upper(),
              "| errors:", res["error_count"], "warnings:", res["warning_count"])
        print("   missing:", res["missing_required_fields"])
        print("   computed:", res["computed"])
        for f in res["findings"]:
            print("   ", f["severity"].upper(), f["code"], "-", f["message_en"])
        print("   source:", res["rules"]["sources"][0]["url"])


if __name__ == "__main__":
    main()
