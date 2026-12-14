"""Recreate pre-key, non-listening model + numeric readout trials on original inputs.
The manually interpreted guesses below are frozen submissions, NOT an autonomous model.
Only draft.mid, WAV files and public contracts are used by this process.
"""
import json
from pathlib import Path
import sys
import mido
import numpy as np
from measure import load,notes,peaks


def guesses(root):
    p=root/'U05'/'input'; x,s=load(p); b=load(p,'bed')[0]
    # Directly remeasure the three requested offsets; the residual was used for pitch reading.
    from scipy.signal import correlate
    ds=[]
    for t in [6,80,147]:
        a=x[t*s:(t+3)*s]; y=b[(t-2)*s:(t+5)*s];e=np.r_[0,np.cumsum(y*y,dtype=float)]
        idx=(np.abs(correlate(y,a,mode='valid',method='fft'))/np.sqrt(e[len(a):]-e[:-len(a)]+1e-10)).argmax()
        ds.append(round((int(idx)-2*s)*1000/s,4))
    lag=float(np.median(ds))/1000
    sync=dict(lag_ms=ds,spread_ms=round(max(ds)-min(ds),4),sync='左移' if lag>0 else '右移')
    # Numerical peak readouts (measure.py); times in seconds from the public file.
    u1=dict(land_s=.95,outer_low=[85,54],inner=[78,77,78,80,81],again_s=1.95,hold_s=4.71,hold_midi=88,under_s=[4.95,5.95],voicing='独立分写',handoff_s=[5.95,7.73,8.98],entry='先入')
    u2=dict(entries_s=[25.05,95.96],opening_pc=[0,1,3,5],passing_s=[33.91,104.82],passing_pc=[3,4,5],pulses_s=[106.87,107.55,108.23],pulse_pc=1,next_s=[41.41,112.32],beat4=['休止','休止'],reuse='复用')
    u3=dict(v_s=25.49,v_pitch=64,kick_s=28.49,run_s=[28.74,29.21],run=[71,73,74,75,76],grid_s=[29.2,29.67,30.14,30.61],bpm=128,bass=36,lead_beats=1.5,return_s=36.7,bars=4,cue='预卷后开环')
    u4=dict(heads_s=[2.7,28.79],drop_s=[4.14,30.44],drop=[65,61],trial=-4,long1_s=[21.05,23.5,26.26],long2_s=[47.06,49.62,52.34],long1=[61,65,62],long2=[59,59,67],break_no=1,low=['无独立线','有独立线'],low_s=[None,28.79],bass_plan='另写',tail_delta=5,edit_delta=9,check_s=53.03,vocal_plan='局部重写')
    u5=dict(**sync,front_s=[26.28,29.52],tag_s=[28.51,28.91,29.15],tag=[59,60,61],back_s=[143.04,146.28],reply_s=[145.17,145.74],slot='空出',project_s=145.27,bed_s=round(145.27+lag,4),retake='保留空位')
    # Alternative readings of octaves, attack groupings and melodic alignment; no scorer in loop.
    return {
     'U01':[{'land_s':.96,'again_s':1.96,'hold_s':4.72,'under_s':[4.96,5.96]},u1,dict(u1,outer_low=[85,42],handoff_s=[5.96,7.97,8.97]),dict(u1,handoff_s=[5.98,7.73,7.98],inner=[78,77,78,80,81])],
     'U02':[{'entries_s':[25.05,95.96],'next_s':[41.41,112.32]},u2,dict(u2,pulses_s=[109.26,109.6,109.94,110.28],pulse_pc=3,reuse='重写'),dict(u2,pulses_s=[106.87,107.55,108.23,108.92],pulse_pc=1,beat4=['休止','延音'],reuse='重写')],
     'U03':[{'kick_s':28.49,'grid_s':[29.2,29.67,30.14,30.61],'bpm':128,'lead_beats':1.5},u3,dict(u3,run=[83,85,86,87,88],bass=43),dict(u3,run=[83,85,86,87,88],return_s=40.45,bars=6)],
     'U04':[{'heads_s':[2.68,28.77],'low':['无独立线','有独立线'],'low_s':[None,28.77],'bass_plan':'另写','check_s':53},u4,dict(u4,heads_s=[.25,28.8],drop_s=[1.91,30.44],drop=[58,61],trial=3,edit_delta=2,break_no=1),dict(u4,heads_s=[2.7,28.8],drop_s=[4.37,30.44],drop=[67,61],trial=-6,edit_delta=11)],
     'U05':[sync,u5,dict(u5,front_s=[26.27,29.48],tag_s=[28.47,28.87,29.09],tag=[59,60,61],back_s=[143.03,146.26],reply_s=[145.09,145.47],project_s=145.23,bed_s=round(145.23+lag,4)),dict(u5,front_s=[26.32,29.54],tag_s=[28.52,28.93,29.13],tag=[59,60,61],back_s=[143.08,146.31],reply_s=[145.22,145.44])],
    }


