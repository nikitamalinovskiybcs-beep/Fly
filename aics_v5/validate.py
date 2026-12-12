from model import *
def validate():
 q=series(read('qqq.csv'));hy=series(read('hy.csv'))
 samples=[]
 for i,(d,p) in enumerate(q[:-20]):
  if d<'2000':continue
  loss=100*(1-min(x for t,x in q[i+1:i+21])/p)
  samples.append((d,q[i+20][0],rank(hy,d)>=80,loss>=10))
 assert len(samples)==6757
 # Walk forward, training labels strictly mature before the next prediction
 report=[]
 for shift in range(20):
  n=[0,0];hits=[0,0];pairs=[];prev=nextrow=None
  for d,t,b,y in samples[shift::20]:
   if prev:
    end,k,z=prev
    if end<d:n[k]+=1;hits[k]+=z
    else:raise ValueError('immature')
   if d>='2012':
    ref=(sum(hits)+1)/(sum(n)+2)
    pred=(hits[b]+1)/(n[b]+2)
    pairs.append(((pred-y)**2,(ref-y)**2))
   # skip the adjacent window ending on the signal date
   prev=nextrow
   nextrow=(t,b,y)
  pp,rr=map(st.mean,zip(*pairs));report.append([shift,len(pairs),pp,rr,1-pp/rr])
 with open('walk.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['offset','windows','brier_HY','brier_reference','skill']);w.writerows(report)
 print(len(samples),sum(r[-1]>0 for r in report),st.median(r[-1] for r in report),min(r[-1] for r in report),max(r[-1] for r in report))
if __name__=='__main__':validate()
