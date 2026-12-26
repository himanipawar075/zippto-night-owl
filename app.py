import pandas as pd
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    d = pd.read_parquet('dashboard_data.parquet')
    d['week'] = pd.to_datetime(d.week).dt.strftime('%Y-%m-%d')
    return d

d = load()
st.title('Zippto Night Owl: do late-night orders make money?')

since = st.sidebar.checkbox('Only since night launch (28 Sep)', value=True)
if since:
    d = d[d.week >= '2026-09-28']
for col, label in [('city','City'), ('hour_band','Hour band'), ('week','Week starting'), ('experiment_group','Experiment group')]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()), placeholder='All')
    if pick:
        d = d[d[col].isin(pick)]
if d.empty:
    st.info('No orders match these filters. Remove one to see results.')
    st.stop()

def kpis(x):
    per_cust = x.customer_id.value_counts()
    return {'Orders': len(x), 'GMV (₹)': x.gmv.sum(), 'AOV (₹)': x.gmv.mean(),
            'Margin per order (₹)': x.margin.mean(), 'Repeat rate (%)': 100*(per_cust >= 2).mean(),
            'On-time (%)': 100*x.on_time.mean()}

for col, (name, v) in zip(st.columns(6), kpis(d).items()):
    col.metric(name, f'{v:,.0f}' if name in ('Orders', 'GMV (₹)') else f'{v:,.2f}')

def table(by):
    return pd.DataFrame([{by: k, **kpis(g)} for k, g in d.groupby(by)]).set_index(by).round(2)

st.subheader('Margin per order by hour of day (₹)')
st.bar_chart(d.groupby('hr').margin.mean())
st.subheader('Weekly trend')
metric = st.selectbox('Measure', list(kpis(d)), index=3)
st.line_chart(table('week')[metric])

st.subheader('Drill down: city, then store, then hour')
st.dataframe(table('city'), width='stretch')
city = st.selectbox('City to open', sorted(d.city.unique()))
d = d[d.city == city]
st.dataframe(table('store_id'), width='stretch')
store = st.selectbox('Store to open', sorted(d.store_id.unique()))
d = d[d.store_id == store]
st.dataframe(table('hr'), width='stretch')
st.caption('Margin = 22% of (GMV − discount) + delivery fee − rider − packaging. Night orders also carry their '
           'store’s weekly night cost. Refunds are not deducted.')
