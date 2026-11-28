"""SYNTHETIC ONLY. This module cannot load the raw diameter column."""
from pathlib import Path
import json,importlib.metadata,hashlib
import numpy as np
import pandas as pd
from sklearn.preprocessing import SplineTransformer,StandardScaler
from sklearn.linear_model import Ridge
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/derived';SEED=20261124
class Model:
 def __init__(self,name):self.name=name
 def basis(self,d,fit=False):
  v=d[['age','log_past_arith_mean6' if self.name=='MH' else 'x']].to_numpy()
  if fit:
   self.in_scaler=StandardScaler().fit(v,sample_weight=self.w);v=self.in_scaler.transform(v)
   self.spl=SplineTransformer(n_knots=4,degree=3,knots='uniform',include_bias=False,extrapolation='linear').fit(v)
  else:v=self.in_scaler.transform(v)
  b=self.spl.transform(v);a,c=np.split(b,2,axis=1)
  b=np.c_[b,(a[:,:,None]*c[:,None,:]).reshape(len(d),-1)]
  if self.name=='M1':
   z=d[['D6']].to_numpy()
   if fit:
    self.d_scaler=StandardScaler().fit(z,sample_weight=self.w);z=self.d_scaler.transform(z)
    self.ds=SplineTransformer(n_knots=2,degree=2,knots='uniform',include_bias=False,extrapolation='linear').fit(z)
   else:z=self.d_scaler.transform(z)
   b=np.c_[b,self.ds.transform(z)]
  if fit:self.out_scaler=StandardScaler().fit(b,sample_weight=self.w)
  return self.out_scaler.transform(b)
 def fit(self,d,y):
  n=d.groupby('id').id.transform('size').to_numpy();self.w=1/(d.id.nunique()*n)
  b=self.basis(d,True)
  self.reg=Ridge(alpha=.01,fit_intercept=True,solver='svd').fit(b,y,sample_weight=self.w)
  assert np.isfinite(self.reg.coef_).all()
  assert np.isclose(self.w.sum(),1)
  assert np.allclose(pd.Series(self.w).groupby(d.id.to_numpy()).sum(),1/d.id.nunique())
  return self
 def predict(self,d):return self.reg.predict(self.basis(d))

