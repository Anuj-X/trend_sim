# Project Log: Business Trend Simulator

A running record of what was done each session and what comes next.
**Newest entry goes at the top.** Copy the template below for each new session.

**Never put secrets, passwords or real business data in this file. The repo is public.**

---

## Quick context (paste this into a new chat to resume)

I'm building a business trend and scenario simulator in Python and Streamlit. The user uploads past monthly business data; the tool forecasts the next year (baseline) and then simulates "what-if" ideas (price change, marketing, new product) against that baseline, with Monte Carlo risk ranges. Stack: Python, pandas, statsmodels (ETS model), Plotly, Streamlit, pytest. Code is split into `app.py` (UI only) and `src/` (data.py, forecast.py, costs.py, scenarios.py, metrics.py), with formulas documented in `docs/model.md`. v0.1 (baseline), v0.2 (refactor, validation, tests) and v0.3 (price lever with cost model and profit comparison) are done; 35 pytest tests pass. Next is v0.4: marketing and new-product levers. GitHub repo: https://github.com/Anuj-X/trend_sim (tests run automatically with GitHub Actions).

---

## Template for a new entry

```
## YYYY-MM-DD: short title

### Done
-

### Decisions made
-

### Problems hit and fixes
-

### Next session starts with
1.
```

---

## 2026-12-21: v0.3 price lever and CI

### Done
- Merged v0.2 and started v0.3 on branch `feature/price-lever`.
- **`docs/model.md`:** wrote down every formula and assumption (drivers, P&L, price lever, cost split, known limits).
- **`src/forecast.py`:** added `baseline_drivers()`. Forecasts `customers` and `revenue` separately (median path), derives `price = revenue / customers`, holds `marketing_spend` flat at the last-12-month average.
- **`src/costs.py`:** `estimate_costs()` fits `costs = fixed + variable_per_customer x customers` on history. Sample data gives fixed about 6,746 and about 54.08 per customer, R² 0.995. Falls back safely if customers never change.
- **`src/scenarios.py`:** `apply_price_change(drivers, price_change, elasticity, start)`. From the start month: `price x (1+p)` and `customers x (1+p)^elasticity`. Rejects invalid inputs (price change at or below -100%, positive elasticity, start out of range). Never modifies the baseline.
- **`src/metrics.py`:** `project_pnl()` (revenue, variable costs, fixed costs, marketing, profit per month), `totals()`, and `payback_month()` (first month from which cumulative extra profit stays above zero).
- **`app.py`:** two tabs. Baseline forecast (as before) and Price change scenario: sliders for price change and start month, elasticity input with an explanatory tooltip, editable cost assumptions, baseline vs scenario chart (profit or revenue), four headline numbers.
- **Tests:** 20 new tests in `tests/test_scenarios.py`. Total **35 passed**.
- Checked the app headlessly: no errors, scenario numbers respond to the inputs.
- **CI:** added `.github/workflows/tests.yml`. On every push to `main` and every pull request, GitHub installs Python 3.13 and `requirements-dev.txt` on a clean machine and runs `pytest`. Merged via PR #3 (`chore/add-ci`). Result: green tick on the commit and a green "Tests | passing" badge at the top of the README.

### Key result on the sample data
+10% price with elasticity -1.2: revenue -1.9%, customers -10.8%, profit about +47,000 over 12 months (revenue falls but profit rises because fewer customers also means lower variable cost). At elasticity -3 the same price rise loses money (about -18,600), and at -4 about -85,000. The outcome depends heavily on the elasticity assumption, which is why Monte Carlo later turns it into a range.

### Decisions made
- **Costs:** estimate the fixed/variable split from history, show it in an editable "Cost assumptions" box, show R² so users know when to distrust it. Assume `costs` excludes `marketing_spend`.
- **Elasticity:** the user enters it directly (default -1.2) with a tooltip guide. It is an assumption, not learned from the data.
- **Demand curve:** constant elasticity `(1+p)^e`, not linear. +10% at -1.2 gives -10.8% customers (not -12%) and stays sensible for large price changes.
- **Scenario tab uses the median baseline** only; uncertainty comes in v0.5.
- Scenario columns required: `revenue`, `customers`, `costs`. `marketing_spend` is optional.

