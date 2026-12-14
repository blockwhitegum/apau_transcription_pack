"""Numeric scratchpad used for the frozen, code-only submissions. No answers needed."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
import mido


def load(p, key='mix'):
    x,sr=sf.read(p/(key+'.wav'),dtype='float32')
    return x.mean(-1),sr


def align(x,b,sr):
    lag=[]
    for t in [6,80,147]:
        a=x[t*sr:(t+3)*sr]; y=b[(t-2)*sr:(t+5)*sr]
        e=np.r_[0,np.cumsum(y*y,dtype=float)]
        ncc=signal.correlate(y,a,mode='valid',method='fft')/np.sqrt((e[len(a):]-e[:-len(a)])*np.dot(a,a)+1e-12)
        lag.append((np.abs(ncc).argmax()-2*sr))
    z=np.roll(b,-int(np.median(lag)))
    print('bed offsets ms',np.array(lag)*1000/sr)
    return z,x-z*(x@z)/(z@z)


def peaks(x,sr,t,d,n=3,lo=25,hi=1200):
    y=x[max(0,round(sr*(t-d/2))):round(sr*(t+d/2))]
    a=np.abs(np.fft.rfft(y*np.hanning(len(y)),n=max(len(y),1<<int(np.ceil(np.log2(sr/2))))))*4/max(1,len(y))
    f=np.arange(len(a))*sr/(2*(len(a)-1))
    k=signal.find_peaks(a)[0];k=k[(f[k]>lo)&(f[k]<hi)]
    k=k[np.argsort(a[k])[::-1][:n]]
    return [(round(69+12*np.log2(f[i]/440),1),int(1000*a[i])) for i in k]


def show(x,sr,start,end,step=.12,d=.16,n=3,lo=25,hi=1200,threshold=0):
    for i,t in enumerate(np.arange(start,end,step)):
        k=peaks(x,sr,t,d,n,lo,hi)
        if len(k) and k[0][1]>=threshold:
            print(f'{t:.2f}',*(f'{p:.0f}/{v}' for p,v in k),end='   ')
        if i%5==4: print()
    print()


def attacks(x,sr,lo=30,hi=120,start=0,end=1e9):
    a=signal.sosfilt(signal.butter(3,[lo,hi],fs=sr,btype='bandpass',output='sos'),x)
    h=round(sr*.01); e=np.sqrt((a[:len(a)//h*h].reshape(-1,h)**2).mean(axis=1))
    v=np.convolve(e,np.ones(5)/5,mode='same');z=v-np.roll(v,5)
    times=signal.find_peaks(z,distance=10,height=np.percentile(z,89))[0]
    print('rises',lo,hi,' '.join(f'{t/100-.04:.2f}:{int(z[t]*1000)}' for t in times if start<=t/100<end))


def notes(p,filename='draft.mid'):
    out={}
    for tr in mido.MidiFile(p/filename).tracks:
        pts=[]; t=0
        for m in tr:
            t+=m.time
            if m.type=='note_on' and m.velocity: pts.append((t//40,m.note))
        if pts:out[tr.name]=pts
    return out


def inspect(path):
    root=Path(path); tid=root.name;p=root/'input'; x,s=load(p)
    if tid=='U01':
        show(x,s,.1,7.8,.10,.125,6,80,1450); attacks(x,s,36,150);show(x,s,7.3,12,.12,.17,3,110,540)
    elif tid=='U02':
        for a,b in [(10,46),(85,116)]:
            show(x,s,a,b,.24,.24,2,30,110);attacks(x,s,50,140,a,b)
    elif tid=='U03':
        attacks(x,s,35,100,21,44);show(x,s,21,34,.12,.14,3,125,1270); show(x,s,26,32,.16,.19,2,30,120);show(x,s,34,44,.2,.19,2,140,440)
    elif tid=='U04':
        for a,b in [(0,5),(19,33),(45,54)]:
            show(x,s,a,b,.15,.15,3,140,610); show(x,s,a,b,.45,.25,1,30,110)
        attacks(x,s,60,150)
    elif tid=='U05':
        bed,res=align(x,load(p,'bed')[0],s)
        for a,b in [(24,33),(141,149)]:
            show(res,s,a,b,.09,.125,2,110,590);show(bed,s,a,b,.15,.18,1,30,140); attacks(res,s,180,550,a,b)
    else:
        c=json.loads((p/'answer_contract.json').read_text('utf8')); k=5/c['tempo']
        for tr,seq in notes(p).items(): print(tr,' '.join(f'{t}:{n}' for t,n in seq))
        if tid=='E03' and (p/'drums.wav').is_file():
            drum=load(p,'drums')[0]; bass=load(p,'bass')[0]
            for t in range(0,c['ticks'][-1]//40,3):
                y=t*k
                pv=peaks(bass,s,y+.058,.105,1,27,115)
                drumv=peaks(drum,s,y+.042,.092,1,30,115)
                print('%d:%d/%d/%d'%(t,drumv[0][1] if drumv else 0,round(pv[0][0]) if pv else 0,pv[0][1] if pv else 0),end=' ')
                if t%24==21:print()
        else:
            if tid=='E02':
                bed=load(p,'bed')[0];x=x-bed
            for t in range(0,c['ticks'][-1]//40,{'E01':3,'E02':6,'E03':3,'E04':2,'E05':3}[tid]):
                y=t*k
                pv=peaks(x,s,y+.069,.131,3,145,720)
                print(f'{t}:',','.join(f'{p:.0f}/{v}' for p,v in pv),end='   ')
                if tid in ('E03','E05'):print('low',peaks(x,s,y+.085,.18,1,30,110),end='  ')
                if t%12==0:print()
        print()

if __name__=='__main__':
    for tid in sys.argv[2:]:inspect(Path(sys.argv[1])/tid)
