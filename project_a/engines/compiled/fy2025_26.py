# Written by Gemini from law/fy2025_26.md (its first attempt). Corrected by hand in three places, all in the explanation:
# no "Taxable Income" line, one step per slab, and no separate "Marginal Relief" line. See fy2025_26_review.md.
from decimal import Decimal, ROUND_HALF_UP
def round_to_10(n):
    return (n / Decimal('10')).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * Decimal('10')
def get_tax_slabs(income, slabs):
    tax = Decimal('0')
    for i in range(len(slabs)):
        lower, upper, rate = slabs[i]
        if income > lower:
            tax += (min(income, upper) - lower) * rate
    return tax
def calculate_regime(person, is_new):
    salary = Decimal(str(person['salary']))
    income_steps = [('Gross Salary', salary, 's. 17(1)')]
    income_left = salary
    sd = Decimal('75000') if is_new else Decimal('50000')
    sd_amt = min(sd, income_left)
    income_left -= sd_amt
    income_steps.append(('Standard Deduction', -sd_amt, 's. 16(ia)'))
    if not is_new:
        basic = Decimal(str(person['basic']))
        city = person['city'].lower()
        rate = Decimal('0.5') if city in ['delhi', 'mumbai', 'kolkata', 'chennai'] else Decimal('0.4')
        hra_ex = min(rate * basic, Decimal(str(person.get('hra_received', 0))), max(Decimal('0'), Decimal(str(person.get('rent_paid', 0))) - Decimal('0.1') * basic))
        hra_ex = min(hra_ex, income_left)
        income_left -= hra_ex
        income_steps.append(('HRA Exemption', -hra_ex, 's. 10(13A)'))
        claims = person.get('claims', {})
        for key, limit, section in [('80C', Decimal('150000'), 's. 80C'), ('80CCD(1B)', Decimal('50000'), 's. 80CCD(1B)'), ('24(b)', Decimal('200000'), 's. 24(b)')]:
            val = min(limit, Decimal(str(claims.get(key, 0))), income_left)
            income_left -= val
            income_steps.append((key, -val, section))
        self_limit = Decimal('50000') if person.get('age', 0) >= 60 else Decimal('25000')
        p_limit = Decimal('50000') if person.get('parents_are_senior', False) else Decimal('25000')
        for key, limit, section in [('80D_self', self_limit, 's. 80D'), ('80D_parents', p_limit, 's. 80D')]:
            val = min(limit, Decimal(str(claims.get(key, 0))), income_left)
            income_left -= val
            income_steps.append((key, -val, section))
    taxable = round_to_10(income_left)
    if taxable != income_left:
        income_steps.append(('Rounding', taxable - income_left, 's. 288A'))
    if is_new:
        slabs = [(0, 400000, Decimal('0')), (400000, 800000, Decimal('0.05')), (800000, 1200000, Decimal('0.10')), (1200000, 1600000, Decimal('0.15')), (1600000, 2000000, Decimal('0.20')), (2000000, 2400000, Decimal('0.25')), (2400000, Decimal('999999999999'), Decimal('0.30'))]
    else:
        age = person.get('age', 0)
        if age >= 80: slabs = [(0, 500000, Decimal('0')), (500000, 1000000, Decimal('0.20')), (1000000, Decimal('999999999999'), Decimal('0.30'))]
        elif age >= 60: slabs = [(0, 300000, Decimal('0')), (300000, 500000, Decimal('0.05')), (500000, 1000000, Decimal('0.20')), (1000000, Decimal('999999999999'), Decimal('0.30'))]
        else: slabs = [(0, 250000, Decimal('0')), (250000, 500000, Decimal('0.05')), (500000, 1000000, Decimal('0.20')), (1000000, Decimal('999999999999'), Decimal('0.30'))]
    tax_steps = []
    base_tax = get_tax_slabs(taxable, slabs)
    clause = 's. 115BAC(1A)(ii)' if is_new else 'First Schedule, Part III, Para A'
    for lower, upper, slab_rate in slabs:
        slab_tax = (min(taxable, upper) - lower) * slab_rate if taxable > lower else 0
        if slab_tax > 0: tax_steps.append((f'{slab_rate:.0%} slab', slab_tax, clause))
    rebate = Decimal('0')
    if is_new:
        if taxable <= 1200000: rebate = min(base_tax, Decimal('60000'))
        else: rebate = max(Decimal('0'), base_tax - (taxable - 1200000))
    elif taxable <= 500000: rebate = min(base_tax, Decimal('12500'))
    if rebate > 0:
        tax_steps.append(('Rebate', -rebate, 's. 87A'))
    tax_after_rebate = base_tax - rebate
    surcharge = Decimal('0')
    if taxable > 5000000:
        sr = Decimal('0.10') if taxable <= 10000000 else Decimal('0.15') if taxable <= 20000000 else Decimal('0.25') if taxable <= 50000000 else (Decimal('0.25') if is_new else Decimal('0.37'))
        surcharge = tax_after_rebate * sr
        thr = 5000000 if taxable <= 10000000 else 10000000 if taxable <= 20000000 else 20000000 if taxable <= 50000000 else 50000000
        tr_sr = Decimal('0') if thr == 5000000 else Decimal('0.10') if thr == 10000000 else Decimal('0.15') if thr == 20000000 else Decimal('0.25')
        tr_tax = get_tax_slabs(Decimal(thr), slabs)
        max_tax = tr_tax + (tr_tax * tr_sr) + (taxable - thr)
        if tax_after_rebate + surcharge > max_tax:
            m_rel = (tax_after_rebate + surcharge) - max_tax
            surcharge -= m_rel
    if surcharge > 0: tax_steps.append(('Surcharge', surcharge, 'Surcharge'))
    cess = (tax_after_rebate + surcharge) * Decimal('0.04')
    tax_steps.append(('Cess', cess, 'Cess'))
    total_tax = tax_after_rebate + surcharge + cess
    final_tax = round_to_10(total_tax)
    if final_tax != total_tax: tax_steps.append(('Rounding', final_tax - total_tax, 's. 288B'))
    return {'taxable_income': taxable, 'tax': final_tax, 'income_steps': income_steps, 'tax_steps': tax_steps}
def compute(person):
    return {'old': calculate_regime(person, False), 'new': calculate_regime(person, True)}
