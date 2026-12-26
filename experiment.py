"""M4: free night delivery vs control. Run after run.py."""
import duckdb, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect('zippto.duckdb')
u = con.execute("""
WITH e AS (SELECT * FROM read_csv('data/experiment_assignment.csv')),
a AS (SELECT customer_id,
  count(*) FILTER (WHERE NOT since_launch) pre_orders,
  coalesce(sum(gmv) FILTER (WHERE NOT since_launch),0) pre_gmv,
  count(*) FILTER (WHERE since_launch AND period='night') night_orders,
  count(*) FILTER (WHERE since_launch AND period='day') day_orders,
  coalesce(sum(gmv) FILTER (WHERE since_launch AND period='night'),0) night_gmv,
  coalesce(sum(variable_margin) FILTER (WHERE since_launch AND period='night'),0) night_margin,
  coalesce(sum(variable_margin) FILTER (WHERE since_launch),0) total_margin,
  coalesce(sum(variable_margin-refund_amt) FILTER (WHERE since_launch),0) total_margin_after_refunds
  FROM order_margin GROUP BY 1)
SELECT e.customer_id, e.experiment_group g, c.city, COLUMNS(a.* EXCLUDE (customer_id))
FROM e JOIN read_csv('data/customers.csv') c USING (customer_id) LEFT JOIN a USING (customer_id)
""").df().fillna(0)
u['converted'] = (u.night_orders > 0).astype(float)
t, c = u[u.g=='free_delivery'], u[u.g=='control']

print('Randomisation')
print(' group size p =', stats.chisquare([len(t), len(c)]).pvalue)
print(' city mix p =', stats.chi2_contingency(pd.crosstab(u.g, u.city))[1])
for m in ['pre_orders','pre_gmv']:
    print(f' {m}: free {t[m].mean():.3f} control {c[m].mean():.3f} p={stats.ttest_ind(t[m],c[m],equal_var=False).pvalue:.3f}')

def diff(x, y):
    d = x.mean()-y.mean(); se = np.sqrt(x.var()/len(x)+y.var()/len(y))
    return dict(free=x.mean(), control=y.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se,
                p=2*stats.norm.sf(abs(d/se)))
rows = [{'metric':m, **diff(t[m], c[m])} for m in
        ['converted','night_orders','day_orders','night_margin','total_margin','total_margin_after_refunds']]

# AOV is a ratio (GMV / orders), so use the delta method with the user as the unit
def ratio(d):
    x, y = d.night_gmv, d.night_orders; r = x.sum()/y.sum()
    return r, (x-r*y).var()/(len(d)*y.mean()**2)
(rt, vt), (rc, vc) = ratio(t), ratio(c); d, se = rt-rc, np.sqrt(vt+vc)
rows.append(dict(metric='night_aov', free=rt, control=rc, diff=d, lo=d-1.96*se, hi=d+1.96*se, p=2*stats.norm.sf(abs(d/se))))
res = pd.DataFrame(rows); res['lift_pct'] = 100*res['diff']/res.control
print(res.round(4).to_string(index=False))

# Novelty: night orders per user, week by week
w = con.execute("""SELECT customer_id, date_diff('day', DATE '2026-09-28', created_ist::DATE)//7+1 wk, count(*) n
                   FROM orders WHERE since_launch AND period='night' GROUP BY 1,2""").df()
weekly = []
for k in range(1,9):
    n = u.customer_id.map(w[w.wk==k].set_index('customer_id').n).fillna(0)
    r = diff(n[u.g=='free_delivery'], n[u.g=='control'])
    weekly.append({'week':k, **r, 'lift_pct':100*r['diff']/r['control']})
weekly = pd.DataFrame(weekly); print(weekly.round(4).to_string(index=False))
print('slope of lift per week', stats.linregress(weekly.week, weekly.lift_pct))
res.to_csv('experiment_results.csv', index=False); weekly.to_csv('experiment_weekly.csv', index=False)