def main():
 d=pd.read_csv(OUT/'window_index.tsv',sep='\t');fold=pd.read_csv(ROOT/'folds.tsv',sep='\t')
 assert 'diameter_3d' not in d
 assert not fold.id.duplicated().any()
 for k in [3,6]:
  # vector checks cover each source history row, identity, segment, nominal time and order
  byrow=d.set_index('row_id')
  for j in range(1,k+1):
   now=d[d[f'complete{k}']];past=byrow.loc[now[f'lag{j}_row_id'].astype(int)]
   assert np.array_equal(now.id.to_numpy(),past.id.to_numpy())
   assert np.array_equal(now.segment.to_numpy(),past.segment.to_numpy())
   assert np.all(now.sample_nr.to_numpy()-past.sample_nr.to_numpy()==j)
   assert np.all((pd.to_datetime(now.nominal_time).to_numpy()-pd.to_datetime(past.nominal_time).to_numpy())/np.timedelta64(1,'s')==10*j)
 d=d[d.eval6].merge(fold[['id','fold']],on='id',validate='many_to_one').reset_index(drop=True)
 rng=np.random.default_rng(SEED);ids=sorted(d.id.unique());effects=dict(zip(ids,rng.normal(0,.15,len(ids))))
 d['SYNTHETIC_y']=5-.4*d.x-.01*d.age+.7*d.D6+d.id.map(effects)+rng.normal(0,.12,len(d))
 pred={m:np.full(len(d),np.nan) for m in ['M0','MH','M1']}
 foldrows=[]
 for k in range(1,11):
  tr=d.fold.ne(k);te=~tr
  assert set(d.loc[tr,'id']).isdisjoint(set(d.loc[te,'id']))
  static0=Model('M0');static0.w=1/(d.loc[tr,'id'].nunique()*d[tr].groupby('id').id.transform('size').to_numpy())
  b0=static0.basis(d[tr],True)
  static1=Model('M1');static1.w=static0.w
  b1=static1.basis(d[tr],True)
  assert np.allclose(b0,b1[:,:b0.shape[1]])
  for m in pred:
   mod=Model(m).fit(d[tr],d.loc[tr,'SYNTHETIC_y']);pred[m][te]=mod.predict(d[te])
   foldrows.append(dict(fold=k,model=m,n_train=int(tr.sum()),n_test=int(te.sum()),n_train_people=d.loc[tr,'id'].nunique(),n_test_people=d.loc[te,'id'].nunique()))
 for m in pred:
  assert np.isfinite(pred[m]).all();d[f'SYNTHETIC_pred_{m}']=pred[m]
  d[f'SYNTHETIC_AE_{m}']=abs(d.SYNTHETIC_y-pred[m])
 per=d.groupby('id')[[f'SYNTHETIC_AE_{m}' for m in pred]].mean();delta=(per.SYNTHETIC_AE_M0-per.SYNTHETIC_AE_M1).to_numpy()
 boot=rng.choice(delta,(5000,len(delta)),replace=True).mean(axis=1)
 assert delta.mean()>0
 # Direct sign unit checks: baseline error 2, augmented 1 -> +1; inverse -> -1.
 assert (np.mean(abs(np.array([3])-np.array([1])))-np.mean(abs(np.array([3])-np.array([2]))))==1
 assert (np.mean(abs(np.array([3])-np.array([2])))-np.mean(abs(np.array([3])-np.array([1]))))==-1
 direction=[]
 for path in OUT.glob('pairs_*.tsv'):
  p=pd.read_csv(path,sep='\t');assert not p.bright_row_id.duplicated().any() and not p.dark_row_id.duplicated().any()
  assert set(p.bright_row_id).isdisjoint(p.dark_row_id)
  base=d.set_index('row_id')
  for m in pred:
   # 30s pairs may lack 60s history, so direction rehearsal on primary 60s specification only.
   if path.name!='pairs_60s_D0.30_cal0.10.tsv':continue
   p[f'SYNTHETIC_bright_error_{m}']=base.loc[p.bright_row_id,'SYNTHETIC_y'].to_numpy()-base.loc[p.bright_row_id,f'SYNTHETIC_pred_{m}'].to_numpy()
   p[f'SYNTHETIC_dark_error_{m}']=base.loc[p.dark_row_id,'SYNTHETIC_y'].to_numpy()-base.loc[p.dark_row_id,f'SYNTHETIC_pred_{m}'].to_numpy()
   pp=p.groupby('id')[[f'SYNTHETIC_bright_error_{m}',f'SYNTHETIC_dark_error_{m}']].mean()
   diff=(pp.iloc[:,0]-pp.iloc[:,1]).to_numpy();ci=np.quantile(rng.choice(diff,(5000,len(diff))).mean(axis=1),[.025,.975])
   bci=np.quantile(rng.choice(pp.iloc[:,0].to_numpy(),(5000,len(pp))).mean(axis=1),[.025,.975]);dci=np.quantile(rng.choice(pp.iloc[:,1].to_numpy(),(5000,len(pp))).mean(axis=1),[.025,.975])
   direction.append(dict(SYNTHETIC_bright_CI=bci.tolist(),SYNTHETIC_dark_CI=dci.tolist(),model=m,SYNTHETIC_bright_error=float(pp.iloc[:,0].mean()),SYNTHETIC_dark_error=float(pp.iloc[:,1].mean()),SYNTHETIC_difference=float(diff.mean()),SYNTHETIC_CI=ci.tolist()))
 d[['id','row_id','fold','SYNTHETIC_y']+[f'SYNTHETIC_pred_{m}' for m in pred]].to_csv(OUT/'SYNTHETIC_predictions.tsv',sep='\t',index=False)
 per.to_csv(OUT/'SYNTHETIC_participant_errors.tsv',sep='\t');pd.DataFrame(foldrows).to_csv(OUT/'SYNTHETIC_fold_checks.tsv',sep='\t',index=False)
 result=dict(label='SYNTHETIC_ONLY_NOT_REAL_EFFECT',seed=SEED,n=len(d),people=len(per),SYNTHETIC_delta_MAE=float(delta.mean()),SYNTHETIC_conditional_CI=np.quantile(boot,[.025,.975]).tolist(),SYNTHETIC_MAE=per.mean().to_dict(),direction=direction,checks='PASS: past-only, same-person same-segment lags, no person leakage, identical rows, equal person weights, unique pairs, delta sign',versions={m:importlib.metadata.version(m) for m in ['numpy','pandas','scipy','scikit-learn']})
 (OUT/'SYNTHETIC_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
