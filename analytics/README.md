# dbt project

Turns the raw CBS and ECB tables into the tested tables behind the dashboard and the prediction model. See the [main README](../README.md) for the whole project.

## Layers

| Folder | Purpose |
|---|---|
| `models/staging` | One cleaned view per source: readable names, dates and types |
| `models/intermediate` | Economic indicators per month and turnover per industry, prepared for the model |
| `models/marts` | Final tables |
| `seeds` | English industry names and the COVID support periods |
| `tests` | Checks written in SQL, next to the ones in the `.yml` files |

## Main tables

| Table | One row per | Used by |
|---|---|---|
| `dashboard_monthly_bankruptcies` | Month and industry | Dashboard |
| `monthly_model_dataset` | Month and main industry | Modelling notebook |
| `dim_industries` | Industry | Other marts |
| `monthly_bankruptcies`, `quarterly_bankruptcies`, `yearly_bankruptcies` | Period, industry and entity type | Analysis and other marts |
| `monthly_bankruptcy_rates` | Month and industry | Analysis |
| `quarterly_business_counts` | Quarter and industry | Other marts |

## Run it

Load the data first with the scripts in `../scripts`, then run this from the `analytics` folder:

```bash
uv run dbt build
```

This builds every table and runs every test. The results go to the `analytics` schema in `../data/bankruptcies.duckdb`. Close any other program that has the database open first.

To browse the models and how they depend on each other:

```bash
uv run dbt docs generate
uv run dbt docs serve
```
