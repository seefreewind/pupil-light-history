#!/usr/bin/env python3
"""Authorized real-outcome Phase 1. Never calls Phase 0 runners or writes their files.
Usage: /Users/zy/.codex/tools/scientific-python/bin/python -B src/phase1.py
Each invocation preserves a new run directory; the fixed report points to the latest run.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import csv,hashlib,json,platform,importlib.util,importlib.metadata,traceback
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
SEED=20261124;MODELS=['M0','MH','M1'];B=5000
RAW_SHA='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd'
SPECS=[('60s_D0.30_cal0.10',6,57,87),('60s_D0.30_cal0.05',6,36,43),('60s_D0.30_cal0.02',6,13,16),('60s_D0.50_cal0.10',6,48,55),('30s_D0.30_cal0.10',3,65,116)]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False))
def save(d,p):d.to_csv(p,sep='\t',index=False,float_format='%.17g')
def table(cols,rows):
 def esc(v):return str(v).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(map(esc,cols))+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+'\n'.join('| '+' | '.join(map(esc,row))+' |' for row in rows)
def ci_text(x,lo,hi):return f'{x:.6f} [{lo:.6f}, {hi:.6f}]'

def preflight(out):
 # Reading these documents is part of the pre-unblinding contract verification.
 report0=(ROOT/'reports/PHASE0_REPORT_CN.md').read_text()
 contract=json.loads((ROOT/'analysis_contract.json').read_text())
 manifest=pd.read_csv(ROOT/'freeze_manifest.tsv',sep='\t');sources=pd.read_csv(ROOT/'sources_manifest.tsv',sep='\t')
 checks=[]
 for group,tab in [('freeze',manifest),('sources',sources)]:
  for z in tab.itertuples():
   p=ROOT/z.path;actual=sha(p) if p.is_file() else 'MISSING'
   checks.append(dict(group=group,path=z.path,expected=z.sha256,actual=actual,match=actual==z.sha256))
 save(pd.DataFrame(checks),out/'preunblind_hash_audit.tsv')
 state={x['path']:x['match'] for x in checks if x['group']=='freeze'}
 main=['analysis_contract.json','src/synthetic.py','src/phase0.py','folds.tsv','data/derived/window_index.tsv','data/raw/merged_data_incl.csv']
 for p in main:assert state.get(p,False),f'Primary dependency hash mismatch: {p}'
 assert sha(ROOT/'data/raw/merged_data_incl.csv')==RAW_SHA
 assert platform.python_version().startswith(contract['implementation']['python']+'.')
 versions={k:importlib.metadata.version(k) for k in contract['implementation']['versions']}
 assert versions==contract['implementation']['versions'], 'Frozen software versions differ'
 w=pd.read_csv(ROOT/'data/derived/window_index.tsv',sep='\t')
 folds=pd.read_csv(ROOT/'folds.tsv',sep='\t')
 assert len(folds)==83 and not folds.id.duplicated().any() and set(folds.fold)==set(range(1,11))
 assert not w.duplicated(['id','sample_nr']).any() and not w.row_id.duplicated().any()
 assert set(w.id)==set(folds.id)
 assert len(w)==16481 and int((w.light_valid&w.pupil_available).sum())==10082
 assert int(w.saturated.sum())==230 and w.loc[w.saturated,'id'].nunique()==63
 for k,n in [(6,9338),(3,9667)]:
  sel=w[w[f'eval{k}']]
  assert len(sel)==n and sel.id.nunique()==83
  assert (sel[f'complete{k}']&sel.pupil_available&sel.light_valid).all()
  # Verify frozen history provenance without regenerating any light features.
  for lag in range(1,k+1):
   past=w.set_index('row_id').loc[sel[f'lag{lag}_row_id'].astype(int)]
   assert np.array_equal(sel.id,past.id) and np.array_equal(sel.segment,past.segment)
   assert (sel.sample_nr.to_numpy()-past.sample_nr.to_numpy()==lag).all()
   assert past.light_valid.all()
 pairs={};specstatus=[]
 for name,k,nperson,npair in SPECS:
  paths=[f'data/derived/pairs_{name}.tsv',f'data/derived/anchors_{name}.tsv']
  try:
   assert all(state.get(p,False) for p in paths),'Relevant anchor/pair hash differs'
   p=pd.read_csv(ROOT/paths[0],sep='\t');a=pd.read_csv(ROOT/paths[1],sep='\t')
   assert len(p)==npair and p.id.nunique()==nperson
   assert not a.row_id.duplicated().any()
   assert not p.bright_row_id.duplicated().any() and not p.dark_row_id.duplicated().any()
   assert set(p.bright_row_id).isdisjoint(p.dark_row_id)
   selected=w[w[f'eval{k}']].set_index('row_id');aa=a.set_index('row_id')
   for side,sign in [('bright',1),('dark',-1)]:
    ids=p[f'{side}_row_id'];end=selected.loc[ids]
    assert np.array_equal(end.id,p.id) and np.array_equal(end.sample_nr,p[f'{side}_sample'])
    assert np.array_equal(aa.loc[ids,'direction'],np.full(len(ids),sign))
    assert np.allclose(end.x,p[f'{side}_x'],rtol=0,atol=1e-14)
   assert np.allclose(abs(p.bright_x-p.dark_x),p.distance,rtol=0,atol=1e-14)
   assert p.distance.le(float(name.split('cal')[1])+1e-14).all()
   pairs[name]=p;specstatus.append(dict(spec=name,status='PASS',people=nperson,pairs=npair,reason=''))
  except Exception as err:specstatus.append(dict(spec=name,status='BLOCKED',people=nperson,pairs=npair,reason=str(err)))
 # Snapshot original manifests as evidence, without changing originals.
 for name in ['freeze_manifest.tsv','sources_manifest.tsv','analysis_contract.json','folds.tsv']:
  (out/('INPUT_SNAPSHOT_'+name)).write_bytes((ROOT/name).read_bytes())
 save(pd.DataFrame(specstatus),out/'secondary_preflight.tsv')
 baseline={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/z for z in manifest.path]+[ROOT/'freeze_manifest.tsv',ROOT/'sources_manifest.tsv'] if p.is_file()}
 audit=dict(status='PASS_PRIMARY',freeze_files=len(manifest),freeze_mismatches=[x for x in checks if x['group']=='freeze' and not x['match']],sources_mismatches=[x for x in checks if x['group']=='sources' and not x['match']],main_rows=9338,secondary30_rows=9667,people=83,versions=versions,secondary_status=specstatus,outcome_accessed=False)
 dump(out/'preunblind_audit.json',audit)
 return w,folds,pairs,audit,baseline

def connect_outcome(w,out):
 # Only parse numeric diameter for the frozen union of evaluation keys.
 want=w[w.eval6|w.eval3][['id','sample_nr','row_id','Original file']].copy()
 desired=set(zip(want.id,want.sample_nr));rows=[];keys=set();dup=0;n=0
 with (ROOT/'data/raw/merged_data_incl.csv').open(encoding='latin-1',newline='') as h:
  for row_id,r in enumerate(csv.DictReader(h)):
   n+=1;key=(r['id'],int(r['sample_nr']))
   if key in keys:dup+=1
   keys.add(key)
   if key in desired:
    rows.append(dict(id=key[0],sample_nr=key[1],raw_row_id=row_id,raw_source_file=r['Original file'],observed_mm=float(r['diameter_3d'])))
 raw=pd.DataFrame(rows);assert dup==0
 joined=want.merge(raw,on=['id','sample_nr'],how='left',validate='one_to_one',indicator=True)
 summary=[]
 for k,nexpect in [(6,9338),(3,9667)]:
  selected=w[w[f'eval{k}']][['id','sample_nr']].merge(joined,on=['id','sample_nr'],validate='one_to_one')
  item=dict(window_seconds=k*10,expected_rows=nexpect,matched_rows=int(selected['_merge'].eq('both').sum()),duplicate_raw_keys=dup,duplicate_index_keys=int(selected.duplicated(['id','sample_nr']).sum()),unmatched_rows=int(selected['_merge'].ne('both').sum()),source_filename_mismatches=int(selected['Original file'].ne(selected.raw_source_file).sum()),raw_row_id_mismatches=int(selected.row_id.ne(selected.raw_row_id).sum()),nonfinite_outcomes=int((~np.isfinite(selected.observed_mm)).sum()),unit='mm')
  summary.append(item)
 save(pd.DataFrame(summary),out/'outcome_join_audit.tsv')
 assert all(x['matched_rows']==x['expected_rows'] and all(x[k]==0 for k in ['duplicate_raw_keys','duplicate_index_keys','unmatched_rows','source_filename_mismatches','raw_row_id_mismatches','nonfinite_outcomes']) for x in summary)
 assert len(joined)==len(desired)==9667 and n==29663
 # Unit provenance: frozen descriptor and registered paper, no rescaling of diameter_3d.
 evidence=(ROOT/'literature/registered.txt').read_text();assert 'millimetres' in evidence
 dump(out/'outcome_access_record.json',dict(unit='mm',unit_evidence='Phase0 frozen literature/registered.txt: manufacturer 3D model yields pupil diameter in millimetres; contract estimand mm',raw_rows_scanned=n,numeric_outcome_rows=9667,excluded_rows_numeric_values_not_converted=n-9667,join_checks=summary))
 return w.merge(joined[['id','sample_nr','observed_mm']],on=['id','sample_nr'],how='left',validate='one_to_one')

def refold(people,seed):
 # Verbatim allocation logic from frozen src/phase0.py, only for prespecified new seeds.
 people=people[['id','age']].drop_duplicates().sort_values('id').copy()
 people['age_band']=pd.cut(people.age,[17,24,34,44,54,64,np.inf],labels=['18-24','25-34','35-44','45-54','55-64','65+'])
 rng=np.random.default_rng(seed);total=np.zeros(10,int);fold={}
 for band,g in people.groupby('age_band',observed=True,sort=True):
  local=np.zeros(10,int)
  for pid in rng.permutation(g.id):
   best=np.flatnonzero(local==local.min());best=best[total[best]==total[best].min()];j=int(rng.choice(best));fold[pid]=j+1;local[j]+=1;total[j]+=1
 people['fold']=people.id.map(fold);return people

def crossfit(w,folds,k,out,label,Model):
 d=w[w[f'eval{k}']].copy().reset_index(drop=True)
 if k==3:
  d['D6']=d.D3;d['log_past_arith_mean6']=d.log_past_arith_mean3
  # Rename only the Model adapter columns; history features remain frozen, not recomputed.
 d=d.merge(folds[['id','fold']],on='id',validate='many_to_one',sort=False)
 assert np.isfinite(d[['age','x','log_past_arith_mean6','D6','observed_mm']]).all().all()
 counts=np.zeros((len(d),3),int);pred=np.full((len(d),3),np.nan);checks=[]
 for fold in range(1,11):
  tr=d.fold.ne(fold);te=~tr;train=d[tr];test=d[te]
  assert set(train.id).isdisjoint(set(test.id))
  fitted=[]
  for j,m in enumerate(MODELS):
   fit=Model(m).fit(train,train.observed_mm);yhat=fit.predict(test)
   assert len(yhat)==len(test) and np.isfinite(yhat).all()
   assert np.isclose(fit.w.sum(),1) and np.allclose(pd.Series(fit.w).groupby(train.id.to_numpy()).sum(),1/train.id.nunique())
   pred[te,j]=yhat;counts[te,j]+=1;fitted.append(fit)
   checks.append(dict(run=label,window_seconds=k*10,fold=fold,model=m,n_train=len(train),n_test=len(test),train_people=train.id.nunique(),test_people=test.id.nunique(),person_overlap=0,weight_sum=float(fit.w.sum()),n_design_columns=len(fit.reg.coef_),finite_predictions=True))
  assert np.allclose(fitted[0].basis(train),fitted[2].basis(train)[:,:35],rtol=0,atol=1e-12)
 assert (counts==1).all() and np.isfinite(pred).all()
 res=d[['id','sample_nr','row_id','Original file','fold','observed_mm']].copy()
 for j,m in enumerate(MODELS):res['pred_'+m+'_mm']=pred[:,j];res['prediction_count_'+m]=counts[:,j]
 save(res,out/f'OOF_{label}.tsv');save(pd.DataFrame(checks),out/f'fit_checks_{label}.tsv')
 errors=pd.DataFrame({'id':d.id,'n_points':1})
 for j,m in enumerate(MODELS):errors['MAE_'+m]=abs(d.observed_mm-pred[:,j])
 per=errors.groupby('id',sort=True).agg({'n_points':'sum',**{'MAE_'+m:'mean' for m in MODELS}}).reset_index()
 per['delta_MAE_mm']=per.MAE_M0-per.MAE_M1
 save(per,out/f'participant_errors_{label}.tsv')
 diagnostics=[]
 for j,m in enumerate(MODELS):diagnostics.append(dict(run=label,model=m,prediction_min=float(pred[:,j].min()),prediction_max=float(pred[:,j].max()),below_1mm=int((pred[:,j]<1).sum()),above_9mm=int((pred[:,j]>9).sum()),nonfinite=0))
 save(pd.DataFrame(diagnostics),out/f'prediction_diagnostics_{label}.tsv')
 return res,per

def aggregate(per):
 delta=per.delta_MAE_mm.to_numpy();rng=np.random.default_rng(SEED);idx=rng.integers(0,len(per),size=(B,len(per)))
 rows=[]
 for m in MODELS:
  vals=per['MAE_'+m].to_numpy();ci=np.quantile(vals[idx].mean(axis=1),[.025,.975])
  rows.append(dict(metric='MAE_'+m,estimate_mm=float(vals.mean()),lower95_mm=float(ci[0]),upper95_mm=float(ci[1]),people=len(per),bootstrap_replicates=B,bootstrap_seed=SEED))
 ci=np.quantile(delta[idx].mean(axis=1),[.025,.975]);rows.append(dict(metric='delta_MAE_M0_minus_M1',estimate_mm=float(delta.mean()),lower95_mm=float(ci[0]),upper95_mm=float(ci[1]),people=len(per),bootstrap_replicates=B,bootstrap_seed=SEED))
 return pd.DataFrame(rows)

def directions(name,p,oof,out):
 base=oof.set_index('row_id');pp=p.copy();cols=[]
 assert not base.index.duplicated().any()
 for side in ['bright','dark']:
  end=base.loc[pp[side+'_row_id']]
  assert np.array_equal(pp.id,end.id) and np.array_equal(pp[side+'_sample'],end.sample_nr)
  for m in ['M0','M1']:
   col=f'{side}_{m}';pp[col]=end.observed_mm.to_numpy()-end['pred_'+m+'_mm'].to_numpy();cols.append(col)
 for m in ['M0','M1']:pp['bright_minus_dark_'+m]=pp['bright_'+m]-pp['dark_'+m];cols.append('bright_minus_dark_'+m)
 for direction in ['bright','dark','bright_minus_dark']:
  col=direction+'_change_M1_minus_M0';pp[col]=pp[direction+'_M1']-pp[direction+'_M0'];cols.append(col)
 per=pp.groupby('id',sort=True)[cols].mean();per['n_pairs']=pp.groupby('id').size()
 save(pp,out/f'pair_endpoint_errors_{name}.tsv');save(per.reset_index(),out/f'direction_participant_errors_{name}.tsv')
 # Same bootstrap draw jointly resamples person, direction, model and model change.
 idx=np.random.default_rng(SEED).integers(0,len(per),size=(B,len(per)));res=[]
 for col in cols:
  v=per[col].to_numpy();ci=np.quantile(v[idx].mean(axis=1),[.025,.975])
  res.append(dict(spec=name,metric=col,estimate_mm=float(v.mean()),lower95_mm=float(ci[0]),upper95_mm=float(ci[1]),people=len(per),pairs=len(p),bootstrap_seed=SEED,bootstrap_replicates=B))
 return pd.DataFrame(res)

def main():
 stamp=datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y%m%dT%H%M%S_%f')
 out=ROOT/'results/phase1'/stamp;out.mkdir(parents=True,exist_ok=False)
 command='/Users/zy/.codex/tools/scientific-python/bin/python -B '+str(ROOT/'src/phase1.py')
 auth={'PHASE1_AUTHORIZATION':True,'FORMAL_OUTCOME_MODEL_AUTHORIZATION':True,'AUTHORIZATION_SCOPE':'FROZEN_PRIMARY_AND_PRESPECIFIED_SECONDARY_ANALYSES','MANUSCRIPT_AUTHORIZATION':False,'authorization_source':'Explicit user request in current Codex chat','execution_time_Asia_Shanghai':stamp,'actual_command':command,'python_executable':sys.executable,'code_sha256':sha(Path(__file__))}
 dump(out/'PHASE1_AUTHORIZATION.json',auth)
 try:
  w,folds,pairs,audit,baseline=preflight(out)
  print('PREFLIGHT PASS; frozen primary 83/9338 and 30s 83/9667; output:',out,flush=True)
  d=connect_outcome(w,out)
  spec=importlib.util.spec_from_file_location('phase0_frozen_model',ROOT/'src/synthetic.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  primary,per=crossfit(d,folds,6,out,'primary60',mod.Model)
  results=aggregate(per);save(results,out/'primary_results.tsv')
  sensitivity=[]
  for seed in range(20261125,20261130):
   sf=refold(folds,seed);save(sf,out/f'folds_sensitivity_{seed}.tsv')
   _,sp=crossfit(d,sf,6,out,f'refold_{seed}',mod.Model)
   sensitivity.append(dict(seed=seed,delta_MAE_mm=float(sp.delta_MAE_mm.mean()),MAE_M0_mm=float(sp.MAE_M0.mean()),MAE_MH_mm=float(sp.MAE_MH.mean()),MAE_M1_mm=float(sp.MAE_M1.mean()),positive_people=int(sp.delta_MAE_mm.gt(0).sum()),zero_people=int(sp.delta_MAE_mm.eq(0).sum()),negative_people=int(sp.delta_MAE_mm.lt(0).sum())))
  sens=pd.DataFrame(sensitivity);save(sens,out/'refold_sensitivity.tsv')
  oof30,per30=crossfit(d,folds,3,out,'secondary30',mod.Model);save(aggregate(per30),out/'secondary30_results.tsv')
  dr=[]
  for name,k,_,_ in SPECS:
   if name in pairs:dr.append(directions(name,pairs[name],primary if k==6 else oof30,out))
  direction=pd.concat(dr,ignore_index=True) if dr else pd.DataFrame();save(direction,out/'direction_results.tsv')
  imm=pd.DataFrame([dict(path=p,before=h,after=sha(ROOT/p),unchanged=h==sha(ROOT/p)) for p,h in baseline.items()]);save(imm,out/'phase0_postrun_immutability.tsv');assert imm.unchanged.all()
  summ=dict(computation_status='COMPLETED_AND_VERIFIED',primary_people=83,primary_rows=len(primary),secondary30_people=83,secondary30_rows=len(oof30),positive_people=int(per.delta_MAE_mm.gt(0).sum()),zero_people=int(per.delta_MAE_mm.eq(0).sum()),negative_people=int(per.delta_MAE_mm.lt(0).sum()),delta_MAE_mm=float(per.delta_MAE_mm.mean()),relative_MAE_reduction_percent=float(100*per.delta_MAE_mm.mean()/per.MAE_M0.mean()),refold_delta_min=float(sens.delta_MAE_mm.min()),refold_delta_max=float(sens.delta_MAE_mm.max()),all_phase0_files_unchanged=True,fit_runs=7,fit_count=210,MANUSCRIPT_AUTHORIZATION=False)
  dump(out/'execution_summary.json',summ)
  from phase1_report import write_report
  report=write_report(ROOT,out,results,per,sens,direction,audit,summ,auth)
  # Per-run report immutable on rerun; protect prior fixed report with its run archive.
  (out/'PHASE1_REPORT_CN.md').write_text(report)
  fixed=ROOT/'reports/PHASE1_REPORT_CN.md'
  if fixed.exists():
   oldsha=sha(fixed);archive=out/('PREVIOUS_PHASE1_REPORT_'+oldsha[:12]+'.md');archive.write_bytes(fixed.read_bytes())
  fixed.write_text(report)
  entries=[]
  for p in sorted(out.rglob('*')):
   if p.is_file() and p.name!='output_manifest.tsv':entries.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)))
  for p in [ROOT/'src/phase1.py',ROOT/'src/phase1_report.py',fixed]:entries.append(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)))
  save(pd.DataFrame(entries),out/'output_manifest.tsv')
  print('REPORT_PATH:',fixed)
  print(results.to_string(index=False))
  print('PERSON DELTA:',summ['positive_people'],'positive;',summ['zero_people'],'zero;',summ['negative_people'],'negative')
  print('REFOLD DELTA RANGE:',summ['refold_delta_min'],summ['refold_delta_max'])
  print('COMPUTATION_STATUS: COMPLETED_AND_VERIFIED; MANUSCRIPT_AUTHORIZATION = FALSE')
 except Exception as err:
  dump(out/'FAILURE.json',dict(error=str(err),traceback=traceback.format_exc(),status='STOPPED_WITHOUT_SILENT_ROW_OR_MODEL_CHANGES',MANUSCRIPT_AUTHORIZATION=False));raise
if __name__=='__main__':main()
