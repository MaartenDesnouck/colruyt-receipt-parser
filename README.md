# colruyt-receipt-parser

Parse Colruyt (Belgium) supermarket receipts into structured, reconciled
line items: article number, description, quantity, unit price, discounts,
deposits (leeggoed) and the payment split (Bancontact / Edenred /
Sodexo-Pluxee meal vouchers).

Built and battle-tested on roughly 200 real household receipts
(2022-2026, paper tickets and digital PDFs) feeding a personal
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
from parser import Receipt, Line

receipt = Receipt(date="2026-01-01", time="10:00", store="CADI GENT",
                  goods_total=100.0, payable=97.0)
receipt.lines = [Line("A", "1", "Item", 1, "pcs", 100.0, 100.0),
                 Line("A", "1155", "Bon 3%", 1, "pcs", -3.0, -3.0)]
assert receipt.reconciles()
```

Run the tests with `python -m pytest`.

## License

MIT
