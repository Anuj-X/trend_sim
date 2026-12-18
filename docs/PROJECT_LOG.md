# Project Log: Business Trend Simulator

A running record of what was done each session and what comes next.
**Newest entry goes at the top.** Copy the template below for each new session.

**Never put secrets, passwords or real business data in this file. The repo is public.**

---

## Quick context (paste this into a new chat to resume)

I'm building a business trend and scenario simulator in Python and Streamlit. The user uploads past monthly business data; the tool forecasts the next year (baseline) and then simulates "what-if" ideas (price change, marketing, new product) against that baseline, with Monte Carlo risk ranges. Stack: Python, pandas, statsmodels (ETS model), Plotly, Streamlit, pytest. Code is split into `app.py` (UI only) and `src/` (data.py, forecast.py). v0.1 and v0.2 are done. Next is v0.3: price lever. GitHub repo: `<paste your repo link here>`.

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
- Model business drivers, not just a multiplier on the forecast (see v0.3 plan).
- Keep this log in the repo at `docs/PROJECT_LOG.md`; README stays short and public-facing.

### Problems hit and fixes
- Dotfiles like `.gitignore` can be renamed `_gitignore` on upload. Check the name.
- statsmodels 0.15 `simulate()` takes `rng=`, not `random_state=`.
- Tests failed to import `src` unless `src/__init__.py` exists and `pytest.ini` (with `pythonpath = .`) is in the project root.

### Next session starts with
1. Run `git status`. Confirm v0.2 is pushed and merged ("working tree clean", "up to date with origin/main"). If not: branch `refactor/src-layout`, commit, push, open a pull request, merge, then `git checkout main` and `git pull`.
2. Commit this log: `git add docs/PROJECT_LOG.md`, commit, push.
3. Start v0.3 (plan below).

---

## Current project structure

```
trend-sim/
├── app.py                  UI only
├── generate_data.py        makes data/sample_data.csv
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt    adds pytest
├── README.md
├── .gitignore
├── data/sample_data.csv
├── docs/PROJECT_LOG.md
├── src/{__init__,data,forecast}.py
└── tests/{test_data,test_forecast}.py
```

**Run the app:** `streamlit run app.py`
**Run the tests:** `pytest`
Both need `(.venv)` active. Git commands do not.

---

## Roadmap

| Version | Contents | Status |
|---|---|---|
| v0.1 | Upload, baseline forecast, chart | Done |
| v0.2 | `src/` refactor, validation, tests | Done |
| **v0.3** | `docs/model.md` formulas, price lever, baseline vs scenario chart, profit and break-even | **Next** |
| v0.4 | Marketing and new-product levers | Todo |
| v0.5 | Monte Carlo risk and probability of profit | Todo |
| v0.6 | Backtesting (hide last 6-12 months, compare), save and compare scenarios, export | Todo |
| v1.0 | Deploy on Streamlit Community Cloud, README screenshot or demo GIF | Todo |

Also to do: GitHub Actions workflow to run tests on every push (with a README badge), and GitHub Issues and milestones to track the roadmap. Once milestones exist, link to them here instead of maintaining this table.

---

## v0.3 plan

1. **Write `docs/model.md`** with the business formulas:
   - `revenue = customers x price x purchases per customer`
   - `profit = revenue - variable costs - fixed costs - marketing - new-idea costs`
   - **Price lever:** price goes up, customers drop by elasticity x the price change. Default elasticity is -1.2 (a 10% price rise cuts volume by about 12%), adjustable by the user.
2. **Build `src/scenarios.py`:** the price lever as a function taking the baseline and assumptions and returning the scenario forecast.
3. **Build `src/metrics.py`:** revenue, profit and break-even month.
4. **Update the app:** sidebar slider for price change, input for elasticity, chart of baseline vs scenario.
5. **Add tests:** a 0% price change equals the baseline; higher elasticity means a bigger demand drop.
6. **Commit on a branch** `feature/price-lever`, open a pull request, merge.

### Open decisions for the start of v0.3
- Which columns the profit calculation uses. The sample data has `revenue`, `costs`, `customers`, `marketing_spend`; we need to decide how costs split into fixed and variable.
- Whether the user enters elasticity directly, or the tool shows a guided default with an explanation.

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
