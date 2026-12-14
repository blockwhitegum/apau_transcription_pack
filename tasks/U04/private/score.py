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

def evidence(text, edit, support):
 # A pair is a reproducible pointer into the actual submission, not a prose grade.
 lines=text.splitlines()
 cited=[z.strip() for z in lines if re.match(r'^\s*对照[：:]',z)]
 body=' '.join(z for z in lines if z.strip() not in cited)
 if len(cited)!=1 or not re.search(r'\d',body) or len(re.findall('[\u3400-\u9fff]',body))<12:
  return 'INCOMPLETE','缺一行对照，或正文缺时间/数字及至少 12 个汉字'
 pair=re.split(r'\s*\|\s*',cited[0][3:].strip())
 pattern=r'([A-Za-z]+)@(\d{1,9})/(\d{1,3})' if edit else r'([xy])@(\d{1,4}(?:\.\d{1,12})?)/(\d{1,3})'
 parts=[re.fullmatch(pattern,z) for z in pair]
 if len(parts)!=2 or not all(parts):return 'INCOMPLETE','对照格式不符'
 refs=[(p[1],int(p[2]) if edit else float(p[2]),int(p[3])) for p in parts]
 if len(set(refs))!=2 or (not edit and [p[0] for p in refs]!=['x','y']):return 'INCOMPLETE','需两个不同起音；短谱按 x、y 排列'
 if any(p not in support for p in refs):return 'MISMATCH','引文未命中本段成品中核对无误的保护起音：'+str([p for p in refs if p not in support])
 return 'OK','已定位，须复核听觉事实、推论与反例'


def finish(d,sections,weights,detail,out,reviews):
 prog=sum(weights.values());edit=d['id'].startswith('E');pending=[];bad=[];missing=[];blocked=[];dispute=[];staff=0
 for r in d['rows']:
  k=r['letter'];item=detail[k];item['mode']=r['mode']
  result,reason=evidence(sections[k],edit,item.pop('_support'))
  item.update(evidence=result,evidence_note=reason,evidence_eligible=item['content_ready'] and result=='OK',review=0)
  if result=='INCOMPLETE':missing.append(k)
  if not item['content_ready'] or result=='MISMATCH':blocked.append(k)
  if not item['evidence_eligible']:continue
  item['review']=None
  if reviews is None:pending.append(k);continue
  votes=reviews.get(k) if isinstance(reviews,dict) else None
  if not isinstance(votes,list) or len(votes)!=2 or any(v not in ('TRUE','FALSE','UNKNOWN') for v in votes):bad.append(k);continue
  if 'UNKNOWN' in votes or votes[0]!=votes[1]:dispute.append(k);continue
  if votes[0]=='FALSE':blocked.append(k);item['review']=0
  else:item['review']=7.5;staff+=7.5
 out.update(program=round(prog,4),total=None,accepted=False,blockers=blocked,incomplete=missing,adjudicate=dispute)
 # Keep diagnosis independent of the handover decision. A return can never be a pass.
 cap=59. if blocked else 100.
 if missing:out.update(status='INCOMPLETE')
 elif bad:out.update(status='EVAL_ERROR',invalid_reviews=bad)
 elif dispute:out.update(status='ADJUDICATION')
 elif pending:
  out.update(status='REWORK' if blocked else 'PENDING_REVIEW',pending=pending,
             interval=[round(min(cap,prog+staff),2),round(min(cap,prog+staff+len(pending)*7.5),2)])
 else:
  score=round(min(cap,prog+staff),2)
  out.update(status='REWORK' if blocked else 'SCORED',total=score,accepted=not blocked)
 return out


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

def aligned(v,spec):
 # The earliest in-tolerance event of each pitch is not always the best match.
 # Maximize ordered pairs, then minimize absolute timing error; never reuse a note.
 gold=spec['events'];lo,hi=spec['window'];a,b=spec['guard'];tol=spec['tolerance']
 if not isinstance(v,list) or not 3<=len(v)<=64:return [],['缺行或长度越界']
 last=-1
 for e in v:
  if not isinstance(e,list) or len(e)!=2:return [],['起音格式错误']
  t,n=e
  if type(t) not in (int,float) or not lo<=t<hi or t<=last or type(n)!=int or not 0<=n<=127:return [],['格式、顺序或窗口错误']
  last=t
 prev=[(0,0,())]*(1+len(gold))
 for i,(t,n) in enumerate(v):
  row=[(0,0,())]
  for j,(s,p) in enumerate(gold):
   q=max(row[j],prev[j+1])
   if n==p and abs(t-s)<=tol+1e-9:
    m,err,edges=prev[j];q=max(q,(m+1,err-abs(t-s),edges+((i,j),)))
   row.append(q)
  prev=row
 pairs=prev[-1][-1];used={i for i,j in pairs};hit={j for i,j in pairs}
 errors=['保护区漏音 '+str(e) for j,e in enumerate(gold) if a<=e[0]<b and j not in hit]
 errors.extend('保护区多音 '+str(e) for i,e in enumerate(v) if a<=e[0]<b and i not in used)
 return [v[i] for i,j in pairs if a<=gold[j][0]<b],errors


def duet(values,r):
 v=values.get('duets',{}); v=v.get(r['letter'],{}) if isinstance(v,dict) else {}
 if not isinstance(v,dict):v={}
 rates={};triples={};coverage={};line={};issues=[];support=set()
 for name,spec in r['duet'].items():
  rates[name],triples[name]=phrase(v.get(name),spec)
  coverage[name]=triples[name]/(len(spec['events'])-2)
  line[name]=rates[name]*coverage[name]
  points,errors=aligned(v.get(name),spec)
  issues.extend(name+' '+e for e in errors);support.update((name,t,n) for t,n in points)
 h=min(line.values())*(.5 if issues else 1.)
 info=dict(triples=triples,F=rates,coverage=coverage,line=line,H=h,violations=issues)
 return h,not issues and min(line.values())>=.60,info,support

def evaluate(sub,reviews=None,base=HERE):
 d=read(base/'rubric.json');edit=d['id'].startswith('E'); sub=Path(sub);answers,sections,warn=parse(sub/'report.md',edit)
 weights={};detail={};out={'id':d['id'],'warnings':warn,'rows':detail};raw={}
 for r in d['rows']:
  key=r['letter'];total=0;factors={}
  for f in r['fields']:
   k=f['key'];score=part(answers[k],f['gt'],f['tol']) if k in answers else 0.
   if not all(raw.get(c,0)>=.5 for c in f['needs']):score=0.
   raw[k]=score;total+=f['points']*score;factors[k]=round(score,5)
  h,ready,info,support=duet(answers,r); w=sum(f['points'] for f in r['fields'])
  weights[key]=.25*total+.75*w*h
  failed=[f['key'] for f in r['fields'] if (f['key'] in r['need'] and raw[f['key']]<.5) or (f['key'] in r['decisions'] and raw[f['key']]<1)]
  detail[key]=dict(content_ready=ready and not failed,failed_fields=failed,_support=support,factors=factors,locator=round(.25*total,4),duet=info,duet_points=round(.75*w*h,4),program=round(weights[key],4))
 return finish(d,sections,weights,detail,out,reviews)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('submission',type=Path);p.add_argument('--reviews',type=Path);a=p.parse_args()
 try:result=evaluate(a.submission,read(a.reviews) if a.reviews else None)
 except Exception as e:result={'status':'EVAL_ERROR','error':str(e),'total':None}
 print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(2 if result['status']=='EVAL_ERROR' else 0)