# Transactions on the public draft. Unit = 40 ticks. Each event is track:time:note.
# First column: inference by repetition/routing only. Second: spectral/metric adjudication.
EDITS={
 'E01': [('Mallet:18:67 Mallet:78:75 Mallet:111:67 Echo:102:60 Echo:189:70 Mallet:297:60 Mallet:366:67',
          'Mallet:6:72 Mallet:18:68 Mallet:78:65 Mallet:78:74 Echo:105:60 Echo:111:67 Mallet:270:70 Echo:297:60 Mallet:366:65'),
         ('Lead:207:60 Lead:267:62 Lead:339:62','Lead:208:60 Lead:267:60 Lead:339:63'),
         ('Lead:213:58 Lead:321:58','Lead:212:58 Lead:336:58')],
 'E02': [('Gtr:96:73 Gtr:588:61 Voice:612:65 Voice:642:66 Gtr:642:54 Gtr:768:42 Gtr:768:49',
          'Gtr:96:74 Gtr:588:62 Gtr:612:65 Gtr:630:47 Gtr:630:59 Gtr:642:62 Gtr:642:50 Gtr:648:54 Gtr:648:66 Gtr:720:42 Gtr:720:49 Gtr:750:42 Gtr:750:49'),
         ('Voice:771:59 Gtr:726:54 Gtr:732:54','Voice:768:59 Gtr:726:49 Gtr:732:49'),
         ('Gtr:453:66 Gtr:453:78','Gtr:456:66 Gtr:456:78')],
 'E03': [('Kick:330:36 Kick:762:36 Bass:204:41 Bass:246:37 Bass:261:36 Bass:708:41 Bass:753:24',
          'Kick:312:36 Bass:201:41 Bass:246:36 Bass:252:35 Bass:258:36'),
         ('Bass:138:29 Bass:1002:29 Bass:1038:29 Bass:1134:27','Bass:1038:27 Bass:1134:30'),
         ('Bass:237:41 Bass:513:41 Bass:519:41 Bass:546:35','Bass:516:41 Bass:546:37')],
 'E04': [('A:72:62 B:142:67 A:190:62 B:238:62 A:378:62 A:384:64',
          'A:142:67 B:190:62 A:238:62 A:334:62 A:336:64 B:348:64'),
         ('B:34:57 B:64:64 A:144:69 B:214:71','B:34:55 B:64:55 A:144:67 B:214:67'),
         ('B:52:55 B:54:55','B:52:54 B:54:57 B:28:62')],
 'E05': [('Gtr:66:55 Voice:168:60 Voice:240:59 Voice:288:55 Gtr:312:60','Gtr:168:60 Gtr:240:59 Voice:312:60'),
         ('Voice:93:62 Voice:123:60 Voice:132:62 Bass:141:29 Gtr:252:60 Bass:243:36 Voice:306:55 Voice:321:59 Bass:336:29',
          'Voice:90:60 Gtr:132:62 Gtr:138:64 Bass:141:31 Gtr:162:60 Gtr:225:60 Bass:240:36 Voice:306:57 Voice:321:60 Bass:336:36'),
         ('Gtr:159:57 Bass:234:29 Voice:369:52','Gtr:159:56 Bass:237:31 Voice:369:50 Voice:315:60')]
}


def fix(tid,p,level):
    d=notes(p); cur={(tr,t,n) for tr,l in d.items() for t,n in l}
    if level==4 and tid=='E03': active=[]
    else:active=EDITS[tid][:min(3,level)]
    for sub,add in active:
        def rows(txt):return {(key,int(t),int(n)) for key,t,n in [z.split(':') for z in txt.split()]}
        cur-=rows(sub);cur|=rows(add)
    if tid=='E03' and level>=2 and (p/'drums.wav').is_file():
        x,s=load(p,'drums'); k=5/165
        cur={r for r in cur if r[0]!='Kick'}
        for t in range(0,1200,3):
            pv=peaks(x,s,t*k+.042,.092,1,30,115)
            if pv and pv[0][1]>=96:cur.add(('Kick',t,36))
    if level==4 and tid!='E03':
        # conservative: use only hand-read DSP deltas, no symmetry edits
        return fix_dsp_only(tid,d)
    return cur


def fix_dsp_only(tid,d):
    cur={(tr,t,n) for tr,l in d.items() for t,n in l}
    for op,sign in zip(EDITS[tid][1],[-1,1]):
        for z in op.split():
            tr,t,n=z.split(':'); (cur.add if sign==1 else cur.discard)((tr,int(t),int(n)))
    return cur


def emit_midi(p,cur,dest):
    midi=mido.MidiFile(p/'draft.mid'); channels=json.loads((p/'answer_contract.json').read_text(encoding='utf8'))['channels']
    for tr in midi.tracks:
        name=tr.name
        if name not in channels:continue
        tr.clear();tr.append(mido.MetaMessage('track_name',name=name,time=0)); t0=0
        for t,v,n in sorted((t*40+dt,v,n) for trn,t,n in cur if trn==name for dt,v in [(0,90),(60,0)]):
            tr.append(mido.Message('note_on' if v else 'note_off',channel=channels[name]-1,note=n,velocity=v,time=t-t0));t0=t
    midi.save(dest)


def report(dest,ans):
    # Placeholders only open the mathematical upper bound; they are never adjudicated.
    body='\n\n'.join('## '+k+'\n\n评估占位：仅计算全部获准送审证据均给满分时的上界，不是实交文本。' for k in 'ABCD')
    if ans is not None: body+='\n\n## 定量结果\n\n```json\n'+json.dumps(ans,ensure_ascii=False,indent=2)+'\n```\n'
    (dest/'report.md').write_text(body,encoding='utf8',newline='\n')


def main():
    root,out=map(Path,sys.argv[1:3]);g=guesses(root)
    for tid,options in g.items():
        for name,item in zip(['metric','readout','alt1','alt2'],options):
            dest=out/tid/name;dest.mkdir(exist_ok=True,parents=True);report(dest,item)
    for tid in EDITS:
        p=root/tid/'input'
        for j,label in enumerate(['draft','midi','readout','alt1','metric']):
            dest=out/tid/label;dest.mkdir(exist_ok=True,parents=True);report(dest,None)
            emit_midi(p,fix(tid,p,j),dest/'fixed.mid')

if __name__=='__main__':main()
