# Arabic Invoice Check

A local structural and arithmetic check for an Egyptian (ETA) or Saudi (ZATCA) invoice: missing mandatory fields, VAT arithmetic, tax registration number shape, and the risk warnings that get invoices bounced.

Runs as a local MCP server. Python 3 standard library only. No upload, no API key, no telemetry, no network calls.

## What this is, and what it is not

**It is** a local analysis of one invoice you give it: does the invoice carry the fields the published rules ask for, do the numbers add up, does the tax number look like a tax number, and what usually gets an invoice sent back.

**It is not** a check against a tax registry. It does not confirm that a tax registration number exists, that it belongs to the company named on the invoice, or that the company is active. Nothing here queries ETA or ZATCA.

**It is not** an integration with either authority. The Egyptian ETA e-invoicing interface is built for registered taxpayers and needs an access token from a registered account; the public surface most people have is a receipt lookup on the e-invoice portal, not an open API. ZATCA's own tooling works on the invoice XML through its SDK. This plugin does none of that: it never signs, submits, clears or files anything, and it needs no credentials because it talks to no one.

A real integration with either authority is a separate piece of work that needs the taxpayer's own credentials and their approval. That is out of scope here on purpose.

## What it checks

- **Required fields** for the country and invoice type (standard or simplified).
- **Tax registration number shape**: Egypt 9 digits; Saudi Arabia 15 digits starting and ending with 3. Shape only, not existence.
- **Arithmetic**: line totals against the subtotal, tax against the stated rate, subtotal + tax against the total, to within 0.02.
- **Standard VAT rate**: 14% in Egypt, 15% in Saudi Arabia. A different rate is a warning, not an error, because zero-rated and exempt supplies exist.
- **Dates**: readable, and not in the future.
- **Risk warnings**: standard invoice with no buyer tax number, Saudi simplified invoice with no QR, missing seller address, negative quantities, currency that does not match the country.

## Rule sources

| Country | Authority | Source | Checked |
|---|---|---|---|
| EG | Egyptian Tax Authority (ETA) | https://www.eta.gov.eg/ and https://invoicing.eta.gov.eg/ | 2026-12-26 |
| SA | Zakat, Tax and Customs Authority (ZATCA) | https://www.zatca.gov.sa/en/E-Invoicing/Introduction/Pages/default.aspx (page last update 10 Aug 2026) | 2026-12-26 |

The rule set carries its own version, `2026-12-26`, and every result includes those sources and that date, so an answer never claims to be newer than the rules it was built from. Every result also says, in the output itself, what was not verified.

## Install

Any MCP client that speaks stdio:

```json
{"mcpServers": {"invoice": {"type": "stdio", "command": "python3", "args": ["<repo>/server/invoice_mcp.py"]}}}
```

As a plugin, `plugin.json`, `.grok-plugin/plugin.json` and `.cursor-plugin/plugin.json` are included.

## Tools

- `check_invoice` — invoice object, JSON string, or `.json` / `.csv` path in, findings out.
- `get_rules` — the rule set for one country with its sources.

## Test

```bash
python3 tests/test_client.py
```

Three samples, three different outcomes:

| Sample | What it is | Result |
|---|---|---|
| `tests/samples/eg_missing_fields.json` | Egyptian invoice with no invoice number, no buyer tax number, an 8-digit seller tax number | `errors` — 3 errors, 2 warnings |
| `tests/samples/sa_wrong_tax.json` | Saudi invoice charging 1,500 SAR tax where 15% of 12,000 is 1,800 | `errors` — `TAX_MISMATCH` |
| `tests/samples/eg_clean.json` | Egyptian invoice that adds up and carries every required field | `clean` — no errors, no warnings |

## Licence

MIT. `python3` must exist on the machine; on Windows that is usually `python`.
