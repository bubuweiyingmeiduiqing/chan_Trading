import sys, os
sys.path.insert(0,os.getenv('CHAN_PATH','chan'))
from Chan import CChan
from ChanConfig import CChanConfig
from Common.CEnum import KL_TYPE
from Common.CTime import CTime
from KLine.KLine_Unit import CKLine_Unit
import pandas as pd
from pathlib import Path
import json
def feed(code,df,lv):
    engine=CChan(code,lv_list=[lv],config=CChanConfig({'trigger_step':True, **({'divergence_rate':0.99,'strict_bsp3':True} if lv==KL_TYPE.K_30M else {})}))
    for bar in df.itertuples():
        t=bar.Index
        k=CKLine_Unit(dict(time_key=CTime(t.year,t.month,t.day,t.hour,t.minute,auto=lv!=KL_TYPE.K_30M),
                        open=bar.open,high=bar.high,low=bar.low,close=bar.close,volume=bar.volume))
        engine.trigger_load({lv:[k]})
        yield t,engine[lv]
def weekly(code,df):
    w=df.resample('W-FRI').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
    out=[]
    for t,k in feed(code,w,KL_TYPE.K_WEEK):
        z=next((x for x in reversed(k.zs_list.zs_lst) if x.is_sure and not x.is_one_bi_zs()),None)
        out.append((z.low,z.high) if z else (None,None))
    w[['zd','zg']]=out
    w['avg']=w.close.rolling(10).mean()
    w['ok']=(w.close>=w.avg)|(w.avg>=w.avg.shift(2))
    w['up']=(w.close>=w.avg)&(w.avg>=w.avg.shift(2))
    return w[['zd','zg','ok','up']].reindex(df.index-pd.Timedelta(days=1),method='ffill').set_axis(df.index)
def read(code):
    x=pd.read_csv('data/'+code+'.csv',parse_dates=['date'],index_col='date').sort_index()
    x=x.loc['2005-01-01':'2020-03-27']
    assert x.index.is_unique
    return x[(x.min(axis=1)>0)&(x.low<=x[['open','close']].min(axis=1))&(x.high>=x[['open','close']].max(axis=1))]
def prep(code):
    df=read(code)
    w=weekly(code,df)
    w.to_csv('weeks/'+code+'.csv')
if __name__=='__main__':
    from multiprocessing import Pool
    Path('weeks').mkdir(exist_ok=True)
    with Pool(4) as pool:pool.map(prep,[p.stem for p in Path('data').glob('*.csv')])
