"""Turn a TaxResult into text that shows every step and the law behind it."""
from project_a.models import TaxResult


def explain(result: TaxResult) -> str:
    lines = []
    for name, regime in [("OLD", result.old), ("NEW", result.new)]:
        lines.append(f"\n{name} REGIME")
        lines += [show(step.label, step.amount, step.clause) for step in regime.income_steps]
        lines.append(show("= Taxable income", regime.taxable_income))
        lines += [show(step.label, step.amount, step.clause) for step in regime.tax_steps]
        lines.append(show("= Tax", regime.tax))
    saving = abs(result.old.tax - result.new.tax)
    lines.append(f"\nChoose the {result.better_regime} regime. It saves Rs {saving:,.0f}." if saving
                 else "\nBoth regimes cost the same. The new regime is the default.")
    return "\n".join(lines)


def show(label, amount, clause="") -> str:
    return f"  {label:34}{amount:>15,.2f}   {clause}".rstrip()
