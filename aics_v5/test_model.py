from model import *
import unittest
class Checks(unittest.TestCase):
 def setUp(self):
  self.seed=json.loads(Path('seed.json').read_text())
  self.data={k:series(read(k)[1:]) for k in ['NASDAQ100','SOFR','DGS30','IORB']}
  self.data.update({k:series(read(k+'.csv')) for k in ['DFF','A679RC1Q027SBEA']})
  self.data['BAMLH0A0HYM2']=series(read('hy.csv'))
 def compute(self):
  s=self.seed
  return score(self.data,series(read('cape.csv')),s['base'],s['events'],s['node_dates'])
 def test_baseline(self):
  r=self.compute()
  self.assertEqual((r['v3_reference'],r['score']),(46.41,54.36))
  self.assertAlmostEqual(sum(i['weight_pct'] for i in r['components'].values()),100,places=2)
 def test_future(self):
  r=self.compute()
  self.data['BAMLH0A0HYM2'].append(('2026-12-11',100))
  self.assertEqual(self.compute(),r)
 def test_missing(self):
  self.seed['events']=[]
  self.assertIsNone(self.compute()['components']['CDS']['value'])
 def test_stop(self):
  self.seed['node_dates']={k:'2025-01-01' for k in self.seed['node_dates']}
  self.assertIsNone(self.compute()['score'])
 def test_stale(self):
  self.data['SOFR']=self.data['SOFR'][:-10]
  with self.assertRaises(ValueError):self.compute()
 def test_liquidity(self):
  self.assertEqual(corporate(self.seed,'2026-12-11')['USD_bn']['Amazon']['stress_balance'],19.912)
if __name__=='__main__':unittest.main()
