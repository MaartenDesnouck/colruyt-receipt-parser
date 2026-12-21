# colruyt-receipt-parser

![Colruyt](colruyt-logo.svg)

Parse Colruyt (Belgium) supermarket receipts into structured, reconciled
line items: article number, description, quantity, unit price, discounts,
deposits (leeggoed) and the payment split (Bancontact / Edenred /
Sodexo-Pluxee meal vouchers).

**Value:** turn years of Colruyt tickets into a clean dataset you can
actually analyse: what you buy, what it really costs after promos,
how prices move, and when bulk-buying in a promo pays off. Generic
OCR or a naive PDF scrape gets the totals wrong on Colruyt's promo
mechanics; this parser reconciles to the cent, so the analysis on
top of it can be trusted.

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
receipt = parse_receipt_text(open("receipt.txt").read())
assert receipt.reconciles()
print(receipt.date, receipt.payable, receipt.payments)
for line in receipt.lines:
    print(line.article, line.description, line.quantity, line.net)
```

Run the tests with `python -m pytest`.

## License

MIT
