import io
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='MAIECC Hotel Asset Intelligence', page_icon='🏨', layout='wide')
st.title('🏨 MAIECC Hotel Asset Intelligence')
st.caption('Predict. Optimize. Decide. | Illustrative financial modelling, AUD')

FIELDS = ['rooms_revenue', 'fb_revenue', 'other_revenue', 'departmental_expenses',
          'undistributed_expenses', 'management_fees', 'property_costs', 'capex']
REQUIRED = ['year'] + FIELDS

def sample_data():
    return pd.DataFrame([
        [2023, 26000000, 12500000, 3500000, 19000000, 11200000, 900000, 1600000, 2200000],
        [2024, 28000000, 13500000, 4000000, 20500000, 12000000, 950000, 1700000, 2300000],
        [2025, 30000000, 15000000, 5000000, 22000000, 13000000, 1000000, 2000000, 2500000],
    ], columns=REQUIRED)

def load_csv(file):
    df = pd.read_csv(file, encoding='utf-8-sig')
    df.columns = df.columns.str.strip().str.lower()
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError('Missing columns: ' + ', '.join(missing))
    df = df[REQUIRED].copy()
    for col in REQUIRED:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    if df.isna().any().any():
        raise ValueError('Every required field must contain a valid number. Remove totals, blank rows and currency symbols.')
    if not np.isfinite(df.to_numpy(dtype=float)).all():
        raise ValueError('CSV contains invalid or infinite numbers.')
    if not (df['year'] == df['year'].astype(int)).all() or df['year'].duplicated().any():
        raise ValueError('Years must be unique whole numbers.')
    if (df[FIELDS] < 0).any().any():
        raise ValueError('Revenue and cost inputs must be non-negative. Enter expenses as positive amounts.')
    df['year'] = df['year'].astype(int)
    return df.sort_values('year').reset_index(drop=True)

def calculate(df):
    d = df.copy()
    d['total_revenue'] = d[['rooms_revenue','fb_revenue','other_revenue']].sum(axis=1)
    d['gop'] = d['total_revenue'] - d['departmental_expenses'] - d['undistributed_expenses']
    d['noi'] = d['gop'] - d['management_fees'] - d['property_costs']
    d['fcf'] = d['noi'] - d['capex']
    return d

def forecast(base, growth, expense_growth, capex_pct, management_pct, property_growth):
    rows = []
    prev = base.copy()
    for n in range(1, 12):  # Year 11 supports the terminal value
        row = {'year': int(base['year']) + n}
        for c in ['rooms_revenue','fb_revenue','other_revenue']:
            row[c] = float(prev[c]) * (1 + growth[c] / 100)
        for c in ['departmental_expenses','undistributed_expenses']:
            row[c] = float(prev[c]) * (1 + expense_growth / 100)
        row['management_fees'] = sum(row[c] for c in ['rooms_revenue','fb_revenue','other_revenue']) * management_pct / 100
        row['property_costs'] = float(prev['property_costs']) * (1 + property_growth / 100)
        row['capex'] = sum(row[c] for c in ['rooms_revenue','fb_revenue','other_revenue']) * capex_pct / 100
        rows.append(row)
        prev = row
    return calculate(pd.DataFrame(rows))

sample = sample_data()
with st.sidebar:
    st.header('Data and assumptions')
    uploaded = st.file_uploader('Upload annual hotel P&L CSV', type=['csv'], help='One row per year, AUD amounts; expenses are positive numbers.')
    st.download_button('Download CSV template', sample.to_csv(index=False).encode('utf-8'), 'hotel_financial_template.csv', 'text/csv')

try:
    history = load_csv(uploaded) if uploaded is not None else sample
except (ValueError, pd.errors.ParserError, UnicodeError) as exc:
    st.error(f'Unable to use CSV: {exc}')
    st.stop()

history = calculate(history)
base = history.iloc[-1]
if uploaded is None:
    st.info('Showing hypothetical sample data. Upload your own annual hotel P&L CSV to replace it.')
else:
    st.success(f'Loaded {len(history)} annual records. Forecast starts after {int(base["year"])}.')

with st.sidebar:
    st.subheader('10-year DCF assumptions')
    rooms_growth = st.slider('Rooms revenue growth / year (%)', -10.0, 15.0, 3.0, 0.5)
    fb_growth = st.slider('F&B revenue growth / year (%)', -10.0, 15.0, 2.5, 0.5)
    other_growth = st.slider('Other revenue growth / year (%)', -10.0, 15.0, 2.0, 0.5)
    expense_growth = st.slider('Operating expense growth / year (%)', -5.0, 15.0, 2.0, 0.5)
    management_pct = st.slider('Management fees (% of revenue)', 0.0, 8.0, 2.0, 0.25)
    property_growth = st.slider('Property cost growth / year (%)', -5.0, 15.0, 2.0, 0.5)
    capex_pct = st.slider('Annual CAPEX / FF&E reserve (% revenue)', 0.0, 12.0, 5.0, 0.5)
    discount = st.slider('Discount rate (%)', 5.0, 20.0, 11.0, 0.5) / 100
    exit_cap = st.slider('Exit capitalization rate (%)', 5.0, 15.0, 8.0, 0.5) / 100
    selling_cost_pct = st.slider('Terminal sale costs (%)', 0.0, 5.0, 1.0, 0.25) / 100

