"""Create cases.json and official_checks.csv. Run: .venv/bin/python -m project_a.tests.make_cases"""
import csv
import json
import random
from pathlib import Path

from project_a.tests.oracle import expected

HERE = Path(__file__).parent
CASES = []


def add(group, **facts):
    person = {"age": 30, "salary": 1500000, "basic": 0, "hra_received": 0, "rent_paid": 0,
              "city": "Pune", "parents_are_senior": False, "claims": {}, **facts}
    number = sum(case["group"] == group for case in CASES) + 1
    CASES.append({"id": f"{group}-{number}", "group": group, "person": person,
                  "expected": expected(person)})


# Taxable income just below, at and just above every slab edge
for edge in (300000, 700000, 1000000, 1200000, 1500000):
    for gap in (-10, 0, 10):
        add("new_slab_edge", salary=edge + 75000 + gap)
for age, edges in {30: (250000, 500000, 1000000), 60: (300000, 500000, 1000000), 80: (500000, 1000000)}.items():
    for edge in edges:
        for gap in (-10, 0, 10):
            add("old_slab_edge", age=age, salary=edge + 50000 + gap)

# New-regime rebate: marginal relief ends near 7,22,220
for extra in (100, 10000, 20000, 22220, 22230, 30000):
    add("rebate_relief", salary=775000 + extra)

# Surcharge levels in both regimes, including where marginal relief applies
for level in (5000000, 10000000, 20000000, 50000000):
    for standard_deduction in (50000, 75000):
        for gap in (-10, 0, 10, 100000, 3000000):
            add("surcharge", salary=level + standard_deduction + gap)

for age in (59, 60, 79, 80):
    for salary in (600000, 1100000, 2500000):
        add("age", age=age, salary=salary)

# Every deduction just below, at and above its limit
for name, limit in {"80C": 150000, "80CCD(1B)": 50000, "80D_self": 25000, "80D_parents": 25000, "24(b)": 200000}.items():
    for amount in (limit - 1000, limit, limit + 1000, limit * 3):
        add("claim_limit", claims={name: amount})
for amount in (49000, 50000, 51000):
    add("senior_claim", age=65, claims={"80D_self": amount})
    add("senior_claim", parents_are_senior=True, claims={"80D_parents": amount})
for age in (59, 60):        # the higher limit starts at exactly 60
    add("senior_claim", age=age, claims={"80D_self": 40000})

# HRA: each of the three limits being the smallest, metro and non-metro, and no rent
for city in ("Mumbai", "Delhi", "Pune", "Bengaluru"):
    add("hra", city=city, basic=600000, hra_received=100000, rent_paid=300000)
    add("hra", city=city, basic=600000, hra_received=400000, rent_paid=150000)
    add("hra", city=city, basic=600000, hra_received=400000, rent_paid=600000)
    add("hra", city=city, basic=600000, hra_received=200000, rent_paid=0)

for salary in (0, 1, 50000, 75000, 1234561, 1234564, 1234565, 1234569):
    add("small_and_rounding", salary=salary)

# Realistic mixed people; the fixed seed gives the same people every time
rng = random.Random(311)
for _ in range(60):
    salary = rng.randrange(400000, 8000000, 1000)
    basic = salary * rng.choice((40, 50)) // 100
    add("mixed", age=rng.randint(22, 85), salary=salary, basic=basic, hra_received=basic * 4 // 10,
        rent_paid=rng.randrange(0, 60000, 500) * 12, city=rng.choice(("Mumbai", "Chennai", "Pune", "Jaipur")),
        parents_are_senior=rng.random() < 0.5,
        claims={"80C": rng.randrange(0, 200000, 5000), "80CCD(1B)": rng.randrange(0, 60000, 5000),
                "80D_self": rng.randrange(0, 60000, 5000), "80D_parents": rng.randrange(0, 60000, 5000),
                "24(b)": rng.randrange(0, 250000, 10000)})

# Rent just below, at and just above 10% of basic, where the HRA exemption starts
for rent in (59990, 60000, 60010, 61000):
    add("rent_edge", basic=600000, hra_received=240000, rent_paid=rent)

# Deductions close to or larger than the salary: taxable income must stop at zero
for salary in (100000, 499990, 500000, 500010, 600000):
    add("deductions_over_salary", salary=salary, claims={"80C": 150000, "80CCD(1B)": 50000, "80D_self": 25000,
                                                         "80D_parents": 25000, "24(b)": 200000})


def main():
    (HERE / "cases.json").write_text(json.dumps(CASES, indent=1))
    sheet = HERE / "official_checks.csv"
    if sheet.exists():                      # never overwrite answers typed in by hand
        print("official_checks.csv kept")
    else:
        groups = sorted({case["group"] for case in CASES})
        picked = [case for g in groups for case in [c for c in CASES if c["group"] == g][1::3][:4]]
        with sheet.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "facts", "official_old_tax", "official_new_tax"])
            for case in picked:
                facts = {k: v for k, v in case["person"].items() if v}
                writer.writerow([case["id"], json.dumps(facts), "", ""])
        print(len(picked), "cases to check on the official calculator")
    print(len(CASES), "cases written")


if __name__ == "__main__":
    main()
