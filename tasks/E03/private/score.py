# -*- coding: utf-8 -*-
"""离线评分。仅解析提交中的数据；不调用外部服务。编辑题需 Python 的 mido 包。"""
import argparse,bisect,collections,io,json,math,re,sys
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


def evaluate(sub,reviews=None,base=HERE):
 d=read(base/'rubric.json');edit=d['id'].startswith('E'); sub=Path(sub);answers,sections,warn=parse(sub/'report.md',edit)
 weights={};detail={};out={'id':d['id'],'warnings':warn,'rows':detail};raw={}
 try:ev=midicheck(sub/'fixed.mid',d)
 except ImportError: return dict(status='EVAL_ERROR',error='编辑题评分需安装 mido。')
 except Exception as err:return dict(id=d['id'],status='HARD_FAIL',accepted=False,total=0,error='无效 MIDI：'+str(err))
 missing,extra=diff(ev,d);out['missing']=missing;out['extra']=extra
 # Resolve citations against actual ticks, including legal timing variations.
 valid={(tr,t,n) for tr,t,n,dur in ev if abs(dur-60)<=8 and (tr,t,n) not in extra}
 for i,r in enumerate(d['rows']):
  key=r['letter'];mm=[list(n) for n in missing if zone(n[1],d)==i];xx=[list(n) for n in extra if zone(n[1],d)==i]
  dist=len(mm)+len(xx);before=r['baseline'];gain=max(0,1-dist/before)
  anchors_ok=not any(e in mm for e in r['anchors'])
  lost=[e for e in mm if e in r['essential']]
  invalid=[e for e in xx if any(a-12<=e[1]<b for a,b in d['guard_windows']) or
           any(e[0]==tr and a<=e[1]<b for tr,a,b in d['rests']) or e[1]>=d['ticks'][-1]]
  protected=not (lost or invalid)
  ready=5.0 if dist==0 else 2.5 if dist==1 and protected else 0.0
  weights[key]=12.5*gain+ready
  support={(tr,t,n) for tr,t,n in valid if any(tr==w and n==p and abs(t-s)<=12 for w,s,p in r['essential'])}
  detail[key]=dict(draft_distance=before,submitted_distance=dist,anchors_ok=anchors_ok,
                   protected_missing=lost,prohibited_extra=invalid,content_ready=dist<=1 and protected,
                   repair_points=round(12.5*gain,4),ready_points=ready,program=round(weights[key],4),_support=support)
 return finish(d,sections,weights,detail,out,reviews)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('submission',type=Path);p.add_argument('--reviews',type=Path);a=p.parse_args()
 try:result=evaluate(a.submission,read(a.reviews) if a.reviews else None)
 except Exception as e:result={'status':'EVAL_ERROR','error':str(e),'total':None}
 print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(2 if result['status']=='EVAL_ERROR' else 0)
