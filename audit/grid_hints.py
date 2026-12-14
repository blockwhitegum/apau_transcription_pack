"""Test for new timing hints. Use candidate MIDI guesses and an explicitly privileged timing oracle.

The prior design disclosed these exact ticks. v6.2 does not. No pitch key is read. Reuse each initial prediction,
remove notes explicitly disallowed by the prompt, and fill missing check ticks with a
nearby candidate event. Quantities are in the proxy's original units of 40 ticks.
"""
import sys
import json
from pathlib import Path
from collections import Counter
from trials import emit_midi, notes, report


def run(inputs, guesses, out):
    for task in sorted(inputs.glob('E??')):
        p = task/'input'
        c = json.loads(Path(__file__).with_name('oracle_ticks.json').read_text(encoding='utf8'))[task.name]
        slots = {s//40 for s in c['check_ticks']}
        banned = c['short_gaps']
        for guess in sorted((guesses/task.name).iterdir()):
            predicted = notes(guess, 'fixed.mid')
            hits = {(tr,t,n) for tr,line in predicted.items() for t,n in line
                    if not any(tr==voice and lo<=40*t<hi for voice,lo,hi in banned)}
            times = {t for _,t,_ in hits}
            for strategy in ('gap','nearest','repeated'):
                edited = set(hits)
                if strategy != 'gap':
                    for s in sorted(slots-times):
                        nearest = min(times,key=lambda t:(abs(t-s),t))
                        pattern = Counter((tr,n) for tr,t,n in sorted(hits) if (t-s)%48==0)
                        candidate = {(tr,n) for tr,t,n in hits if t==nearest}
                        if strategy=='repeated' and pattern:
                            candidate={pattern.most_common(1)[0][0]}
                        for tr,n in candidate:
                            if any(tr==v and lo<=40*s<hi for v,lo,hi in banned):continue
                            if any(k==tr and p0==n and abs(t-s)<2 for k,t,p0 in edited):continue
                            edited.add((tr,s,n))
                destination = out/task.name/(guess.name+'_'+strategy)
                destination.mkdir(parents=True,exist_ok=True)
                report(destination,None)
                emit_midi(p,edited,destination/'fixed.mid')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:4]))
