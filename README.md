# How much do late deliveries hurt customer reviews?

## Context and questions

For an online shop, a late parcel can cost more than the shipping: it can cost a bad review. This project uses about 96,000 real deliveries from Olist, a Brazilian online marketplace (2016-2018), and asks:

1. How do review scores change when a delivery is late?
2. Does it matter if the customer is still waiting when the review is requested?
3. When are deliveries late most often?

## Key findings

**Late deliveries receive low scores far more often.** Only 9% of on-time deliveries get 1 or 2 stars. With a delay of 1-3 days it is 32%, and from 8 days it is 79%.

- **Few deliveries, many bad reviews:** late deliveries are 6.8% of the total, but receive about one third (32.5%) of all low scores.
- **The review is often requested before the parcel arrives:** this happened for 74% of late deliveries with a review. With a similar delay of 1-3 days, customers still waiting give low scores in 60% of cases, against 25% of those who already have the parcel.
- **Delays are concentrated:** the peaks are November 2017 (12%), February 2018 (14%) and March 2018 (19%). In the other months of 2017 and 2018 the share stays below 8%. The few orders from 2016 are not shown in the chart.

**What it means:** two actions are worth testing. Send the review request only after the parcel has arrived, and warn customers early when a delivery is going to be late.

![Power BI dashboard with the main results](images/dashboard.png)

*Dashboard built in Power BI on the star schema described below, here with all states ("Tutte") selected. Decimals use the Italian format. Full-size image: [`images/dashboard.png`](images/dashboard.png).*

![Low scores by situation when the review was requested](images/review_moment.png)

## How the pipeline works

```mermaid
flowchart LR
    A[CSV files] --> B[Bronze<br>original data]
    B --> C[Silver<br>clean tables]
    C --> D{Quality rules}
    D -- passed or accepted --> E[Gold<br>star schema]
    D -- failed --> F[Pipeline stops]
    E --> G[Tables, charts<br>and Power BI files]
```

| Step | What happens | File |
|---|---|---|
| 1. Load | Copies the original files into the database, unchanged | [`load.py`](pipeline/load.py) |
| 2. Silver | Keeps the useful columns and one review per order | [`silver.sql`](sql/silver.sql) |
| 3. Quality | Applies 11 rules and decides whether to continue | [`quality.py`](pipeline/quality.py) |
| 4. Gold | Builds the star schema, then the answers | [`gold.sql`](sql/gold.sql), [`answers.sql`](sql/answers.sql) |
| 5. Report | Saves tables, charts and the files used by the dashboard | [`report.py`](pipeline/report.py) |

### The star schema

One table with the facts, surrounded by the tables used to filter and group them:

```mermaid
erDiagram
    dim_date ||--o{ fact_deliveries : "purchase date"
    dim_state ||--o{ fact_deliveries : "customer state"
    dim_delay ||--o{ fact_deliveries : "delay group"
    fact_deliveries {
        varchar order_id
        date purchase_date
        varchar customer_state
        int delay_id
        int days_late
        int review_score
        boolean reviewed_before_delivery
    }
```

## Data quality: stop or accept?

Not every problem deserves the same reaction. The rules are written in [`quality_rules.yaml`](quality_rules.yaml), with two levels:

- **Error:** the pipeline stops, even for one row. Example: an order without a customer.
- **Warning:** a known imperfection, accepted up to a limit. Above the limit, something has changed and the pipeline stops.

In this run, 6 rules had no problems and 5 had small, accepted ones. For example, 8 orders are marked as delivered but have no delivery date. See the [quality report](results/quality_report.csv).

## Decisions

| Topic | Decision | Reason |
|---|---|---|
| Late delivery | Delivered after the promised day | Delivery on the promised day is on time, at any hour |
| Low score | 1 or 2 stars | Easier to read than an average |
| Several reviews for one order | Keep the most recent answer | It is the customer's latest opinion |
| Orders not delivered | Excluded | Without a delivery date, the delay cannot be measured |
| Limits for warnings | Set after exploring the data | They describe what is normal for this dataset |

## Limits

- The data shows a strong link between delays and low scores, but does not prove the cause. Only an experiment could confirm the effect of changing the review request.
- The review date is the day the request was sent, not the day the customer answered. Some customers may have received the parcel in between.
- Cancelled and lost orders are excluded, so the total impact of delivery problems may be higher.
- The data covers one Brazilian marketplace until 2018 and may not represent other markets.

## How to run it

Tested with Python 3.12.

1. Download the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) from Kaggle.
2. Create the folder `data/bronze` and copy these files into it: `olist_orders_dataset.csv`, `olist_order_reviews_dataset.csv`, `olist_customers_dataset.csv`.
3. On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run_pipeline.py
```

To run the tests, which do not need the dataset:

```powershell
.\.venv\Scripts\python -m unittest
```

## Repository structure

```text
├── run_pipeline.py      runs all the steps
├── quality_rules.yaml   quality rules and accepted limits
├── pipeline/            Python code, one file per step
├── sql/                 transformations and answers
├── tests/               automatic tests on invented data
├── results/             final tables and quality report
└── images/              charts and Power BI dashboard (dashboard.png)
```

## Data source and licence

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The original files are not included here. The tables in `results/` and the charts in `images/` are adapted from this dataset and keep the same licence. The code is under the [MIT licence](LICENSE).

## In breve (italiano)

Pipeline di dati in Python e SQL, con dashboard in Power BI, su circa 96.000 consegne reali di un marketplace brasiliano. Le consegne puntuali ricevono voti bassi nel 9% dei casi, quelle con 8 o più giorni di ritardo nel 79%. Spesso la recensione viene chiesta prima che il pacco arrivi, e in quel caso i voti sono peggiori. Le regole di qualità distinguono tra errori che fermano il processo e imperfezioni note, accettate entro un limite.
