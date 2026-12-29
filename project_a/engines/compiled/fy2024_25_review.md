1. Write every rate as a Decimal from a string, such as Decimal("0.05"). Multiplying a Decimal by a float crashes.
2. quantize(Decimal("10")) rounds to the nearest 1, not 10. Divide by 10, round to a whole number, then multiply by 10.
3. Marginal relief on surcharge is missing. For the threshold just crossed (50 lakh, 1 crore, 2 crore, 5 crore),
   income-tax plus surcharge may not exceed: the income-tax on exactly that threshold, plus the surcharge that
   applies at exactly that threshold (the lower rate), plus the income above the threshold.
4. Return one tax step per slab with its rate and clause, not a single "Base Tax" line.
5. The standard deduction and other deductions may not take income below zero; the steps must still add up exactly.
6. Every step needs the section of the law as its clause.
7. In marginal relief, the surcharge at exactly the threshold uses the rate BELOW that threshold, not the new rate.
   At exactly 50 lakh it is 0%, at 1 crore 10%, at 2 crore 15%, at 5 crore 25%.
   Example, new regime: taxable income 50,10,000 has income-tax 11,93,000 and surcharge 7,000, not 1,19,300.
8. Add a "Rounding" income step whenever s. 288A changes the income, so income_steps add up exactly to taxable_income.
   Cap each deduction at the income still left, so the steps never go below zero.
9. Leave out steps whose amount is zero.
10. Comment 8 was not followed: salary 1,00,000 with 6,00,000 of deductions gives income_steps adding up to -4,00,000.
    Keep a running variable income_left. For every deduction: amount = min(limit, claimed, income_left);
    append the step with -amount; then income_left -= amount. Rounding starts from income_left.

Outcome of comment 10: Gemini rewrote the whole file, still did not cap the deductions, and lost the clauses on the
slab steps. That version was thrown away. The previous version was kept and six lines were corrected by hand.
