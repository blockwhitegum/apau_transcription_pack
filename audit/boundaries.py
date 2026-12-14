"""Generate inspectable boundary submissions from the public candidate references.

No WAV is copied. All review votes here are synthetic unit-test inputs.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
from pathlib import Path
import re
import tempfile

import mido

ROOT = Path(__file__).resolve().parents[1]
IDS = [f'{group}0{i}' for group in 'UE' for i in range(1, 6)]
# These are deliberate errors, not public hints to insert in candidate ZIPs.
INSERT = dict(U01=('A', 'x', 1.419, 85), U02=('D', 'y', 111.620, 36),
              U03=('C', 'x', 29.678, 36), U04=('D', 'x', 46.140, 71),
              U05=('D', 'y', 145.288, 59))
# Each is an existing, correct MIDI event in the draft, not an artificial repair anchor.
CORE = dict(E01=('Mallet', 720, 72), E02=('Gtr', 5280, 71), E03=('Kick', 5280, 36),
            E04=('B', 1840, 55), E05=('Bass', 11520, 29))
AUX = dict(E01=('Mallet', 1200, 72), E02=('Gtr', 6720, 76), E03=('Kick', 2400, 36),
           E04=('B', 960, 57), E05=('Bass', 1680, 31))
FILL = dict(E01=('Echo', 960, 60), E02=('Voice', 4800, 59), E03=('Kick', 6240, 36),
            E04=('A', 1920, 57), E05=('Voice', 9120, 60))


def score_module(priv):
    spec = importlib.util.spec_from_file_location('judge', priv / 'score.py')
    judge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge)
    return judge


def write_midi(path, d, events, equivalent=False):
    smf = mido.MidiFile(type=1, ticks_per_beat=480)
    control = smf.add_track('Tempo')
    control.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(d['tempo'])))
    control.append(mido.MetaMessage('time_signature', numerator=4, denominator=4))
    parts = list(d['channels'].items())
    if equivalent:
        parts.reverse()
    for track, channel in parts:
        lane = smf.add_track(track)
        attacks = [(t+delay, velocity, n) for part,t,n in events if part==track
                   for delay,velocity in ((0, 49 if equivalent else 96), (68 if equivalent else 60, 0))]
        last = 0
        for t,v,n in sorted(attacks):
            lane.append(mido.Message('note_on' if v else 'note_off', time=t-last,
                                     velocity=v, note=n, channel=channel-1))
            last = t
    smf.save(path)


def run(root):
    results = {}
    for tid in IDS:
        priv = ROOT / 'tasks' / tid / 'private'
        mod = score_module(priv)
        d = mod.read(priv/'rubric.json')
        ref = (priv/'reference/report.md').read_text(encoding='utf8')
        edit = tid[0] == 'E'
        gold = set(map(tuple,d['gold'])) if edit else None
        cases = results[tid] = {}
        yes = {k:['TRUE','TRUE'] for k in 'ABCD'}

        def sample(name, body=ref, events=gold, votes=yes, equivalent=False):
            folder = root / tid / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder/'report.md').write_text(body,encoding='utf8',newline='\n')
            if edit:
                write_midi(folder/'fixed.mid', d, events, equivalent)
            out = mod.evaluate(folder)
            trial = mod.evaluate(folder, votes)
            cases[name] = dict(program=out['program'], before_review=out['status'],
                               eligible=[k for k,row in out['rows'].items() if row['evidence_eligible']],
                               simulated_status=trial['status'],simulated_total=trial['total'],
                               return_sections=trial['blockers'],missing=trial['incomplete'])
            return trial

        sample('reference')
        sample('missing_all', re.sub(r'(?ms)^## [ABCD]\n.*?(?=^## |\Z)', '', ref))
        sample('missing_A', ref[ref.index('## B'):])
        sample('citation_not_in_product', re.sub(r'(?m)(^对照：\w+@[^/]+/)\d+',r'\g<1>127',ref,count=1))
        sample('no_reason',re.sub(r'(?s)^## A.*?对照：','## A\n\n对照：',ref,count=1))
        if not edit:
            head, block = ref.split('```json\n')
            ans = json.loads(block.split('```')[0])

            def submit(obj, prose=head):
                return prose+'```json\n'+json.dumps(obj,ensure_ascii=False,indent=2)+'\n```\n'

            rounded = copy.deepcopy(ans)
            for section in rounded['duets'].values():
                for line in section.values():
                    for point in line:
                        point[0] = round(point[0],2)
            prose = re.sub(r'([xy])@([.\d]+)/',lambda p:f'{p[1]}@{float(p[2]):.2f}/',head)
            sample('equivalent', submit(rounded,prose))
            k, line, t, n = INSERT[tid]
            bad = copy.deepcopy(ans)
            lane = bad['duets'][k][line]
            lane.append([t,n]); lane.sort()
            sample('false_attack', submit(bad))
            short = copy.deepcopy(ans)
            for pairs in short['duets'].values():
                for key in pairs:
                    pairs[key] = pairs[key][:3]
            sample('heads_only',submit(short))
            # One extra edge note, well outside the named critical zone.
            partial = copy.deepcopy(ans)
            k, line, t, n = {'U01':('A','x',4.85,88),'U02':('A','x',29.41,56),
                              'U03':('A','x',20.92,63),'U04':('A','x',10.35,60),
                              'U05':('B','x',31.4,61)}[tid]
            lane = partial['duets'][k][line]; lane.append([t,n]);lane.sort()
            sample('peripheral_extra',submit(partial))
            if tid=='U01':
                wrong = copy.deepcopy(ans); wrong['duets']['B']['y'][2][1]=74
                sample('parallel_sevenths',submit(wrong))
            elif tid=='U03':
                wrong = copy.deepcopy(ans)
                for x in wrong['duets']['B'].values():
                    del x[8:]
                sample('first_cycle_only',submit(wrong))
                wrong=copy.deepcopy(ans);wrong['grid_s']=[29.678,30.147,30.615,31.084]
                sample('one_beat_late',submit(wrong))
            elif tid=='U04':
                wrong=copy.deepcopy(ans);z=wrong['duets']['D'];z['x'],z['y']=z['y'],z['x']
                sample('swapped_singers',submit(wrong))
            elif tid=='U05':
                wrong=copy.deepcopy(ans);lane=wrong['duets']['D']['y']
                lane.extend([[145.288,59],[145.693,60],[145.896,61]]);lane.sort()
                sample('pasted_syllables',submit(wrong))
        else:
            draft = {e[:3] for e in mod.midicheck(priv.parent/'input/draft.mid',d)}
            assert {CORE[tid],AUX[tid]} <= gold & draft
            sample('equivalent',equivalent=True)
            sample('protected_loss',events=gold-{CORE[tid]})
            sample('auxiliary_loss',events=gold-{AUX[tid]})
            sample('filled_rest',events=gold|{FILL[tid]})
            if tid=='E01':
                sample('aligned_echo',events=gold-{('Echo',4200,60)}|{('Echo',3840,60)})
            elif tid=='E03':
                for tr in d['channels']:
                    sample('only_'+tr,events={e for e in gold if e[0]==tr}|{e for e in draft if e[0]!=tr})
            elif tid=='E04':
                sample('premature_syllable',events=gold|{('B',2560,64)})
                sample('linked_again',events=gold|{('A',15120,62)})
            elif tid=='E05':
                minus=gold-{CORE[tid]}
                for delta in (-13,-12,12,13):
                    tick=11520+delta
                    body=ref.replace('Bass@11520/',f'Bass@{tick}/').replace('Bass 11520',f'Bass {tick}').replace('840 ticks',f'{840-delta} ticks').replace('20.00 秒贝斯',f'{tick/576:.3f} 秒贝斯').replace('1.46 秒',f'{(840-delta)/576:.2f} 秒')
                    sample(f'boundary_{delta:+}',body,minus|{('Bass',tick,29)})
                sample('wrong_track',events=minus|{('Voice',11520,29)})
                claim='20.00 秒由 Voice 先起，Bass 要到 21.46 秒才接入；所以应让歌手先给低音提示。'
                false_prose=re.sub(r'(?s)## D.*?对照：','## D\n\n'+claim+'\n\n对照：',ref)
                sample('false_prose',false_prose,votes={**yes,'D':['FALSE','FALSE']})
                sample('disagreement',false_prose,votes={**yes,'D':['TRUE','FALSE']})
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='New directory for playable examples. Never overwrites an existing directory.')
    args=parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True)
        data=run(args.output)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            data=run(Path(tmp))
    print(json.dumps(data,ensure_ascii=False,indent=2))
