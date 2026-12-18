"""只回放严格版。每个形态作为独立的单标的资金账户。"""
from backtest import *
from collections import defaultdict

def stamp(klu):
    return pd.Timestamp(str(klu.time)).normalize()

def signals(s,m):
    seen=set()
    events=defaultdict(list)
    for t,k in feed(s,m,KL_TYPE.K_30M):
        for p in k.bs_point_lst.get_latest_bsp(12):
            if not p.bi.is_sure:continue
            for typ in p.type:
                key=(p.klu.idx,typ.value,p.is_buy)
                if key in seen:continue
                seen.add(key)
                if p.is_buy and typ.value=='2' and p.relate_bsp1 and p.klu.low>p.relate_bsp1.klu.low:
                    events[t.normalize()].append(('B2',stamp(p.relate_bsp1.klu),p.klu.low))
                if p.is_buy and typ.value in ('3a','3b'):
                    events[t.normalize()].append(('B3',stamp(p.bi.get_begin_klu()),p.klu.low))
                if not p.is_buy and typ.value in ('1','1p'):
                    events[t.normalize()].append(('top',stamp(p.klu),p.klu.high))
    return events

def checked(s,m,d):
    if not m.index.is_unique or not m.index.is_monotonic_increasing:raise ValueError('分钟时间异常')
    if not (m.min(axis=1)>0).all():raise ValueError('分钟数据非正')
    expected=['10:00','10:30','11:00','11:30','13:30','14:00','14:30','15:00']
    for t,part in m.groupby(m.index.normalize()):
        if part.index.strftime('%H:%M').tolist()!=expected:raise ValueError(f'{s} 分钟缺口 {t}')
    agg=m.groupby(m.index.normalize()).agg(dict(open='first',high='max',low='min',close='last'))
    if not agg.index.equals(d.index) or not np.allclose(agg,d[agg.columns],rtol=.002):
        raise ValueError('分钟与日线覆盖或价格口径不同')

def execute(e,x,ev):
    stop=e.base
    crossed=None
    reduced=False
    cash,shares,avg=1.,0.,0.
    pending=None
    actions=[]
    curve=[]
    ready=x.index.get_loc(e.ready)
    a=x.index.get_loc(e.first)
    for i in range(ready,len(x)):
        b=x.iloc[i]
        t=x.index[i]
        if pending:
            target,reason=pending
            if b.high==b.low:
                if not shares:break
                curve.append((t,cash+shares*b.close))
                if reason=='exit' or b.close<stop:pending=(0,'exit')
                else:pending=None
                continue
            delta=(target*(cash+shares*b.open)/b.open)-shares
            if delta>0 and b.open<stop:
                pending=None
                if not shares:break
                delta=0
            if delta:
                if delta>0:avg=(avg*shares+delta*b.open*1.0008)/(shares+delta)
                cash-=delta*b.open*(1.0008 if delta>0 else .9982)
                shares+=delta
                actions.append((t,reason,b.open,target))
            pending=None
            if shares==0:
                curve.append((t,cash))
                break
        curve.append((t,cash+shares*b.close))
        fail=b.close<stop or (not crossed and (not b.ok or
             (b.close<max(b.open,b.prev) and (b.volume>=e.vol or b.vr>=1.5))))
        if fail or (i-a>20 and not shares):
            if not shares:break
            pending=(0,'exit')
            continue
        if not crossed and b.prev<=e.ceiling<b.close and b.vr>=1.5:crossed=t
        today=ev.get(t,[])
        if b.stall or any(k=='top' for k,_,_ in today):
            if shares and not reduced and b.close*.9982>avg:
                pending=(shares*b.close/(cash+shares*b.close)/2,'reduce')
                reduced=True
            continue
        if not (b.market and b.sector and b.ok) or reduced:continue
        for kind,origin,low in reversed(today):
            if b.close<low or low<stop:continue
            if kind=='B2' and not crossed and not shares and origin>=pd.Timestamp(e.second) and b.up and b.vr<1.5 and b.volume<e.vol:
                pending=(.05,'B2')
            elif kind=='B3' and crossed and origin>=crossed and b.close>e.ceiling and not any(a[1]=='B3' for a in actions):
                pending=(.15 if shares else .05,'B3')
            else:continue
            stop=max(stop,low)
            break
    return actions,curve

def window(e):
    x=features(e.code)
    i=x.index.get_loc(e.ready)
    return x.iloc[max(0,i-120):]

if __name__=='__main__':
    for e in pd.read_csv('wick.csv',dtype={'code':str}).itertuples():
        d=window(e)
        path=Path('minute')/(e.code+'.csv')
        if not path.exists():
            print(e.code,'缺少30分钟行情，无法计算交易结果')
            continue
        m=pd.read_csv(path,index_col=0,parse_dates=True).loc[d.index.min():d.index.max()+pd.Timedelta(hours=16)]
        checked(e.code,m,d)
        actions,nav=execute(e,d,signals(e.code,m))
        pd.DataFrame(actions,columns=['date','event','price','weight']).to_csv(e.code+'_fills.csv',index=False)
        pd.DataFrame(nav,columns=['date','nav']).to_csv(e.code+'_nav.csv',index=False)
        print(e.code,len(actions),nav[-1])
