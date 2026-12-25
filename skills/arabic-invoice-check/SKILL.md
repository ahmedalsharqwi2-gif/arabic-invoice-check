---
name: arabic-invoice-check
description: Check an Egyptian (ETA) or Saudi (ZATCA) invoice before it goes to a client or an accountant - missing mandatory fields, tax arithmetic, tax registration numbers, and risk warnings. Use when someone asks to review, check, audit or sanity-check an Arabic invoice, فاتورة, or a VAT/tax calculation for Egypt or Saudi Arabia.
---

# Arabic invoice check

Use the `check_invoice` tool from the `invoice` MCP server.

## When to use it

- Someone pastes an invoice or points at a `.json` / `.csv` invoice and asks whether it is correct.
- Someone asks whether the VAT on an Egyptian or Saudi invoice is right.
- Someone wants to know what is missing before sending an invoice to a client or an accountant.

## How to call it

Pass `invoice` as an object, a JSON string, or a file path. The invoice looks like this:

```json
{
  "country": "EG",
  "invoice_type": "standard",
  "invoice_number": "EG-2026-1187",
  "issue_date": "2026-12-22",
  "currency": "EGP",
  "seller": {"name": "...", "tax_registration_number": "214875369", "address": "..."},
  "buyer":  {"name": "...", "tax_registration_number": "587412963", "address": "..."},
  "lines": [{"description": "...", "quantity": 3, "unit_price": 18500, "tax_rate": 14}],
  "totals": {"subtotal": 81000, "tax": 11340, "total": 92340}
}
```

`country` is `EG` (Egypt) or `SA` (Saudi Arabia). `invoice_type` is `standard` or `simplified`.
A `.csv` file is read as line items only, so ask for the header fields separately when you use one.

## What it returns

`status` is `clean`, `warnings` or `errors`. Each finding has a `code`, a `severity`, an English and an Arabic message, and the field it concerns. The result also carries the computed subtotal, tax and total, the official rule source with the date it was checked, and a disclaimer.

## What to say to the person

- Report the findings in their language, most severe first.
- Name the authority and the rule source with its date, and say the rules are the ones published as of that date.
- Always say the final review belongs to an accountant. This tool does not file, does not submit to ETA or ZATCA, and does not replace a tax adviser.
- Never say an invoice has been accepted, approved or filed by a tax authority.

## Limits worth stating plainly

- It is a **local structural and arithmetic check**, not a tax-registry lookup. It never confirms that a tax number exists or belongs to the company named on the invoice.
- It is **not an integration with ETA or ZATCA**. The Egyptian e-invoicing interface needs an access token from a registered taxpayer account, and ZATCA's tooling works on the invoice XML; a real integration is separate work that needs the taxpayer's own credentials.
- It checks shape and arithmetic, not legal substance: exemptions, withholding, and the treatment of specific goods are the accountant's call.
- It does not read PDF or image invoices; ask for the JSON, or the values as text.
