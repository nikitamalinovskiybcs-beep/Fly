"""AICS 5.0. Research only. Python 3.10+, curl. Run in this directory."""
import csv,datetime as dt,json,statistics as st,subprocess,sys,math,bisect
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
day=dt.date.fromisoformat
def read(f):return list(csv.reader(Path(f).read_text(encoding="utf-8-sig").splitlines()))
def table(f):return list(csv.DictReader(Path(f).read_text(encoding="utf-8-sig").splitlines()))
def series(rows):
 a=[(d,float(x)) for d,x in rows if x not in ('','.')]
 if not a or any(not math.isfinite(x) or day(d).isoformat()!=d for d,x in a) or any(t[0]>=u[0] for t,u in zip(a,a[1:])):raise ValueError('bad series')
 return a
def download(url):
 return subprocess.check_output(['curl','-fsSL','--max-time','55','--retry','1',url]).decode('utf-8-sig')
def fred(k):
 r=list(csv.reader(download('https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k).splitlines()))
 if r[0][1]!=k:raise ValueError(k)
 return series(r[1:])
def rank(h,d):
 j=bisect.bisect_left(h,(d,));x=[round(v*100) for _,v in h[max(0,j-147):j]]
 if len(x)!=147:raise ValueError('short HY')
 z=[b-a for a,b in zip(x,x[20:])]
 return 100*sum((v<z[-1])+.5*(v==z[-1]) for v in z[:-1])/126
def age(d,t):return (day(d)-day(t)).days
def month(d,m):
 a=day(d);y,i=divmod(a.year*12+a.month-1+m,12)
 return dt.date(y,i+1,1).isoformat()
def last(a,d):return max(r for r in a if r[0]<=d)
def macro(d,data,cape):
 u,c=last(cape,month(d,-2));t,f=last(data['DFF'],(day(d)-dt.timedelta(days=1)).isoformat())
 it=data['A679RC1Q027SBEA'];v,g=last(it,month(d,-5))
 if u!=month(d,-2) or age(d,t)>4 or month(v,8)<=d:return None
 rate=100*(g/dict(it)[month(v,-12)]-1)
 return dict(cape=c,effr=f,it_yoy=round(rate,3),flags=sum([c>=30,f>=4,rate>=10]))
weights=dict(ust=125,repo=100,equity=100,power=50,semis=50,spv=100,private_credit=150,insurers=125,neoclouds=100,hyperscalers=100,ai_demand=50)
def score(data,cape,base,events,node_dates):
 d=data['NASDAQ100'][-1][0]
 if d<base['date']:raise ValueError('snapshot not yet available')
 def prior(k):return [r for r in data[k] if r[0]<d]
 y=prior('DGS30')[-22:-1];rd,rf=prior('SOFR')[-1];h=prior('BAMLH0A0HYM2')
 if len(y)!=21 or age(d,y[-1][0])>7 or age(d,rd)>5 or age(d,h[-1][0])>5:raise ValueError('stale market inputs')
 ust=min(100,10*st.stdev(round(100*(b[1]-a[1]),6) for a,b in zip(y,y[1:])))
 repo=max(0,min(100,round(500*(rf-dict(data['IORB'])[rd]),6)))
 nodes={k:float(base[k]) for k in weights};nodes.update(ust=ust,repo=repo)
 nominal={k:70*w/1050 for k,w in weights.items()}
 dates={k:base['date'] for k in nodes}
 dates.update(ust=y[-1][0],repo=rd,equity=base['equity_date'],power=base['power_public_cutoff'],semis=base['semi_publication'],spv=base['spv_public_cutoff'],**node_dates)
 credit=rank(h,d);nodes['HY']=credit;dates['HY']=h[-1][0];nominal['HY']=20
 active={}
 for r in events:
  if r['available']<=d<=r['expires']:active[r['key']]=r
 for name,keys in [('KBW',['KBW']),('CDS',['Oracle','CoreWeave']),('DC',['Nscale']),('GPU',['H100'])]:
  nominal[name]=2.5
  if all(k in active for k in keys):
   nodes[name]=100*int(all(float(active[k]['value'])>=float(active[k]['limit']) for k in keys))
   dates[name]=min(active[k]['available'] for k in keys)
 def quality(k):
  if k not in nodes:return 0
  a=age(d,dates[k]);limit={'equity':35,'power':100,'semis':45}.get(k,120)
  if a<0 or not 0<=nodes[k]<=100:raise ValueError(k)
  if k in ['ust','repo','HY','KBW','CDS','DC','GPU']:return 1
  return min(1,max(0,2-2*a/limit))
 mass={k:w*quality(k) for k,w in nominal.items()};coverage=sum(mass.values())
 contrib={k:dict(value=nodes.get(k),date=dates.get(k),weight_pct=round(100*mass[k]/coverage,4),points=round(nodes.get(k,0)*mass[k]/coverage,4)) for k in nominal}
 macrodata=macro(d,data,cape)
 static=sum(w*nodes[k] for k,w in weights.items())/1050
 return dict(date=d,version='5.0-research',score=round(sum(x['points'] for x in contrib.values()),2) if coverage>=80 else None,coverage=round(coverage,2),v3_reference=round(.8*static+.2*credit,2) if d=='2026-12-11' else None,macro=macrodata,regime_alert=(credit>=80 and macrodata['flags']==3) if macrodata else None,components=contrib)
def corporate(seed,d):
 if d<='2026-10-30' or age(d,'2026-09-30')>150:return None
 out={}
 for name,(cash,securities,ocf,capex,debt,lease,div,buy,unstarted) in seed['corporate'].items():
  net=.9*ocf-1.1*capex-debt-lease-div-buy
  out[name]=dict(FCF=round(ocf-capex,3),coverage=round(ocf/capex,3),stress_balance=round(cash+securities+net,3),haircut_balance=round(cash+.8*securities+net,3),leases_future=unstarted)
 return {'asof':'2026-09-30','USD_bn':out}

def run(live=False):
 seed=json.loads(Path('seed.json').read_text())
 keys=['NASDAQ100','DGS30','SOFR','IORB','BAMLH0A0HYM2','DFF','A679RC1Q027SBEA']
 if live:
  with ThreadPoolExecutor(8) as pool:
   jobs={k:pool.submit(fred,k) for k in keys}
   cap=pool.submit(download,'https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv')
  data={k:v.result() for k,v in jobs.items()}
  cape=series([(r['Date'],r['PE10']) for r in csv.DictReader(cap.result().splitlines()) if r['Date']>'1999'])
  a=age(dt.datetime.now(dt.timezone.utc).date().isoformat(),data['NASDAQ100'][-1][0])
  if not 0<=a<=5:raise ValueError('stale NASDAQ100')
 else:
  data={k:series(read(k)[1:] if k in keys[:4] else read('hy.csv' if k==keys[4] else k+'.csv')) for k in keys}
  cape=series(read('cape.csv'))
 result=score(data,cape,seed['base'],seed['events'],seed['node_dates'])
 result['corporate']=corporate(seed,result['date'])
 out=json.dumps(result,indent=2)
 Path('latest.json').write_text(out+'\n')
 print(out)
if __name__=='__main__':run('--live' in sys.argv)
