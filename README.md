# colruyt-receipt-parser

![Colruyt](colruyt-logo.svg)

Parse Colruyt (Belgium) supermarket receipts into structured, reconciled
line items: article number, description, quantity, unit price, discounts,
deposits (leeggoed) and the payment split (Bancontact / Edenred /
Sodexo-Pluxee meal vouchers).

Built and battle-tested on roughly 200 real household receipts
(2022-2026, paper tickets and digital PDFs), feeding a personal
price/promo tracking spreadsheet. Regular tickets reconcile exactly.

**Not supported: invoices.** Invoice-format receipts (facturen) do
not work; only regular checkout tickets are supported.

## Why this exists

Colruyt receipts look simple and are not. The quirks this parser encodes:

- **Quantity benefit is already in the price.** "Hoeveelheidsvoordeel
  toegekend" must be recorded as metadata, never subtracted again.
- **"Totale korting met Xtra" is a receipt total**, not a line discount,
  and some general percentage coupons are excluded from it. Booking
  `discount = goods - payable` always reconciles.
- **Plain "KORTING 20%" lines** are not part of the Xtra total.
- **General coupons** (e.g. a 3% bon with no article) become pseudo-lines
  so the net sum equals the amount payable.
- **Deposits (leeggoed)** go both ways.
- **Duplicates**: check date + time + payable amount. Digital PDF
  filenames use UTC, paper tickets local time (CEST = UTC+2).

Every parsed receipt is validated: line nets + deposits must equal the
amount payable within 2 cents, or it is flagged instead of silently
accepted.

## Usage

```python
from parser import parse_receipt_text

# Text layer of a digital receipt, e.g. `pdftotext -layout receipt.pdf -`
text = """
Maandag   05/01/2026 10:23
CADI GENT
A     29628 wortelen          0,500kg 1,09            0,55
A     15032 SPECIAL K 750g          2    5,48         10,96
                 Korting bon    B100733           25%                    -2,74
FOOD INC  TOTAAL GOEDEREN  TOT.LEEGGOED  TE BETALEN
          € 8,77           € 11,51        € 0,00        € 8,77
          BANCONTACT                                     € 8,77
"""
receipt = parse_receipt_text(text)
assert receipt.reconciles()
print(receipt.date, receipt.payable, receipt.payments)
for line in receipt.lines:
    print(line.article, line.description, line.quantity, line.net)
# 2026-01-05 8.77 {'bancontact': 8.77}
# 29628 wortelen 0.5 0.55
# 15032 SPECIAL K 750g 2 8.22
```

Run the tests with `python -m pytest`.

## License

MIT
