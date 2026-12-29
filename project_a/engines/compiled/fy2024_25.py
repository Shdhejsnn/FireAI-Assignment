# Written by Gemini from law/fy2024_25.md. Corrected by hand: each deduction stops at the income still left
# (the six `gross - deductions` limits). See fy2024_25_review.md.
from decimal import Decimal, ROUND_HALF_UP
def round_10(amount):
    return (Decimal(amount) / 10).to_integral_value(rounding=ROUND_HALF_UP) * 10
def get_slabs(taxable_income, regime, age):
    if regime == 'new':
        slabs = [(0, 300000, 0), (300000, 700000, Decimal('0.05')), (700000, 1000000, Decimal('0.10')), (1000000, 1200000, Decimal('0.15')), (1200000, 1500000, Decimal('0.20')), (1500000, float('inf'), Decimal('0.30'))]
        clause = 's. 115BAC(1A)(ii)'
    else:
        if age < 60:
            slabs = [(0, 250000, 0), (250000, 500000, Decimal('0.05')), (500000, 1000000, Decimal('0.20')), (1000000, float('inf'), Decimal('0.30'))]
        elif age < 80:
            slabs = [(0, 300000, 0), (300000, 500000, Decimal('0.05')), (500000, 1000000, Decimal('0.20')), (1000000, float('inf'), Decimal('0.30'))]
        else:
            slabs = [(0, 500000, 0), (500000, 1000000, Decimal('0.20')), (1000000, float('inf'), Decimal('0.30'))]
        clause = 'First Schedule, Part III, Para A'
    steps = []
    remaining = taxable_income
    tax = Decimal(0)
    for start, end, rate in slabs:
        if remaining > start:
            taxable_in_slab = min(remaining, Decimal(end) if end != float('inf') else remaining) - start
            slab_tax = taxable_in_slab * rate
            if slab_tax > 0:
                steps.append((f'Slab {start/100000:.1f}L-{end/100000 if end != float("inf") else "inf"}L', slab_tax, clause))
                tax += slab_tax
    return tax, steps
def compute(person):
    gross = Decimal(person['salary'])
    basic = Decimal(person['basic'])
    hra_rec = Decimal(person['hra_received'])
    rent = Decimal(person['rent_paid'])
    age = person['age']
    city = person['city'].upper()
    claims = person.get('claims', {})
    results = {}
    for regime in ['old', 'new']:
        steps_inc = [('Gross Salary', gross, 's. 17(1)')]
        std_ded = Decimal(50000) if regime == 'old' else Decimal(75000)
        std_ded = min(gross, std_ded)
        steps_inc.append(('Standard Deduction', -std_ded, 's. 16(ia)'))
        deductions = std_ded
        if regime == 'old':
            hra_ex = min(hra_rec, (Decimal('0.5') if city in ['DELHI', 'MUMBAI', 'KOLKATA', 'CHENNAI'] else Decimal('0.4')) * basic, max(Decimal(0), rent - Decimal('0.1') * basic), gross - deductions)
            if hra_ex > 0: steps_inc.append(('HRA Exemption', -hra_ex, 's. 10(13A)'))
            deductions += hra_ex
            c80c = min(Decimal(150000), Decimal(claims.get('80C', 0)), gross - deductions)
            if c80c > 0: steps_inc.append(('80C', -c80c, 's. 80C'))
            deductions += c80c
            c80ccd = min(Decimal(50000), Decimal(claims.get('80CCD(1B)', 0)), gross - deductions)
            if c80ccd > 0: steps_inc.append(('80CCD(1B)', -c80ccd, 's. 80CCD(1B)'))
            deductions += c80ccd
            lim_self = Decimal(50000) if age >= 60 else Decimal(25000)
            c80d_s = min(lim_self, Decimal(claims.get('80D_self', 0)), gross - deductions)
            if c80d_s > 0: steps_inc.append(('80D Self', -c80d_s, 's. 80D'))
            deductions += c80d_s
            lim_par = Decimal(50000) if person.get('parents_are_senior', False) else Decimal(25000)
            c80d_p = min(lim_par, Decimal(claims.get('80D_parents', 0)), gross - deductions)
            if c80d_p > 0: steps_inc.append(('80D Parents', -c80d_p, 's. 80D'))
            deductions += c80d_p
            c24b = min(Decimal(200000), Decimal(claims.get('24(b)', 0)), gross - deductions)
            if c24b > 0: steps_inc.append(('24(b)', -c24b, 's. 24(b)'))
            deductions += c24b
        raw_income = max(Decimal(0), gross - deductions)
        taxable = round_10(raw_income)
        if taxable != raw_income: steps_inc.append(('Rounding', taxable - raw_income, 's. 288A'))
        tax, tax_steps = get_slabs(taxable, regime, age)
        if regime == 'old' and taxable <= 500000:
            rebate = min(tax, Decimal(12500))
            if rebate > 0: tax_steps.append(('Rebate', -rebate, 's. 87A'))
            tax -= rebate
        elif regime == 'new':
            if taxable <= 700000:
                rebate = min(tax, Decimal(25000))
                if rebate > 0: tax_steps.append(('Rebate', -rebate, 's. 87A'))
                tax -= rebate
            elif taxable > 700000:
                rebate = max(Decimal(0), tax - (taxable - 700000))
                if rebate > 0: tax_steps.append(('Rebate', -rebate, 's. 87A'))
                tax -= rebate
        if tax > 0:
            surch_rate = Decimal(0)
            if taxable > 50000000: surch_rate = Decimal('0.37') if regime == 'old' else Decimal('0.25')
            elif taxable > 20000000: surch_rate = Decimal('0.25')
            elif taxable > 10000000: surch_rate = Decimal('0.15')
            elif taxable > 5000000: surch_rate = Decimal('0.10')
            surcharge = tax * surch_rate
            if surch_rate > 0:
                thr_s = [5000000, 10000000, 20000000, 50000000]
                base_surch = [Decimal(0), Decimal('0.10'), Decimal('0.15'), Decimal('0.25')]
                for i, thr in enumerate(thr_s):
                    if taxable > thr:
                        thr_tax, _ = get_slabs(Decimal(thr), regime, age)
                        limit = thr_tax + (thr_tax * base_surch[i]) + (taxable - thr)
                        if (tax + surcharge) > limit:
                            surcharge = limit - tax
                if surcharge < 0: surcharge = Decimal(0)
                if surcharge > 0: tax_steps.append(('Surcharge', surcharge, 'Surcharge'))
                tax += surcharge
        cess = tax * Decimal('0.04')
        tax_steps.append(('Cess', cess, 'Cess'))
        raw_tax = tax + cess
        final_tax = round_10(raw_tax)
        if final_tax != raw_tax: tax_steps.append(('Rounding', final_tax - raw_tax, 's. 288B'))
        results[regime] = {'taxable_income': taxable, 'tax': final_tax, 'income_steps': steps_inc, 'tax_steps': tax_steps}
    return results
