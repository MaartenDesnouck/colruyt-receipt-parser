"""Parse Colruyt (Belgium) receipt text into structured line items.

The parser works on text extracted from a receipt (OCR of a paper ticket or
the text layer of a digital PDF) and reconciles the result against the
printed totals. It encodes the quirks found while processing ~200 real
receipts from 2022-2026:

- Lines start with a VAT code letter (A = 6%, C = 21%, also E/F).
- "Hoeveelheidsvoordeel toegekend" (quantity benefit) is already included
  in the printed unit price. Record it as metadata, never subtract twice.
- "Totale korting met Xtra" is a receipt-level total of coupon discounts,
  not a line discount. Some general percentage coupons are excluded from
  that printed total; booking discount = goods - payable always reconciles.
- A plain "KORTING 20%" line discount is not part of the Xtra total.
- General coupons with no article become pseudo-lines so the net sum
  reconciles to the amount payable.
- Deposits (leeggoed) can be positive or negative.
- Duplicate detection must use date + time + payable amount. Digital PDF
  filenames use UTC, paper tickets local time (CEST = UTC+2 in summer).
- Invoice-format receipts print prices excluding VAT; convert per VAT
  code (A x1.06, C x1.21) to match normal tickets.
"""
from dataclasses import dataclass, field
import re

VAT_RATES = {"A": 0.06, "C": 0.21}

@dataclass
class Line:
    vat_code: str
    article: str
    description: str
    quantity: float
    unit: str  # "pcs" or "kg"
    unit_price: float
    line_total: float
    discount: float = 0.0
    promo: str = ""

    @property
    def net(self) -> float:
        return round(self.line_total - self.discount, 2)

@dataclass
class Receipt:
    date: str
    time: str
    store: str
    lines: list = field(default_factory=list)
    goods_total: float = 0.0
    payable: float = 0.0
    deposits: float = 0.0
    payments: dict = field(default_factory=dict)  # e.g. {"bancontact": 10.0}

    @property
    def discount_total(self) -> float:
        """Booked discount so goods - discount + deposits = payable."""
        return round(self.goods_total + self.deposits - self.payable, 2)

    def reconciles(self, tolerance: float = 0.02) -> bool:
        net = round(sum(line.net for line in self.lines), 2)
        return abs(net + self.deposits - self.payable) <= tolerance

    def duplicate_key(self) -> tuple:
        return (self.date, self.time, round(self.payable, 2))

def to_incl_vat(amount: float, vat_code: str) -> float:
    """Convert an ex-VAT invoice-format amount to incl. VAT."""
    return round(amount * (1 + VAT_RATES.get(vat_code, 0.0)), 4)

MONEY = r"-?\d+[.,]\d{2}"

def parse_money(text: str) -> float:
    return float(text.replace(".", "").replace(",", ".")) if text.count(",") else float(text)

ITEM_RE = re.compile(
    r"^([ACEF])\s+(\d+)\s+(.+?)\s{2,}"
    r"(?:(-?\d+[.,]\d{2})\s+)?"                # optional leeggoed column
    r"(\d+(?:[.,]\d+)?)(kg)?\s+"               # quantity (+kg for weight items)
    r"(-?\d+[.,]\d{2,3})\s+"                   # unit price (2-3 decimals)
    r"(-?\d+[.,]\d{2})\s*$"                    # line total
)
COUPON_RE = re.compile(
    r"^(?:([ACEF])\s+)?Korting bon\s+(B\d+)\s+([\d.,]+%)\s+(-[\d.,]+)\s*$")
BENEFIT_RE = re.compile(r"Hoeveelheidsvoordeel toegekend:\s*€?\s*([\d.,]+)")
PROMO_RE = re.compile(
    r"^(?:([ACEF])\s+)?(.+?)\s+(B\d+)\s+([\d.,]+%)\s+(-[\d.,]+)\s*$")
GENERAL_BON_RE = re.compile(
    r"^(?:Uw )?([Kk]orting .+?)\s+(\d+)\s+(\d+)\s+(-[\d.,]+)\s+(-[\d.,]+)\s*$")
PLAIN_DISCOUNT_RE = re.compile(r"KORTING\s+([\d.,]+%)\s+(-[\d.,]+)\s*$")
DATE_RE = re.compile(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{2}:\d{2})")
TOTALS_RE = re.compile(
    r"€\s*([\d.,]+)\s+€\s*([\d.,]+)\s+€\s*(-?[\d.,]+)\s+€\s*(-?[\d.,]+)")
