"""POST_PHASE1_SUPPLEMENTARY. Entry: python -B phase2/src/run.py.
No original primary model, fold, cohort or estimand is replaced.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import importlib.util,hashlib,json,csv,platform
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler,SplineTransformer
ROOT=Path(__file__).resolve().parents[2]
P1=ROOT/'results/phase1/20261124T163650_766935'
LABEL='POST_PHASE1_SUPPLEMENTARY';SEED=20261124;B=5000;ALPHAS=[.0001,.001,.01,.1,1.]
spec=importlib.util.spec_from_file_location('frozen_model',ROOT/'src/synthetic.py');frozen=importlib.util.module_from_spec(spec);spec.loader.exec_module(frozen)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
def save(d,p):d=d.copy();d.insert(0,'analysis_status',LABEL) if 'analysis_status' not in d else None;d.to_csv(p,sep='\t',index=False,float_format='%.17g')

def preflight(out):
 checks=[];before={}
 sources=pd.read_csv(ROOT/'sources_manifest.tsv',sep='\t');sc=[]
 for r in sources.itertuples():
  actual=sha(ROOT/r.path);sc.append(dict(path=r.path,expected=r.sha256,actual=actual,match=actual==r.sha256));before[r.path]=actual
 save(pd.DataFrame(sc),out/'historical_sources_preflight.tsv');assert all(x['match'] for x in sc)
 assert sha(ROOT/'data/raw/merged_data_incl.csv')=='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd'
 for group,path in [('Phase0',ROOT/'freeze_manifest.tsv'),('Phase1',P1/'output_manifest.tsv')]:
  tab=pd.read_csv(path,sep='\t')
  for r in tab.itertuples():
   actual=sha(ROOT/r.path);checks.append(dict(group=group,path=r.path,expected=r.sha256,actual=actual,match=actual==r.sha256));before[r.path]=actual
  before[str(path.relative_to(ROOT))]=sha(path)
 for path in [ROOT/'analysis_contract.json',ROOT/'PROJECT_RULES.json',P1/'PHASE1_AUTHORIZATION.json',P1/'INPUT_SNAPSHOT_analysis_contract.json']:
  json.loads(path.read_text());before[str(path.relative_to(ROOT))]=sha(path)
 for path in [ROOT/'reports/PHASE0_REPORT_CN.md',ROOT/'reports/PHASE1_REPORT_CN.md']:path.read_text()
 save(pd.DataFrame(checks),out/'historical_hash_audit.tsv');assert all(x['match'] for x in checks)
 w=pd.read_csv(ROOT/'data/derived/window_index.tsv',sep='\t');folds=pd.read_csv(ROOT/'folds.tsv',sep='\t')
 assert len(folds)==83 and not folds.id.duplicated().any()
 old=pd.read_csv(P1/'OOF_primary60.tsv',sep='\t');assert len(old)==9338 and old.id.nunique()==83
 per=errors(old,['M0','MH','M1']);delta=per.M0-per.M1
 expected={'M0':.637530,'MH':.528876,'M1':.508488}
 for key,val in expected.items():assert round(per[key].mean(),6)==val
 ci=np.quantile(np.random.default_rng(SEED).choice(delta.to_numpy(),(B,83)).mean(axis=1),[.025,.975])
 assert round(delta.mean(),6)==.129042 and np.array_equal(np.round(ci,6),[.108805,.149671]) and (delta>0).sum()==77
 dump(out/'historical_primary_verification.json',dict(status='PASS',N=83,N_OBSERVATIONS=9338,MAE={k:float(per[k].mean()) for k in expected},DELTA_MAE=float(delta.mean()),CONDITIONAL_CI95=ci.tolist(),IMPROVED_PARTICIPANTS=int((delta>0).sum())))
 return w,folds,old,before

def errors(oof,models):
 p=pd.DataFrame({'id':oof.id})
 for m in models:p[m]=abs(oof.observed_mm-oof['pred_'+m+'_mm'])
 return p.groupby('id',sort=True).mean()

def summary(per,contrasts,task,out):
 idx=np.random.default_rng(SEED).integers(0,len(per),(B,len(per)));rows=[]
 for metric,v in [(f'MAE_{m}',per[m].to_numpy()) for m in per]+[(n,(per[a]-per[b]).to_numpy()) for n,a,b in contrasts]:
  ci=np.quantile(v[idx].mean(axis=1),[.025,.975]);contrast=not metric.startswith('MAE_')
  rows.append(dict(task=task,metric=metric,estimate_mm=float(v.mean()),lower95_mm=float(ci[0]),upper95_mm=float(ci[1]),participants=len(per),improved_people=int((v>0).sum()) if contrast else None,zero_people=int((v==0).sum()) if contrast else None,worsened_people=int((v<0).sum()) if contrast else None,bootstrap_seed=SEED,bootstrap_replicates=B))
 save(per.reset_index(),out/f'{task}_participant_errors.tsv');res=pd.DataFrame(rows);save(res,out/f'{task}_results.tsv');return res

class Model(frozen.Model):
 def __init__(self,name,alpha=.01,time=False):super().__init__(name);self.alpha=alpha;self.time=time
 def basis(self,d,fit=False):
  b=super().basis(d,fit)
  if self.time:
   t=d[['elapsed_minutes']].to_numpy()
   if fit:
    self.ts=StandardScaler().fit(t,sample_weight=self.w);t=self.ts.transform(t)
    self.tb=SplineTransformer(n_knots=3,degree=2,knots='uniform',include_bias=False,extrapolation='linear').fit(t)
    z=self.tb.transform(t);self.tbs=StandardScaler().fit(z,sample_weight=self.w)
   else:z=self.tb.transform(self.ts.transform(t))
   b=np.c_[b,self.tbs.transform(z)]
  return b
 def fit(self,d,y):
  self.w=1/(d.id.nunique()*d.groupby('id').id.transform('size').to_numpy());x=self.basis(d,True)
  self.reg=Ridge(alpha=self.alpha,fit_intercept=True,solver='svd').fit(x,y,sample_weight=self.w)
  assert np.isfinite(self.reg.coef_).all() and np.isclose(self.w.sum(),1)
  assert np.allclose(pd.Series(self.w).groupby(d.id.to_numpy()).sum(),1/d.id.nunique())
  return self

def adapter(d,kind):
 d=d.copy()
 if kind=='MH_geo':d['log_past_arith_mean6']=d.past_log_mean6
 if kind=='M1_arith':d['D6']=d.x-d.log_past_arith_mean6
 if kind=='C30':d['D6']=d.D3
 return d

def cv(d,kind,out):
 base='MH' if kind=='MH_geo' else 'M0' if kind in ['D0','static_all'] else 'M1'
 dd=adapter(d,kind);pred=np.full(len(dd),np.nan);count=np.zeros(len(dd),int);check=[]
 for fold in range(1,11):
  tr=dd.fold.ne(fold);te=~tr;assert set(dd.loc[tr,'id']).isdisjoint(dd.loc[te,'id'])
  fit=Model(base,time=kind in ['D0','D1']).fit(dd[tr],dd.loc[tr,'observed_mm']);pred[te]=fit.predict(dd[te]);count[te]+=1
  check.append(dict(model=kind,fold=fold,training_rows=int(tr.sum()),test_rows=int(te.sum()),training_people=dd.loc[tr,'id'].nunique(),test_people=dd.loc[te,'id'].nunique(),person_overlap=0,columns=len(fit.reg.coef_),alpha=.01))
 assert (count==1).all() and np.isfinite(pred).all()
 o=dd[['id','sample_nr','row_id','fold','observed_mm']].copy();o['pred_'+kind+'_mm']=pred
 save(o,out/f'OOF_{kind}.tsv');save(pd.DataFrame(check),out/f'fit_checks_{kind}.tsv');return o

def groupfold(people,seed,n=5):
 p=people[['id','age']].drop_duplicates().sort_values('id').copy();p['band']=pd.cut(p.age,[17,24,34,44,54,64,np.inf],labels=['18-24','25-34','35-44','45-54','55-64','65+'])
 rng=np.random.default_rng(seed);total=np.zeros(n,int);assignment={}
 for _,g in p.groupby('band',observed=True,sort=True):
  local=np.zeros(n,int)
  for pid in rng.permutation(g.id):
   best=np.flatnonzero(local==local.min());best=best[total[best]==total[best].min()];j=int(rng.choice(best));assignment[pid]=j+1;local[j]+=1;total[j]+=1
 return p[['id']].assign(inner_fold=p.id.map(assignment))

def nested(d,out):
 res=d[['id','sample_nr','row_id','fold','observed_mm']].copy();pred={m:np.full(len(d),np.nan) for m in ['M0','MH','M1']};scores=[];choices=[];all_inner=[];checks=[]
 for fold in range(1,11):
  train=d[d.fold.ne(fold)].copy();test=d[d.fold.eq(fold)].copy();assert set(train.id).isdisjoint(set(test.id))
  inner=groupfold(train,2026112400+fold);assert set(inner.id)==set(train.id) and set(inner.id).isdisjoint(set(test.id))
  all_inner.append(inner.assign(outer_fold=fold,seed=2026112400+fold));tr=train.merge(inner,on='id',validate='many_to_one')
  for m in ['M0','MH','M1']:
   ipred=np.full((len(tr),len(ALPHAS)),np.nan)
   for infold in range(1,6):
    it=tr.inner_fold.ne(infold);iv=~it;assert set(tr.loc[it,'id']).isdisjoint(set(tr.loc[iv,'id']))
    # Fit each training transform only once for the same alpha-independent design.
    mod=Model(m);mod.w=1/(tr.loc[it,'id'].nunique()*tr[it].groupby('id').id.transform('size').to_numpy());x=mod.basis(tr[it],True);v=mod.basis(tr[iv])
    for j,alpha in enumerate(ALPHAS):
     fit=Ridge(alpha=alpha,fit_intercept=True,solver='svd').fit(x,tr.loc[it,'observed_mm'],sample_weight=mod.w);ipred[iv,j]=fit.predict(v)
    checks.append(dict(outer_fold=fold,model=m,inner_fold=infold,inner_train_people=tr.loc[it,'id'].nunique(),inner_validation_people=tr.loc[iv,'id'].nunique(),outer_test_people=test.id.nunique(),inner_person_overlap=0,outer_person_overlap=0))
   assert np.isfinite(ipred).all()
   vals=[]
   for j,a in enumerate(ALPHAS):
    error=pd.Series(abs(tr.observed_mm.to_numpy()-ipred[:,j])).groupby(tr.id.to_numpy()).mean().mean();vals.append(error);scores.append(dict(outer_fold=fold,model=m,alpha=a,inner_person_equal_MAE=float(error)))
   j=int(np.argmin(vals));alpha=ALPHAS[j];choices.append(dict(outer_fold=fold,model=m,selected_alpha=alpha,inner_MAE=float(vals[j])))
   fit=Model(m,alpha).fit(train,train.observed_mm);pred[m][d.fold.eq(fold)]=fit.predict(test)
 for m in pred:assert np.isfinite(pred[m]).all();res['pred_'+m+'_mm']=pred[m]
 save(res,out/'OOF_B1_nested.tsv');save(pd.DataFrame(scores),out/'B1_inner_scores.tsv');save(pd.DataFrame(choices),out/'B1_selected_alpha.tsv');save(pd.concat(all_inner),out/'B1_inner_folds.tsv');save(pd.DataFrame(checks),out/'B1_leakage_checks.tsv')
 return res

def direction_MH(out):
 rows=[]
 for pairfile in sorted((ROOT/'data/derived').glob('pairs_*.tsv')):
  name=pairfile.stem[6:];p=pd.read_csv(pairfile,sep='\t');base=pd.read_csv(P1/('OOF_secondary30.tsv' if name.startswith('30') else 'OOF_primary60.tsv'),sep='\t').set_index('row_id');vals=p[['id']].copy()
  for m in ['M0','MH','M1']:
   for side in ['bright','dark']:
    z=base.loc[p[side+'_row_id']];assert np.array_equal(z.id,p.id);vals[side+'_'+m]=z.observed_mm.to_numpy()-z['pred_'+m+'_mm'].to_numpy()
   vals['gap_'+m]=vals['bright_'+m]-vals['dark_'+m]
  for side in ['bright','dark','gap']:
   vals[side+'_MH_minus_M0']=vals[side+'_MH']-vals[side+'_M0'];vals[side+'_M1_minus_MH']=vals[side+'_M1']-vals[side+'_MH']
  per=vals.groupby('id',sort=True).mean();idx=np.random.default_rng(SEED).integers(0,len(per),(B,len(per)))
  for col in per:
   v=per[col].to_numpy();ci=np.quantile(v[idx].mean(axis=1),[.025,.975]);rows.append(dict(spec=name,metric=col,estimate_mm=float(v.mean()),lower95_mm=float(ci[0]),upper95_mm=float(ci[1]),participants=len(per),pairs=len(p)))
  save(per.reset_index(),out/f'A_direction_participant_{name}.tsv')
 res=pd.DataFrame(rows);save(res,out/'A_direction_results.tsv');return res

def run_analysis(out):
 w,folds,old,before=preflight(out)
 a=summary(errors(old,['M0','MH','M1']),[('A1_M0_minus_MH','M0','MH'),('A2_MH_minus_M1','MH','M1'),('A3_M0_minus_M1','M0','M1')],'A',out);direction_MH(out)
 # E1 authorization: numeric outcomes now read for all 10082 current-valid points only.
 sel=w[w.light_valid&w.pupil_available].copy();assert len(sel)==10082
 wanted=set(zip(sel.id,sel.sample_nr));raw=[];seen=set()
 with (ROOT/'data/raw/merged_data_incl.csv').open(encoding='latin-1',newline='') as h:
  for i,z in enumerate(csv.DictReader(h)):
   key=(z['id'],int(z['sample_nr']));assert key not in seen;seen.add(key)
   if key in wanted:raw.append(dict(id=key[0],sample_nr=key[1],source=z['Original file'],raw_row_id=i,observed_mm=float(z['diameter_3d'])))
 allpoints=sel.merge(pd.DataFrame(raw),on=['id','sample_nr'],validate='one_to_one').merge(folds[['id','fold']],on='id',validate='many_to_one')
 assert len(allpoints)==10082 and np.isfinite(allpoints.observed_mm).all() and allpoints.source.eq(allpoints['Original file']).all() and allpoints.raw_row_id.eq(allpoints.row_id).all()
 d=allpoints[allpoints.eval6].copy().reset_index(drop=True);assert len(d)==9338 and d.complete3.all();assert set(d.row_id)==set(old.row_id)
 # Original OOF y and person folds must match precisely.
 old=old.set_index('row_id').loc[d.row_id].reset_index();assert np.allclose(d.observed_mm,old.observed_mm,atol=1e-14,rtol=0) and np.array_equal(d.fold,old.fold)
 starts=pd.to_datetime(w.nominal_time).groupby(w.id).min();allpoints['elapsed_minutes']=(pd.to_datetime(allpoints.nominal_time)-pd.to_datetime(allpoints.id.map(starts))).dt.total_seconds()/60
 d['elapsed_minutes']=(pd.to_datetime(d.nominal_time)-pd.to_datetime(d.id.map(starts))).dt.total_seconds()/60
 assert d.elapsed_minutes.ge(0).all();save(d[['id','row_id','elapsed_minutes']],out/'D_elapsed_features.tsv')
 dump(out/'outcome_access_E1.json',dict(numeric_rows=10082,new_vs_primary60=744,new_vs_Phase1_union30and60=415,unit='mm',key_duplicates=0,unmatched=0,filename_mismatch=0,phase1_outcomes_unchanged=True))
 b1=nested(d,out);summary(errors(b1,['M0','MH','M1']),[('M0_minus_MH','M0','MH'),('MH_minus_M1','MH','M1'),('M0_minus_M1','M0','M1')],'B1',out)
 combined=old.copy()
 for kind in ['MH_geo','M1_arith','C30','D0','D1']:
  z=cv(d,kind,out);assert np.array_equal(z.row_id,combined.row_id);combined['pred_'+kind+'_mm']=z['pred_'+kind+'_mm'].to_numpy()
 save(combined,out/'OOF_supplementary_common9338.tsv')
 summary(errors(combined,['M0','MH','M1','MH_geo','M1_arith']),[('M0_minus_MH_geo','M0','MH_geo'),('MH_minus_MH_geo','MH','MH_geo'),('M0_minus_M1_arith','M0','M1_arith'),('M1_arith_minus_M1','M1_arith','M1'),('MH_geo_minus_M1','MH_geo','M1'),('MH_minus_M1_arith','MH','M1_arith')],'B2',out)
 summary(errors(combined,['M0','C30','M1']),[('C0_minus_C30','M0','C30'),('C0_minus_C60','M0','M1'),('C30_minus_C60','C30','M1')],'C',out)
 summary(errors(combined,['D0','D1']),[('D0_minus_D1','D0','D1')],'D',out)
 stat=cv(allpoints.reset_index(drop=True),'static_all',out);strategy=stat.rename(columns={'pred_static_all_mm':'pred_S_mm'})
 strategy['complete60']=allpoints.eval6.to_numpy();mapping=combined.set_index('row_id').pred_M1_mm
 strategy['pred_H_mm']=np.where(strategy.complete60,strategy.row_id.map(mapping),strategy.pred_S_mm)
 assert strategy.loc[~strategy.complete60,'pred_H_mm'].equals(strategy.loc[~strategy.complete60,'pred_S_mm'])
 save(strategy,out/'OOF_E1_strategies.tsv')
 summary(errors(strategy,['S','H']),[('S_minus_H','S','H')],'E1_all10082',out)
 for status,n in [(True,9338),(False,744)]:
  z=strategy[strategy.complete60.eq(status)];assert len(z)==n
  summary(errors(z,['S','H']),[('S_minus_H','S','H')],f'E1_{n}',out)
 rare=combined[combined.pred_M1_mm.lt(1)].merge(d[['row_id','Mel_EDI','x','D6']],on='row_id',validate='one_to_one');assert len(rare)==8;save(rare,out/'E2_original_M1_below1.tsv')
 clipped=old.copy()
 for m in ['M0','MH','M1']:clipped['pred_'+m+'_mm']=clipped['pred_'+m+'_mm'].clip(1,9)
 save(clipped,out/'OOF_E2_clipped.tsv');summary(errors(clipped,['M0','MH','M1']),[('M0_minus_M1','M0','M1'),('MH_minus_M1','MH','M1')],'E2',out)
 pd.concat([pd.read_csv(p,sep='\t') for p in sorted(out.glob('*_results.tsv')) if 'direction' not in p.name and not p.name.startswith('._')],ignore_index=True).to_csv(out/'ALL_SUMMARY_RESULTS.tsv',sep='\t',index=False)
 dump(out/'history_baseline_hashes.json',before)
 return before
