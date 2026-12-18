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
    return round(amount * (1 + VAT_RATES.get(vat_code, 0.0)), 2)

MONEY = r"-?\d+[.,]\d{2}"

def parse_money(text: str) -> float:
    return float(text.replace(".", "").replace(",", ".")) if text.count(",") else float(text)
