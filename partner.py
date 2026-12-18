"""Convert local, end-stamped A-share CSVs to the baseline 30-minute format."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

def aggregate(frame, interval):
    if interval not in (1,5,15,30):
        raise ValueError('支持 1/5/15/30 分钟')
    data=frame[['open','high','low','close','volume']].astype(float)
    t=pd.DatetimeIndex(pd.to_datetime(frame['datetime'],errors='raise'))
    if t.empty or t.tz is not None or not t.is_unique or not t.is_monotonic_increasing or not t.equals(t.floor('min')):
        raise ValueError('须按北京时间升序，时间戳无时区、无重复且为整分钟')
    data.index=t
    o,h,l,c,v=(data[k] for k in data)
    if not np.isfinite(data.values).all() or (v<0).any() or (l<=0).any() or (h<np.maximum(o,c)).any() or (l>np.minimum(o,c)).any():
        raise ValueError('行情异常')
    mins=t.hour*60+t.minute
    if not ((((mins>570)&(mins<=690))|((mins>780)&(mins<=900)))&(mins%interval==0)).all():
        raise ValueError('仅接受连续交易时段的结束时间标签')
    if (data.groupby(t.normalize()).size()!=240//interval).any():
        raise ValueError('日内缺失数据，拒绝补齐')
    return data.groupby(t.ceil('30min')).agg(dict(open='first',high='max',low='min',close='last',volume='sum'))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--interval',type=int,required=True)
    args=parser.parse_args()
    from trade import window,checked
    events=pd.read_csv('wick.csv',dtype={'code':str})
    missing=[]
    for code,group in events.groupby('code'):
        source=args.folder/(code+'.csv')
        if not source.is_file():
            missing.append(code)
            continue
        d=window(next(group.itertuples()))
        f=pd.read_csv(source)
        ts=pd.to_datetime(f.datetime)
        m=aggregate(f.loc[ts.dt.normalize().between(d.index.min(),d.index.max())],args.interval)
        checked(code,m,d)
        dest=Path('minute')/source.name
        dest.parent.mkdir(exist_ok=True)
        m.to_csv(dest,mode='x')
        print(code,len(m),'OK')
    if missing:
        raise SystemExit('未覆盖 '+','.join(missing))
if __name__=='__main__':
    main()
