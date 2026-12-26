import pandas as pd
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl', layout='wide')
BANDS = ['00-04 night', '04-10', '10-16', '16-20', '20-24']

@st.cache_data
def load():
    o = pd.read_csv('data/orders_clean.csv', parse_dates=['created_ist'],
                    usecols=['order_id','customer_id','store_id','city','created_ist','gmv','discount',
                             'delivery_fee','refund','promised_minutes','delivered_minutes'])
    hour = o.created_ist.dt.hour
    o['date'] = o.created_ist.dt.date
    o['week'] = (o.created_ist - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    o['hour_band'] = pd.cut(hour, [-1, 3, 9, 15, 19, 23], labels=BANDS).astype(str)
    o['on_time'] = o.delivered_minutes <= o.promised_minutes
    exp = pd.read_csv('data/experiment_assignment.csv').set_index('customer_id').experiment_group
    o['group'] = o.customer_id.map(exp)
    rider = pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    o['margin'] = 0.22*(o.gmv - o.discount) + o.delivery_fee - hour.map(rider) - 7
    # night store cost: each city's weekly cost spread over its night orders that week
    stores = pd.read_csv('data/stores.csv')
    weekly_cost = stores[stores.night_enabled].groupby('city').size() * 2300 * 7
    night = (hour < 4) & (o.created_ist >= '2026-09-28')
    n = o[night].groupby(['city','week']).order_id.transform('size')
    o.loc[night, 'margin'] -= o.loc[night, 'city'].map(weekly_cost) / n
    return o

def metrics(d):
    per_customer = d.groupby('customer_id').size()
    return pd.Series({'Orders': len(d), 'GMV': d.gmv.sum(), 'AOV': d.gmv.mean(),
                      'Margin/order': d.margin.mean(), 'Repeat %': 100*(per_customer >= 2).mean(),
                      'On-time %': 100*d.on_time.mean()})

o = load()
st.title('Zippto Night Owl: do late nights make money?')

s = st.sidebar
cities = s.multiselect('City', sorted(o.city.unique()), default=sorted(o.city.unique()))
bands = s.multiselect('Hour band', BANDS, default=BANDS)
weeks = s.slider('Week (night launch = week 9)', 1, 16, (9, 16))
groups = s.multiselect('Experiment group', ['control','free_delivery'], default=['control','free_delivery'])

d = o[o.city.isin(cities) & o.hour_band.isin(bands) & o.week.between(*weeks) & o.group.isin(groups)]
if d.empty:
    st.warning('No orders match these filters.')
    st.stop()

m = metrics(d)
formats = ['{:,.0f}', '₹{:,.0f}', '₹{:,.2f}', '₹{:,.2f}', '{:.2f}%', '{:.2f}%']
for col, name, fmt in zip(st.columns(6), m.index, formats):
    col.metric(name, fmt.format(m[name]))

st.subheader('Weekly trend')
trend = d.groupby(['week','hour_band']).agg(orders=('order_id','size'), margin=('margin','mean'))
left, right = st.columns(2)
left.caption('Orders')
left.line_chart(trend.orders.unstack().rename(index='W{:02d}'.format))
right.caption('Margin per order (₹)')
right.line_chart(trend.margin.unstack().rename(index='W{:02d}'.format))

st.subheader('Drill down: city → store → day')
city = st.selectbox('City to drill into', ['All cities'] + sorted(d.city.unique()))
level = 'city'
if city != 'All cities':
    d = d[d.city == city]
    level = 'store_id'
    store = st.selectbox('Store', ['All stores'] + sorted(d.store_id.unique()))
    if store != 'All stores':
        d = d[d.store_id == store]
        level = 'date'
table = pd.DataFrame({key: metrics(g) for key, g in d.groupby(level)}).T
st.dataframe(table.round(2), use_container_width=True)