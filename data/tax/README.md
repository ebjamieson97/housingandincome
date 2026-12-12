# Income tax parameters

Federal and provincial personal income tax rates, brackets and credits, plus the payroll contributions that feed
into them. They exist so the site can show median employment income after income tax.

Everything is in the dollars of the tax year itself. Nothing is adjusted for inflation.

## Who the numbers describe

One simple filer: single, under 65, no dependants, employment income only. That filer claims what every employee
gets automatically:

- the basic personal exemption (to 1987) or basic personal amount (1988 on)
- the employment expense deduction (to 1987) or Canada employment amount (2006 on)
- relief for CPP/QPP contributions, UI/EI premiums and, in Quebec, QPIP premiums
- low-income tax reductions that are part of the tax calculation itself

Levies charged on the income tax return are counted as income tax: the Ontario Health Premium (2004 on) and the
Quebec health contribution (2010–2016). Left out: refundable credits and benefits (GST/HST credit, property and
sales tax credits, the Quebec solidarity credit and the like), the Quebec credit for a person living alone, and
health premiums billed outside the return (Alberta and B.C. medical premiums).

## Coverage

| Jurisdiction | Years | Not covered |
|---|---|---|
| Federal | 1985–2024 | 1976–1984 |
| Ontario | 1985, 1988–2024 | 1986, 1987 |
| Manitoba | 1985–2024 | |
| Alberta | 1985–2024 | |
| British Columbia | 1986–2024 | 1985 |
| Quebec | 1999–2003, 2005, 2008–2024 | before 1999; 2004, 2006, 2007 |

The missing years are those for which no copy of the official form is openly archived. Ottawa–Gatineau would use
Ontario.

## Files

| File | One row per | Contents |
|---|---|---|
| `brackets.csv` | jurisdiction, year, bracket | Lower bound of each bracket and its rate. Provinces appear from the year they set their own brackets (2000; Alberta 2001; Quebec throughout). |
| `parameters.csv` | jurisdiction, year, parameter | Everything else: basic amounts, credit rates, surtaxes, tax reductions, provincial tax as a percent of federal tax (to 1999/2000). |
| `parameter_definitions.csv` | parameter | What each parameter means and the formula it enters. |
| `cpp.csv` | year | CPP ceiling, exemption and employee rates, 1966–2025. `base_rate_pct` is the part that earns a credit; the rest (2019 on) and the second-ceiling contribution (2024 on) are deducted from income. |
| `qpp.csv` | year | The same for the Quebec Pension Plan, 2001–2024. Before 2001 the QPP matched the CPP. |
| `ei.csv` | year | UI/EI employee rate and maximum insurable earnings, 1972–2025, with the reduced Quebec rate from 2006. |
| `qpip.csv` | year | Quebec Parental Insurance Plan employee rate and maximums, 2006–2023. |
| `ontario_health_premium.csv` | income band | Ontario Health Premium schedule (unchanged since 2004). |
| `quebec_health_contribution.csv` | year, income band | Quebec health contribution, 2010–2016. |
| `validation.csv` | year, province, income | Published tax figures used to check the calculator. |
| `sources.csv` | source | Title, publisher and URL for every value in the `source` columns. |

Jurisdiction codes: `CA` federal, `ON`, `MB`, `AB`, `BC`, `QC`.

## Sources

Every row names its source. Almost all values are read from the official tax forms for that year: the Canada Revenue
Agency's T1 return, Schedule 1 and provincial forms (428), and Revenu Québec's TP-1 return and work charts. Past
years' forms come from the Internet Archive. A source such as `5006-c-08e.pdf` is the CRA's own file name (form
5006-C, tax year 2008); `sources.csv` gives the title and URL pattern for each.

`scripts/fetch_tax_forms.py` downloads the CRA forms.

Each bracket table was checked against the cumulative "tax on base amount" printed on the same form.

## Calculator and checks

`scripts/tax_model.py` turns these tables into tax for a given year, province and employment income:

```
python scripts/tax_model.py          # income tax as % of income, every covered year
python scripts/tax_model.py check    # compare with validation.csv
```

`validation.csv` holds figures from the Canadian Tax Foundation's *Finances of the Nation* comparison tables for a
single taxpayer. The calculator matches them to the dollar for 2004 and 2012 outside Quebec, and within $3 for 2008.
Quebec figures are within $20 where the published table uses the same rules. Each remaining difference comes from a
choice the published table makes and is explained in the `note` column.

## Known limits

- EI 1995: the maximum insurable earnings are not sourced; the calculator uses the 1994 maximum.
- EI 1996 and 1997: the rate is inferred from the published maximum premium.
- QPIP 2024 is not archived; the calculator uses 2023. This matters only above about $91,000.
- QPP second-ceiling contribution (2024) is not recorded. This matters only above $68,500.
- Federal basic personal amount, 2020 on: the value is the maximum; the reduction for very high incomes is not
  recorded.
- Quebec health contribution, 2010–2012: the low-income exemption is not recorded.
- Quebec 1999–2005: the filer takes the larger of the flat amount on the return and their actual
  contributions.
