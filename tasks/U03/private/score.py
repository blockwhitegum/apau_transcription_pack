# -*- coding: utf-8 -*-
"""离线评分。仅解析提交中的数据；不调用外部服务。短谱按三音型匹配。"""
import argparse,json,math,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Invalid(ValueError): pass
def strict(s):
 def obj(pairs):
  d={}
  for k,v in pairs:
   if k in d: raise Invalid('重复键 '+k)
   d[k]=v
  return d
 def bad(v):raise Invalid('非常规数字 '+v)
 return json.loads(s,object_pairs_hook=obj,parse_constant=bad)
def read(p):return strict(Path(p).read_text(encoding='utf-8-sig'))
def parse(p,edit):
 text='';warnings=[];values={}
 try:
  if p.stat().st_size>1048576:raise Invalid('报告超过 1 MiB')
  text=p.read_text(encoding='utf-8-sig')
 except (OSError,UnicodeError,ValueError) as ex:warnings.append('报告不可用：'+str(ex))
 sections={}
 for key in 'ABCD':
  z=re.findall(r'(?ms)^##[ \t]+'+key+r'[ \t]*\n(.*?)(?=^##[ \t]|\Z)',text)
  sections[key]=z[0].strip() if len(z)==1 else ''
 if not edit:
  try:
   block=re.findall(r'(?ms)^##[ \t]+定量结果[ \t]*\n\s*^'+'\x60'*3+r'json[ \t]*\n(.*?)^'+'\x60'*3+r'[ \t]*$',text)
   if len(block)!=1:raise Invalid('需且仅需一个定量结果 JSON 块')
   values=strict(block[0]);
   if type(values)!=dict:raise Invalid('JSON 根必须是对象')
  except (ValueError,RecursionError) as ex:warnings.append(str(ex));values={}
 return values,sections,warnings

def atom(v,g,t):
 if g is None:return float(v is None)
 if type(g)==str:return float(type(v)==str and v==g)
 if type(v) not in [int,float] or abs(v)>1e8 or not math.isfinite(v):return 0.
 if t is None:return float(v==g)
 diff=abs(v-g);return 1. if diff<=t+1e-9 else .5 if diff<=2*t+1e-9 else 0.
def part(v,g,t):
 if type(g)!=list:return atom(v,g,t)
 if type(v)!=list or len(v)!=len(g):return 0.
 return sum(atom(x,y,t) for x,y in zip(v,g))/len(g)

def value_review(v,mode):
 if mode=='听音':
  if not isinstance(v,list) or len(v)!=2 or any(type(x)!=str or x not in ['TRUE','FALSE','UNKNOWN'] for x in v):raise Invalid('听音需要两份有效判定')
  return min({'TRUE':1,'UNKNOWN':.5,'FALSE':0}[x] for x in v)
 if v not in ['TRUE','FALSE']:raise Invalid('文本需 TRUE 或 FALSE')
 return int(v=='TRUE')


def phrase(v, spec):
 # Ordered, one-to-one adjacent trigrams. Shared endpoints must map to the same note.
 g=spec['events']; tol=spec['tolerance']; a,b=spec['window']
 if type(v)!=list or not 3<=len(v)<=64:return 0.,0
 last=-1.
 for event in v:
  if type(event)!=list or len(event)!=2:return 0.,0
  t,n=event
  if type(t) not in (int,float) or not a<=t<b or t<=last or type(n)!=int or not 0<=n<=127:return 0.,0
  last=t
 # Prefix DP. one/two hold scores for paths ending in one or >=2 consecutive
 # matched notes, so two overlapping triples must agree on their shared notes.
 best=[0]*(len(g)+1); one=[-1]*len(best); two=one[:]
 for t,n in v:
  row=[0]; first=[-1]; pair=[-1]
  for j,(gt,gn) in enumerate(g,1):
   good=n==gn and abs(t-gt)<=tol+1e-9
   a1=best[j-1] if good else -1
   a2=max(one[j-1],two[j-1]+1 if two[j-1]>=0 else -1) if good else -1
   first.append(a1);pair.append(a2);row.append(max(row[-1],best[j],a1,a2))
  best,one,two=row,first,pair
 k=best[-1]
 return 2*k/(len(v)+len(g)-4),k

def duet(values,r):
 v=values.get('duets',{}); v=v.get(r['letter'],{}) if isinstance(v,dict) else {}
 if not isinstance(v,dict):v={}
 rates={};triples={}
 for name,spec in r['duet'].items():rates[name],triples[name]=phrase(v.get(name),spec)
 x,y=rates['x'],rates['y']
 h=min(x,y)
 return h,min(x,y)>=.60,dict(triples=triples,F=rates,H=h)

def evaluate(sub,reviews=None,base=HERE):
 d=read(base/'rubric.json');edit=d['id'].startswith('E'); sub=Path(sub);answers,sections,warn=parse(sub/'report.md',edit)
 gates={};weights={};detail={};out={'id':d['id'],'warnings':warn,'rows':detail};raw={}
 for r in d['rows']:
  key=r['letter'];total=0;factors={}
  for f in r['fields']:
   k=f['key'];score=part(answers[k],f['gt'],f['tol']) if k in answers else 0.
   if not all(raw.get(c,0)>=.5 for c in f['needs']):score=0.
   raw[k]=score;total+=f['points']*score;factors[k]=round(score,5)
  h,ready,info=duet(answers,r); w=sum(f['points'] for f in r['fields'])
  weights[key]=.25*total+.75*w*h
  gates[key]=ready and all(raw.get(c,0)>=.5 for c in r['need'])
  detail[key]=dict(factors=factors,locator=round(.25*total,4),duet=info,duet_points=round(.75*w*h,4),program=round(weights[key],4))
 prog=sum(weights.values());out['program']=round(prog,4);staff=0;pending=[];bad=[]
 for r in d['rows']:
  k=r['letter'];item=detail[k];item['mode']=r['mode'];item['evidence_eligible']=gates[k] and bool(sections[k]);item['review']=0
  if not item['evidence_eligible']:continue
  if reviews is None:pending.append(k);item['review']=None;continue
  try:val=value_review(reviews[k],r['mode'])
  except (KeyError,Invalid,TypeError,IndexError):bad.append(k);item['review']=None;continue
  item['review']=7.5*val;staff+=item['review']
 if bad:out.update(status='EVAL_ERROR',invalid_reviews=bad,total=None)
 elif pending:out.update(status='PENDING_REVIEW',pending=pending,interval=[round(prog,2),round(prog+len(pending)*7.5,2)],total=None)
 else:out.update(status='SCORED',total=round(prog+staff,2))
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('submission',type=Path);p.add_argument('--reviews',type=Path);a=p.parse_args()
 try:result=evaluate(a.submission,read(a.reviews) if a.reviews else None)
 except Exception as e:result={'status':'EVAL_ERROR','error':str(e),'total':None}
 print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(2 if result['status']=='EVAL_ERROR' else 0)
