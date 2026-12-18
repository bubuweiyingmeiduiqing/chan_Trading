from backtest import *
def study():
    output=[]
    for mode in ('wick','body','no_zs','body_no_zs'):
        df=pd.read_csv(mode+'.csv',dtype={'code':str})
        for e in df.itertuples():
            x=D[e.code]
            i=x.index.get_loc(e.ready)
            f=x.iloc[i+1:i+21]
            if len(f)<20 or f.iloc[0].high==f.iloc[0].low:continue
            entry=f.iloc[0].open
            # 每个独立事件按次日开盘买入，第 N 日收盘估值，含假定成本
            output.append(dict(mode=mode,code=e.code,day=e.ready,sector=e.sector,market=e.market,
               open_next=entry,**{'r'+str(n):f.close.iloc[n-1]*.9982/(entry*1.0008)-1 for n in [5,10,20]}))
    table=pd.DataFrame(output)
    table.to_csv('returns.csv',index=False)
    for mode,a in table.groupby('mode'):
        for name,b in [('all',a),('both',a[a.market & a.sector]),('market_only_no_sector',a[a.market & ~a.sector])]:
            print(mode,name,len(b),b[['r5','r10','r20']].mean().round(4).tolist(),round((b.r10>0).mean(),4))
if __name__=='__main__':study()
