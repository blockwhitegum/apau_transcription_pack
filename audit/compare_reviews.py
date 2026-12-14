"""Compare two sealed, mix-only listening sheets. No answer key or marks are used."""
import argparse
import csv
import math
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1]/'docs/独立核听.csv'


def entries(path):
    with path.open(encoding='utf-8-sig',newline='') as src:
        rows=list(csv.reader(src))[1:]
    if any(len(r)!=9 for r in rows) or len({r[0] for r in rows})!=len(rows):
        raise ValueError('列数错误或重复编号')
    return {r[0]:r for r in rows}


def unpack(row):
    if row[5].strip()!='明确' or not row[6].strip() or not row[7].strip() or not row[8].strip():
        return None
    if not row[3].strip() or not row[4].strip():
        return None
    try:
        ts=list(map(float,row[3].split(';'))); ps=list(map(int,row[4].split(';')))
        if len(ts)!=len(ps) or any(not math.isfinite(t) or t<0 for t in ts):return None
        if any(not 0<=n<128 for n in ps) or any(a>=b for a,b in zip(ts,ts[1:])):return None
        return ts,ps
    except ValueError:
        return None


def compare(first,second):
    template=entries(TEMPLATE);a,b=entries(first),entries(second)
    if set(a)!=set(b) or set(a)!=set(template):raise ValueError('核听项目不完整')
    names=[{z[7].strip() for z in tab.values() if z[7].strip()} for tab in (a,b)]
    if any(len(x)>1 for x in names) or names[0]&names[1]:raise ValueError('两张表分别由不同的单一评阅人填写')
    checks={}
    for key,original in template.items():
        if a[key][:3]!=original[:3] or b[key][:3]!=original[:3]:raise ValueError('核听项目被更改：'+key)
        x,y=unpack(a[key]),unpack(b[key])
        if x is None or y is None:
            checks[key]='暂缓：缺项、格式错误或有歧义'
        elif x[1]!=y[1] or len(x[0])!=len(y[0]):
            checks[key]='仲裁：音高、归属或数量不同'
        else:
            error=max(abs(s-t) for s,t in zip(x[0],y[0]))
            checks[key]=('待查证据' if error<=.080000001 else '仲裁')+f'：最大时差 {error:.3f} 秒'
    return checks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path);p.add_argument('second',type=Path)
    args=p.parse_args()
    for key,result in compare(args.first,args.second).items():print(key,result)
    print('不自动签认。时差是两人定位差异，不是 MIDI 的 ±12 ticks 验收容差。')
