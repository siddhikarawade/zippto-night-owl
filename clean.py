import pandas as pd

o = pd.read_csv('data/orders.csv')
log = [('raw rows', len(o))]

# 1. Timestamps: legacy_pos is UTC (ends in Z), app is already IST
utc = o.created_at.str.endswith('Z')
log.append(('UTC rows converted to IST', utc.sum()))
ts = pd.to_datetime(o.created_at.str.rstrip('Z').str.replace('T', ' '))
o['created_ist'] = ts + pd.to_timedelta(utc * 330, unit='min')

# 2. City spellings -> 4 names
names = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
         'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram',
         'gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
fixed = o.city.str.strip().str.lower().map(names)
assert fixed.notna().all()
log.append(('city values corrected', (fixed != o.city).sum()))
o['city'] = fixed

# 3. Duplicates: same order_id and status
before = len(o)
same = o[o.duplicated(['order_id','status'], keep=False)].groupby(['order_id','status'])
for c in ['created_ist','gmv','discount','delivery_fee','city','customer_id']:
    print('copies that disagree on', c, (same[c].nunique() > 1).sum())
o = o.drop_duplicates(['order_id','status'])
log.append(('duplicate rows removed', before - len(o)))

# 4. Test orders
log.append(('test orders removed', o.is_test.sum()))
o = o[~o.is_test]

# 5. Refunds: negative rows, id = original id + '-R'
r = o[o.status == 'REFUNDED']
refund = (-r.gmv).groupby(r.order_id.str.replace('-R', '', regex=False)).sum()
log.append(('refund rows', len(r)))
log.append(('cancelled rows excluded', (o.status == 'CANCELLED').sum()))
d = o[o.status == 'DELIVERED'].copy()
log.append(('refunds with no delivered order', (~refund.index.isin(d.order_id)).sum()))
d['refund'] = d.order_id.map(refund).fillna(0)
log.append(('delivered orders (final)', len(d)))
log.append(('delivered with blank minutes', d.delivered_minutes.isna().sum()))

d.to_csv('data/orders_clean.csv', index=False)
log = pd.DataFrame(log, columns=['step','rows'])
log.to_csv('data/cleaning_log.csv', index=False)
print(log.to_string(index=False))