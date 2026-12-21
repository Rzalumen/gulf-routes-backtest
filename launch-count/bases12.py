import csv,collections,json,sys
a,b=sys.argv[1],sys.argv[2]
K={'missile':0,'drone':1,'air_defense':2}
def base(p,k):
  p=p.lower()
  for keys,n in [(('jask',),'Jask'),(('larak',),'Larak'),(('qeshm','ramkan','nariman'),'Qeshm'),(('kuhestak',),'Kuhestak'),(('hendijan',),'Hendijan'),(('behbahan',),'Behbahan'),(('omidiyeh',),'Omidiyeh'),(('sirik',),'Sirik'),(('haftkel','haftkal'),'Haftkel'),(('meymeh',),'Meymeh'),(('ahvaz',),'Ahvaz')]:
    if any(x in p for x in keys): return n
  if k!='air_defense':
    if any(x in p for x in ('ramshir','aghajari','ramhormoz')): return 'Omidiyeh'
    if any(x in p for x in ('abshurak','bandar-abbas','bandar abbas')): return 'Khorgu Base'
    if any(x in p for x in ('andimeshk','dokuheh','qaleh')): return 'Dezful N. Base'
  return 'Other'
c=collections.defaultdict(lambda:[0,0,0]); unk=collections.Counter()
for r in csv.DictReader(open('iran-launch-reports.csv')):
  if a<=r['date_utc']<=b and r['kind'] in K:
    n=int(r['number']) if r['number'].isdigit() else 1
    bb=base(r['place'],r['kind']); c[bb][K[r['kind']]]+=n
    if bb=='Other': unk[r['place']]+=n
out=sorted([[k]+v for k,v in c.items() if k!='Other'],key=lambda x:-sum(x[1:]))
out.append(['Other']+c['Other'])
print(json.dumps(out)); print('tot',[sum(x[i] for x in out) for i in (1,2,3)]); print(unk.most_common(25),file=sys.stderr)
