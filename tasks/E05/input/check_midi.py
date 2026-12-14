# -*- coding: utf-8 -*-
# 在 input 内运行 python check_midi.py ../submission/fixed.mid；仅查格式，不判断音高和起音。
import sys,io,json
from pathlib import Path
class Invalid(ValueError):pass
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

if __name__=='__main__':
 try:
  d=json.loads(Path(__file__).with_name('answer_contract.json').read_text(encoding='utf8'))
  notes=midicheck(Path(sys.argv[1]),d)
  print('格式通过，音符数',len(notes),'；时值超出 60±8 ticks 的音符数',sum(abs(e[3]-60)>8 for e in notes),'。不代表内容正确。')
 except IndexError:sys.exit('用法：python check_midi.py 文件路径')
 except Exception as e:sys.exit('检查失败：'+str(e))
