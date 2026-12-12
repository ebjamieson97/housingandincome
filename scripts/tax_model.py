"""Income tax on employment income for a simple filer, from the tables in data/tax/.

The filer is single, under 65, has no dependants and no income other than
employment income, and claims only what every employee gets automatically:
the basic personal amount (or exemption), the employment deduction or amount,
and relief for CPP/QPP, UI/EI and QPIP premiums.  Levies charged on the income
tax return (Ontario Health Premium, Quebec health contribution) are counted;
refundable credits and benefits (GST credit, property and sales tax credits,
and so on) are transfers, not income tax, and are left out.

Provinces: ON, MB, AB, BC and QC (Quebec has its own return and a federal
abatement).  Years: see data/tax/README.md.

    from tax_model import TaxModel
    TaxModel().tax(1995, "ON", 30000)   # -> dict of components

    python scripts/tax_model.py          # tax as % of income, every covered year
    python scripts/tax_model.py check    # compare with data/tax/validation.csv

Everything here is in the dollars of the tax year itself.
"""
import csv
from collections import defaultdict

from common import ROOT

TAX = ROOT / "data" / "tax"


def _rows(name):
    with open(TAX / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _num(text):
    return float(text) if text not in ("", None) else None


class TaxModel:
    def __init__(self):
        self.brackets = defaultdict(list)          # (jurisdiction, year) -> [(lower, rate)]
        for r in _rows("brackets.csv"):
            self.brackets[(r["jurisdiction"], int(r["year"]))].append(
                (float(r["lower_bound"]), float(r["rate_pct"]) / 100))
        for rows in self.brackets.values():
            rows.sort()
        self.params = defaultdict(dict)            # (jurisdiction, year) -> {name: value}
        for r in _rows("parameters.csv"):
            self.params[(r["jurisdiction"], int(r["year"]))][r["parameter"]] = float(r["value"])
        self.cpp = {int(r["year"]): r for r in _rows("cpp.csv")}
        self.ei = {int(r["year"]): r for r in _rows("ei.csv")}
        self.ohp = [{"over": float(r["taxable_income_over"]), "base": float(r["premium_at_threshold"]),
                     "rate": float(r["rate_pct_on_excess"]) / 100, "cap": float(r["premium_cap"])}
                    for r in _rows("ontario_health_premium.csv")]
        self.qpp = {int(r["year"]): r for r in _rows("qpp.csv")}
        self.qpip = {int(r["year"]): r for r in _rows("qpip.csv")}
        self.qc_health = defaultdict(list)
        for r in _rows("quebec_health_contribution.csv"):
            self.qc_health[int(r["year"])].append(
                {"over": float(r["net_income_over"]), "base": float(r["contribution_at_threshold"]),
                 "rate": float(r["rate_pct_on_excess"]) / 100, "cap": float(r["contribution_cap"])})

    # ---- coverage -------------------------------------------------------
    def covers(self, year, province):
        return ((("CA", year) in self.brackets) and (("CA", year) in self.params)
                and ((province, year) in self.params) and year in self.cpp and year in self.ei)

    # ---- building blocks ------------------------------------------------
    def schedule(self, jurisdiction, year, income):
        tax = 0.0
        rows = self.brackets[(jurisdiction, year)]
        for i, (lower, rate) in enumerate(rows):
            upper = rows[i + 1][0] if i + 1 < len(rows) else float("inf")
            if income > lower:
                tax += (min(income, upper) - lower) * rate
        return tax

    def cpp_contribution(self, year, earnings):
        """(base contribution, enhanced contribution).  The enhanced part (2019 on)
        is deducted from income; the base part earns a credit."""
        r = self.cpp[year]
        pensionable = max(0.0, min(earnings, float(r["max_pensionable_earnings"])) - float(r["basic_exemption"]))
        rate = float(r["employee_rate_pct"])
        base_rate = _num(r.get("base_rate_pct")) or rate
        enhanced = pensionable * (rate - base_rate) / 100
        if _num(r.get("second_ceiling")):
            enhanced += max(0.0, min(earnings, float(r["second_ceiling"])) - float(r["max_pensionable_earnings"])
                            ) * float(r["second_rate_pct"]) / 100
        return pensionable * base_rate / 100, enhanced

    def qpp_contribution(self, year, earnings):
        """Quebec Pension Plan; before 2001 (not in qpp.csv) it matched the CPP."""
        if year not in self.qpp:
            return self.cpp_contribution(year, earnings)
        r = self.qpp[year]
        pensionable = max(0.0, min(earnings, float(r["max_pensionable_earnings"])) - float(r["basic_exemption"]))
        return (pensionable * float(r["employee_base_rate_pct"]) / 100,
                pensionable * (_num(r["employee_additional_rate_pct"]) or 0.0) / 100)

    def qpip_premium(self, year, earnings):
        """Quebec Parental Insurance Plan (2006 on); a year not in qpip.csv uses the latest one."""
        if year < min(self.qpip):
            return 0.0
        r = self.qpip[min(year, max(self.qpip))]
        premium = earnings * float(r["employee_rate_pct"]) / 100
        return min(premium, float(r["max_employee_premium"]))

    def ei_premium(self, year, earnings, quebec=False):
        """Assumes the earnings were spread evenly over the whole year."""
        r = self.ei[year]
        annual, back = None, year
        while annual is None:                      # 1995: maximum not sourced, use 1994's
            q = self.ei[back]
            annual = _num(q["max_annual_insurable_earnings"])
            if annual is None and q["max_weekly_insurable_earnings"]:
                annual = 52 * float(q["max_weekly_insurable_earnings"])
            back -= 1
        rate = float(r["employee_rate_pct"])
        if r["employee_rate_pct_from_july"]:
            rate = (rate + float(r["employee_rate_pct_from_july"])) / 2
        if quebec and r["quebec_employee_rate_pct"]:   # lower rate since Quebec runs its own parental plan
            rate = float(r["quebec_employee_rate_pct"])
        return min(earnings, annual) * rate / 100

    # ---- federal --------------------------------------------------------
    def federal(self, year, earnings, quebec=False):
        p = self.params[("CA", year)]
        cpp_base, cpp_enhanced = (self.qpp_contribution if quebec else self.cpp_contribution)(year, earnings)
        cpp = cpp_base + cpp_enhanced
        ei = self.ei_premium(year, earnings, quebec)
        qpip = self.qpip_premium(year, earnings) if quebec else 0.0
        amounts = 0.0
        if "basic_exemption" in p:                 # exemptions and deductions (to 1987)
            deduction = min(earnings * p["employment_deduction_rate_pct"] / 100,
                            p["employment_deduction_max"])
            net = earnings - deduction - cpp - ei
            taxable = max(0.0, net - p["basic_exemption"])
            basic = self.schedule("CA", year, taxable)
        else:                                      # non-refundable credits (1988 on)
            net = taxable = earnings - cpp_enhanced
            amounts = (p["basic_amount"] + cpp_base + ei + qpip
                       + min(earnings, p.get("canada_employment_amount", 0.0)))
            if "supplement_base" in p:             # 1998-1999 low-income supplement
                extra = p["supplement_base"] - p["supplement_phaseout_rate_pct"] / 100 * max(
                    0.0, net - p["supplement_threshold"])
                amounts += max(0.0, extra) * p["supplement_fraction_pct"] / 100
            basic = max(0.0, self.schedule("CA", year, taxable) - amounts * p["credit_rate_pct"] / 100)

        reduction = 0.0
        if "tax_reduction_max" in p:               # 1985 federal tax reduction
            reduction = min(basic, p["tax_reduction_max"]) - p["tax_reduction_phaseout_rate_pct"] / 100 * max(
                0.0, basic - p["tax_reduction_phaseout_threshold"])
            reduction = max(0.0, reduction)

        general = basic * p.get("surtax_general_rate_pct", 0.0) / 100
        surtax = general
        for k in ("1", "2"):
            if f"surtax_high{k}_rate_pct" in p:
                surtax += p[f"surtax_high{k}_rate_pct"] / 100 * max(0.0, basic - p[f"surtax_high{k}_threshold"])
        if "surtax_reduction_base" in p:           # 1998-1999
            relief = max(0.0, p["surtax_reduction_base"] - p["surtax_reduction_rate_pct"] / 100 * max(
                0.0, basic - p["surtax_reduction_threshold"]))
            if year == 1998:
                relief = min(relief, general)
            surtax = max(0.0, surtax - relief * p["surtax_reduction_fraction_pct"] / 100)

        federal_tax = basic - reduction + surtax
        if quebec:                                 # refundable Quebec abatement
            federal_tax -= basic * self.params[("QC", year)]["federal_abatement_pct"] / 100
        return {"cpp": cpp, "cpp_base": cpp_base, "cpp_enhanced": cpp_enhanced, "ei": ei, "qpip": qpip,
                "net_income": net, "taxable_income": taxable,
                "basic_federal_tax": basic, "federal_tax": federal_tax,
                "exemptions": p.get("basic_exemption", 0.0), "credit_amounts": amounts}

    # ---- Quebec (its own return; 1999 on in the data) -------------------
    def quebec(self, year, earnings, fed):
        p = self.params[("QC", year)]
        deduction = min(earnings * p.get("worker_deduction_rate_pct", 0.0) / 100,
                        p.get("worker_deduction_max", 0.0))
        net = taxable = earnings - deduction - fed["cpp_enhanced"]
        amounts = p["basic_amount"]
        if p.get("contributions_credited"):        # to 2007; later folded into the basic amount
            amounts += max(fed["cpp_base"] + fed["ei"] + fed["qpip"], p["contributions_minimum_amount"])
        tax = max(0.0, self.schedule("QC", year, taxable) - amounts * p["credit_rate_pct"] / 100)
        health = 0.0
        for r in self.qc_health.get(year, []):     # health contribution, 2010-2016
            if net > r["over"]:
                health = min(r["cap"], r["base"] + r["rate"] * (net - r["over"]))
        return tax + health

    # ---- provinces that taxed a percentage of basic federal tax ---------
    def provincial_on_federal(self, year, province, fed):
        p = self.params[(province, year)]
        bft, taxable, net = fed["basic_federal_tax"], fed["taxable_income"], fed["net_income"]
        basic = bft * p["rate_pct_of_bft"] / 100
        surtax = 0.0
        for k in ("1", "2"):
            if f"surtax{k}_rate_pct" in p:
                surtax += p[f"surtax{k}_rate_pct"] / 100 * max(0.0, basic - p[f"surtax{k}_threshold"])
        tax = basic + surtax

        if province == "ON":
            if "reduction_basic_amount" in p:
                cut = p["reduction_basic_multiplier"] * p["reduction_basic_amount"] - p["reduction_tax_multiplier"] * tax
                tax -= min(tax, max(0.0, cut))
            elif "reduction_full_below_taxable_income" in p:      # 1985
                if taxable <= p["reduction_full_below_taxable_income"]:
                    tax = 0.0
                elif taxable < p["reduction_zero_above_taxable_income"]:
                    tax -= min(tax, (p["reduction_zero_above_taxable_income"] - taxable) / 2)

        elif province == "MB":
            levy = net * p.get("net_income_tax_rate_pct", 0.0) / 100
            tax += levy
            if "surtax_net_income_threshold" in p and net > p["surtax_net_income_threshold"]:
                tax += max(0.0, levy - p["surtax_basic_credit"])
            cut = 0.0
            if "reduction_net_income_rate_pct" in p:              # 1988 on
                cut = p["reduction_basic"] - levy
            elif "reduction_exemptions_rate_pct" in p:            # 1987
                cut = max(p["reduction_minimum_base"],
                          p["reduction_exemptions_rate_pct"] / 100 * fed["exemptions"]) - levy
            elif "reduction_taxable_income_rate_pct" in p:        # 1986
                if taxable < p["reduction_taxable_income_limit"]:
                    cut = p["reduction_basic"] - p["reduction_taxable_income_rate_pct"] / 100 * taxable
            tax -= min(tax, max(0.0, cut))

        elif province == "AB":
            tax += taxable * p.get("flat_tax_rate_pct_of_taxable_income", 0.0) / 100
            if "reduction_basic" in p:
                cut = p["reduction_basic"] - p["reduction_tax_share_pct"] / 100 * tax
                tax -= min(tax, max(0.0, cut))

        elif province == "BC":
            tax *= 1 + p.get("health_care_surtax_pct", 0.0) / 100

        return tax

    # ---- provinces with their own tax on income (2000 on; Alberta 2001) --
    def health_premium(self, taxable):
        """Ontario Health Premium for a full year (same schedule since 2004)."""
        premium = 0.0
        for r in self.ohp:
            if taxable > r["over"]:
                premium = min(r["cap"], r["base"] + r["rate"] * (taxable - r["over"]))
        return premium

    def provincial_toni(self, year, province, fed):
        p = self.params[(province, year)]
        taxable, net = fed["taxable_income"], fed["net_income"]
        if p.get("credits_use_federal_amounts"):
            amounts = fed["credit_amounts"]
        else:
            amounts = p["basic_amount"] + fed["cpp_base"] + fed["ei"]
        if "family_benefit_basic" in p:            # Manitoba, 2008 on
            amounts += max(0.0, p["family_benefit_basic"] - p["family_benefit_net_income_rate_pct"] / 100 * net)
        gross = self.schedule(province, year, taxable)
        levy = 0.0
        if "net_income_tax_rate_pct" in p:         # Manitoba 2000
            levy = net * p["net_income_tax_rate_pct"] / 100
            gross += levy
            if net > p["surtax_net_income_threshold"]:
                gross += max(0.0, levy - p["surtax_basic_credit"])
        tax = max(0.0, gross - amounts * p["credit_rate_pct"] / 100)
        tax += sum(p[f"surtax{k}_rate_pct"] / 100 * max(0.0, tax - p[f"surtax{k}_threshold"])
                   for k in ("1", "2") if f"surtax{k}_rate_pct" in p)      # Ontario; B.C. 2000

        cut = 0.0
        if "reduction_basic_amount" in p:          # Ontario
            cut = p["reduction_basic_multiplier"] * p["reduction_basic_amount"] - p["reduction_tax_multiplier"] * tax
        elif "reduction_net_income_rate_pct" in p:  # Manitoba 2000
            cut = p["reduction_basic"] - levy
        elif "family_reduction_basic" in p:        # Manitoba 2001-2007
            cut = p["family_reduction_basic"] - p["family_reduction_net_income_rate_pct"] / 100 * net
        elif "reduction_rate_pct" in p:            # British Columbia, 2005 on
            cut = p["reduction_basic"] - p["reduction_rate_pct"] / 100 * max(0.0, net - p["reduction_base_amount"])
        tax -= min(tax, max(0.0, cut))

        if "health_premium_fraction_pct" in p:     # Ontario, 2004 on
            tax += self.health_premium(taxable) * p["health_premium_fraction_pct"] / 100
        return tax

    # ---- everything -----------------------------------------------------
    def tax(self, year, province, earnings):
        """Income tax and payroll premiums on employment income.  Raises KeyError
        or NotImplementedError where the tables do not cover the year."""
        if not self.covers(year, province):
            raise NotImplementedError(f"{province} {year}")
        fed = self.federal(year, earnings, quebec=province == "QC")
        p = self.params[(province, year)]
        if province == "QC":
            provincial = self.quebec(year, earnings, fed)
        elif "rate_pct_of_bft" in p:
            provincial = self.provincial_on_federal(year, province, fed)
        else:
            provincial = self.provincial_toni(year, province, fed)
        income_tax = fed["federal_tax"] + provincial
        premiums = fed["cpp"] + fed["ei"] + fed["qpip"]
        return {"earnings": earnings, "federal_tax": fed["federal_tax"], "provincial_tax": provincial,
                "income_tax": income_tax, "cpp": fed["cpp"], "ei": fed["ei"], "qpip": fed["qpip"],
                "after_income_tax": earnings - income_tax,
                "after_tax_and_premiums": earnings - income_tax - premiums}


def check():
    """Print the model next to the published figures in validation.csv."""
    m = TaxModel()
    print("year prov  income published   model  diff")
    for r in _rows("validation.csv"):
        year, prov, income = int(r["year"]), r["province"], float(r["employment_income"])
        model = round(m.tax(year, prov, income)["income_tax"])
        published = int(r["published_income_tax"])
        print(f"{year} {prov:>4} {income:7.0f} {published:9d} {model:7d} {model - published:5d}  {r['note'][:70]}")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["check"]:
        check()
        sys.exit()
    m = TaxModel()
    incomes = (10000, 20000, 30000, 50000, 80000)
    print("income tax as % of employment income")
    print("year prov " + " ".join(f"{i:>7}" for i in incomes))
    for year in range(1985, 2025):
        for prov in ("QC", "ON", "MB", "AB", "BC"):
            if not m.covers(year, prov):
                continue
            cells = [f"{100 * m.tax(year, prov, i)['income_tax'] / i:7.2f}" for i in incomes]
            print(year, prov, "  " + " ".join(cells))