### Problems hit and fixes
- The README badge first showed as a broken image: the URL used the wrong repo name (`trend-sim` instead of `trend_sim`). The badge URL must match the exact GitHub username and repo name. Fixed by editing the README.
- Dot-folders such as `.github` are safest created by typing the full path (`.github/workflows/tests.yml`) as the file name in VS Code, not by downloading them.
- Nothing else blocking. Note: customers and revenue are forecast separately, so the derived price can wobble month to month. Accepted for now; listed under known limits in `docs/model.md`.

### Next session starts with
1. Run `git checkout main` and `git pull`, then `git status`, and confirm everything is merged and up to date.
2. Commit this log.
3. Optional: delete the merged branches on GitHub (`refactor/src-layout`, `feature/price-lever`, `chore/add-ci`).
4. Start v0.4 (plan below). First settle the open decision on where "cost per new customer" comes from.

---

## 2026-12-18: Planning, v0.1, GitHub setup, v0.2

### What we're building
A tool where you upload past business data (monthly revenue, costs, customers, marketing spend) and it:
1. Forecasts the next year if nothing changes (the **baseline**).
2. Simulates a new idea (price rise, more marketing, new product) and compares it with the baseline.
3. Shows risk by running many randomized versions of the year, e.g. "70% chance of profit".

Design rule: the tool must not look more certain than it is. Past data can predict trends but not how a never-tried idea will perform, so users set assumptions and the tool shows ranges.

### Done
- Planned two engines (baseline forecast, scenario layer) with Monte Carlo risk on top.
- Chose the stack: Python, pandas, statsmodels, Plotly, Streamlit.
- **v0.1:** `generate_data.py` makes 3 years of fake monthly data. `app.py` takes a CSV, fits an ETS model (trend + seasonality, damped trend), simulates 500 futures, and plots history, median forecast and a 10-90% range with three summary numbers. Seasonality switches off below 24 months of data, with a warning.
- **GitHub setup:** created the repo, `.venv`, `.gitignore` and README. Ran `git init` and pushed. `git ls-files` confirmed `.venv` is not uploaded.
- Confirmed the app runs on newer library versions (streamlit 1.68, pandas 3.1, numpy 2.5, statsmodels 0.15, plotly 7.2).
- **v0.2:** split the code into `src/data.py` (load, clean, validate) and `src/forecast.py` (model and low/mid/high band). `app.py` is now UI only.
- Data validation gives clear errors for: missing `month` column, invalid dates, duplicate months, fewer than 12 months, no numeric columns. Gaps are filled and column names normalized.
- Added 15 pytest tests. Result: **15 passed**.
- Moved sample data to `data/sample_data.csv`; added `pytest.ini` and `requirements-dev.txt`.
- Replaced deprecated `use_container_width=True` with `width="stretch"`.

### Decisions made
- Keep the engine (`src/`) free of any Streamlit code so it can be tested and the UI swapped later.
- Model business drivers, not just a multiplier on the forecast (formulas now in `docs/model.md`).
- Keep this log in the repo at `docs/PROJECT_LOG.md`; README stays short and public-facing.

### Problems hit and fixes
- Dotfiles like `.gitignore` can be renamed `_gitignore` on upload. Check the name.
- statsmodels 0.15 `simulate()` takes `rng=`, not `random_state=`.
- Tests failed to import `src` unless `src/__init__.py` exists and `pytest.ini` (with `pythonpath = .`) is in the project root.

### Next session starts with
1. Run `git status`. Confirm v0.2 is pushed and merged ("working tree clean", "up to date with origin/main"). If not: branch `refactor/src-layout`, commit, push, open a pull request, merge, then `git checkout main` and `git pull`.
2. Commit this log: `git add docs/PROJECT_LOG.md`, commit, push.
3. Start v0.3 (done, see the 2026-12-21 entry).

---

