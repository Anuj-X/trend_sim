# Trend Simulator

Upload past business data, forecast the next year, and test "what-if" ideas.

## Run it
```
pip install -r requirements.txt
python generate_data.py
streamlit run app.py
```

## Run the tests
```
pip install -r requirements-dev.txt
pytest
```

## Project layout
```
app.py            UI only (Streamlit)
src/data.py       load, clean and validate the CSV
src/forecast.py   baseline forecast with a likely range
tests/            pytest tests
data/             sample data (fake)
```

Your CSV needs a `month` column (e.g. `2024-01-01`) plus numeric columns, with at least 12 months of data (24+ recommended).

## Status
- v0.1: upload CSV, baseline forecast with range
- v0.2: code split into `src/`, data validation, tests
- Next: price lever and baseline vs scenario chart
