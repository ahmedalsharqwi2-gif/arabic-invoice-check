"""Invoice checks for Egypt (ETA) and Saudi Arabia (ZATCA).

Pure standard library. No network, no upload, no API key.
"""
import csv
import json
import os
import re
from datetime import date, datetime

from rules import RULES, RULES_VERSION, DISCLAIMER_AR, DISCLAIMER_EN

TOL = 0.02


def _get(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    # Arabic-Indic digits and Arabic decimal separator
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
    s = s.translate(table).replace(",", "").replace(" ", "")
    s = re.sub(r"[^\d.\-]", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def load_invoice(data):
    """Accept a dict, a JSON string, a .json file path, or a flat .csv file path."""
    if isinstance(data, dict):
        return data, None
    if not isinstance(data, str):
        raise ValueError("INVOICE_INPUT_TYPE")
    s = data.strip()
    if s.startswith("{"):
        return json.loads(s), None
    if not os.path.exists(s):
        raise FileNotFoundError(s)
    if s.lower().endswith(".json"):
        with open(s, encoding="utf-8") as f:
            return json.load(f), None
    if s.lower().endswith(".csv"):
        with open(s, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        lines = []
        for r in rows:
            low = { (k or "").strip().lower(): v for k, v in r.items() }
            lines.append({
                "description": low.get("description") or low.get("item") or low.get("الصنف") or "",
                "quantity": low.get("quantity") or low.get("qty") or low.get("الكمية"),
                "unit_price": low.get("unit_price") or low.get("price") or low.get("السعر"),
                "tax_rate": low.get("tax_rate") or low.get("vat") or low.get("الضريبة"),
            })
        return {"country": None, "lines": lines}, None
    raise ValueError("UNSUPPORTED_FILE_TYPE")


def _finding(code, severity, ar, en, field=None):
    return {"code": code, "severity": severity, "field": field, "message_ar": ar, "message_en": en}


def check(data):
    invoice, _ = load_invoice(data)
    country = (invoice.get("country") or "").upper()
    if country not in RULES:
        return {
            "ok": False,
            "error": "UNKNOWN_COUNTRY",
            "message_en": "Set country to EG (Egypt) or SA (Saudi Arabia). The rules differ between the two.",
            "message_ar": "حدد الدولة EG (مصر) أو SA (السعودية). القواعد مختلفة بين الاتنين.",
        }
    rules = RULES[country]
    findings = []
    invoice_type = (invoice.get("invoice_type") or "standard").lower()
    if invoice_type not in ("standard", "simplified"):
        findings.append(_finding("BAD_INVOICE_TYPE", "error",
                                 "نوع الفاتورة لازم يكون standard أو simplified.",
                                 "invoice_type must be standard or simplified.", "invoice_type"))
        invoice_type = "standard"

    required = list(rules["required_fields"])
    if invoice_type == "standard":
        required += rules["required_for_standard"]

    missing = []
    for field in required:
        v = _get(invoice, field)
        if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, list) and not v):
            missing.append(field)
            findings.append(_finding("MISSING_REQUIRED", "error",
                                     f"الحقل المطلوب ناقص: {field}",
                                     f"Required field is missing: {field}", field))

    # tax registration numbers
    for side in ("seller", "buyer"):
        trn = _get(invoice, f"{side}.tax_registration_number")
        if trn is None:
            continue
        s = re.sub(r"\D", "", str(trn))
        if not re.match(rules["tax_id_pattern"], s):
            findings.append(_finding("BAD_TAX_NUMBER", "error",
                                     f"{rules['tax_id_name_ar']} لـ{side} شكله غير صحيح. {rules['tax_id_hint_ar']}",
                                     f"The {rules['tax_id_name_en']} for the {side} has the wrong shape. {rules['tax_id_hint_en']}",
                                     f"{side}.tax_registration_number"))

    # dates
    issue = invoice.get("issue_date")
    if issue:
        d = None
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                d = datetime.strptime(str(issue).strip(), fmt).date()
                break
            except ValueError:
                continue
        if d is None:
            findings.append(_finding("BAD_DATE", "error",
                                     "تاريخ الإصدار غير مقروء. استخدم YYYY-MM-DD.",
                                     "The issue date is not readable. Use YYYY-MM-DD.", "issue_date"))
        else:
            if d > date.today():
                findings.append(_finding("FUTURE_DATE", "warning",
                                         "تاريخ الإصدار في المستقبل.",
                                         "The issue date is in the future.", "issue_date"))

    # lines and arithmetic
    lines = invoice.get("lines") or []
    if lines and not isinstance(lines, list):
        findings.append(_finding("BAD_LINES", "error",
                                 "البنود لازم تكون قائمة.",
                                 "lines must be a list.", "lines"))
        lines = []

    computed_subtotal = 0.0
    computed_tax = 0.0
    subtotal_known = True
    tax_known = True
    for i, ln in enumerate(lines, 1):
        if not isinstance(ln, dict):
            continue
        qty = _num(ln.get("quantity"))
        price = _num(ln.get("unit_price"))
        rate = _num(ln.get("tax_rate"))
        if rate is not None and rate > 1:
            rate = rate / 100.0
        if qty is None or price is None:
            subtotal_known = False
            findings.append(_finding("LINE_INCOMPLETE", "warning",
                                     f"البند {i}: الكمية أو السعر غير مقروء، الحساب اتم على الباقي فقط.",
                                     f"Line {i}: quantity or unit price is not readable; the totals check skipped it.",
                                     f"lines[{i-1}]"))
            continue
        line_total = qty * price
        computed_subtotal += line_total
        if rate is None:
            tax_known = False
        else:
            computed_tax += line_total * rate
            if abs(rate - rules["standard_vat_rate"]) > 1e-9:
                findings.append(_finding("NON_STANDARD_RATE", "warning",
                                         f"البند {i}: نسبة الضريبة {rate:.0%} مش النسبة القياسية {rules['standard_vat_rate']:.0%}. لو فيه إعفاء لازم يتكتب سببه.",
                                         f"Line {i}: tax rate {rate:.0%} is not the standard {rules['standard_vat_rate']:.0%}. If it is exempt or zero-rated, state the reason.",
                                         f"lines[{i-1}].tax_rate"))
        if qty is not None and qty < 0:
            findings.append(_finding("NEGATIVE_QTY", "error",
                                     f"البند {i}: كمية سالبة.",
                                     f"Line {i}: negative quantity.", f"lines[{i-1}].quantity"))

    totals = invoice.get("totals") or {}
    sub = _num(totals.get("subtotal"))
    tax = _num(totals.get("tax"))
    total = _num(totals.get("total"))

    if sub is not None and subtotal_known and lines:
        if abs(sub - computed_subtotal) > TOL:
            findings.append(_finding("SUBTOTAL_MISMATCH", "error",
                                     f"مجموع البنود {computed_subtotal:,.2f} مش مطابق للمجموع قبل الضريبة {sub:,.2f}.",
                                     f"The lines add up to {computed_subtotal:,.2f}, but the subtotal says {sub:,.2f}.",
                                     "totals.subtotal"))
    if tax is not None and tax_known and lines:
        if abs(tax - computed_tax) > TOL:
            findings.append(_finding("TAX_MISMATCH", "error",
                                     f"الضريبة المحسوبة من البنود {computed_tax:,.2f} مش مطابقة للضريبة المكتوبة {tax:,.2f}.",
                                     f"Tax computed from the lines is {computed_tax:,.2f}, but the invoice says {tax:,.2f}.",
                                     "totals.tax"))
    if sub is not None and tax is not None and total is not None:
        if abs((sub + tax) - total) > TOL:
            findings.append(_finding("TOTAL_MISMATCH", "error",
                                     f"المجموع قبل الضريبة + الضريبة = {sub + tax:,.2f}، مش {total:,.2f}.",
                                     f"Subtotal plus tax is {sub + tax:,.2f}, not {total:,.2f}.",
                                     "totals.total"))

    # currency
    cur = (invoice.get("currency") or "").upper()
    if cur and cur != rules["currency"]:
        findings.append(_finding("CURRENCY_MISMATCH", "warning",
                                 f"العملة {cur} مش {rules['currency']}.",
                                 f"Currency {cur} is not {rules['currency']}.", "currency"))

    # risk warnings
    if invoice_type == "standard" and not _get(invoice, "buyer.tax_registration_number"):
        findings.append(_finding("B2B_NO_BUYER_ID", "warning",
                                 "فاتورة قياسية بدون رقم ضريبي للمشتري — دي أشهر نقطة بتترفض في المراجعة.",
                                 "A standard invoice without the buyer's tax number is one of the most common review rejections.",
                                 "buyer.tax_registration_number"))
    if country == "SA" and invoice_type == "simplified" and not invoice.get("qr"):
        findings.append(_finding("SIMPLIFIED_NO_QR", "warning",
                                 "فاتورة مبسطة سعودية من غير QR. الـQR مطلوب في الفاتورة المبسطة.",
                                 "A Saudi simplified invoice without a QR code. The QR is required on simplified invoices.",
                                 "qr"))
    if not _get(invoice, "seller.address"):
        findings.append(_finding("NO_SELLER_ADDRESS", "warning",
                                 "عنوان البائع مش مكتوب.",
                                 "The seller address is not stated.", "seller.address"))

    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    return {
        "ok": True,
        "country": country,
        "invoice_type": invoice_type,
        "status": "errors" if errors else ("warnings" if warnings else "clean"),
        "missing_required_fields": missing,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "findings": findings,
        "computed": {
            "subtotal": round(computed_subtotal, 2),
            "tax": round(computed_tax, 2),
            "total": round(computed_subtotal + computed_tax, 2),
        },
        "rules": {
            "authority_en": rules["authority_en"],
            "authority_ar": rules["authority_ar"],
            "standard_vat_rate": rules["standard_vat_rate"],
            "sources": rules["sources"],
            "rules_version": RULES_VERSION,
            "notes_ar": rules["notes_ar"],
            "notes_en": rules["notes_en"],
        },
        "not_verified": [
            "the tax registration number is not checked against any tax registry",
            "the seller and buyer are not checked for registration or active status",
            "nothing is submitted, signed or cleared with ETA or ZATCA",
            "exemptions, withholding and the treatment of specific goods are not decided",
        ],
        "disclaimer_ar": DISCLAIMER_AR,
        "disclaimer_en": DISCLAIMER_EN,
    }
