# Weekly Sales Forecasting and Automated Reporting

An end to end pipeline that turns a raw order export into a weekly
sales report on its own. It aggregates orders by week, forecasts the
next four weeks of sales with Prophet, generates a written summary
with a large language model, and runs the whole chain on a weekly
schedule in n8n.

## How the workflow fits together

No single tool does all of this. Each step has one job, and n8n is
the scheduler that calls them in order.

1. **Data source.** A spreadsheet of individual orders. This project
   uses the public Sample Superstore dataset (9,994 orders, 2014 to
   2017). The pipeline only needs three columns, a date, a sales
   amount, and a category, so any order export with those columns can
   be dropped in.
2. **Step 1, weekly summary (Python, pandas).**
   `step1_weekly_summary_public.py` groups orders into weeks starting
   on Monday and produces total sales, order count, the best selling
   category of the week, and the change against the previous week.
3. **Step 2, forecast (Prophet).** `step2_forecast.py` trains a
   Prophet model on the complete weeks and forecasts the next four
   weeks, with an uncertainty interval for every week.
4. **Step 3, report summary (Claude).** `step3_weekly_report.py`
   collects the key figures into a fixed prompt template and calls
   the Claude API to write the summary section of the weekly report.
   Without an API key it saves the finished prompt to a file instead,
   so the step can be tested by hand.
5. **Step 4, scheduling (n8n).** `step4_n8n_workflow.json` is an
   importable n8n workflow. A schedule trigger fires every Monday
   morning, three Execute Command nodes run steps 1 to 3 in order,
   and an email node sends the finished report. The same chain can be
   rebuilt in Make with a scheduled scenario that reads the sheet,
   calls the same scripts through a hosted endpoint, and sends the
   result.

## Method decisions worth explaining

- **Partial weeks are excluded from training.** The first and last
  weeks of the data range cover fewer than seven days. Feeding a one
  day week to the model as if it were a full week would drag the
  forecast down, so the summary table flags them and the forecast
  step drops them.
- **The forecast is reported as a range.** Prophet returns a lower
  and upper bound with every prediction. The weekly report quotes
  the range, because a single point forecast for weekly retail sales
  would claim more precision than the data supports.
- **Seasonality is set to automatic.** With four years of history,
  Prophet enables yearly seasonality on its own, which is what
  captures the December peak in this dataset. With less than two
  years of data it switches yearly seasonality off, because a yearly
  pattern cannot be estimated from a single pass through the year.
- **The summary prompt only allows given numbers.** The template
  instructs the model to use only the figures provided, to invent
  nothing, and to add no metric of its own. Every number in the
  sample report below can be traced back to the two output tables.

## Sample results

Weekly sales across the 209 weeks of the dataset. The two circled
points are the partial weeks at the edges of the range.

![Weekly sales](weekly_sales_chart_public.png)

The latest complete week is the week starting December 18, 2017,
with sales of 23,662 dollars, up 125.4 percent on the previous week,
and Office Supplies as the best selling category.

The forecast for the following four weeks, with intervals:

![Forecast](forecast_chart_public.png)

| Week starting | Forecast | Lower bound | Upper bound |
| --- | ---: | ---: | ---: |
| 2017-12-25 | 16,190 | 9,342 | 22,924 |
| 2018-01-01 | 11,647 | 5,303 | 18,206 |
| 2018-01-08 | 8,703 | 2,300 | 15,586 |
| 2018-01-15 | 8,567 | 2,356 | 14,906 |

The decline after the December peak is the yearly seasonality the
model learned from the four years of history. The full generated
summary for this week is in
[weekly_report_public.md](weekly_report_public.md).

## The same results in Tableau

The charts in this README are drawn by the scripts, because the
scheduled pipeline runs unattended and cannot wait for a person to
open a dashboard tool. For interactive exploration, the file
`tableau_weekly_and_forecast.csv` combines the 207 complete weeks of
actual sales and the four forecast weeks, with the forecast interval,
into one table that Tableau can connect to directly. Built as a
Tableau Public dashboard, it gives the same view as the forecast
chart above, with filters and hover detail.

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 step1_weekly_summary_public.py
python3 step2_forecast.py
python3 step3_weekly_report.py
```

To run step 3 against the Claude API, set the `ANTHROPIC_API_KEY`
environment variable first. To schedule the pipeline, import
`step4_n8n_workflow.json` into n8n, set the folder path in the three
Execute Command nodes, and fill in your own mail credentials in the
email node.

## What this demonstrates

- Data cleaning and weekly aggregation of a raw order export with
  pandas, including mixed date formats and incomplete edge weeks
- Time series forecasting with Prophet, including seasonality
  settings and honest reporting of forecast intervals
- Prompt design that keeps a language model grounded in supplied
  figures only
- Workflow automation with n8n, chaining a schedule trigger, Python
  scripts, an API call, and email delivery
- Data visualisation of both the historical series and the forecast

## Limitations

Weekly retail sales are noisy, so the forecast intervals are wide.
They are a planning range, not a commitment. The model uses no
external information such as promotions or holidays beyond the
seasonality it learns from the history itself, and four weeks is as
far ahead as this setup should be trusted.

## Data source

Sample Superstore, a public sample dataset published by Tableau,
downloaded from
https://huggingface.co/datasets/An-j96/SuperstoreData