PAYMENT_RE = re.compile(
    r"(BANCONTACT|EMCHE EDENRED|PLUXEE / SODEXO|CONTANT|CASH)\s+€\s*(-?[\d.,]+)")

def _num(text: str) -> float:
    return float(text.replace(".", "").replace(",", ".")) \
        if text.count(",") == 1 and text.rsplit(",", 1)[1].__len__() != 3 \
        or text.count(".") else float(text.replace(",", "."))

def parse_receipt_text(text: str) -> Receipt:
    """Parse the text layer of a digital Colruyt receipt (pdftotext -layout)
    or equivalent OCR output."""
    receipt = Receipt(date="", time="", store="")
    last_line = None
    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            continue
        m = DATE_RE.search(line)
        if m and not receipt.date:
            receipt.date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            receipt.time = m.group(4)
            continue
        if stripped.startswith("CADI ") and not receipt.store:
            receipt.store = stripped
            continue
        m = ITEM_RE.match(stripped)
        if m:
            vat, article, desc, leeggoed, qty, kg, unit_price, total = m.groups()
            last_line = Line(
                vat_code=vat, article=article, description=desc.strip(),
                quantity=_num(qty), unit="kg" if kg else "pcs",
                unit_price=_num(unit_price), line_total=_num(total))
            receipt.lines.append(last_line)
            if leeggoed:
                receipt.deposits = round(receipt.deposits + _num(leeggoed), 2)
            continue
        m = COUPON_RE.match(stripped)
        if m:
            _vat, bon, pct, amount = m.groups()
            discount = abs(_num(amount))
            if last_line is not None and last_line.discount == 0:
                last_line.discount = discount
                last_line.promo = f"Korting bon {bon} {pct}"
            else:
                # General coupon with no article: pseudo-line so the
                # net sum reconciles to the amount payable.
                receipt.lines.append(Line(
                    "A", bon, f"Korting bon {bon} {pct}", 1, "pcs",
                    -discount, -discount))
            continue
        m = PROMO_RE.match(stripped)
        if m:
            vat, label, bon, pct, amount = m.groups()
            discount = abs(_num(amount))
            receipt.lines.append(Line(
                vat or "A", bon, f"{label.strip()} {bon} {pct}", 1, "pcs",
                -discount, -discount))
            continue
        m = GENERAL_BON_RE.match(stripped)
        if m:
            label, bon, _qty, _unit, total = m.groups()
            receipt.lines.append(Line(
                "A", bon, f"{label} {bon}", 1, "pcs",
                _num(total), _num(total)))
            continue
        m = BENEFIT_RE.search(stripped)
        if m and last_line is not None:
            # Already included in the unit price: metadata only.
            note = f"Hoeveelheidsvoordeel {m.group(1)} (in prijs verrekend)"
            last_line.promo = f"{last_line.promo}; {note}" if last_line.promo else note
            continue
        m = PLAIN_DISCOUNT_RE.search(stripped)
        if m and last_line is not None:
            last_line.discount = abs(_num(m.group(2)))
            last_line.promo = f"KORTING {m.group(1)}"
            continue
        if "TOTAAL GOEDEREN" in line or "TE BETALEN" in line:
            continue
        m = TOTALS_RE.search(line)
        if m:
            _food, goods, deposits, payable = m.groups()
            receipt.goods_total = _num(goods)
            receipt.deposits = _num(deposits)
            receipt.payable = _num(payable)
            continue
        m = PAYMENT_RE.search(line)
        if m:
            key = {"BANCONTACT": "bancontact", "EMCHE EDENRED": "edenred",
                   "PLUXEE / SODEXO": "pluxee_sodexo",
                   "CONTANT": "cash", "CASH": "cash"}[m.group(1)]
            receipt.payments[key] = _num(m.group(2))
    if "EXC EUR" in text:
        # Invoice-format receipt: printed prices exclude VAT.
        for line in receipt.lines:
            line.unit_price = to_incl_vat(line.unit_price, line.vat_code)
            line.line_total = to_incl_vat(line.line_total, line.vat_code)
            line.discount = to_incl_vat(line.discount, line.vat_code)
    return receipt
