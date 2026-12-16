import streamlit as st
import pandas as pd
import plotly.express as px

# ======================================
# PAGE CONFIGURATION
# ======================================

st.set_page_config(
    page_title="MAIECC Hotel Asset Intelligence",
    page_icon="🏨",
    layout="wide"
)

st.title("🏨 MAIECC Hotel Asset Intelligence")

st.caption("Predict. Optimize. Decide.")

st.markdown(
    "### Hotel Asset Management & Valuation Dashboard"
)

st.info(
    "Illustrative financial model using hypothetical hotel data."
)

# ======================================
# SIDEBAR ASSUMPTIONS
# ======================================

st.sidebar.header("Hotel Assumptions")

rooms = st.sidebar.number_input(
    "Number of Rooms",
    min_value=1,
    value=300
)

occupancy = st.sidebar.slider(
    "Occupancy (%)",
    40,
    95,
    75
)

adr = st.sidebar.slider(
    "Average Daily Rate (AUD)",
    200,
    600,
    350
)

labour_saving = st.sidebar.slider(
    "Labour Cost Reduction (%)",
    0,
    15,
    0
)

expense_saving = st.sidebar.slider(
    "Other Expense Reduction (%)",
    0,
    12,
    0
)

cap_rate = st.sidebar.slider(
    "Capitalization Rate (%)",
    6.0,
    12.0,
    8.0,
    0.5
)

# ======================================
# BASELINE FINANCIAL DATA
# ======================================

available_rooms = rooms * 365

baseline_occupancy = 0.75
baseline_adr = 350

baseline_room_revenue = (
    available_rooms
    * baseline_occupancy
    * baseline_adr
)

# Fixed illustrative ancillary revenue
ancillary_revenue = 50000000 - (
    300 * 365 * 0.75 * 350
)

baseline_revenue = (
    baseline_room_revenue + ancillary_revenue
)

baseline_labour_cost = 15000000

baseline_other_operating_cost = 20000000

owner_level_deductions = 3000000

# ======================================
# SCENARIO CALCULATIONS
# ======================================

room_revenue = (
    available_rooms
    * occupancy / 100
    * adr
)

total_revenue = (
    room_revenue + ancillary_revenue
)

labour_cost = (
    baseline_labour_cost
    * (1 - labour_saving / 100)
)

other_operating_cost = (
    baseline_other_operating_cost
    * (1 - expense_saving / 100)
)

operating_expenses = (
    labour_cost + other_operating_cost
)

gop = total_revenue - operating_expenses

gop_margin = (
    gop / total_revenue * 100
)

noi = gop - owner_level_deductions

hotel_value = noi / (cap_rate / 100)

revpar = adr * occupancy / 100

goppar = gop / available_rooms

# ======================================
# BASELINE COMPARISON
# ======================================

baseline_gop = (
    baseline_revenue
    - baseline_labour_cost
    - baseline_other_operating_cost
)

baseline_noi = (
    baseline_gop - owner_level_deductions
)

baseline_value = (
    baseline_noi / (cap_rate / 100)
)

value_creation = (
    hotel_value - baseline_value
)

# ======================================
# EXECUTIVE DASHBOARD
# ======================================

st.header("Executive Asset Performance")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Revenue",
    f"A${total_revenue/1e6:,.2f}M"
)

col2.metric(
    "Gross Operating Profit",
    f"A${gop/1e6:,.2f}M"
)

col3.metric(
    "GOP Margin",
    f"{gop_margin:.2f}%"
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "Net Operating Income",
    f"A${noi/1e6:,.2f}M"
)

col5.metric(
    "Hotel Valuation",
    f"A${hotel_value/1e6:,.2f}M"
)

col6.metric(
    "Value Creation",
    f"A${value_creation/1e6:,.2f}M"
)

# ======================================
# PRODUCTIVITY KPIs
# ======================================

st.header("Hotel Productivity")

p1, p2, p3 = st.columns(3)

p1.metric(
    "RevPAR",
    f"A${revpar:,.2f}"
)

p2.metric(
    "GOPPAR",
    f"A${goppar:,.2f}"
)

p3.metric(
    "Labour Cost %",
    f"{labour_cost/total_revenue*100:.2f}%"
)

# ======================================
# REVENUE MIX
# ======================================

st.header("Revenue Intelligence")

revenue_df = pd.DataFrame({
    "Department": [
        "Rooms",
        "F&B and Other"
    ],
    "Revenue": [
        room_revenue,
        ancillary_revenue
    ]
})

fig = px.pie(
    revenue_df,
    names="Department",
    values="Revenue",
    title="Hotel Revenue Composition",
    hole=0.45
)

st.plotly_chart(
    fig,
    use_container_width=True
)

# ======================================
# VALUE CREATION BRIDGE
# ======================================

st.header("Asset Value Creation")

room_revenue_change = (
    room_revenue - baseline_room_revenue
)

labour_savings_amount = (
    baseline_labour_cost - labour_cost
)

expense_savings_amount = (
    baseline_other_operating_cost
    - other_operating_cost
)

bridge_df = pd.DataFrame({
    "Initiative": [
        "Room Revenue Change",
        "Labour Savings",
        "Other Expense Savings"
    ],
    "Annual NOI Impact": [
        room_revenue_change,
        labour_savings_amount,
        expense_savings_amount
    ]
})

fig2 = px.bar(
    bridge_df,
    x="Initiative",
    y="Annual NOI Impact",
    color="Initiative",
    title="Annual NOI Improvement by Initiative"
)

st.plotly_chart(
    fig2,
    use_container_width=True
)

# ======================================
# VALUATION SENSITIVITY
# ======================================

st.header("Hotel Valuation Sensitivity")

cap_rates = [
    0.06,
    0.07,
    0.08,
    0.09,
    0.10,
    0.11,
    0.12
]

valuation_df = pd.DataFrame({
    "Capitalization Rate": [
        f"{rate*100:.1f}%"
        for rate in cap_rates
    ],
    "Baseline Value (AUD M)": [
        baseline_noi / rate / 1e6
        for rate in cap_rates
    ],
    "Scenario Value (AUD M)": [
        noi / rate / 1e6
        for rate in cap_rates
    ]
})

st.dataframe(
    valuation_df,
    use_container_width=True,
    hide_index=True
)

st.caption(
    "Valuation is based on stabilized NOI divided "
    "by the capitalization rate. This is not a full DCF. "
    "The model excludes implementation costs, CAPEX, "
    "demand elasticity and service-quality impacts."
)

st.success(
    "MAIECC Global | Predict. Optimize. Decide."
)
