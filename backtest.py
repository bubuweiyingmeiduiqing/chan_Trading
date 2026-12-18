from engine import *
import numpy as np
from collections import Counter
from functools import lru_cache
G={s:g for g,codes in json.load(open('groups.json')).items() for s in codes.split()}
D={s:read(s) for s in G}
C=pd.DataFrame({s:x.close for s,x in D.items()})
R=C.pct_change(fill_method=None)
V=pd.DataFrame({s:x.volume/x.volume.shift().rolling(20).mean() for s,x in D.items()})
M=R.mean(axis=1)
B=(R>0).sum(axis=1)/R.count(axis=1)
market=(B>=.4)&(R.count(axis=1)>=40)
def features(s):
    x=D[s].copy()
    peers=[k for k in G if k!=s and G[k]==G[s]]
    r=R[peers]
    x['sector']=(r.count(axis=1)>=5)&((r>0).sum(axis=1)>=.6*r.count(axis=1))&(r.mean(axis=1)>0)&(r.mean(axis=1).rolling(5).sum()>M.rolling(5).sum().reindex(r.index))&(V[peers].median(axis=1).reindex(r.index)>=1)
    x['market']=market
    x['vr']=V[s]
    x['prev']=x.close.shift()
    x['probe']=(x.close>=1.03*x.open)&(x.vr>=1.5)
    lo=x.low.shift().rolling(250).min()
    hi=x.high.shift().rolling(250).max()
    x['loc']=(x.prev-lo)/(hi-lo)
    x['box']=x.high.shift().rolling(20).max()/x.low.shift().rolling(20).min()<=1.18
    x['stall']=(x['loc']>.8)&(x.vr>=1.8)&(x.close/x.prev<=1.01)
    return x.join(pd.read_csv('weeks/'+s+'.csv',index_col=0,parse_dates=True))
def scan(s,x,edge='wick',zs=True):
    stats=Counter()
    out=[]
    stage=0
    for i,b in enumerate(x.itertuples()):
        if b.Index<pd.Timestamp('2010-01-01') or pd.isna(b.loc):continue
        stats['bars']+=1
        if not stage:
            if not b.probe:continue
            stats['probe']+=1
            if b.loc>.4 or not b.box:continue
            stats['bottom']+=1
            if not b.ok or (zs and not b.zd<=b.prev<=b.zg):continue
            stats['weekly']+=1
            if not b.market:continue
            stats['first']+=1
            stage=1
            a=i
            base=b.high if edge=='wick' else b.close
            vol=b.volume
            continue
        if b.close<base or not b.ok or (b.close<max(b.prev,b.open) and (b.volume>=vol or b.vr>=1.5)):
            stats['invalid']+=1
            stage=0
            continue
        if stage==1:
            if i-a>10:
                stage=0
            elif b.probe and b.close>base:
                stage=2
                j=i
                vol=b.volume
                stats['second']+=1
            continue
        if (b.low if edge=='wick' else min(b.open,b.close))<base:
            stage=0
            stats['lost']+=1
        elif i-j==3:
            stage=0
            stats['held']+=1
            stats['sector_on_day3']+=int(b.sector and b.market)
            out.append(dict(code=s,industry=G[s],first=x.index[a],second=x.index[j],ready=b.Index,
                 base=base,ceiling=max(x.high.iloc[a],x.high.iloc[j]),sector=b.sector,market=b.market,vol=vol))
    return stats,out
if __name__=='__main__':
    X={s:features(s) for s in G}
    for mode in ('wick','body','no_zs','body_no_zs'):
        counts=Counter()
        rows=[]
        for s,x in X.items():
            n,events=scan(s,x,'body' if 'body' in mode else 'wick','no_zs' not in mode)
            counts.update(n)
            rows.extend(events)
        print(mode,counts)
        print(pd.DataFrame(rows).head(10))
        pd.DataFrame(rows).to_csv(mode+'.csv',index=False)
        json.dump(dict(counts),open(mode+'.json','w'))
