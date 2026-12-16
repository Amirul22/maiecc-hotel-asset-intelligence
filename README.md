# MAIECC Hotel Asset Intelligence V3.0

One-page Streamlit consulting dashboard with CSV upload, operating KPIs, 10-year unlevered DCF, value-creation scenarios, sensitivity and report export. All sample data is synthetic.

## Deploy
Upload `app.py`, `requirements.txt`, and `hotel_monthly_sample.csv` to the root of a GitHub repository. In Streamlit Community Cloud choose the `main` branch, entrypoint `app.py`, and Python 3.12. Ensure the file is named exactly `requirements.txt` (not `.txt.txt`).

## Data
One row per year/month/scenario. `scenario` values: Actual, Budget, Last Year. Monetary values AUD, expenses positive. `rooms_available` and `rooms_sold` are room nights. `labour_hours` is paid hours. Last Year rows in the sample are illustrative comparison data.

## Financial definitions
GOP = revenue - departmental expenses - undistributed expenses. NOI = GOP - management fees - property costs. Unlevered FCF = NOI - CAPEX. Year-11 NOI is capitalized to estimate terminal value; sale costs are deducted; discount annual FCF and net exit proceeds. No financing, taxes, working-capital or transaction acquisition costs. Not a certified valuation.
