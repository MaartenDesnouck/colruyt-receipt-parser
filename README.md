# colruyt-receipt-parser

Parse Colruyt (Belgium) supermarket receipts into structured, reconciled
line items: article number, description, quantity, unit price, discounts,
deposits (leeggoed) and the payment split (Bancontact / Edenred /
Sodexo-Pluxee meal vouchers).

Built and battle-tested on roughly 200 real household receipts
(2022-2026, paper tickets and digital PDFs). The text parser reconciles
32 of 33 digital PDFs exactly; the one invoice-format receipt (prices
excluding VAT) lands within 76 cents due to per-category VAT rounding feeding a personal
price/promo tracking spreadsheet.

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
- **Invoice-format receipts** print prices excluding VAT; convert per
  VAT code (A = 6%, C = 21%).

Every parsed receipt is validated: line nets + deposits must equal the
amount payable within 2 cents, or it is flagged instead of silently
accepted.

## Usage

```python
from parser import parse_receipt_text

# Text layer of a digital receipt, e.g. `pdftotext -layout receipt.pdf -`
receipt = parse_receipt_text(open("receipt.txt").read())
assert receipt.reconciles()
print(receipt.date, receipt.payable, receipt.payments)
for line in receipt.lines:
    print(line.article, line.description, line.quantity, line.net)
```

Run the tests with `python -m pytest`.

## License

MIT
