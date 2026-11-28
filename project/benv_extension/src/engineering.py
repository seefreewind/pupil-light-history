"""POST_PHASE2_ENGINEERING_SUPPLEMENTARY. No protected output is changed."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import importlib.util,json,hashlib,platform
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parents[2];O=R/'benv_extension/results'
spec=importlib.util.spec_from_file_location('frozen',R/'src/synthetic.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
LABEL='POST_PHASE2_ENGINEERING_SUPPLEMENTARY';SEED=20261124;B=5000
P1=R/'results/phase1/20261124T163650_766935';P2=R/'phase2/runs/20261124T165751_779695'
MODELS=['M0','MH','M1','MH_geo','M1_arith']
def save(d,name):
 d=d.copy();d.insert(0,'analysis_status',LABEL) if 'analysis_status' not in d else None
 d.to_csv(O/name,sep='\t',index=False,float_format='%.17g')
def dump(name,x):(O/name).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
def ci(v):
 v=np.asarray(v);idx=np.random.default_rng(SEED).integers(0,len(v),(B,len(v)));return np.quantile(v[idx].mean(1),[.025,.975])
def summary(o,models,contrasts,task,unit='mm'):
 y=o.observed_mm.to_numpy();p=pd.DataFrame({'id':o.id})
 if unit=='mm2':
  assert (y>0).all() and all(o['pred_'+m+'_mm'].gt(0).all() for m in models)
  y=np.pi*y*y/4
 for m in models:
  z=o['pred_'+m+'_mm'].to_numpy();z=np.pi*z*z/4 if unit=='mm2' else z;p[m]=abs(y-z)
 per=p.groupby('id',sort=True).mean();save(per.reset_index(),task+'_participant_errors.tsv');rows=[]
 for metric,v,iscontrast in [(m,per[m],False) for m in models]+[(a+'_minus_'+b,per[a]-per[b],True) for a,b in contrasts]:
  lo,hi=ci(v);rows.append(dict(task=task,metric=metric,estimate=float(v.mean()),lower95=float(lo),upper95=float(hi),unit=unit,participants=len(per),observations=len(o),improved=int((v>0).sum()) if iscontrast else None,zero=int((v==0).sum()) if iscontrast else None,worsened=int((v<0).sum()) if iscontrast else None))
 ans=pd.DataFrame(rows);save(ans,task+'_summary.tsv');return ans
def fitcv(d,model,name):
 d=d.reset_index(drop=True);pred=np.full(len(d),np.nan);count=np.zeros(len(d),int);checks=[]
 for k in range(1,11):
  tr=d.fold.ne(k);te=~tr;assert set(d[tr].id).isdisjoint(d[te].id)
  mod=f.Model(model).fit(d[tr],d.loc[tr,'observed_mm']);pred[te]=mod.predict(d[te]);count[te]+=1
  checks.append(dict(model=name,fold=k,train_people=d[tr].id.nunique(),test_people=d[te].id.nunique(),train_rows=int(tr.sum()),test_rows=int(te.sum()),person_overlap=0,alpha=.01))
 assert (count==1).all() and np.isfinite(pred).all();save(pd.DataFrame(checks),'fit_checks_'+name+'.tsv');return pred
def directions(o,name,unit):
 o=o.set_index('row_id');rows=[]
 for pf in sorted((R/'data/derived').glob('pairs_*.tsv')):
  if pf.name.startswith('._') or (name=='60' and pf.name.startswith('pairs_30')) or (name=='30' and pf.name.startswith('pairs_60')):continue
  pairs=pd.read_csv(pf,sep='\t');vals=pd.DataFrame({'id':pairs.id})
  for m in MODELS:
   for side in ['bright','dark']:
    z=o.loc[pairs[side+'_row_id']];assert np.array_equal(z.id,pairs.id)
    y=z.observed_mm.to_numpy();p=z['pred_'+m+'_mm'].to_numpy();assert (y>0).all() and (p>0).all()
    vals[m+'_'+side]=np.pi*(y*y-p*p)/4 if unit=='mm2' else y-p
   vals[m+'_gap']=vals[m+'_bright']-vals[m+'_dark']
  per=vals.groupby('id',sort=True).mean();save(per.reset_index(),'direction_'+unit+'_'+pf.stem+'.tsv')
  for col in per:
   m,side=col.rsplit('_',1);lo,hi=ci(per[col]);rows.append(dict(spec=pf.stem[6:],model=m,direction=side,estimate=per[col].mean(),lower95=lo,upper95=hi,participants=len(per),pairs=len(pairs),unit=unit))
  # Changes in the magnitude of group mean bias: bootstrap paired contributors,
  # transform AFTER each replicate's person-weighted aggregation.
  idx=np.random.default_rng(SEED).integers(0,len(per),(B,len(per)))
  changes=[]
  for base in ['M0','MH','MH_geo']:
   for m in MODELS:
    if m==base:continue
    for side in ['bright','dark']:
     a=per[base+'_'+side].to_numpy();b=per[m+'_'+side].to_numpy();boots=abs(a[idx].mean(1))-abs(b[idx].mean(1));lo,hi=np.quantile(boots,[.025,.975]);changes.append(dict(spec=pf.stem[6:],baseline=base,model=m,direction=side,absolute_mean_bias_reduction=abs(a.mean())-abs(b.mean()),lower95=lo,upper95=hi,unit=unit,participants=len(per),pairs=len(pairs)))
  save(pd.DataFrame(changes),'absolute_bias_changes_'+unit+'_'+pf.stem+'.tsv')
 return pd.DataFrame(rows)
def main():
 before=json.loads((O/'HISTORICAL_BASELINE_HASHES.json').read_text())
 assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==v for p,v in before.items())
 w=pd.read_csv(R/'data/derived/window_index.tsv',sep='\t');fold=pd.read_csv(R/'folds.tsv',sep='\t')
 raw=pd.read_csv(R/'data/raw/merged_data_incl.csv',encoding='latin-1',usecols=['id','sample_nr','Original file','phot_lux','Mel_EDI']);raw['row_id']=np.arange(len(raw))
 assert not raw.duplicated(['id','sample_nr']).any();joined=w.merge(raw,on=['id','sample_nr','row_id'],suffixes=('','_raw'),validate='one_to_one')
 assert len(joined)==16481 and joined['Original file'].eq(joined['Original file_raw']).all() and np.allclose(joined.Mel_EDI,joined.Mel_EDI_raw,equal_nan=True)
 p1=pd.read_csv(P1/'OOF_primary60.tsv',sep='\t');p2=pd.read_csv(P2/'OOF_supplementary_common9338.tsv',sep='\t')
 d=joined[joined.eval6].merge(p1[['row_id','observed_mm','fold']],on='row_id',validate='one_to_one').reset_index(drop=True)
 by=raw.set_index('row_id');phot=np.column_stack([d.phot_lux]+[by.loc[d['lag'+str(j)+'_row_id'].astype(int),'phot_lux'].to_numpy() for j in range(1,7)])
 mel=np.column_stack([d.Mel_EDI]+[by.loc[d['lag'+str(j)+'_row_id'].astype(int),'Mel_EDI'].to_numpy() for j in range(1,7)])
 qualified=np.isfinite(phot).all(1)&(phot>0).all(1)&np.isfinite(mel).all(1)&(mel>0).all(1)
 gate=dict(status='QUALIFIED',source='author-corrected merged_data_incl.csv',photopic_field='phot_lux',photopic_unit='lx',melanopic_field='Mel_EDI',melanopic_unit='lx',not_irradiance='MelIrrad is a distinct excluded predictor',author_code_commit='9729220658c5b9aa897c7fbc92381c9974af8155',identity_code='03_datamerge/30_datamerge.R lines 193-196,244-247',primary_rows=9338,common_rows=int(qualified.sum()),common_people=int(d[qualified].id.nunique()),additional_exclusions=int((~qualified).sum()),source_filename_mismatches=0)
 dump('PHOTOPIC_QUALIFICATION.json',gate);assert qualified.sum()>0
 d=d[qualified].reset_index(drop=True);phot=phot[qualified];mel=mel[qualified]
 joint=d[['id','sample_nr','row_id','fold','observed_mm']].copy()
 for prefix,a in [('P',phot),('M',mel)]:
  z=d.copy();logs=np.log10(a);z['x']=logs[:,0];z['past_log_mean6']=logs[:,1:].mean(1);z['log_past_arith_mean6']=z.past_log_mean6;z['D6']=z.x-z.past_log_mean6
  for suffix,base in [('0','M0'),('H','MH'),('1','M1')]:
   name=prefix+suffix+('_joint' if prefix=='M' else '');joint['pred_'+name+'_mm']=fitcv(z,base,name)
 save(joint,'OOF_photopic_melanopic_common.tsv')
 summaries=[summary(joint,['P0','PH','P1','M0_joint','MH_joint','M1_joint'],[('P0','P1'),('M0_joint','M1_joint'),('P0','M0_joint'),('PH','MH_joint'),('P1','M1_joint'),('PH','P1'),('MH_joint','M1_joint')],'B_metric')]
 if len(d)==9338:
  chk=joint.merge(p2[['row_id','pred_M0_mm','pred_M1_mm','pred_MH_geo_mm']],on='row_id',validate='one_to_one');assert np.allclose(chk.pred_M0_joint_mm,chk.pred_M0_mm,atol=1e-12,rtol=0) and np.allclose(chk.pred_M1_joint_mm,chk.pred_M1_mm,atol=1e-12,rtol=0) and np.allclose(chk.pred_MH_joint_mm,chk.pred_MH_geo_mm,atol=1e-12,rtol=0)
 pos=[]
 for m in ['observed']+MODELS:
  v=p2.observed_mm if m=='observed' else p2['pred_'+m+'_mm'];pos.append(dict(model=m,rows=len(v),nonpositive=int(v.le(0).sum()),minimum=float(v.min()),maximum=float(v.max())))
 save(pd.DataFrame(pos),'area_positivity_audit.tsv');assert not any(x['nonpositive'] for x in pos)
 contrasts=[(a,b) for a in ['M0','MH','MH_geo'] for b in MODELS if a!=b]
 summaries.append(summary(p2,MODELS,contrasts,'C_area','mm2'))
 p30=pd.read_csv(P1/'OOF_secondary30.tsv',sep='\t');z=w.merge(p30[['row_id','observed_mm','fold']],on='row_id',validate='one_to_one');assert len(z)==9667 and np.array_equal(z.row_id.to_numpy(),p30.row_id.to_numpy()), '30s OOF alignment'
 z['log_past_arith_mean6']=z.past_log_mean3;z['D6']=z.D3
 p30['pred_MH_geo_mm']=fitcv(z,'MH','30s_MH_geo')
 z['D6']=z.x-z.log_past_arith_mean3;p30['pred_M1_arith_mm']=fitcv(z,'M1','30s_M1_arith')
 save(p30,'OOF_30s_two_restricted_completion.tsv')
 for unit in ['mm','mm2']:save(pd.concat([directions(p2,'60',unit),directions(p30,'30',unit)],ignore_index=True),'D_direction_'+unit+'_all.tsv')
 e=pd.read_csv(P2/'OOF_E1_strategies.tsv',sep='\t')
 for sub in ['all','complete','missing']:
  v=e if sub=='all' else e[e.complete60.eq(sub=='complete')];summaries.append(summary(v,['S','H'],[('S','H')],'C_area_fallback_'+sub,'mm2'))
 save(pd.concat(summaries,ignore_index=True),'ALL_ENGINEERING_SUMMARIES.tsv')
 scenes=['indoor','outdoor','indoor_outdoor_transition','daylight','electric_lighting','reading_screen']
 save(pd.DataFrame([dict(scene=s,status='UNKNOWN',reason='No reliable time-point-joinable source label in processed table or author categorisation code; coarse Field label only',inference_from_light_or_order=False) for s in scenes]),'SCENE_IDENTITY_AUDIT.tsv')
 import importlib.metadata
 dump('execution.json',dict(analysis_status=LABEL,bootstrap_seed=SEED,bootstrap_replicates=B,versions={m:importlib.metadata.version(m) for m in ['numpy','pandas','scipy','scikit-learn']},python=sys.version,command='python -B benv_extension/src/engineering.py',historical_unchanged=all(hashlib.sha256((R/p).read_bytes()).hexdigest()==v for p,v in before.items())))
 print(gate);print(pd.concat(summaries).to_string(index=False))
if __name__=='__main__':main()
