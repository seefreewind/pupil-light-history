"""Independent recomputation from saved OOF tables, without model refitting."""
from analyze import ROOT,P1,sha,save,dump,SEED,B
import numpy as np,pandas as pd,json,platform,importlib.metadata

def verify(out):
 rows=[]
 def ok(name,value,detail=''):
  rows.append(dict(check=name,pass_check=bool(value),detail=detail));assert value,(name,detail)
 hist=json.loads((out/'history_baseline_hashes.json').read_text());post=[]
 for p,h in hist.items():post.append(dict(path=p,expected=h,actual=sha(ROOT/p),match=sha(ROOT/p)==h))
 save(pd.DataFrame(post),out/'historical_postrun_immutability.tsv');ok('Historical Phase0/1 bytes unchanged',all(r['match'] for r in post),f'{len(post)} protected paths')
 src=pd.read_csv(ROOT/'sources_manifest.tsv',sep='\t');ss=[]
 for r in src.itertuples():ss.append(dict(path=r.path,expected=r.sha256,actual=sha(ROOT/r.path),match=sha(ROOT/r.path)==r.sha256))
 save(pd.DataFrame(ss),out/'sources_postrun_audit.tsv');ok('All frozen sources SHA256',all(r['match'] for r in ss),f'{len(ss)} source files')
 ok('Raw merged SHA256',sha(ROOT/'data/raw/merged_data_incl.csv')=='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd')
 common=pd.read_csv(out/'OOF_supplementary_common9338.tsv',sep='\t');nested=pd.read_csv(out/'OOF_B1_nested.tsv',sep='\t');old=pd.read_csv(P1/'OOF_primary60.tsv',sep='\t');strategy=pd.read_csv(out/'OOF_E1_strategies.tsv',sep='\t');clip=pd.read_csv(out/'OOF_E2_clipped.tsv',sep='\t');folds=pd.read_csv(ROOT/'folds.tsv',sep='\t').set_index('id').fold
 for name,z,n in [('common',common,9338),('nested',nested,9338),('strategies',strategy,10082),('clipped',clip,9338)]:
  pc=[c for c in z if c.startswith('pred_')];ok(name+' unique/every row predicted',len(z)==n and not z[['id','sample_nr']].duplicated().any() and np.isfinite(z[pc+['observed_mm']].to_numpy()).all());ok(name+' original person fold',np.array_equal(z.fold,z.id.map(folds)))
  if n==9338:ok(name+' exact original keys',set(zip(z.id,z.sample_nr))==set(zip(old.id,old.sample_nr)))
 for m in ['M0','MH','M1']:
  joined=common.set_index('row_id').loc[old.row_id];ok('Original '+m+' predictions reused',np.array_equal(joined['pred_'+m+'_mm'],old['pred_'+m+'_mm']))
 w=pd.read_csv(ROOT/'data/derived/window_index.tsv',sep='\t');ok('60 s complete rows also complete 30 s',w.loc[w.eval6,'complete3'].all())
 ok('E1 fallback predictions identical',np.array_equal(strategy.loc[~strategy.complete60,'pred_S_mm'],strategy.loc[~strategy.complete60,'pred_H_mm']))
 ok('E1 history model identical original',np.array_equal(strategy.set_index('row_id').loc[old.row_id,'pred_H_mm'],old.pred_M1_mm))
 mapping={'A':old,'B1':nested,'B2':common,'C':common,'D':common,'E1_all10082':strategy,'E1_9338':strategy[strategy.complete60],'E1_744':strategy[~strategy.complete60],'E2':clip}
 for task,z in mapping.items():
  saved=pd.read_csv(out/(task+'_participant_errors.tsv'),sep='\t').set_index('id');res=pd.read_csv(out/(task+'_results.tsv'),sep='\t');calc=pd.DataFrame(index=sorted(z.id.unique()))
  for m in saved.columns:
   if m=='analysis_status':continue
   v=(z.observed_mm-z['pred_'+m+'_mm']).abs().groupby(z.id).mean();calc[m]=v;ok(task+' saved per-person '+m,np.allclose(v.loc[saved.index],saved[m],atol=1e-12,rtol=0))
  idx=np.random.default_rng(SEED).integers(0,len(calc),(B,len(calc)))
  for r in res.itertuples():
   metric=r.metric
   if metric.startswith('MAE_'):v=calc[metric[4:]].to_numpy()
   else:
    clean=metric
    if task=='A':clean=clean[3:]
    clean=clean.replace('C0','M0').replace('C60','M1');a,b=clean.split('_minus_');v=(calc[a]-calc[b]).to_numpy()
    ok(task+' individual sign counts '+metric,(int((v>0).sum()),int((v==0).sum()),int((v<0).sum()))==(int(r.improved_people),int(r.zero_people),int(r.worsened_people)))
   ci=np.quantile(v[idx].mean(axis=1),[.025,.975]);ok(task+' estimate and conditional CI '+metric,np.allclose([v.mean(),*ci],[r.estimate_mm,r.lower95_mm,r.upper95_mm],atol=1e-12,rtol=0))
 # Independently extract directional pairs from original row IDs.
 dr=pd.read_csv(out/'A_direction_results.tsv',sep='\t')
 for spec in dr.spec.unique():
  pairs=pd.read_csv(ROOT/'data/derived'/('pairs_'+spec+'.tsv'),sep='\t');base=pd.read_csv(P1/('OOF_secondary30.tsv' if spec.startswith('30') else 'OOF_primary60.tsv'),sep='\t').set_index('row_id');v=pd.DataFrame({'id':pairs.id})
  for m in ['M0','MH','M1']:
   for side in ['bright','dark']:
    z=base.loc[pairs[side+'_row_id']];ok(spec+' '+side+' person match '+m,np.array_equal(z.id,pairs.id));v[side+'_'+m]=z.observed_mm.to_numpy()-z['pred_'+m+'_mm'].to_numpy()
   v['gap_'+m]=v['bright_'+m]-v['dark_'+m]
  for side in ['bright','dark','gap']:
   v[side+'_MH_minus_M0']=v[side+'_MH']-v[side+'_M0'];v[side+'_M1_minus_MH']=v[side+'_M1']-v[side+'_MH']
  v=v.groupby('id',sort=True).mean();idx=np.random.default_rng(SEED).integers(0,len(v),(B,len(v)))
  for r in dr[dr.spec.eq(spec)].itertuples():
   x=v[r.metric].to_numpy();ci=np.quantile(x[idx].mean(axis=1),[.025,.975]);ok(spec+' direction '+r.metric,np.allclose([x.mean(),*ci],[r.estimate_mm,r.lower95_mm,r.upper95_mm],atol=1e-12,rtol=0))
 inner=pd.read_csv(out/'B1_inner_folds.tsv',sep='\t');scores=pd.read_csv(out/'B1_inner_scores.tsv',sep='\t');choices=pd.read_csv(out/'B1_selected_alpha.tsv',sep='\t')
 for f in range(1,11):
  it=inner[inner.outer_fold.eq(f)];ok(f'B1 outer {f} inner people isolated',not it.id.duplicated().any() and set(it.id)==set(folds[folds.ne(f)].index) and set(it.inner_fold)==set(range(1,6)))
 for r in choices.itertuples():
  z=scores[scores.outer_fold.eq(r.outer_fold)&scores.model.eq(r.model)].sort_values('alpha');best=z.loc[z.inner_person_equal_MAE.idxmin()];ok(f'B1 alpha choice {r.model}/{r.outer_fold}',r.selected_alpha==best.alpha)
 checks=pd.read_csv(out/'B1_leakage_checks.tsv',sep='\t');ok('B1 all recorded overlaps zero',checks[['inner_person_overlap','outer_person_overlap']].eq(0).all().all())
 for p in out.glob('fit_checks_*.tsv'):
  if p.name.startswith('._'):continue
  c=pd.read_csv(p,sep='\t');ok(p.stem+' all ten folds / no overlap',len(c)==10 and c.person_overlap.eq(0).all() and c.test_rows.sum() in [9338,10082])
 rare=pd.read_csv(out/'E2_original_M1_below1.tsv',sep='\t');ok('Original M1 low outputs complete',len(rare)==8 and set(rare.row_id)==set(old.loc[old.pred_M1_mm.lt(1),'row_id']))
 save(pd.DataFrame(rows),out/'independent_verification_checks.tsv');dump(out/'independent_verification.json',dict(status='COMPLETED_AND_VERIFIED',checks=len(rows),all_passed=True,atol_mm=1e-12,bootstrap_seed=SEED,bootstrap_replicates=B,verification='separate recomputation from serialized OOF predictions and frozen pair IDs; no refit',primary_unchanged=True,MANUSCRIPT_AUTHORIZATION=False))
 versions={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','matplotlib','pillow']};dump(out/'software_versions.json',dict(python=platform.python_version(),executable=__import__('sys').executable,packages=versions,platform=platform.platform(),plot_runtime_install='matplotlib and pillow installed into existing user scientific-python runtime; no frozen numerical dependency upgrade'))
 return rows
