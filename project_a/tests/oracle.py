"""A second, independent tax calculation, used only for expected answers.

It shares no code or settings with the calculator, and uses a different method:
the "fixed amount + rate above" tables, e.g. 12,500 + 20% of income above 5 lakh.
"""
from fractions import Fraction

# (income above, fixed tax up to there, rate on the rest), highest first
OLD_UNDER_60 = [(1000000, 112500, 30), (500000, 12500, 20), (250000, 0, 5)]
OLD_60_TO_79 = [(1000000, 110000, 30), (500000, 10000, 20), (300000, 0, 5)]
OLD_80_PLUS = [(1000000, 100000, 30), (500000, 0, 20)]
# What differs by year: the new-regime table, and the income up to which the new-regime tax is zero
NEW = {
    "fy2024_25": [(1500000, 140000, 30), (1200000, 80000, 20), (1000000, 50000, 15),
                  (700000, 20000, 10), (300000, 0, 5)],
    "fy2025_26": [(2400000, 300000, 30), (2000000, 200000, 25), (1600000, 120000, 20),
                  (1200000, 60000, 15), (800000, 20000, 10), (400000, 0, 5)],
}
NEW_ZERO_TAX_UPTO = {"fy2024_25": 700000, "fy2025_26": 1200000}

# (income above, surcharge rate, rate just below), highest first
NEW_SURCHARGE = [(20000000, 25, 15), (10000000, 15, 10), (5000000, 10, 0)]
OLD_SURCHARGE = [(50000000, 37, 25)] + NEW_SURCHARGE


def expected(p: dict, year: str) -> dict:
    old_income = round_to_10(max(0, p["salary"] - hra(p) - 50000 - old_claims(p)))
    new_income = round_to_10(max(0, p["salary"] - 75000))

    table = OLD_80_PLUS if p["age"] >= 80 else OLD_60_TO_79 if p["age"] >= 60 else OLD_UNDER_60
    old_tax = 0 if old_income <= 500000 else with_surcharge(old_income, table, OLD_SURCHARGE)

    zero_upto = NEW_ZERO_TAX_UPTO[year]
    if new_income <= zero_upto:
        new_tax = 0
    else:
        new_tax = min(with_surcharge(new_income, NEW[year], NEW_SURCHARGE), new_income - zero_upto)

    return {"old_income": old_income, "old_tax": round_to_10(old_tax * Fraction(104, 100)),
            "new_income": new_income, "new_tax": round_to_10(new_tax * Fraction(104, 100))}


def hra(p):
    city_share = 50 if p["city"] in ("Delhi", "Mumbai", "Kolkata", "Chennai") else 40
    return max(0, min(p["hra_received"], p["rent_paid"] - Fraction(p["basic"], 10),
                      Fraction(p["basic"] * city_share, 100)))


def old_claims(p):
    c = p["claims"]
    return (min(c.get("80C", 0), 150000) + min(c.get("80CCD(1B)", 0), 50000)
            + min(c.get("80D_self", 0), 50000 if p["age"] >= 60 else 25000)
            + min(c.get("80D_parents", 0), 50000 if p["parents_are_senior"] else 25000)
            + min(c.get("24(b)", 0), 200000))


def slab_tax(income, table):
    for above, fixed, rate in table:
        if income > above:
            return fixed + Fraction((income - above) * rate, 100)
    return 0


def with_surcharge(income, table, levels):
    tax = slab_tax(income, table)
    for above, rate, rate_below in levels:
        if income > above:
            full = tax * Fraction(100 + rate, 100)
            relieved = slab_tax(above, table) * Fraction(100 + rate_below, 100) + income - above
            return min(full, relieved)
    return tax


def round_to_10(amount):
    return (int(amount) + 5) // 10 * 10
