# Zippto Night Owl Analytics

🚀 **Live Dashboard:** https://zippto-night-owl-hetkawqgewcascywpebczc.streamlit.app/

📂 **GitHub Repository:** https://github.com/Kalai-092/zippto-night-owl


# Zippto Night Owl – Late-Night Order Profitability Analysis

## Project Overview

This project analyzes whether Zippto's late-night food delivery operations are financially profitable.

The analysis focuses on late-night orders placed between 12:00 AM and 4:00 AM IST, comparing their business performance with daytime orders.

The objective is to understand order patterns, revenue, operational costs, customer behavior, refunds, and the impact of a free-delivery experiment.

## Business Problem

Zippto wants to determine whether its late-night delivery operations generate positive contribution margin or result in financial losses.

The project answers key business questions:

- Are late-night orders profitable?
- Which cities perform poorly during night hours?
- Do night customers place repeat orders?
- Does free delivery increase order frequency?
- Does increased order frequency translate into higher contribution?

## Tools & Technologies

- Python
- Pandas and NumPy
- SQL (SQLite)
- Streamlit
- Plotly
- SciPy and Statsmodels
- Jupyter Notebook

## Project Workflow

1. **Data Cleaning:** Removed duplicate orders, excluded test and non-delivered orders, standardized city names, and converted UTC timestamps to IST.
2. **Data Validation:** Checked duplicate IDs, missing timestamps, unmatched refunds, and data consistency.
3. **Exploratory Data Analysis:** Analyzed order volume, AOV, city-level GMV, hourly trends, and customer behavior.
4. **Unit Economics:** Calculated net revenue, rider cost, packaging cost, store costs, and contribution margin.
5. **SQL Analysis:** Answered all 12 business questions using SQLite.
6. **Experiment Analysis:** Compared control and free-delivery groups using statistical tests and confidence intervals.
7. **Dashboard:** Built an interactive Streamlit dashboard with filters, charts, experiment results, and order-level drilldowns.

## Key Business Findings

| Metric | Result |
|---|---:|
| Total delivered orders | 316,981 |
| Since-launch orders | 173,726 |
| Night order share | 16.89% |
| Night AOV | ₹475.08 |
| Day AOV | ₹575.30 |
| Night contribution/order | -₹21.52 |
| Day contribution/order | ₹97.17 |
| Night repeat customer rate | 85.72% |
| Night refund rate | 4.62% |
| Day refund rate | 2.99% |

## City-Level Night Profitability

| City | Night Contribution / Order |
|---|---:|
| Bengaluru | -₹1.77 |
| Mumbai | -₹9.41 |
| Gurugram | -₹50.65 |
| Hyderabad | -₹52.14 |

Hyderabad has the weakest night contribution per order, followed by Gurugram.

## Free-Delivery Experiment

The experiment compared a control group with a free-delivery group.

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Orders per assigned user | 0.6501 | 0.7467 |
| Contribution per assigned user | ₹40.30 | ₹27.82 |

**Key observations:**

- Free delivery increased night orders per assigned user by 14.85%.
- Contribution per assigned user decreased by ₹12.48.
- The order-frequency difference was statistically significant.
- The conversion-rate difference was not statistically significant.
- The frequency advantage narrowed during the final experiment week, suggesting a possible novelty effect.

## Business Recommendation

A blanket free-delivery rollout is not recommended because the increase in order frequency did not compensate for lost contribution.

Recommended actions:

- Optimize night operations in Hyderabad and Gurugram.
- Run targeted promotions instead of offering free delivery to everyone.
- Evaluate campaigns using contribution per assigned user.
- Monitor repeat behavior, refund rates, and profitability over time.

## Financial Assumptions

- Gross margin on goods: 22%.
- Packaging cost: ₹7 per order.
- Night store operating cost: ₹2,300 per store per night.
- Rider cost varies by delivery hour.
- Night store fixed costs are allocated across all night-enabled store-nights.
- Refund rates are analyzed separately and are not deducted from the contribution-margin calculation.
- AOV represents average gross order value before discounts.

## Project Structure

```text
zippto-night-owl/
│
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   └── cleaned/
├── reports/
├── sql/
│   └── analysis_queries.sql
├── src/
│   ├── 01_data_cleaning.py
│   ├── 02_validate_cleaning.py
│   ├── 03_eda.py
│   ├── 04_unit_economics.py
│   ├── 05_business_questions.py
│   ├── 06_experiment_economics.py
│   ├── 07_load_sqlite.py
│   └── 08_run_sql_queries.py
├── zippto_analytics.db
└── README.md
```

## How to Run

1. Install the required libraries:

```bash
pip install pandas numpy matplotlib plotly streamlit scipy statsmodels
```

2. Run the data-processing scripts in order:

```bash
python src/01_data_cleaning.py
python src/02_validate_cleaning.py
python src/03_eda.py
python src/04_unit_economics.py
python src/05_business_questions.py
python src/06_experiment_economics.py
```

3. Load and execute SQL analysis:

```bash
python src/07_load_sqlite.py
python src/08_run_sql_queries.py
```

4. Launch the dashboard:

```bash
streamlit run dashboard/app.py
```

## Conclusion

The analysis shows that late-night operations currently generate negative contribution after allocating night store fixed costs.

Although free delivery increases order frequency, it reduces contribution per assigned user.

Zippto should focus on city-level cost optimization and targeted incentives rather than maximizing night order volume alone.