f = forecast(base, {'rooms_revenue':rooms_growth,'fb_revenue':fb_growth,'other_revenue':other_growth},
             expense_growth, capex_pct, management_pct, property_growth)
f10 = f.iloc[:10].copy()
f11 = f.iloc[10]
# Terminal value capitalizes year-11 NOI. A normalized year-11 reserve is then
# deducted from terminal value at exit, rather than capitalizing cash flow after CAPEX.
terminal_gross = float(f11['noi']) / exit_cap
terminal_net = terminal_gross * (1 - selling_cost_pct)
periods = np.arange(1, 11)
pv_operating = float(np.sum(f10['fcf'].to_numpy() / (1 + discount) ** periods))
pv_terminal = terminal_net / (1 + discount) ** 10
asset_value = pv_operating + pv_terminal

money = lambda v: f'A${v/1e6:,.2f}M'
st.subheader('Executive performance')
a,b,c,d = st.columns(4)
a.metric(f'{int(base["year"])} Revenue', money(base['total_revenue']))
b.metric('Historical GOP', money(base['gop']))
c.metric('Historical NOI', money(base['noi']))
d.metric('10-year DCF asset value', money(asset_value))
a,b,c,d = st.columns(4)
a.metric('Year 1 forecast revenue', money(f10.iloc[0]['total_revenue']))
b.metric('Year 1 forecast NOI', money(f10.iloc[0]['noi']))
c.metric('PV of operating FCF', money(pv_operating))
d.metric('PV of terminal value', money(pv_terminal))

st.subheader('Historical uploaded financials')
st.dataframe(history.style.format({c:'A${:,.0f}' for c in history.columns if c != 'year'}), use_container_width=True, hide_index=True)

st.subheader('10-year operating forecast')
plot = f10.melt(id_vars='year', value_vars=['total_revenue','gop','noi','fcf'], var_name='Metric', value_name='AUD')
st.plotly_chart(px.line(plot, x='year', y='AUD', color='Metric', markers=True, title='Projected revenue, profit and cash flow'), use_container_width=True)
st.dataframe(f10.style.format({c:'A${:,.0f}' for c in f10.columns if c != 'year'}), use_container_width=True, hide_index=True)
st.download_button('Download 10-year DCF forecast CSV', f10.to_csv(index=False).encode('utf-8'), 'maiecc_10_year_dcf.csv', 'text/csv')

st.subheader('DCF valuation breakdown')
valuation = pd.DataFrame({'Component':['PV of 10 annual FCFs','PV of net terminal value','Indicated unlevered asset value'],
                          'AUD':[pv_operating,pv_terminal,asset_value]})
st.dataframe(valuation.style.format({'AUD':'A${:,.0f}'}), hide_index=True, use_container_width=True)
st.caption(f'Terminal year {int(f11["year"])} NOI: {money(f11["noi"])}; gross terminal value: {money(terminal_gross)}; sale costs: {selling_cost_pct:.2%}.')

st.subheader('DCF sensitivity: discount rate vs exit cap rate')
rates = np.round(np.clip(discount + np.array([-0.02,-0.01,0,0.01,0.02]), 0.01, None), 4)
caps = np.round(np.clip(exit_cap + np.array([-0.02,-0.01,0,0.01,0.02]), 0.01, None), 4)
sensitivity = pd.DataFrame(index=[f'{r:.1%}' for r in rates], columns=[f'{r:.1%}' for r in caps], dtype=float)
for r in rates:
    operating_pv = float(np.sum(f10['fcf'].to_numpy() / (1 + r) ** periods))
    for cap in caps:
        sensitivity.loc[f'{r:.1%}',f'{cap:.1%}'] = (operating_pv + float(f11['noi']) / cap * (1-selling_cost_pct) / (1+r)**10) / 1e6
fig = go.Figure(data=go.Heatmap(z=sensitivity.to_numpy(dtype=float), x=sensitivity.columns.tolist(), y=sensitivity.index.tolist(), colorscale='Blues', text=np.round(sensitivity.to_numpy(dtype=float),1), texttemplate='%{text:.1f}', colorbar_title='AUD M'))
fig.update_layout(xaxis_title='Exit cap rate', yaxis_title='Discount rate', title='Estimated asset value (AUD millions)')
st.plotly_chart(fig, use_container_width=True)

st.warning('Illustrative unlevered DCF, not a formal valuation. Assumes no debt, taxes, working-capital changes or major one-off renovation costs. Forecasts mechanically grow the latest historical year; Year 11 NOI is capitalized at exit, while annual CAPEX is deducted from years 1–10 cash flow. Validate hotel-specific NOI definitions, management contracts, FF&E reserves, terminal capitalization assumptions and market comparables before investment decisions.')
st.caption('MAIECC Global | Predict. Optimize. Decide.')
