# Fashion Evolution Analyzer

A beginner-friendly Python project for exploring the digitized Mary A. Barton Fashion Illustration Collection at Iowa State University.

## Data source

- Collection page: https://digitalcollections.lib.iastate.edu/fashionplates
- Metadata JSON: https://digitalcollections.lib.iastate.edu/fashionplates/assets/data/metadata.json

The collection page describes the broader collection as spanning 1776–2003, while its current digital collection timeline is listed as 1802–1922 with 270 image items. The app inspects the downloadable JSON at runtime and calculates the actual date range from records with parseable dates; it does not assume every year is represented.

## What the app does

- Downloads and preserves the original metadata JSON in `data/raw/metadata.json`.
- Cleans a separate copy using Pandas.
- Trims surrounding whitespace and extracts years from the source date field.
- Removes only repeated non-empty `objectid` identifiers. Similar titles are not considered duplicates.
- Preserves missing values rather than inventing data.
- Produces a cleaning report and cleaned CSV.
- Displays decade/year counts, text-keyword category indicators from titles/descriptions, a searchable data table, and CSV downloads.
- Counts each record at most once per keyword category, even when a keyword is repeated in the text. These categories are heuristic indicators, not official archive classifications.
- Interface ("Midnight Fashion Archive"): sidebar navigation with five pages (Home, Fashion Timeline, Data Analysis, Archive Explorer, About Project). Every page reads the same cleaned DataFrame, which is loaded and cleaned once and cached.

## Important limitation

The number of records in a digitized archive measures what is represented in that archive, not the popularity of a fashion style among the general public. Missing years do not mean that fashion did not change in those years. The current metadata has the same five broad subject tags on every record, so subject counts cannot distinguish the items. Text-keyword indicators are used as an additional exploratory view; they depend on the words in titles/descriptions and are not verified garment labels. Neither subject counts nor keyword mentions should be interpreted as a complete measure of real-world fashion prevalence.

## Run on Windows 11

1. Install Python 3.11 or a compatible version from https://www.python.org/downloads/ and enable **Add Python to PATH** during setup.
2. Extract the project ZIP to a normal folder.
3. Open that folder in Visual Studio Code.
4. Open Terminal > New Terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run this command in the current terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

The browser should open the dashboard. The first data download requires an internet connection. After the first successful download, the raw JSON is cached locally; use the sidebar refresh button to download it again.

## Run on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Note on `events-fc.json`

The Fashion Calendar events file (event listings, not illustrations) is not used by the dashboard. If it is added later, it must be shown as a separate source with its own meaning, never as image or popularity data.

## Run tests

```powershell
pytest -q
```

Tests use small illustrative records to test cleaning logic; they are not presented as real archive records and are not used in the dashboard.

## Project structure

```text
fashion_evolution_analyzer/
├── app.py
├── pytest.ini
├── requirements.txt
├── .streamlit/
│   └── config.toml        # Midnight Fashion Archive theme colors
├── README.md
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py   # download + cleaning (unchanged)
│   ├── analysis.py        # counts, filters, summaries used by every page
│   └── ui.py              # CSS and small UI helpers
├── tests/
│   ├── test_data_pipeline.py
│   └── test_analysis.py
├── data/
│   ├── raw/
│   └── processed/
└── reports/
```
