import unittest
from trade import *
class Test(unittest.TestCase):
    def test_week(self):
        d=D['600123'].iloc[:700]
        pd.testing.assert_frame_equal(weekly('600123',d).iloc[:600],weekly('600123',d.iloc[:600]))
    def test_minute(self):
        # 仅验证接口，合成行情不用于回测
        rng=np.random.default_rng(1)
        idx=pd.date_range('2010-01-01',periods=1600,freq='30min')
        p=100+rng.normal(size=len(idx)).cumsum()
        m=pd.DataFrame(dict(open=p,close=p,high=p+.1,low=p-.1,volume=10.),index=idx)
        events=signals('demo',m)
        self.assertTrue(events)
        short=signals('demo',m.iloc[:960])
        self.assertEqual(dict(short),{t:v for t,v in events.items() if t<idx[960]})
    def test_daily(self):
        x=features('600123')
        e=scan('600123',x)[1][0]
        self.assertTrue(e['sector'])
        self.assertEqual(str(e['ready'].date()),'2010-10-15')
        event=next(pd.DataFrame([e]).itertuples())
        self.assertFalse(execute(event,x,{})[0])
        orders,_=execute(event,x,{e['ready']:[('B3',e['ready'],17.1)]})
        self.assertEqual(orders[0][0],pd.Timestamp('2010-10-18'))
        self.assertEqual(orders[0][-1],.05)
