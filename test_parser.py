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

from parser import parse_receipt_text

SAMPLE = """
Maandag   05/01/2026 10:23
CADI GENT
A     29628 wortelen                                                                                    0,500kg 1,09            0,55
A     15032 SPECIAL K Original 750g                                                                          2    5,48         10,96
                 Korting bon                                                                    B100733           25%                    -2,74
C                Top promo 1+1 gratis                                                        B1112             50%                 -20,00
C     39860 PAMPERS luiers M5 80st                                                                          2   20,00         40,00
                 Hoeveelheidsvoordeel toegekend:€ 1,32 (in prijs verrekend)
                 Korting Colruyt Trakteert 1182                                                                     1    -10,00        -10,00
                  Totale korting met Xtra: € 32,74
FOOD INC                                     TOTAAL GOEDEREN        TOT.LEEGGOED           TE BETALEN
                        € 11,51                         € 51,51              € 0,00                                        € 18,77
                                                                    PLUXEE / SODEXO                          €                   11,51
                                                                    BANCONTACT                                     €                    7,26
"""

def test_parse_full_receipt_text():
    r = parse_receipt_text(SAMPLE)
    assert r.date == "2026-01-05" and r.time == "10:23"
    assert r.store == "CADI GENT"
    assert r.payable == 18.77
    assert r.payments == {"pluxee_sodexo": 11.51, "bancontact": 7.26}
    assert r.reconciles()
    carrots = r.lines[0]
    assert carrots.unit == "kg" and carrots.quantity == 0.5
    special_k = r.lines[1]
    assert special_k.discount == 2.74
