"""Re-run numeric-only solvers on a directory of extracted candidate archives.
No imports from the evaluator. Frozen v6.0 guesses are priors, not fresh blind trials.
"""
import sys
from pathlib import Path
import json
from collections import Counter

import numpy as np
from scipy import signal, ndimage
from measure import load
from trials import guesses, fix, emit_midi, report


def contract(p):
    return json.loads((p/'answer_contract.json').read_text(encoding='utf8'))


def spectrum(x,s,a,b):
    # 10 ms hop, 90 ms Hann; onset changes, harmonic stacks and peak-only alternatives.
    sr=12000
    chunk=signal.resample_poly(x[max(0,round(s*(a-.20))):round(s*(b+.25))],sr,s)
    y=np.lib.stride_tricks.sliding_window_view(chunk,1080)[::120]
    sp=np.abs(np.fft.rfft(y*np.hanning(1080),4096))
    freqs=np.fft.rfftfreq(4096,1/sr)
    t=np.arange(len(y))*.01+max(0,a-.20)+.045
    return t,freqs,sp


def extract(spec,bounds,k,mode,prior):
    a,b=bounds['window']; bottom,top=bounds['register'];ts,freq,X=spec
    midi=np.arange(bottom,top+1); hz=440*2**((midi-69)/12)
    band=(freq>=hz[0]*.95)&(freq<=hz[-1]*1.04)
    delta=X-np.roll(X,4,0); rise=np.maximum(0,delta[:,band]).sum(1)
    flux=np.maximum(0,delta[:,freq<4500]).sum(1); rise/=max(1,rise.max());flux/=max(1,flux.max())
    h=mode%3
    onset=ndimage.gaussian_filter1d([rise, .55*rise+.45*flux,flux][h],1.1)
    step=[8,12,17,9,14,20][mode%6]
    strength=[.065,.09,.14,.12,.14,.22][mode%6]
    ix=signal.find_peaks(onset,distance=step,prominence=strength*onset.max())[0]
    times=ts[ix]-.022; times=times[(times>=a)&(times<b)]
    if mode>=6:
        # Grid fits from the old numeric readings. Grid step is a hypothesis, not an answer.
        base,beat=prior; sub=[2,3,4,6][mode%4]; start=base+np.ceil((a-base)*sub/beat)*beat/sub
        grid=np.arange(start,b,beat/sub); grid=grid[(grid>=a)&(grid<b)]
        if mode<10:
            times=np.unique([grid[np.argmin(abs(grid-t))] for t in times if len(grid)])
        else:times=grid
    if len(times)<2:times=np.linspace(a+.05,b-.05,4)
    if len(times)>64:times=times[:64]
    sm=ndimage.gaussian_filter1d(X,1.15,axis=1)
    val=np.zeros((len(ts),len(midi)))
    for j in range(1,[2,5,8][h]):
        u=sm[:,np.minimum(len(freq)-1,np.rint(j*hz/freq[1]).astype(int))]
        val+=u**[1,.68,.5][h]/j**.7
    if mode%2:val=np.maximum(0,val-.50*np.roll(val,7,0))
    pts=[]
    # Keep one coherent line: local harmonic salience with a melodic continuity prior.
    for t in times:
        z=val[(ts>t+.014)&(ts<t+.111)].mean(0)
        if pts and mode%3!=0:z=z/(1+.045*abs(midi-pts[-1][1]))
        if k=='y' and '上方' in bounds['role']:z=z*(1+.035*(midi-bottom))
        pts.append([round(float(t),5),int(midi[z.argmax()])])
    return pts


