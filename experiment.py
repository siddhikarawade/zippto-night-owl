import os
import pandas as pd
from scipy import stats

os.makedirs('outputs', exist_ok=True)
LAUNCH = pd.Timestamp('2026-09-28')
o = pd.read_csv('data/orders_clean.csv', parse_dates=['created_ist'])
o['night'] = o.created_ist.dt.hour < 4
rider = pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
# margin before the fixed store cost, which does not change with the experiment group
o['margin'] = 0.22*(o.gmv - o.discount) + o.delivery_fee - o.created_ist.dt.hour.map(rider) - 7
users = pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'), on='customer_id')
users = users.set_index('customer_id')
pre, post = o[o.created_ist < LAUNCH], o[o.created_ist >= LAUNCH]
night = post[post.night]

def add(name, series, fill=True):
    users[name] = series
    if fill:
        users[name] = users[name].fillna(0)

add('pre_orders', pre.groupby('customer_id').size())
add('pre_gmv', pre.groupby('customer_id').gmv.sum())
add('converted', (night.groupby('customer_id').size() > 0).astype(int))
add('night_orders', night.groupby('customer_id').size())
add('night_aov', night.groupby('customer_id').gmv.mean(), fill=False)
add('night_margin', night.groupby('customer_id').margin.sum())
add('all_orders', post.groupby('customer_id').size())
add('all_margin', post.groupby('customer_id').margin.sum())

f = users[users.experiment_group == 'free_delivery']
c = users[users.experiment_group == 'control']

def compare(metric):
    a, b = f[metric].dropna(), c[metric].dropna()
    t = stats.ttest_ind(a, b, equal_var=False)
    ci = t.confidence_interval()
    return dict(metric=metric, free=a.mean(), control=b.mean(), diff=a.mean()-b.mean(),
                ci_low=ci.low, ci_high=ci.high, p_value=t.pvalue)

print('Group sizes:', len(f), len(c), ' split-test p =', round(stats.chisquare([len(f), len(c)]).pvalue, 4))
print('City mix p =', round(stats.chi2_contingency(pd.crosstab(users.city, users.experiment_group)).pvalue, 4))
balance = pd.DataFrame([compare(m) for m in ['pre_orders', 'pre_gmv']])
effects = pd.DataFrame([compare(m) for m in ['converted','night_orders','night_aov','night_margin','all_orders','all_margin']])

# novelty: night orders per assigned user, week by week
night = night.assign(week=(night.created_ist - LAUNCH).dt.days // 7 + 1)
w = night.join(users.experiment_group, on='customer_id').groupby(['week','experiment_group']).size().unstack()
weekly = pd.DataFrame({'free': w.free_delivery/len(f), 'control': w.control/len(c)})
weekly['lift_pct'] = 100*(weekly.free/weekly.control - 1)

# is the lift in weeks 5-8 different from weeks 1-4?
early = night[night.week <= 4].groupby('customer_id').size()
late = night[night.week > 4].groupby('customer_id').size()
add('change', late.reindex(users.index, fill_value=0) - early.reindex(users.index, fill_value=0))
f = users[users.experiment_group == 'free_delivery']
c = users[users.experiment_group == 'control']
novelty = pd.DataFrame([compare('change')])

for name, table in [('balance', balance), ('effects', effects), ('weekly', weekly.reset_index()), ('novelty', novelty)]:
    table.to_csv(f'outputs/experiment_{name}.csv', index=False)
    print(f'\n{name.upper()}\n{table.round(4).to_string(index=False)}')