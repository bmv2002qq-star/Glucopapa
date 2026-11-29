"""Independent exact rational reference; generated inputs are not patient data."""
from fractions import Fraction
import random,json,subprocess
from pathlib import Path
rng=random.Random(16017)
C={'scope':'SYNTHETIC_QA_ONLY','profile':'qa-q16-fixture','revision':3,'epoch':2,'generation':5,'snapshot':'qa-independent'}
def stamp(h,m=0): return f'2026-11-29T{h:02d}:{m:02d}:00.000Z'
def fact(id,kind,at,**fields): return dict(id='qa-'+id,kind=kind,at=at,context=C.copy(),confirmed=True,receipt='QA_CONFIRMED',**fields)
def frac(x,unit): return {'numerator':str(x.numerator),'denominator':str(x.denominator),'unit':unit}
inputs=[];refs={}
for i in range(128):
    meals=[];shots=[];expected_slots={};total_g=total_food=0;total_r=0
    # Each slot has 1 or 2 explicitly paired fixtures; no pairing policy inferred.
    for idx,(slot,h) in enumerate(zip(['00-06','06-12','12-18','18-00'],[4,8,14,20])):
        g=u=0
        for j in range(1+(i+idx)%2):
            c=rng.randint(1,250000);food=rng.randint(1,10000);extra=rng.randint(0,4000) if j else 0
            s=f's{idx}-{j}';m=f'm{idx}-{j}';at=stamp(h+j)
            fields=dict(doseMilliU=food+extra,insulin='RINFAST',purpose='MIXED' if extra else 'MEAL',linkedMeal='qa-'+m)
            if extra: fields.update(splitConfirmed=True,mealMilliU=food,correctionMilliU=extra)
            shots.append(fact(s,'injection',at,**fields));meals.append(fact(m,'meal',stamp(h+j,10),carbMilliG=c,linkedInjection='qa-'+s,linkConfirmed=True));g+=c;u+=food;total_r+=food+extra
        total_g+=g;total_food+=u;expected_slots[slot]=frac(Fraction(g,u),'g/U')
    correction=rng.randint(1,5000);basal=rng.randint(1,30000);before=rng.randint(2000,25000);after=rng.randint(2000,25000)
    shot=fact('correction','injection',stamp(12),doseMilliU=correction,insulin='RINFAST',purpose='CORRECTION');shots += [shot,fact('basal','injection',stamp(23),doseMilliU=basal,insulin='LEVEMIR',purpose='BASAL')];total_r+=correction
    rng.shuffle(shots);rng.shuffle(meals)
    day=dict(context=C.copy(),provenance='SYNTHETIC_FIXTURE',injectionsComplete=True,mealsComplete=True,finalized=True,zone='UTC',start=stamp(3),end='2026-11-30T03:00:00.000Z',asOf='2026-11-30T03:00:00.000Z',meals=meals,injections=shots)
    corr=dict(context=C.copy(),provenance='SYNTHETIC_FIXTURE',kind='QA_CORRECTION_EQUATION',injection=shot,before=fact('before','cgm',stamp(11,55),unit='mmol/L',glucoseMilliMmolL=before),after=fact('after','cgm',stamp(16),unit='mmol/L',glucoseMilliMmolL=after),asOf=stamp(17))
    cid=f'fixture-{i:03d}';inputs.append(dict(id=cid,context=C.copy(),day=day,correction=corr));refs[cid]={'tdd':str(total_r+basal),'rapid':str(total_r),'basal':str(basal),'startupUk':frac(Fraction(500000,total_r+basal),'g/U'),'startupIsf':frac(Fraction(100000,total_r+basal),'mmol/L/U'),'daily':frac(Fraction(total_g,total_food),'g/U'),'slots':expected_slots,'equation':frac(Fraction(before-after,correction),'mmol/L/U')}
Path('crosscheck_inputs.json').write_text(json.dumps(inputs,separators=(',',':')))
Path('crosscheck_reference.json').write_text(json.dumps(refs,indent=2))
subprocess.run(['node','crosscheck_runner.js','crosscheck_inputs.json','crosscheck_outputs.json'],check=True)
outputs=json.loads(Path('crosscheck_outputs.json').read_text());assert len(outputs)==len(refs) and {x['id'] for x in outputs}==set(refs)
checks=[]
for x in outputs:
    cid=x['id'];ref=refs[cid]
    try:
        for k in ('tdd','daily','slots','equation'):
            r=x[k];assert r['status']==('QA_EQUATION_ONLY' if k=='equation' else 'QA_ARITHMETIC')
            assert r['proposal'] is None and r['activeValue'] is None and all(r[k] is False for k in ('allowDose','allowWrite','autoApply','clinicalValidated'))
            assert r['observation']['context']['snapshot']==C['snapshot']
        t=x['tdd']['observation'];assert t['totalMilliU']==ref['tdd'] and t['rinfastMilliU']==ref['rapid'] and t['levemirMilliU']==ref['basal'];assert t['startupUk']==ref['startupUk'] and t['startupIsf']==ref['startupIsf']
        assert x['daily']['observation']['uk']==ref['daily'];assert {k:v['uk'] for k,v in x['slots']['observation']['slots'].items()}==ref['slots'];assert x['equation']['observation']['isfEquation']==ref['equation'] and x['equation']['observation']['eligible'] is None
        checks.append(dict(id=cid,passed=True))
    except AssertionError as e: checks.append(dict(id=cid,passed=False,error=str(e)))
Path('crosscheck_results.json').write_text(json.dumps(checks,indent=2));print(f"{sum(x['passed'] for x in checks)}/{len(checks)} independent synthetic fixture comparisons");assert all(x['passed'] for x in checks)