## Current project structure

```
trend-sim/
├── app.py                  UI only (two tabs)
├── generate_data.py        makes data/sample_data.csv
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt    adds pytest
├── README.md
├── .gitignore
├── data/sample_data.csv
├── docs/
│   ├── PROJECT_LOG.md
│   └── model.md            formulas and assumptions
├── src/
│   ├── __init__.py
│   ├── data.py             load, clean, validate CSV
│   ├── forecast.py         baseline forecast, baseline drivers
│   ├── costs.py            fixed / per-customer cost split
│   ├── scenarios.py        levers (price change so far)
│   └── metrics.py          P&L, totals, payback month
└── tests/
    ├── test_data.py
    ├── test_forecast.py
    └── test_scenarios.py
```

**Run the app:** `streamlit run app.py`
**Run the tests:** `pytest` (they also run automatically on GitHub for every push and pull request)
Both need `(.venv)` active. Git commands do not.

---

## Roadmap

| Version | Contents | Status |
|---|---|---|
| v0.1 | Upload, baseline forecast, chart | Done |
| v0.2 | `src/` refactor, validation, tests | Done |
| v0.3 | `docs/model.md` formulas, price lever, baseline vs scenario chart, profit and payback | Done |
| **v0.4** | Marketing and new-product levers, combined scenario builder | **Next** |
| v0.5 | Monte Carlo risk and probability of profit | Todo |
| v0.6 | Backtesting (hide last 6-12 months, compare), save and compare scenarios, export | Todo |
| v1.0 | Deploy on Streamlit Community Cloud, README screenshot or demo GIF | Todo |

Also to do: GitHub Issues and milestones to track the roadmap. (GitHub Actions CI with README badge: done.) Once milestones exist, link to them here instead of maintaining this table.

---

## v0.4 plan

Goal: add the marketing lever and the new-product lever, and let the user combine all levers (price, marketing, product) into one scenario.

1. **Shared ramp helper.** New ideas don't deliver instantly. Add a small function that turns "starts in month N, reaches full effect after R months" into a 0 to 1 multiplier per month. Reuse it in both levers (and optionally in the price lever later).
2. **Marketing lever** (`src/scenarios.py`): extra monthly spend buys extra customers with a delay and diminishing returns.
   `extra_customers = (extra_spend / cost_per_new_customer) x ramp`, with returns shrinking as spend grows.
3. **New-product lever:** launch month, one-off launch cost, ramp-up months, expected monthly revenue at maturity, and its margin. This is where `payback_month()` becomes meaningful, because there is an upfront cost to recover.
4. **Combine levers:** apply them in sequence to the baseline drivers (price, then marketing, then product), so one scenario can hold several ideas.
5. **App:** replace the single price tab with a "Scenario builder" tab where each lever sits in its own expander with an on/off switch. Keep the baseline tab.
6. **Update `docs/model.md`** with the new formulas and assumptions before or while coding.
7. **Tests:** zero extra spend equals baseline; ramp multiplier goes 0 to 1 and never exceeds 1; more spend never reduces customers; launch cost shows up in the first month; combining levers equals applying them one after another.
8. **Branch** `feature/marketing-product-levers`, pull request, merge.

### Open decisions for the start of v0.4
- Where "cost per new customer" comes from. Options: a user input with a guided default (say, last-12-month marketing spend divided by customers gained), or regress customers on past marketing (usually too noisy). Leaning toward an input with a default.
- Diminishing-returns shape: a simple square-root or saturation curve, kept easy to explain.
- For the new product: does it add its own customers or just revenue? Leaning toward revenue and margin only, to keep it simple.
- Whether the price lever should also get a ramp (customers react gradually) for consistency.

---

## Git routine

Every time you finish a piece of work:
```
git add .
git commit -m "Short description of what you changed"
git push
```

New feature on a branch:
```
git checkout -b feature/name
# work, then add and commit as above
git push -u origin feature/name
```
On GitHub click **Compare & pull request**, then **Merge pull request**. Back in the terminal: `git checkout main`, then `git pull`.
