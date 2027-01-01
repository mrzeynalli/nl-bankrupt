# Bankruptcies in the Netherlands

**How many businesses in each industry will go bankrupt next month?**

This project answers that question with public data. It collects official Dutch statistics, turns them into tested tables, shows them in a live dashboard and predicts next month's bankruptcies for all 20 main industries.

**[Open the live dashboard](https://bankruptcies.mrzeynalli.com)** | [December 2026 predictions](#predictions-for-december-2026) | [Modelling notebook](modelling/modelling.ipynb)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/dashboard-dark.png">
  <img src="docs/dashboard-light.png" alt="Dashboard showing monthly bankruptcies in the Netherlands from January 2009 to November 2026">
</picture>

## In short

- **Data:** 91,305 bankruptcies from January 2009 to November 2026, by month, industry and entity type.
- **Prediction:** about **333 bankruptcies in December 2026**, published here before the official figures.
- **Accuracy:** on 23 months the model had never seen, its error was 4% lower than that of a simple 3-month average. That is a modest gain, and it is reported as such.
- **Main finding:** the calendar and recent bankruptcies predict next month best. Unemployment, inflation, interest rates and consumer confidence did not improve the predictions.

## Predictions for December 2026

Made on 1 January 2027 with data up to November 2026. Statistics Netherlands (CBS) is expected to publish the real figures around 11 January 2027. The [commit history](https://github.com/mrzeynalli/dutch-bankruptcy-forecast/commits/main/modelling/prediction_2026_12.csv) shows when the predictions were saved.

| Industry | Prediction | Likely range | 3-month average | Actual |
|---|--:|:-:|--:|:-:|
| G Wholesale and retail trade | **59.7** | 46–73 | 52.7 | |
| F Construction | **46.3** | 34–58 | 46.0 | |
| M Specialised business services | **38.4** | 27–49 | 36.0 | |
| C Manufacturing | **28.9** | 19–38 | 28.7 | |
| K Financial institutions | **28.7** | 19–38 | 27.7 | |
| N Renting and other business support | **26.5** | 17–35 | 23.7 | |
| I Accommodation and food serving | **26.1** | 17–35 | 25.0 | |
| H Transportation and storage | **24.3** | 16–33 | 21.7 | |
| Q Health and social work activities | **14.5** | 8–21 | 14.3 | |
| J Information and communication | **14.2** | 8–21 | 13.7 | |
| S Other service activities | **6.9** | 4–10 | 5.7 | |
| R Culture, sports and recreation | **4.4** | 2–7 | 4.3 | |
| P Education | **4.4** | 2–7 | 5.3 | |
| L Renting, buying, selling real estate | **4.3** | 2–7 | 4.3 | |
| A Agriculture, forestry and fishing | **3.2** | 1–5 | 3.3 | |
| E Water supply and waste management | **1.0** | 0–2 | 0.3 | |
| D Electricity and gas supply | **0.9** | 0–2 | 0.7 | |
| B Mining and quarrying | **0.1** | 0–1 | 0.0 | |
| O Public administration and services | **0.1** | 0 | 0.0 | |
| T Activities of households | **0.1** | 0 | 0.0 | |
| **Total** | **332.9** | | **313.3** | |

**How to read the ranges:** they come from the model's own past errors and were designed to contain the real number 8 times out of 10. On 2025 and 2026 they did so 88% of the time, so they are slightly wider than intended. The ranges cannot be added up into a range for the total.

The same numbers are in [`prediction_2026_12.csv`](modelling/prediction_2026_12.csv). The last column will be filled in once CBS publishes.

## What the data shows

- **Peak and low:** bankruptcies peaked at 9,431 in 2013 and fell to 1,818 in 2021, when COVID support was open. They rose again to 4,270 in 2024.
- **Now:** the 12 months to November 2026 had 3,560 bankruptcies, 3.5% fewer than the 12 months before.
- **Largest industries:** in those 12 months, trade (600), construction (530) and specialised business services (431) had the most bankruptcies. Together that is 44% of the total.
- **Size is not risk:** specialised business services had 8 bankruptcies per 10,000 businesses, and manufacturing had 35.
- **The calendar matters:** August is on average 10% below the monthly average of its year. Months with five Tuesdays are 11% above it, and months with four are 6% below.
- **Entity type:** 88% of recent bankruptcies were companies and institutions, and 12% were sole proprietors.

## Dashboard

The [dashboard](https://bankruptcies.mrzeynalli.com) makes these patterns easy to explore.

![Industry ranking, sub-industry map, size against risk, and change from the year before](docs/dashboard-industries.png)

| Question | View |
|---|---|
| How is it developing? | Trend by month, quarter or year, in total or per industry |
| Which industries? | Ranking, map of sub-industries, size against risk, change from the year before |
| When in the year? | Calendar effects and a month-by-month heatmap |
| Which businesses? | Companies against sole proprietors, and all businesses by company size |

You can filter by period, industry and entity type, select several industries at once, and switch between counts and rates. It works on phones and has a light and a dark mode.

## How it works

```mermaid
flowchart LR
    CBS[CBS open data] --> Scripts[Python ingestion]
    ECB[ECB data] --> Scripts
    Scripts --> DB[(DuckDB)]
    DB --> dbt[dbt models and tests]
    dbt --> DM[dashboard_monthly_bankruptcies]
    dbt --> MM[monthly_model_dataset]
    DM --> Dashboard[Live dashboard]
    MM --> Model[XGBoost model]
    Model --> Predictions[Monthly predictions]
```

1. **Collect.** Four Python scripts download the data and save the raw files before loading them. A release that is already saved is not downloaded again.
2. **Transform.** dbt cleans the data in staging models and builds the final tables. The dashboard and the model each read one table made for them.
3. **Test.** 48 data tests check, for example, that companies and sole proprietors add up to the total, and that the model never sees information from the future.
4. **Use.** The dashboard and the notebook read those tested tables.

### Tech stack

| Part | Tools |
|---|---|
| Ingestion | Python 3.13, httpx, CBS OData v4 API, ECB data API |
| Storage | DuckDB |
| Transformation and testing | dbt Core, SQL |
| Modelling | XGBoost, scikit-learn, pandas, Jupyter |
| Dashboard | HTML, CSS, JavaScript and SVG, with a small Python server |
| Hosting | Linux server, systemd, nginx, Let's Encrypt |
| Packages | uv |

### Data sources

| Source | Data | Frequency |
|---|---|---|
| [CBS 82244NED](https://www.cbs.nl/nl-nl/cijfers/detail/82244NED) | Bankruptcies by industry and entity type | Monthly |
| [CBS 81589NED](https://www.cbs.nl/nl-nl/cijfers/detail/81589NED) | Number of businesses by industry and size | Quarterly |
| [CBS 85806NED](https://www.cbs.nl/nl-nl/cijfers/detail/85806NED), [85809NED](https://www.cbs.nl/nl-nl/cijfers/detail/85809NED), [85828NED](https://www.cbs.nl/nl-nl/cijfers/detail/85828NED) | Turnover in manufacturing, construction, and trade and services | Monthly and quarterly |
| [CBS 80590ned](https://www.cbs.nl/nl-nl/cijfers/detail/80590ned) | Unemployment | Monthly |
| [CBS 83693NED](https://www.cbs.nl/nl-nl/cijfers/detail/83693NED) | Consumer confidence | Monthly |
| [CBS 86144NED](https://www.cbs.nl/nl-nl/cijfers/detail/86144NED) | Inflation (HICP) | Monthly |
| [ECB Data Portal](https://data.ecb.europa.eu) | 3-month Euribor and the rate on new loans to Dutch companies | Monthly |

## Predictive model

### What it predicts

One number per industry: the bankruptcies in the next month. The forecast is designed for around the 11th, when CBS publishes the month before. Each input is delayed to match when it is normally published, so the model only uses what would have been known at that moment.

The dataset has 4,080 rows: 20 industries over 204 months. The last 20 rows are the month to predict.

### Choosing the inputs

24 inputs were tested by removing one group at a time and measuring the error again. These are the average errors on 2017–2024, where all inputs together score 3.35:

| Group removed | Error without it | Decision |
|---|--:|---|
| Calendar: month and number of Tuesdays | 3.71 | Keep |
| Last year: same month and 12-month average | 3.55 | Keep |
| Recent months: last 3 months and their average | 3.46 | Keep |
| Turnover change | 3.38 | Keep |
| Industry | 3.37 | Keep |
| Number of businesses | 3.35 | Remove |
| COVID support and tax repayment | 3.34 | Keep, a judgement call |
| Economy: unemployment, confidence, inflation, interest rates | 3.30 | Remove |
| National bankruptcy trend | 3.25 | Remove |

The removals were then tested in combination, which left 12 inputs.

### Comparing models

Models were compared with an expanding window: each was trained on all earlier years and checked on the next one, for every year from 2017 to 2024. The training data grows each time and never includes the future. The error is the mean absolute error: how many bankruptcies a prediction is off, per industry per month. **Lower is better.**

| Model | Error |
|---|--:|
| **XGBoost** | **3.24** |
| XGBoost and Poisson regression averaged | 3.24 |
| Random forest | 3.31 |
| Poisson regression | 3.33 |
| 3-month average | 3.47 |
| 12-month average | 3.63 |

XGBoost tied with the combination, so the simpler option won. Its inputs and settings were chosen on these same years, which gives it a small advantage here. That is why the final test uses other years.

### Final test

January 2025 to November 2026 was set aside and not used for any choice above.

| Model | Error |
|---|--:|
| **XGBoost** | **3.20** |
| 3-month average | 3.33 |
| 12-month average | 3.33 |

- XGBoost beat the 3-month average in 13 of 20 industries and 14 of 23 months.
- The largest gains were in transportation (18% lower error), construction (12%) and hospitality (10%).
- It did worse in trade, the largest industry (7.95 against 7.32).

### Limitations

- The improvement is small, and 14 of 23 months is not enough to prove that it is consistent.
- Monthly counts are noisy. In the larger industries the typical error is 4 to 8 bankruptcies.
- The model cannot foresee shocks such as a pandemic or a new support scheme.
- CBS has no turnover data for 10 of the 20 industries.
- The input delays are based on recent publication dates. Later revisions of the data are not taken into account.
- CBS moved financial holdings to other industries in July 2023 and removed solar panel owners in July 2025. Rates for those industries are not comparable across these dates.
- The latest months are provisional. Counts are not corrected for the number of court session days, so they can differ from the CBS headline figure.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and Git.

```bash
git clone https://github.com/mrzeynalli/dutch-bankruptcy-forecast.git
cd dutch-bankruptcy-forecast
uv sync

uv run python scripts/ingest_bankruptcies.py
uv run python scripts/ingest_business_counts.py
uv run python scripts/ingest_economic_indicators.py
uv run python scripts/ingest_interest_rates.py

cd analytics
uv run dbt build
cd ..

uv run python dashboard/server.py
```

The dashboard then runs at http://localhost:8050. For the model, open `modelling/modelling.ipynb` and run all cells. Newer CBS data moves the month to predict forward, so your results will change with it.

DuckDB allows one program at a time to write to the database. Close any open DuckDB window before running the scripts or dbt.

### Project structure

```
scripts/      download the CBS and ECB data
analytics/    dbt project: staging, intermediate and mart models, seeds and tests
dashboard/    web page and server
modelling/    notebook and predictions
deploy/       nginx and systemd configuration
docs/         images for this page
```

## Next steps

- Compare the December predictions with the real figures, and repeat this every month to build a track record
- Explain individual predictions with SHAP
- Run the monthly update automatically

## Licence

The code is available under the [MIT licence](LICENSE).

CBS data is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Interest rates come from the European Central Bank. This is an independent project, not affiliated with either.
