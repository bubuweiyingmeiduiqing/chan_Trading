import unittest
import pandas as pd
from partner import aggregate
class Partner(unittest.TestCase):
    def test_grid(self):
        for n in (1,5,15,30):
            t=[pd.Timestamp('2020-03-02 '+start)+pd.Timedelta(minutes=k)
               for start in ('09:30','13:00') for k in range(n,121,n)]
            x=pd.DataFrame(dict(datetime=t,open=10,high=11,low=9,close=10,volume=2))
            m=aggregate(x,n)
            self.assertEqual(m.index.strftime('%H:%M').tolist(),'10:00 10:30 11:00 11:30 13:30 14:00 14:30 15:00'.split())
            self.assertTrue((m.volume==60//n).all())
            for bad in (x.iloc[:-1],pd.concat([x,x.tail(1)]),x.assign(low=12),x.assign(datetime=x.datetime-pd.Timedelta(minutes=n))):
                with self.assertRaises(ValueError):aggregate(bad,n)