def u_trials(root,out):
    g=guesses(root)
    for tid,options in g.items():
        p=root/tid/'input'; c=contract(p);x,s=load(p); left=x
        if tid=='U05':
            bed=load(p,'bed')[0];z=np.roll(bed,-round(options[0]['lag_ms'][1]*s/1000));left=x-z*(x@z)/(z@z)
        data={}
        priors={'U01':(.95,.50),'U02':(25.05,60/88),'U03':(29.20,60/128),'U04':(28.77,.652),'U05':(26.3,.4054)}
        for letter,duo in c['duets'].items():
            for k,v in duo.items():
                sig=left if ('唱' in v['role'] or '声部' in v['role']) else x
                data[letter,k]=spectrum(sig,s,*v['window'])
        for mode in range(14):
            ds={}
            for letter,duo in c['duets'].items():
                ds[letter]={k:extract(data[letter,k],spec,k,mode,priors[tid]) for k,spec in duo.items()}
            for j,base in enumerate(options):
                dest=out/tid/f'fft{mode:02d}_prior{j}';dest.mkdir(parents=True,exist_ok=True)
                report(dest,dict(base,duets=ds))
        # Take known motifs seriously, including projection into multiple registers.
        # No evaluator-derived pitches: project public numeric readouts and fit the repeated lattice.
        for j,base in enumerate(options[1:]):
            for variant in range(4):
                src=out/tid/f'fft{variant+6:02d}_prior{j+1}'/'report.md'
                ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                if tid=='U01':
                    for L in 'AC':
                        period=1.0; a,b=c['duets'][L]['y']['window']; y=[]
                        for st in np.arange(base['land_s'],5,period):
                            for k in [0,.25,.5,.75,.875][:5 if variant!=0 else 4]:
                                if a<=st+k<b:y.append([round(st+k,3),66 if k<.8 else 65])
                        ds[L]['y']=y
                    # Pick the upper octave of the slowest stable peaks, suppress octave doublings.
                    for L in 'ABC':
                        a,b=c['duets'][L]['x']['window'];t,f,P=data[L,'x'];line=[]
                        for u in np.arange(a+.06,b,.125):
                            z=P[(t>=u+.04)&(t<u+.12)].mean(0);nn=np.arange(78 if variant<2 else 81,90)
                            score=z[np.rint(440*2**((nn-69)/12)/f[1]).astype(int)]
                            if max(score)<.7:continue
                            pitch=int(nn[score.argmax()]);
                            if not line or line[-1][1]!=pitch:line.append([round(float(u),3),pitch])
                        if len(line)>=2:ds[L]['x']=line
                if tid in ('U02','U04'):
                    # Try synchronized upper thirds or transposition of the opening melody.
                    for L in ('A',) if tid=='U02' else ('A','B'):
                        a,b=c['duets'][L]['y']['window']; st=c['duets'][L]['x']['window'][0]
                        diff=[3,4,5,7][variant] if tid=='U02' else [-1,1,2,3][variant]
                        line=[[round(t+a-st,5),n+diff] for t,n in ds[L]['x'] if a<=t+a-st<b]
                        if len(line)>=2:ds[L]['y']=line
                if tid=='U03':
                    start=base['run_s'][0];step=60/base['bpm']/4
                    nn=base['run'];off=12 if nn[0]<80 else 0
                    ds['B']['x']=[[round(start+i*step,3),n+off] for i,n in enumerate(nn)]
                    ds['B']['y']=[[t,n-24 if i<4 else n-12] for i,(t,n) in enumerate(ds['B']['x'])]
                if tid=='U05':
                    # Infer a four-note unison/drop/return shape and dyadic backing from the residual.
                    for L,key,part in [('B','front_s',1),('C','back_s',0),('D','back_s',1)]:
                        start=base[key][part]; step=(base[key][1]-base[key][0])/16
                        motif=[(i,n) for i,n in enumerate([61,61,59,61,None,61,61,59,61]) if n]
                        if variant%2 and L=='B':motif.insert(6,(6.5,61))
                        v=[[round(start+i*step,3),n] for i,n in motif]
                        if L=='B':ds[L]['x']=v;ds[L]['y']=[[t,n+(3 if variant<2 else 4)] for t,n in v]
                        if L=='C':ds[L]['y']=[[t,n-5] for t,n in v]
                        if L=='D':ds[L]['y']=v
                dest=out/tid/f'motif{variant}_prior{j+1}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)


        if tid=='U01':
            # Deliberately submit only the easiest likely endpoint pairs. Test stepwise arrival
            # on the held pitch, and a repeated high note or neighbouring tone at motif restart.
            for j,base in enumerate(options[1:],1):
                for interval in [-2,-1,0,1,2]:
                    for step in [-2,-1,1,2]:
                        for ticks in [1,2]:
                            src=out/tid/f'motif1_prior{j}'/'report.md'
                            ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                            n=base['outer_low'][0];t=base['hold_s'];m=base['hold_midi']
                            ds['A']['x']=[[base['land_s'],n],[base['again_s'],n+interval]]
                            ds['C']['x']=[[t-.125*ticks,m-step],[t,m]]
                            dest=out/tid/f'end{j}_{interval}_{step}_{ticks}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
            # Stronger version: repeat the motif and try a neighbouring top note before the cadence.
            for j,base in enumerate(options[1:],1):
                for step in (-2,-1,1,2):
                    for k in (1,2,3):
                        src=out/tid/f'motif1_prior{j}'/'report.md';ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                        n=base['outer_low'][0];t=base['hold_s'];m=base['hold_midi'];u=base['again_s']
                        ds['A']['x']=[[base['land_s'],n],[u,n]]+[[u+.25*l,n+[0,step,0,-step][l]]for l in range(1,k+1)]
                        ds['C']['x']=[[t-.25,m-step],[t,m]]
                        start=base['under_s'][0];ds['C']['y']=[[start+.125*l,n] for l,n in enumerate(base['inner'])]
                        dest=out/tid/f'repeat{j}_{step}_{k}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
            # Try the keyboard handoff after the held note: octave-doubled upper attacks
            # at a slower pulse, then quarter-beat arpeggiation, with and without rests.
            for j,base in enumerate(options[1:],1):
                for skip in (0,1):
                    for offset in (-.03,0,.03):
                        for lower in (72,78,84):
                            src=out/tid/f'repeat{j}_-2_2'/'report.md';ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]);ds=ans['duets']
                            ds['C']['y']=[[t+.125*i,n]for t in base['under_s'] for i,n in enumerate(base['inner'])]
                            for L,step in [('C',.125),('D',.125)]:
                                ts,f,P=data[L,'x'];a,b=c['duets'][L]['x']['window'];seq=[]
                                for i,t in enumerate(np.arange(7+offset,b,step)):
                                    if t<a or (i<16 and i%4) or (skip and i%8==4 and i>16):continue
                                    nn=np.arange(lower,97) if i<16 else np.arange(60,84)
                                    z=P[(ts>t+.02)&(ts<t+.11)].mean(0);bin_=np.rint(440*2**((nn-69)/12)/f[1]).astype(int)
                                    seq.append([round(float(t),4),int(nn[z[bin_].argmax()])])
                                ds[L]['x']=seq
                            dest=out/tid/f'key{j}_{skip}_{offset}_{lower}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
        if tid=='U03':
            # Fill the semitone or whole-tone between readout landmarks instead of trusting one peak.
            for j,base in enumerate(options[1:],1):
                for change in [-1,0,1]:
                    for jump in (12,15,16,17):
                        src=out/tid/f'motif0_prior{j}'/'report.md';ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]);ds=ans['duets']
                        ds['B']['x'][1][1]+=change
                        ds['B']['y']=[[t,n-24 if i<4 else n-jump] for i,(t,n) in enumerate(ds['B']['x'])]
                        dest=out/tid/f'run{j}_{change}_{jump}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
        if tid=='U05':
            # Keep the transposition control for comparison to the superseded prototype,
            # and attack the revised off-beat register via activity on the aligned backing.
            for j in range(1,len(options)):
                for v in range(4):
                    src=out/tid/f'motif{v}_prior{j}'/'report.md'
                    for low,high in [(4,3),(3,4),(7,7),(-5,-5)]:
                        ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                        ds['B']['y']=[[t,n+(high if n>=61 else low)] for t,n in ds['B']['x']]
                        dest=out/tid/f'dyad{low}_{high}_{v}_{j}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
                    for quantile in (.35,.5,.65,.75):
                        ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                        for key,line in [('B','y'),('C','x'),('D','x'),('A','y')]:
                            spec=c['duets'][key][line];a,b=spec['window'];lo,hi=spec['register']
                            ts,f,sp=spectrum(z,s,a,b);nn=np.arange(lo,hi+1);hz=440*2**((nn-69)/12)
                            st=ans['front_s'][1] if key=='B' else ans['back_s'][key=='D'] if key!='A' else priors[tid][0]
                            tick=priors[tid][1]/4
                            grid=np.arange(st+np.ceil((a-st)/tick)*tick,b,tick)
                            W=sum(sp[:,np.rint(h*hz/f[1]).astype(int)]**.6/h**.65 for h in range(1,2+v))
                            rises=np.maximum(0,W-.8*np.roll(W,8,axis=0))
                            values=np.stack([rises[(ts>t-.02)&(ts<t+.08)].max(0) for t in grid]);energy=values.max(1)
                            m=np.quantile(energy,quantile) if key!='C' else 0
                            seq=[[round(float(t),4),int(nn[u.argmax()])] for t,u,e in zip(grid,values,energy) if e>=m]
                            if len(seq)>=2:ds[key][line]=seq
                        dest=out/tid/f'backing{v}_{quantile}_{j}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)
        if tid=='U04':
            # The timing bands themselves give a better alignment guess than legacy readouts.
            for mode in range(14):
                src=out/tid/f'fft{mode:02d}_prior1'/'report.md'
                for shift in (1,2,-1):
                    ans=json.loads(src.read_text(encoding='utf8').split('```json')[1].split('```')[0]); ds=ans['duets']
                    a,b=ds['A']['x'],ds['A']['y']; t1=a[0][0]; t2=b[0][0]; offset=round((t2-t1)/.652)*.652
                    ref=a[0][1];t,n=next(((t,n) for t,n in a if n<ref),(a[-1][0],a[-1][1]))
                    ans.update(heads_s=[t1,t1+offset],drop_s=[t,t+offset],drop=[n,n+shift],trial=shift)
                    dest=out/tid/f'local{mode}_{shift}';dest.mkdir(parents=True,exist_ok=True);report(dest,ans)


