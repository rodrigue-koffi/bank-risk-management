# Bank risk measurement: credit, market and counterparty risk

Redesign of the risk measurement framework of a fictitious bank, the Banque Fictive du Centre (BFC), carried out as a simulated engagement.
The scope covers credit risk (IRB, IFRS 9), market risk (VaR, ES, FRTB) and counterparty credit risk (EE, PFE, CVA, SA-CCR), from raw data to the risk committee memo.
All data is public. Model documentation follows the structure expected by an independent model validation function.

Detailed documentation, code comments and the committee memo are in French.

| | |
|---|---|
| As-of dates | credit 31/12/2025 · market 12/11/2026 · yield curve 31/07/2026 |
| Full run | `python -m riskbank.runAll` (about 10 s) |
| Tests | 15 unit tests (`pytest`), linting (`ruff`), GitHub Actions continuous integration |
| Documentation (FR) | [`docs/`](docs): engagement letter, model development reports, validation report, regulatory mapping |
| Committee memo (FR) | [`presentation/noteComiteDesRisques.pdf`](presentation/noteComiteDesRisques.pdf) |

---

## 1. Key results

### Risk appetite dashboard

| Risk | Metric | Value | Limit | Utilisation | Status |
|---|---|---:|---:|---:|:---:|
| Market | Historical VaR 99% 1-day | USD 757k | 900k | 84% | Amber |
| Market | Worst stress loss (combined shock) | USD 4.76m | 6.0m | 79% | Green |
| Counterparty | Peak PFE 97.5% (netted, collateralised) | 0.80m | 1.0m | 80% | Amber |
| Counterparty | CVA (netted, uncollateralised) | 69k | 150k | 46% | Green |
| Credit | 1-year cost of risk, adverse scenario | 39.5% | 45% | 88% | Amber |

Thresholds: green below 80% of the limit, amber from 80% to 100% (alert and action plan), red at 100% or above (escalation to the committee).

### Credit risk (portfolio of 1,000 consumer loans)

| Step | Result |
|---|---|
| Scorecard | 5 variables (current account, duration, amount, savings, age); **gender excluded** (prohibited discriminatory criterion) |
| Discriminatory power (Gini) | development 63% · test 36% · **out-of-time 47%** · **5-fold cross-validation 50% ± 8** |
| Stability (PSI development to out-of-time) | 0.024 (stable, below 0.10) |
| Rating scale | 5 monotonic grades; long-run average PD from 4.5% to 31.2% |
| Regulatory PD | long-run average of annual cohorts 2018-2025 + margin of conservatism (category C: 90% Wilson upper bound, category A: +10%) + 0.05% floor |
| Regulatory LGD (downturn, 30% floor) | homeowners 62% · tenants 87% |
| RWA density on performing EAD | 167% (high-risk portfolio: 30% bad rate) |
| IFRS 9 coverage | stage 1: 13% · stage 2: 28% · stage 3: 68% |
| Reverse stress test | a systemic shock Z = −1.41 (about 1 year in 12) exhausts expected loss plus allocated capital |

### Market risk (USD 33m gross portfolio: gold, Brent, EURUSD, GBPUSD, USDJPY)

| Measure | Value (1-day) |
|---|---:|
| VaR 99% historical / EWMA / Student-t / GARCH | 757k / 503k / 572k / 528k |
| Historical ES 97.5% | 740k |
| Stressed VaR (window May 2019 to April 2020) | 1.19m |
| FRTB 10-day ES with liquidity horizons | 4.36m |
| Historical VaR backtest (1,000 days) | 19 exceptions, Kupiec rejected (p = 1.1%), **amber zone** (multiplier 3.5) |
| EWMA / GARCH VaR backtest | 11 and 9 exceptions, Kupiec accepted, green zone |
| Worst historical stress | Covid (March 2020): −3.6m |

### Counterparty credit risk (3 interest rate swaps, 100m notional, one netting set)

| Measure | No netting | Netting | Netting + collateral (10-day MPOR) |
|---|---:|---:|---:|
| EEPE | 0.80m | 0.33m | 0.15m |
| Peak PFE 97.5% | 6.96m | 6.35m | 0.80m |
| CVA (CDS 120 bp, R = 40%) | 96k | 69k | 8k |

The one-factor Hull-White model is fitted to the EIOPA curve; the martingale test error is below 2.6 bp at 10 years.
On the capital side, SA-CCR EAD is **3.0m** against 0.46m under the internal model method (unmargined), a ratio of 6.6.

---

## 2. Conclusions and recommendations to the committee

1. **Market: concentration on Brent.**
   - Following the 2026 oil shock, Brent accounts for almost 100% of VaR (Euler allocation). Gold, weakly correlated with oil, contributes almost nothing.
   - *Recommendation*: reduce or hedge the Brent position from 5m to 3m. EWMA VaR would fall by 34% (503k to 333k) and historical VaR by 17% (757k to 629k).
