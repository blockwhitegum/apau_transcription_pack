# -*- coding: utf-8 -*-
"""离线评分。仅解析提交中的数据；不调用外部服务。编辑题需 Python 的 mido 包。"""
import argparse,bisect,collections,hashlib,io,json,math,re,sys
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

def midicheck(path,d):
 import mido
 if path.stat().st_size>2**20:raise Invalid('MIDI 超过 1 MiB')
 m=mido.MidiFile(file=io.BytesIO(path.read_bytes()))
 if m.type!=1 or m.ticks_per_beat!=480:raise Invalid('需 SMF 1，480 PPQ')
 names=d['channels']; tracks=set();ev=[];tempos=[];meters=[];empty=0
 for track in m.tracks:
  lab=track.name; t=0; playing={}; ispart=lab in names
  if ispart:
   if lab in tracks:raise Invalid('重复目标轨：'+lab)
   tracks.add(lab)
  else:empty+=1
  for msg in track:
   t+=msg.time
   if msg.is_meta:
    if msg.type=='set_tempo':tempos.append((t,msg.tempo))
    if msg.type=='time_signature':meters.append((t,msg.numerator,msg.denominator))
    continue
   if msg.type not in ('note_on','note_off') or not ispart:raise Invalid('非目标轨音符或非音符 MIDI 消息')
   if msg.channel+1!=names[lab]:raise Invalid('错误通道：'+lab)
   if msg.type=='note_on' and msg.velocity>0:
    if msg.note in playing:raise Invalid('同轨同音重叠')
    playing[msg.note]=t
   else:
    if msg.note not in playing:raise Invalid('多余 note-off')
    t0=playing.pop(msg.note)
    if t<=t0:raise Invalid('无效音长')
    ev.append((lab,t0,msg.note,t-t0))
  if playing:raise Invalid('悬挂音')
 if tracks!=set(names) or empty!=1:raise Invalid('需原名目标轨及一条无音符控制轨')
 if {v[0] for v in ev}!=set(names):raise Invalid('目标轨不可整轨为空')
 if not tempos or min(x[0] for x in tempos)!=0 or any(not v or abs(60000000/v-d['tempo'])>.02 for t,v in tempos):raise Invalid('BPM 缺失或错误')
 if not meters or min(x[0] for x in meters)!=0 or any((n,k)!=(4,4) for t,n,k in meters):raise Invalid('拍号缺失或错误')
 return sorted(ev)

def diff(ev,d):
 # 参考网格最小间距大于 24 ticks，同轨同音任一候选最多只落入一个容差窗。
 pool=set(map(tuple,d['gold']));idx=collections.defaultdict(list);extra=[]
 for tr,t,p in pool:idx[tr,p].append(t)
 for tr,t,p,dur in ev:
  got=next((v for v in idx[tr,p] if (tr,v,p) in pool and abs(v-t)<=12 and abs(dur-60)<=8),None)
  if got is None:extra.append((tr,t,p))
  else:pool.remove((tr,got,p))
 return sorted(pool),sorted(extra)
def zone(t,d):return min(3,max(0,bisect.bisect_right(d['ticks'],t+12)-1))
def value_review(v,mode):
 if mode=='听音':
  if not isinstance(v,list) or len(v)!=2 or any(type(x)!=str or x not in ['TRUE','FALSE','UNKNOWN'] for x in v):raise Invalid('听音需要两份有效判定')
  return min({'TRUE':1,'UNKNOWN':.5,'FALSE':0}[x] for x in v)
 if v not in ['TRUE','FALSE']:raise Invalid('文本需 TRUE 或 FALSE')
 return int(v=='TRUE')

def evaluate(sub,reviews=None,base=HERE):
 d=read(base/'rubric.json');edit=d['id'].startswith('E'); sub=Path(sub);answers,sections,warn=parse(sub/'report.md',edit)
 gates={};weights={};detail={};out={'id':d['id'],'warnings':warn,'rows':detail};raw={}
 if edit:
  try:ev=midicheck(sub/'fixed.mid',d)
  except ImportError: return dict(status='EVAL_ERROR',error='编辑题评分需安装 mido。')
  except Exception as err:return dict(id=d['id'],status='HARD_FAIL',total=0,error='无效 MIDI：'+str(err))
  missing,extra=diff(ev,d);out['missing']=missing;out['extra']=extra
  for i,r in enumerate(d['rows']):
   key=r['letter'];mm=[list(n)for n in missing if zone(n[1],d)==i];xx=[list(n)for n in extra if zone(n[1],d)==i];dist=len(mm)+len(xx);before=r['baseline'];gain=max(0,1-dist/before)
   weights[key]=17.5*gain;gates[key]=bool(gain>0 and not any(e in mm for e in r['anchors']))
   detail[key]=dict(draft_distance=before,submitted_distance=dist,program=round(weights[key],4))
 else:
  for r in d['rows']:
   key=r['letter'];total=0;factors={}
   for f in r['fields']:
    k=f['key'];score=part(answers[k],f['gt'],f['tol']) if k in answers else 0.
    if not all(raw.get(c,0)>=.5 for c in f['needs']):score=0.
    raw[k]=score;total+=f['points']*score;factors[k]=round(score,5)
   weights[key]=total;gates[key]=all(raw.get(c,0)>=.5 for c in r['need']);detail[key]=dict(factors=factors,program=round(total,4))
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