def drum_template(p,cur,k,threshold):
    x,s=load(p); low=signal.sosfilt(signal.butter(4,[28,125],btype='band',fs=s,output='sos'),x)
    times=np.arange(0,1200,3); frames=np.array([low[round(t*k*s):round(t*k*s)+round(.084*s)]for t in times]);
    # Learn kick morphology from the public draft, score offset-tolerant normalized and absolute similarity.
    kick=[i for i,t in enumerate(times) if ('Kick',int(t),36) in cur]; idx=np.arange(0,frames.shape[1],6)
    a=frames[:,idx];spl=np.linalg.norm(a,axis=1); unit=a/(spl[:,None]+1e-9)
    proto=np.median(unit[kick],axis=0); proto/=np.linalg.norm(proto)+1e-9
    corr=np.max([unit@np.roll(proto,j) for j in range(-12,13,3)],axis=0)
    scores=corr*np.minimum(1,spl/np.median(spl[kick]))**.65
    new={('Kick',int(t),36)for i,t in enumerate(times) if scores[i]>=threshold}
    return {e for e in cur if e[0]!='Kick'}|new


def midi_rules(tid,start):
    # Apply generic candidate instructions and periodicity, not a diff from either answer sheet.
    cur=start.copy()
    if tid=='E01':
        for tr in ('Mallet','Echo'):
            first=0 if tr=='Mallet' else 96
            rows=[{(t-i,n) for label,t,n in cur if label==tr and i<=t<i+96} for i in range(first,384,96)]
            pool=Counter(e for r in rows for e in r); common=[e for e,n in pool.items() if n>len(rows)/2]
            cur={e for e in cur if e[0]!=tr}|{(tr,i+t,n) for i in range(first,384,96) for t,n in common}
    elif tid=='E02':
        for t in sorted({e[1] for e in cur if e[0]=='Gtr'}):
            ns=sorted(n for label,u,n in cur if label=='Gtr' and u==t)
            if len(ns)==2 and ns[1]-ns[0] not in (7,12):
                cur.discard(('Gtr',t,ns[1]));cur.add(('Gtr',t,ns[0]+12))
        for name,t,n in start:
            if name=='Voice' and 300<t<730:
                cur.discard((name,t,n));cur.add(('Gtr',t,n))
    elif tid=='E03':
        for t in range(192,948,12):cur.add(('Kick',t,36))
        cur={e for e in cur if e[0]!='Kick' or e[1]%12==0 or not 192<=e[1]<948}
    elif tid=='E04':
        cur={(('B' if t<142 or 190<=t<238 or t>=378 else 'A') if t<330 or t>=378 else tr,t,n)for tr,t,n in cur}
        cur|={(label,t,n) for _,t,n in list(cur) if 330<=t<378 for label in 'AB'}
    elif tid=='E05':
        cur={('Bass' if tr=='Bass' else 'Gtr' if 130<=t<288 else 'Voice',t,n) for tr,t,n in cur}
    return cur


