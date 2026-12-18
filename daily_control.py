"""日线对照，独立逐事件，一次买入，不使用分钟信号，不模拟组合。"""
from backtest import *
def simulate(x,e):
    i=x.index.get_loc(e.ready)+1
    if i>=len(x) or x.high.iloc[i]==x.low.iloc[i] or x.open.iloc[i]<e.base:return None
    price=x.open.iloc[i]*1.0008
    reason=''
    for j in range(i,len(x)):
        if reason and x.high.iloc[j]!=x.low.iloc[j]:
            return dict(buy=x.index[i],sell=x.index[j],entry=x.open.iloc[i],exit=x.open.iloc[j],
                        reason=reason,net=x.open.iloc[j]*.9982/price-1)
        if x.close.iloc[j]<e.base:reason='stop'
        elif j-i>=19 and not reason:reason='time'
    return None
if __name__=='__main__':
    rows=[]
    for mode in ['wick','body','no_zs','body_no_zs']:
        for e in pd.read_csv(mode+'.csv',dtype={'code':str}).itertuples():
            if not e.market:continue
            a=simulate(D[e.code],e)
            if a:rows.append(dict(mode=mode,code=e.code,sector=e.sector,**a))
    df=pd.DataFrame(rows)
    df.to_csv('daily_trades.csv',index=False)
    print(df.groupby(['mode','sector']).net.agg(['count','mean','median','min','max',lambda x:(x>0).mean()]))
    print(df.iloc[0])
