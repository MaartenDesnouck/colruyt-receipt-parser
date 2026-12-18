from parser import Line, Receipt, to_incl_vat

def test_quantity_benefit_not_double_subtracted():
    # 24 bottles, quantity benefit already in the unit price,
    # coupon discount booked once on the line.
    line = Line("A", "5184", "Water 1,5L", 24, "pcs", 0.948, 22.75,
                discount=7.59, promo="12+6 gratis")
    assert line.net == 15.16

def test_receipt_reconciles_with_pseudo_line():
    r = Receipt("2026-01-01", "10:00", "CADI GENT",
                goods_total=100.0, payable=97.0)
    r.lines = [Line("A", "1", "Item", 1, "pcs", 100.0, 100.0),
               Line("A", "1155", "Bon 3%", 1, "pcs", -3.0, -3.0)]
    assert r.discount_total == 3.0
    assert r.reconciles()

def test_duplicate_key_uses_date_time_payable():
    a = Receipt("2026-05-05", "19:51", "CADI GENT", payable=83.77)
    b = Receipt("2026-05-05", "17:51", "CADI GENT", payable=83.77)
    # Same ticket, digital filename in UTC vs paper in CEST: normalise
    # the time before comparing keys.
    assert a.duplicate_key() != b.duplicate_key()

def test_invoice_ex_vat_conversion():
    assert to_incl_vat(10.0, "A") == 10.60
    assert to_incl_vat(10.0, "C") == 12.10