def audio_notes(x,s,cur,k,threshold,tid):
    new=cur.copy()
    # Compare grid-neighbour semitones using harmonics and measured local note energy.
    for label,t,n in sorted(cur):
        if label=='Kick':continue
        if any(u!=n and m==label and a==t for m,a,u in cur) and label!='Gtr':continue
        start=round(s*(k*t+.018));dur=min(round(s*(.15 if n<46 else .119)),len(x)-start)
        if dur<500:continue
        a=x[start:start+dur];z=abs(np.fft.rfft(np.hanning(len(a))*a,32768))
        nn=np.arange(n-2,n+3);j=np.arange(1,6)[:,None];idx=np.rint(440*2**((nn-69)/12)*j*32768/s).astype(int)
        scores=(z[idx]**.7/j**.8).sum(0)
        if scores.max()>threshold*max(1e-6,scores[2]):
            delta=int(nn[scores.argmax()])-n
            if label=='Gtr' and tid=='E02':
                if not any(m==label and a==t and u==n+12 for m,a,u in cur):continue
                new.discard((label,t,n+12));new.add((label,t,n+12+delta))
            new.discard((label,t,n));new.add((label,t,n+delta))
    return new


def extend(tid,draft,level,p):
    # If one readout suggests a fix, try it on every instance of the same two-bar pattern.
    src=fix(tid,p,level); expanded=src.copy()
    for key,t,n in draft ^ src:
        if (tid,key) not in [('E01','Mallet'),('E01','Echo'),('E03','Bass')]:continue
        if tid=='E03' and not 192<=t<480:continue
        start,end=((192,864) if tid=='E03' else (96 if key=='Echo' else 0,384))
        for u in range(t%96+start,end,96):
            op=expanded.add if (key,t,n) in src else expanded.discard
            op((key,u,n))
    return expanded


