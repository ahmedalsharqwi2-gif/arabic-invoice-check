"""Rule data for Arabic invoice checks (Egypt ETA and Saudi ZATCA).

Everything here is a plain statement of what the two authorities publish about
invoice content. It is not legal advice and it is not a filing integration.

Sources (fetched and checked 2026-12-26):
  EG  https://www.eta.gov.eg/                      Egyptian Tax Authority (home)
  EG  https://invoicing.eta.gov.eg/                ETA e-invoicing portal
  SA  https://www.zatca.gov.sa/en/E-Invoicing/Introduction/Pages/default.aspx
                                                   ZATCA E-Invoicing (Fatoora), page last update 10 Aug 2026
"""

RULES_VERSION = "2026-12-26"

RULES = {
    "EG": {
        "country_name_ar": "مصر",
        "country_name_en": "Egypt",
        "authority_ar": "مصلحة الضرائب المصرية (ETA)",
        "authority_en": "Egyptian Tax Authority (ETA)",
        "standard_vat_rate": 0.14,
        "tax_id_name_ar": "رقم التسجيل الضريبي",
        "tax_id_name_en": "Tax registration number",
        "tax_id_pattern": r"^\d{9}$",
        "tax_id_hint_ar": "رقم التسجيل الضريبي المصري ٩ أرقام.",
        "tax_id_hint_en": "The Egyptian tax registration number is 9 digits.",
        "currency": "EGP",
        "required_fields": [
            "invoice_number", "issue_date", "seller.name", "seller.tax_registration_number",
            "lines", "totals.subtotal", "totals.tax", "totals.total",
        ],
        "required_for_standard": ["buyer.name", "buyer.tax_registration_number"],
        "sources": [
            {"name": "Egyptian Tax Authority", "url": "https://www.eta.gov.eg/", "checked": "2026-12-26"},
            {"name": "ETA e-invoicing portal", "url": "https://invoicing.eta.gov.eg/", "checked": "2026-12-26"},
        ],
        "notes_ar": "المصدر الرسمي لقواعد الفاتورة الإلكترونية والرقم الضريبي هو مصلحة الضرائب المصرية. الأدوات هنا تفحص الشكل والحساب فقط، ولا ترسل شيئًا إلى المنظومة.",
        "notes_en": "The Egyptian Tax Authority is the official source for e-invoice rules and tax registration numbers. This tool checks shape and arithmetic only and never transmits anything to the authority systems.",
    },
    "SA": {
        "country_name_ar": "السعودية",
        "country_name_en": "Saudi Arabia",
        "authority_ar": "هيئة الزكاة والضريبة والجمارك (ZATCA)",
        "authority_en": "Zakat, Tax and Customs Authority (ZATCA)",
        "standard_vat_rate": 0.15,
        "tax_id_name_ar": "الرقم الضريبي",
        "tax_id_name_en": "VAT registration number",
        "tax_id_pattern": r"^3\d{13}3$",
        "tax_id_hint_ar": "الرقم الضريبي السعودي ١٥ رقمًا، يبدأ بـ٣ وينتهي بـ٣.",
        "tax_id_hint_en": "The Saudi VAT registration number is 15 digits, starting with 3 and ending with 3.",
        "currency": "SAR",
        "required_fields": [
            "invoice_number", "issue_date", "seller.name", "seller.tax_registration_number",
            "lines", "totals.subtotal", "totals.tax", "totals.total",
        ],
        "required_for_standard": ["buyer.name", "buyer.tax_registration_number"],
        "sources": [
            {"name": "ZATCA E-Invoicing (Fatoora)", "url": "https://www.zatca.gov.sa/en/E-Invoicing/Introduction/Pages/default.aspx", "checked": "2026-12-26", "page_last_update": "2026-08-10"},
        ],
        "notes_ar": "هيئة الزكاة والضريبة والجمارك هي المصدر الرسمي لمتطلبات الفاتورة الإلكترونية والرقم الضريبي. الأدوات هنا تفحص الشكل والحساب فقط، ولا ترسل شيئًا إلى منصة فاتورة.",
        "notes_en": "ZATCA is the official source for e-invoice requirements and VAT registration numbers. This tool checks shape and arithmetic only and never transmits anything to Fatoora.",
    },
}

DISCLAIMER_AR = (
    "دي مراجعة آلية للشكل والحساب فقط. مش إقرار ضريبي، ومش تقديم للمصلحة أو لهيئة الزكاة، "
    "ومش بديل عن محاسب. القرار النهائي والمراجعة النهائية على محاسب مؤهل."
)
DISCLAIMER_EN = (
    "This is an automated shape-and-arithmetic check only. It is not a tax filing, it does not "
    "submit anything to ETA or ZATCA, and it is not a substitute for an accountant. Final review "
    "belongs to a qualified accountant."
)
