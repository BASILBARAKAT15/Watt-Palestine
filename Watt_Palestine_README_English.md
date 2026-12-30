# Watt Palestine

A local, home-use application for estimating electricity grid consumption and bills in shekels, and understanding the impact of appliances, tariffs, and solar energy, as well as comparing scenarios. It works without an external account and without an internet connection after installation. It does not upload or share bills. The external links on the tariff screen are optional.

## Running on Windows

From inside the project folder, double-click `setup.bat` for the first-time installation, then `run.bat` for normal use. The setup process looks for an existing environment or Python 3.11 or later, and can use the local Python copy bundled with the working environment. An internet connection is required only for the initial installation. After recreating the environment, run the file from its new path if the project has been moved to another computer. You do not need to activate the environment in PowerShell.

```powershell
cd C:\Users\HP\Downloads\watt
.\setup.bat
.\run.bat
```

If Python is installed on the system-wide PATH, the following equivalent commands can be run from the project root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.prepare
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Open the [calculator](http://127.0.0.1:8000) or the [local API documentation](http://127.0.0.1:8000/docs). Stop the server by pressing Ctrl+C in its window. If the port is already in use, make sure another server is not running. SQLite retains the history between runs. The application is intended for one local user; do not expose it to the network or share the database. Do not load Joblib files from unknown sources.

## Quick tour

1. Select the governorate and locality by their Arabic or English names. The search results show the ID and translation status. Some names appear more than once, so verify the code.
2. Select the month, year, and period length from 28 to 31 days. The tariff validity check starts on the first day of the month and covers the specified number of days; the default period is 30 days. Select the meter type. Enter the provider's price or choose the historical reference if one appears. You can complete the energy calculation without a price.
3. Choose one method and enter the values. The estimate updates automatically. The Calculate button takes you to the result. The Nablus example shows a 300 kWh subscriber at the 2025 tariff, assuming zero tax and fees for illustrative purposes only.
4. Save the estimate. Select two records to compare, or open a record to view its original result. Editing and then updating replaces the record after recalculation. Opening a record, changing its data, and then saving the estimate creates another copy. Export from the saved records and print from the result card.
5. The annual line chart represents the latest saved estimate for each month at the same location and year, replacing the displayed month with the current estimate. The bars show the average of the available months in each season of the selected year. Winter is December, January, and February. Interpret different household scenarios separately because grouping by location does not identify a household. Missing months are not interpolated or filled with zero. Simulation predictions are kept separate from other predictions. Hover over chart elements to see details.

## Architecture and technologies

FastAPI serves the interface and requests from the same origin. Pydantic validates fields and supports Arabic numerals. OpenPyXL reads the workbook and writes reports, while SQLite stores estimate inputs, results, price sources, and timestamps. The frontend files are served locally, along with local Swagger assets. The interface uses HTML5, CSS Grid, Flexbox, JavaScript, SVG, and the locally licensed Cairo font. The training modules use Pandas, NumPy, Scikit-learn, and Joblib.

```text
backend/
  main.py                 API routes and frontend service
  config.py schemas.py    Paths and data models
  database.py             Storage and export
  prepare.py launch.py    Setup checks and launch
  services/               data_loader, tariff_service, consumption_service
frontend/
  index.html style.css app.js charts.js icons.js
  assets/                 House illustration, logo, font, and its license
ml/                       preprocessing, train_model, predict, generate_demo_data
  models/                 Separate files for the real model and demo model
data/
  tariffs/                Source registry and tariff table
  processed/              Standalone reference copy of the workbook
  training/               Simulated data
  history.sqlite3         Local history
notebooks/                Watt_Palestine_ML.ipynb
tests/                    Server, machine-learning, and browser tests
```

## Original workbooks

- `Watt_Palestine.xlsx` is the primary source. Row 6 contains the headers in the PS sheets. `PS_Calc` contains an example, `PS_Localities` is the locality directory in columns B to L, `PS_Tariffs` contains prepaid tariff references, and `PS_Bills` contains bills in columns B to U. The `raw_data` and `columns` sheets are for the Jordanian reference only.
- At the time of inspection, `PS_Localities` contained 924 unique IDs and 902 distinct Arabic names across 16 governorates, including 84 localities in Nablus. There are 756 names from the source and 168 approximate translations. The directory includes PCBS17 and HDX19, and their boundaries may overlap. Similar names are not merged. There are 747 GEN25 codes, 32 JER25 codes, and 145 CHECK codes. IDs remain text values.
- To add a locality, keep the original workbook as a backup and use a working copy with the same name. Add a row starting at row 7 with a unique text ID, governorate, both names, area, name reference, code, reference price and its status, display label, and translation status. Use `CHECK` when verification is missing. The backend maps H to code B in `PS_Tariffs` and reads E, G, and the H link, so it does not require the stored result of formula I. Restart the server. If the workbook is missing, manual calculation remains available without locality selection.
- Inspection of `electricity_bills_raw.xlsx` and the reference notebook is documented in [Project Explanation](PROJECT_EXPLANATION.md). Jordanian references are excluded from calculations and training. `PS_Bills` was empty when the project was created.

## Tariffs and their sources

See the [source registry](data/tariffs/tariff_sources.csv) and the [table](data/tariffs/verified_tariffs.json). Review date: December 30, 2026. An effective price has not been confirmed for all areas, nor have the mandatory tax and fee rates. These references do not apply to private generators.

- [WAFA, reporting on the Energy Authority on March 10, 2025](https://www.wafa.ps/Pages/Details/116651), published a flat residential prepaid price before tax of 0.5551 shekels per kWh, and 0.5057 for Jericho and the Jordan Valley. The publication date does not establish when the price took effect or when it expires. `JER25` applies to Jericho and the Jordan Valley. Do not use the general price for Jerusalem or Gaza. Verify the price especially in the northern Jordan Valley.
- [MAS Institute, Table 1, page 7](https://mas.ps/cached_uploads/download/2025/05/07/special-bulletin-18-arb-1746604680.pdf#page=7) lists five monthly tiers from the Electricity Regulatory Council for 2025. The `POST25` option is for historical comparison within `GEN25` only. A complete Jericho tariff table was not available. Therefore, enter the tiers manually in other areas or display consumption only.
- The [South Electricity Company file](https://selco.ps/files/tarif.pdf) is insufficient to determine whether the tariff is in effect, the meter type, or whether tax is included. It is excluded from pricing. No particular provider is assumed for any village.

To update the data, add a new record using the fields already defined in the JSON; do not delete old records. Assign a unique ID and specify the governorate scope or locality ID, and the provider if it is specific; use the `residential` category and meter type, a price in shekels or continuous tiers, tax status and source, publication date, and validity period in `YYYY-MM-DD` format. `vat_rate` is recorded in percentage points, and `fixed_monthly_fee` is the total monthly fee including tax. Use `verified` only after verification and only with a confirmed `effective_from` date. The engine prioritizes the specified location, then the provider, then the latest effective start date covering the entire period. Keep `CHECK` until the scope is verified and the locality code is updated. Restart after any change. To reproduce the separate workbook copy, use the following command after saving a copy of any local changes to the processed version.

```powershell
.\.venv\Scripts\python.exe -c "from backend.prepare import update; update()"
```

## Calculations

- Direct consumption, or the current meter reading minus the previous reading. The end-of-month forecast multiplies grid consumption through the current day by the period length and divides it by the elapsed days. The remaining cost is the difference between the cumulative energy costs.
- An appliance's energy in kWh equals watts × quantity × daily hours × days × operating percentage ÷ 100,000, when the percentage is entered from 0 to 100. Enter actual operating hours with 100%, or the connected duration with an operating percentage. Do not combine the appliance method with a meter reading. Check the appliance's rated power on its label.
- Convert agoras to shekels by dividing by 100. Cost equals energy multiplied by the unit price, or the sum of the tier portions multiplied by their respective prices. Enter cumulative tier boundaries as 0 to 160, then 160 to 250, and so on, leaving the final upper limit blank. Do not count a boundary point twice. Do not convert a monthly tariff into a daily tariff.
- The backend uses `Decimal` and rounds final amounts to the nearest agora. For a price that excludes tax, an energy tax is added as a percentage, followed by the fees including tax. For a tax-inclusive price, tax is not added a second time. If required fees or tax are not entered, the total remains unknown. A separate recommendation is calculated by reducing operating time by one hour, or by the available duration if it is shorter, and comparing energy costs before and after the reduction.
- When entering household load or appliances, only self-consumed solar energy is deducted. Meter readings, the monthly forecast, and the model represent imported energy. Optional imported energy is matched against the calculated grid quantity for verification. Enter solar data for the full period. Exports are not credited without an explicit agreed price. If the credit is greater than the cost, the negative figure is an arithmetic difference and does not establish an entitlement to a payment.

## Training

Use a working copy of the workbook. In `PS_Bills`, starting at row 7, enter one real grid bill for each household and period, with an anonymous `household_id`, `period_start` as an Excel date, `locality_id` as text from the directory, `period_days` as the number of days, and `kwh` as grid consumption. Complete the known household characteristics before prediction, following the row 6 headers, and use Yes or No for binary fields. Do not enter names, account numbers, or simulated data. Close the workbook and restart after training.

```powershell
.\.venv\Scripts\python.exe -m ml.train_model
.\.venv\Scripts\python.exe -m ml.train_model --grouped
```

The second command is an alternative experiment for unseen households and replaces the saved model if it succeeds. The notebook uses the time-based split. The project's initial requirement is 100 complete bills, 6 different months, and at least 5 households, with at least 60 training records and 10 validation records and variation in the target. Meeting the minimum does not guarantee that the data represents the population. The time-based split uses approximately the latest five start dates and excludes overlapping periods. Preprocessing is fitted within the training set. It compares MAE, MSE, RMSE, and R² for six models, retrains the model with the lowest MAE on valid records, and saves `real.joblib` and `real.json`. Validation data was used for model selection, so an independent test is required when available. Retrain when the data changes and check the release date before relying on the model.

The educational demo is disabled by default. To regenerate it, run the following two commands, then enable the simulation switch in the AI method.

```powershell
.\.venv\Scripts\python.exe -m ml.generate_demo_data
.\.venv\Scripts\python.exe -m ml.train_model --demo
```

This produces 5,040 independent records in `data/training`, marked with `is_synthetic`, with appliance power, hours, and pre-tax costs based on the `GEN25` scenario. Demo files are separate. Their metrics do not represent actual Palestinian performance.

## API and testing

All the following routes are under `/api`. See [Swagger](http://127.0.0.1:8000/docs) for request fields. Input errors return status 422 with `detail` in Arabic.

| Method | Routes | Purpose |
| --- | --- | --- |
| GET | `health`, `governorates`, `localities?governorate=نابلس&q=بيت` | Status and search |
| GET | `tariffs`, `tariffs/11150920`, `appliances` | Tariffs and appliances |
| POST | `calculate`, `predict`, `predict-month`, `appliance-consumption`, `recommendations` | Estimation and savings |
| GET | `model/status`, `model/metrics` | Add `?demo=true` for the demo |
| GET and POST | `history` | View and save |
| GET, PUT, and DELETE | `history/{id}` | Open, update, and delete |
| GET | `export/csv`, `export/excel` | Download the history |

```json
{"mode":"direct","location_id":"11150920","kwh":300,"tariff":"reference","vat":0,"fees":0}
```

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Additional browser tests use Edge, Node.js, and trained demo data. They create a temporary database and use a separate port. The test tool must be installed once.

```powershell
npm.cmd install --prefix .qa playwright-core
.\.venv\Scripts\python.exe -m tests.browser
```

The calculation is an estimate. It does not handle tariff changes during a period, automatic net-metering policies, or future outages. The monthly forecast may be affected by changes in behavior or electricity availability hours. The household description is not used to add unmeasured estimated factors.
