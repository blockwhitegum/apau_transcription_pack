"""Offline scoring phase. No execution of candidate code or submission-supplied judgements."""
import argparse
from pathlib import Path
import importlib.util
import hashlib
import json


def scorer(path):
    spec=importlib.util.spec_from_file_location('audit_scorer',path/'score.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def harvest(base,root,printing=True):
    results={}
    for folder in sorted(Path(root).iterdir()):
        if not folder.is_dir():continue
        task=folder.name;priv=Path(base)/'tasks'/task/'private';m=scorer(priv);r=m.read(priv/'rubric.json')
        line_best={k:dict(x=0,y=0) for k in 'ABCD'};section_ceiling={k:0 for k in 'ABCD'}; per=[]; answer=m.evaluate(priv/'reference',None); assert answer['interval']==[70,100]
        for path in sorted(folder.iterdir()):
            if not path.is_dir():continue
            row=m.evaluate(path,None)
            if row.get('status') not in ('PENDING_REVIEW','SCORED'):raise ValueError((str(path),row))
            sha=hashlib.sha256()
            for file in sorted(path.iterdir()):sha.update(file.name.encode()+b'\0'+file.read_bytes())
            points=row['program'];possible=len(row.get('pending',[]));upper=row['interval'][1] if possible else row['total']
            entry=dict(strategy=path.name,sha256=sha.hexdigest(),program=points,eligible=possible,upper=upper)
            details=row['rows']
            for key,x in details.items():
                section_ceiling[key]=max(section_ceiling[key],x['program']+7.5*x['evidence_eligible'])
            if 'duet' in details['A']:
                for k,x in details.items():
                    for line,F in x['duet']['F'].items():line_best[k][line]=max(line_best[k][line],F)
                entry['duet_points']=round(sum(x['duet_points'] for x in details.values()),4)
                entry['oracle_locator_upper']=round(17.5+entry['duet_points']+7.5*sum(min(x['duet']['F'].values())>=.60 for x in details.values()),3)
                entry['matched_triples']=sum(sum(x['duet']['triples'].values())for x in details.values())
            per.append(entry)
        v=max(per,key=lambda q:q['upper']);maxima={k:max(q[k]for q in per) for k in v if k not in ('strategy','sha256')}
        results[task]=dict(n=len(per),unique=len({x['sha256'] for x in per}),oracle_sections=round(sum(section_ceiling.values()),3),maxima=maxima,worst=v['strategy'],trials=per)
        if 'duet' in details['A']:
            total=17.5
            for rr in r['rows']:
                x,y=line_best[rr['letter']].values();w=sum(f['points'] for f in rr['fields'])
                total+=.75*w*min(x,y)+7.5*(min(x,y)>=.6)
            results[task]['oracle_independent_lines']=round(total,3)
        if printing: print(task,results[task].get('oracle_independent_lines'),len(per),maxima,'splice',results[task]['oracle_sections'],'worst',v['strategy'], 'variants',[(q['strategy'],q['upper']) for q in sorted(per,key=lambda i:-i['upper'])[:3]])
    assert set(results)=={f'{k}0{i}' for k in 'UE' for i in range(1,6)}
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkout');p.add_argument('answers');p.add_argument('output');p.add_argument('--limit',type=float);a=p.parse_args()
    data=harvest(a.checkout,a.answers);Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    if a.limit is not None:
        failures=[k for k,v in data.items() if v['maxima']['upper']>a.limit]
        if failures:raise SystemExit('Over limit: '+', '.join(failures))
