"""可选。按严格候选下载，拒绝缺失和无法对齐的分钟线。"""
from trade import *
import baostock as bs
def download(e):
    d=window(e)
    name=('sh.' if e.code[0]=='6' else 'sz.')+e.code
    parts=[]
    for year,chunk in d.groupby(d.index.year):
        res=bs.query_history_k_data_plus(name,'date,time,open,high,low,close,volume',
                start_date=str(chunk.index.min().date()),end_date=str(chunk.index.max().date()),
                frequency='30',adjustflag='3')
        if res.error_code!='0':raise RuntimeError(res.error_msg)
        rows=[]
        while res.next():rows.append(res.get_row_data())
        if not rows:raise ValueError(f'{name} {year} 缺少分钟行情')
        part=pd.DataFrame(rows,columns=res.fields)
        part.index=pd.to_datetime(part.pop('time').str[:14],format='%Y%m%d%H%M%S')
        parts.append(part.drop(columns='date').astype(float))
    m=pd.concat(parts).sort_index()
    # 分钟价按历史日线同日收盘比例对齐，仅在日终使用。四价全部核验。
    dates=m.index.normalize()
    scale=d.close/m.groupby(dates).close.last()
    for c in ['open','high','low','close']:m[c]*=scale.reindex(dates).to_numpy()
    checked(e.code,m,d)
    path=Path('minute')
    path.mkdir(exist_ok=True)
    m.to_csv(path/(e.code+'.csv'))
if __name__=='__main__':
    login=bs.login()
    if login.error_code!='0':raise RuntimeError(login.error_msg)
    try:
        for e in pd.read_csv('wick.csv',dtype={'code':str}).itertuples():download(e)
    finally:bs.logout()