2. **Market: historical VaR reacts too slowly.**
   - 19 exceptions over 1,000 days, clustered (Christoffersen test borderline at p = 4.9%), leading to the amber zone and a capital multiplier of 3.5 instead of 3.
   - The EWMA and GARCH models pass the tests.
   - *Recommendation*: move the management VaR to filtered historical simulation (FHS) or EWMA.
3. **Counterparty: collateral is the main lever.**
   - Netting reduces EEPE by 59% but peak PFE by only 9%: the portfolio is directional, with 70m payer swaps against 30m receiver swaps.
   - A CSA with daily margining reduces peak PFE by 87%.
   - *Recommendation*: negotiate a CSA. SA-CCR is highly conservative (6.6 times the internal model): document the resulting capital cost.
4. **Credit: robust model, high-risk portfolio.**
   - The out-of-time Gini (47%) is consistent with cross-validation (50%). The gap with the development sample (63%) reflects overfitting on about 400 observations, so the development figure is not used.
   - The adverse-scenario cost of risk uses 88% of its limit.
   - *Recommendation*: tighten origination on grades 4 and 5, in particular maturities above 36 months and borrowers without savings.
5. **Data.**
   - Loan timelines, recoveries and IFRS 9 behaviour are simulated, as the public dataset does not contain them.
   - Credit results illustrate the methodology and are not a basis for real decisions (see the [validation report](docs/validation/rapportValidation.md)).

---

## 3. Charts

| Credit | Market | Counterparty |
|---|---|---|
| ![ROC](outputs/graphes/credit02Roc.png) | ![VaR](outputs/graphes/market03VarMethods.png) | ![Profiles](outputs/graphes/counterparty03Profiles.png) |
| ![PD](outputs/graphes/credit04PdByGrade.png) | ![Backtest](outputs/graphes/market05Backtesting.png) | ![Curve](outputs/graphes/counterparty01Curve.png) |
| ![IFRS9](outputs/graphes/credit07Ifrs9.png) | ![Stress](outputs/graphes/market07StressTests.png) | ![EAD](outputs/graphes/counterparty05Ead.png) |

All 23 charts are in [`outputs/graphes`](outputs/graphes) and the tables (32 CSV files and 4 JSON summaries) in [`outputs/tables`](outputs/tables). Chart labels are in French.

---

## 4. Code structure

```
bank-risk-management/
├── data/raw/                     source data (see data/sources.md)
├── src/riskbank/
│   ├── common/                   config (ALL assumptions), data quality checks, logging, outputs
│   ├── credit/                   data → scorecard → calibration → lgdEad → capital → ifrs9 → stress → validation → pipeline
│   ├── market/                   data → var → backtest → stress → pipeline
│   ├── counterparty/             curve → hullWhite → exposure → cvaSaccr → pipeline
│   ├── riskAppetite.py           limit dashboard
│   └── runAll.py                 full calculation run
├── tests/                        unit tests (mathematical and regulatory properties)
├── outputs/                      charts, tables, logs (regenerated at each run)
├── docs/                         engagement, model documentation, validation, regulation (French)
└── presentation/                 risk committee memo (PDF, French)
```

Conventions:
- **camelCase** for variables, functions, files and outputs.
- One business step per module, each starting with a docstring that sets out the method and its formulas.
- All assumptions live in `common/config.py`; nothing is hard-coded elsewhere.
- A BLOCKING data quality check stops the calculation chain.

## 5. Running the project

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q                     # 15 tests
python -m riskbank.runAll     # regenerates outputs/ and outputs/logs/run.log
```

## 6. Data

| Dataset | Source | Use |
|---|---|---|
| German Credit (UCI, 1,000 loans) | UCI Machine Learning Repository, CC BY 4.0 | credit |
| Daily gold XAUUSD 2015-2026 (closes rebuilt from one-minute bars) | public GitHub repository | market |
| Brent (EIA) and exchange rates (Federal Reserve), via GitHub datasets | public domain / PDDL | market |
| EIOPA risk-free rate curve, France, monthly 2023-2026 | EIOPA | counterparty |

Sources and data quality checks are detailed in [`data/sources.md`](data/sources.md) and [`docs/donnees.md`](docs/donnees.md).

## 7. Known limitations

- **Credit**: small sample of 1,000 loans. Timelines, recoveries and IFRS 9 behaviour are simulated. No off-balance-sheet exposures, hence no CCF.
- **Market**: linear positions only, no options, hence no gamma or vega. The FRTB capital charge is simplified: no NMRF, no default risk charge (DRC), no P&L attribution test.
- **Counterparty**: single rate factor. No wrong-way risk. Accrued coupons ignored. Flat CDS spread.

These limitations are listed, with severity and remediation plan, in the [validation report](docs/validation/rapportValidation.md).