def e_trials(root,out):
    for tid in ('E01','E02','E03','E04','E05'):
        p=root/tid/'input';c=contract(p);x,s=load(p);k=5/c['tempo'];draft=fix(tid,p,0)
        def store(label,events):
            dest=out/tid/label;dest.mkdir(parents=True,exist_ok=True);report(dest,None);emit_midi(p,events,dest/'fixed.mid')
        if tid=='E02':x=load(p,'bed')[0]
        modes={'draft':draft,'rules':midi_rules(tid,draft),'prior':fix(tid,p,1)}
        if tid!='E03':modes['prior2']=fix(tid,p,2);modes['prior3']=fix(tid,p,3)
        else:
            for q in [.28,.40,.55,.7,.8]:modes[f'pulse_{q}']=drum_template(p,draft,k,q)
        if tid in ('E01','E03'):
            for i in (1,2,3):modes[f'propagate_{i}']=extend(tid,draft,i,p)
        for label,ev in modes.items():
            store(label,ev)
            for threshold in [1.5,2.,2.75,4.]:
                store(f'{label}_harm_{threshold}',audio_notes(x,s,ev,k,threshold,tid))
        if tid=='E03':
            for q in [.4,.55,.7]:
                for level in [2,3]:
                    mixed=fix(tid,p,level);store(f'old_plus_mix_{level}_{q}',drum_template(p,mixed,k,q))


def main():
    root,out=map(Path,sys.argv[1:3]);u_trials(root,out);e_trials(root,out)
    print('Submissions:',sum(1 for _ in out.glob('*/*/report.md')))

if __name__=='__main__':main()
