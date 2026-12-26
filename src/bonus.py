"""Run with python -m src.bonus from the repository root."""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import ttest_ind

OUT = Path('data/dashboard')
LAUNCH = pd.Timestamp('2026-09-28')


def load():
    orders = pd.read_parquet('data/cleaned/cleaned_orders.parquet')
    people = pd.read_csv('data/cleaned/experiment_assignment.csv')
    assert people.customer_id.is_unique and len(people) == 42000
    orders = orders.merge(people, how='left', validate='many_to_one')
    assert orders.experiment_group.notna().all()
    orders['week'] = (orders.created_at_ist - LAUNCH).dt.days // 7 + 1
    return orders, people.set_index('customer_id')


def frequencies(post):
    # Each customer belongs to one city and one arm, so histograms can be added.
    assert post.groupby('customer_id').city.nunique().max() == 1
    masks = np.arange(1, 256)
    selections = ((masks[:, None] >> np.arange(8)) & 1).astype('int16')
    records = []
    for (city, arm), part in post.groupby(['city', 'experiment_group']):
        for band in ['Day', 'Night', 'All Hours']:
            subset = part if band == 'All Hours' else part[part.hour_band == band]
            matrix = subset.groupby(['customer_id', 'week']).size().unstack(fill_value=0)
            matrix = matrix.reindex(columns=range(1, 9), fill_value=0).to_numpy('int16')
            for mask, counts in zip(masks, selections @ matrix.T):
                # Zero orders are excluded. Last frequency bucket is 6+.
                buckets = np.bincount(counts.clip(max=6), minlength=7)
                records.append([city, arm, band, mask, *buckets[1:]])
    return pd.DataFrame(records, columns=['city','arm','band','mask','1','2','3','4','5','6+'])


def behaviour(orders, people):
    day = orders[orders.hour_band == 'Day']
    users = people.copy()
    for name, part in [('before', day[day.week <= 0]), ('after', day[day.week > 0])]:
        users[name] = part.groupby('customer_id').size()
        users[name+'_gmv'] = part.groupby('customer_id').gmv.sum()
    users = users.fillna(0)
    users['change'] = users.after - users.before
    users['gmv_change'] = users.after_gmv - users.before_gmv
    night = orders[(orders.week > 0) & (orders.hour_band == 'Night')]
    users['night'] = users.index.isin(night.customer_id)
    rows = []
    for label, flag in [('Night vs no night', users.night),
                        ('Free vs control', users.experiment_group == 'free_delivery')]:
        for metric in ['before','after','change','before_gmv','after_gmv','gmv_change']:
            a, b = users.loc[flag, metric], users.loc[~flag, metric]
            test = ttest_ind(a, b, equal_var=False)
            low, high = test.confidence_interval()
            rows.append([label,metric,len(a),len(b),a.mean(),b.mean(),a.mean()-b.mean(),low,high,test.pvalue])
    return pd.DataFrame(rows, columns=['Comparison','Metric','N_A','N_B','A','B','Gap','Lower','Upper','p'])


def forecast(post):
    weekly = post[post.hour_band == 'Night'].groupby('week').size()
    assert list(weekly.index) == list(range(1,9))
    models = {'Last week':lambda y:y.iloc[-1], 'Two-week mean':lambda y:y.tail(2).mean(),
              'Four-week mean':lambda y:y.tail(4).mean()}
    scores = []
    for name, model in models.items():
        errors = np.array([weekly.iloc[i] - model(weekly.iloc[:i]) for i in range(4,8)])
        scores.append([name, np.abs(errors).mean(), np.sqrt(np.mean(errors**2)),
                       100*np.abs(errors).sum()/weekly.iloc[4:].sum(), np.abs(errors).max()])
    scores = pd.DataFrame(scores,columns=['Model','MAE','RMSE','WAPE_pct','Max_error']).sort_values('MAE')
    best = scores.iloc[0]
    base = models[best.Model](weekly)
    # Four one-step errors cannot calibrate a 95% prediction interval.
    spread = best.Max_error * np.sqrt(np.arange(1,5))
    result = pd.DataFrame({'Monday':pd.date_range(LAUNCH, periods=12, freq='7D'),
                           'Orders':list(weekly)+[np.nan]*4})
    result.loc[8:,'Forecast'] = round(base)
    result.loc[8:,'Low'] = np.maximum(0,np.floor(base-spread))
    result.loc[8:,'High'] = np.ceil(base+spread)
    return result, scores


def aov_check(orders, people):
    """Ratio-of-means delta method with one independent row per assigned user."""
    from scipy.stats import norm
    night = orders[(orders.week > 0) & (orders.hour_band == 'Night')]
    baskets = night.groupby('customer_id').gmv.agg(['sum','size'])
    panel = people.join(baskets).fillna(0)
    results = {}
    for arm, block in panel.groupby('experiment_group'):
        ratio = block['sum'].sum() / block['size'].sum()
        influence = (block['sum'] - ratio * block['size']) / block['size'].mean()
        results[arm] = (ratio, influence.var() / len(block))
    gap = results['free_delivery'][0] - results['control'][0]
    se = np.sqrt(sum(var for _,var in results.values()))
    return pd.DataFrame([dict(gap=gap,lower=gap-1.96*se,upper=gap+1.96*se,
                              p=2*norm.sf(abs(gap/se)))])


if __name__ == '__main__':
    orders, people = load()
    post = orders[orders.week > 0]
    frequencies(post).to_parquet(OUT/'frequencies.parquet',index=False)
    behaviour(orders, people).to_csv(OUT/'behaviour.csv',index=False)
    demand, scores = forecast(post)
    demand.to_csv(OUT/'demand.csv',index=False)
    scores.to_csv(OUT/'validation.csv',index=False)
    aov_check(orders,people).to_csv(OUT/'aov_check.csv',index=False)
