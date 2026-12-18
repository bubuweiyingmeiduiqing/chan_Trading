# chan_Trading · 双阳试盘研究

独立研究仓库。基线为 V0.2 的 120 股研究，新增本地分钟转换及同一股票多事件时间窗口裁剪。没有合作方行情、凭证或交易权限。REPORT.md 是旧版研究记录。另一项全 A 审计的 fixed 源码未提供，本仓库不能复现其 SP3/SP4 组合收益。

## 首次运行

```bash
git clone https://github.com/bubuweiyingmeiduiqing/chan_Trading.git
cd chan_Trading
```

在项目根目录使用 Python 3.12。restore 按哈希恢复指定版本的 chan.py 与公开历史数据，需访问 GitHub。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest test_partner -v
python restore.py
python engine.py
python backtest.py
python -m unittest test_v2 -v
python diagnostic.py
python daily_control.py
```

检查四个版本的 held 计数依次为 1、5、35、57。仓库内的测试独立于真实分钟回测。可选的 fetch_minutes.py 另需 baostock。

## 接入合作方分钟数据

将每股一个 CSV 存在仓库外，例如 /data/partner/600123.csv。表头如下。

```csv
datetime,open,high,low,close,volume
```

北京时间无时区，格式 YYYY-MM-DD HH:MM，时间标记为每根结束时刻。只收 09:30 至 11:30、13:00 至 15:00 的完整交易时段，左开右闭。支持 1、5、15、30 分钟，成交量为每根增量。需与基线日线同复权尺度。日内缺口、跨日缺失、价格口径不一致将报错，禁止填造。转换不会覆盖已有文件。

```bash
python partner.py /data/partner --interval 1
python trade.py
```

仅处理 wick.csv 严格候选。基线唯一候选 600123 的 2010 年信号需要从守稳前 120 个交易日至样本末 2020-03-27 的数据。若只有近期行情，需先替换日线和历史股票池、重算周线及候选。当前成交是单事件权重近似，未实现多股组合撮合。日线对照使用全天同价判断开盘成交，存在前视风险。
