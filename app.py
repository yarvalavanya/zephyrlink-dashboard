"""Zephyrlink Fibre dashboard: built for Workora Data Analytics, Task 5.

Start it on your computer:
    pip install -r requirements.txt
    streamlit run app.py

The data is made up for practice.
"""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / 'data'
st.set_page_config(page_title='Zephyrlink Fibre dashboard', layout='wide')


def inr(value):
    """Indian digit grouping: 6954510 -> 69,54,510."""
    whole = f'{value:.0f}'
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ','.join(([head] if head else []) + parts + [tail])


@st.cache_data
def load():
    bills = pd.read_csv(DATA / 'monthly_bills.csv')
    customers = pd.read_csv(DATA / 'customers.csv', parse_dates=['SignupDate', 'ChurnDate'])
    plans = pd.read_csv(DATA / 'plans.csv')
    cities = pd.read_csv(DATA / 'cities.csv')
    customers = customers.merge(cities[['City', 'Region']], on='City', how='left')
    bills = (bills.merge(customers[['CustomerID', 'City', 'Region', 'PaymentMethod', 'ChurnDate']],
                         on='CustomerID', how='left')
                  .merge(plans[['PlanID', 'PlanCategory']], on='PlanID', how='left'))
    bills['LeftThisMonth'] = bills['ChurnDate'].dt.strftime('%Y-%m') == bills['BillMonth']
    return bills


def month_label(month):
    return pd.Timestamp(month + '-01').strftime('%b %Y')


bills = load()
months = sorted(bills['BillMonth'].unique().tolist())

st.title('Zephyrlink Fibre: customers and revenue')
st.caption('Yarva Lavanya · Made-up practice data · Workora Data Analytics, Task 5')

# ---- filters -------------------------------------------------------------------------------
f1, f2, f3 = st.columns([2, 1, 1])
start, end = f1.select_slider('Months', options=months, value=(months[0], months[-1]), format_func=month_label)
regions = f2.multiselect('Region', sorted(bills['Region'].unique().tolist()), placeholder='All regions')
categories = f3.multiselect('Plan category', ['Basic', 'Standard', 'Premium', 'Ultra'], placeholder='All categories')

view = bills[(bills['BillMonth'] >= start) & (bills['BillMonth'] <= end)]
if regions:
    view = view[view['Region'].isin(regions)]
if categories:
    view = view[view['PlanCategory'].isin(categories)]
if view.empty:
    st.warning('No bills match these filters. Clear a filter to see data.')
    st.stop()

# ---- KPI cards -----------------------------------------------------------------------------
revenue = view['AmountINR'].sum()
active = view.loc[view['BillMonth'] == end, 'CustomerID'].nunique()
churn = view.loc[view['LeftThisMonth'], 'CustomerID'].nunique() / view['CustomerID'].nunique() * 100
ticket = revenue / len(view)

k1, k2, k3, k4 = st.columns(4)
k1.metric('Total revenue', f'₹{inr(revenue)}')
k2.metric(f'Active users ({month_label(end)})', inr(active))
k3.metric('Churn %', f'{churn:.1f}%')
k4.metric('Avg ticket size', f'₹{ticket:,.0f}')
st.caption('Churn % = customers who left in the selected months ÷ customers billed in them. '
           'Avg ticket size = revenue ÷ number of bills.')

# ---- charts --------------------------------------------------------------------------------
monthly = view.groupby('BillMonth', as_index=False)['AmountINR'].sum()
monthly['Month'] = pd.to_datetime(monthly['BillMonth'] + '-01')
st.subheader('Revenue by month (₹)')
st.line_chart(monthly, x='Month', y='AmountINR')

left, right = st.columns(2)

with left:
    st.subheader('Revenue by region (₹)')
    st.bar_chart(view.groupby('Region')['AmountINR'].sum(), y_label='Revenue (₹)', sort='-AmountINR')

with right:
    st.subheader('Churn % by plan category')
    billed = view.groupby('PlanCategory')['CustomerID'].nunique()
    leavers = view[view['LeftThisMonth']].groupby('PlanCategory')['CustomerID'].nunique()
    st.bar_chart((leavers.reindex(billed.index, fill_value=0) / billed * 100).rename('Churn %'), y_label='Churn %')

st.subheader('Top 10 cities by revenue (₹)')
top = view.groupby('City')['AmountINR'].sum().nlargest(10)
st.bar_chart(top, horizontal=True, sort='-AmountINR', x_label='Revenue (₹)')
