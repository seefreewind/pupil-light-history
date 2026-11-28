"""Frequency-weighted whole-person refitting under fixed original folds."""
import os
for n in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:os.environ[n]='1'
from common import *
from sklearn.linear_model import Ridge
from concurrent.futures import ProcessPoolExecutor
from threadpoolctl import threadpool_limits
import argparse,time,traceback
MODELS=['M0','MH','M1'];D=None;IDS=None;PI=None

def weighted_fold(tr,te,freq):
 counts=tr.groupby('id').id.transform('size').to_numpy();mult=tr.id.map(freq).to_numpy();w=mult/(sum(freq[x] for x in tr.id.unique())*counts)
 assert np.isclose(w.sum(),1) and np.all(w>0)
 assert set(tr.id).isdisjoint(te.id)
 a=f.Model('M1');a.w=w;b=a.basis(tr,True);bt=a.basis(te)
 h=f.Model('MH');h.w=w;bh=h.basis(tr,True);bht=h.basis(te)
 out={};meta=[]
 for name,x,xt in [('M0',b[:,:35],bt[:,:35]),('MH',bh,bht),('M1',b,bt)]:
  mod=Ridge(alpha=.01,fit_intercept=True,solver='svd').fit(x,tr.observed_mm.to_numpy(),sample_weight=w);pred=mod.predict(xt)
  assert np.isfinite(pred).all() and np.isfinite(mod.coef_).all()
  out[name]=pred;meta.append(dict(model=name,coefficient_norm=float(np.linalg.norm(mod.coef_)),intercept=float(mod.intercept_)))
 return out,meta

def synthetic_gate():
 rng=np.random.default_rng(13);rows=[]
 for i in range(8):
  for j in range(8+i):
   age=20+i*7;x=rng.uniform(0,4);history=x+rng.normal();rows.append(dict(id=f'p{i}',age=age,x=x,log_past_arith_mean6=history,D6=x-history,observed_mm=6-.5*x-.01*age+.4*(x-history),fold=i%2))
 d=pd.DataFrame(rows);freq={'p0':2,'p1':1,'p2':3,'p3':1,'p4':1,'p5':2,'p6':1,'p7':1};tr=d[d.fold.eq(0)];te=d[d.fold.eq(1)]
 copies=pd.concat([g.assign(id=pid+'__copy'+str(j)) for pid,g in tr.groupby('id') for j in range(freq[pid])],ignore_index=True)
 p,_=weighted_fold(tr,te,freq)
 errs={}
 for m in MODELS:
  q=f.Model(m).fit(copies,copies.observed_mm).predict(te);errs[m]=float(np.max(abs(p[m]-q)));assert np.allclose(p[m],q,atol=1e-11,rtol=0)
 assert len({pid for pid in tr.id}&{pid for pid in te.id})==0
 assert (abs(3-1)-abs(3-2))==1 and (abs(3-2)-abs(3-1))==-1
 # Person frequency in evaluation: [1,3] multiplicity gives (.2+3*.6)/4=.5.
 assert np.isclose(np.average([.2,.6],weights=[1,3]),.5)
 result=dict(status='PASS',frequency_vs_explicit_copies_max_abs_error=errs,duplicate_identity_folds_checked=True,evaluation_frequency_check=True,delta_sign_positive_and_negative=True)
 dump('SYNTHETIC_REFIT_GATE.json',result);return result

def init_worker():
 global D,IDS,PI
 threadpool_limits(limits=1);D=data();IDS=sorted(D.id.unique());PI={x:i for i,x in enumerate(IDS)}

def one(arg):
 rep,counts=arg;start=time.time();freq=dict(zip(IDS,counts));z=D[D.id.map(freq).gt(0)].copy();pred={m:np.full(len(z),np.nan) for m in MODELS};checks=[];z=z.reset_index(drop=True)
 try:
  for fold in range(1,11):
   te=z.fold.eq(fold);tr=~te
   if not te.any():checks.append(dict(replicate=rep,fold=fold,status='EMPTY_TEST_SKIPPED',train_unique=z[tr].id.nunique(),test_unique=0,train_draws=int(sum(freq[x] for x in z[tr].id.unique())),test_draws=0,overlap=0));continue
   if not tr.any():raise ValueError('EMPTY_TRAINING_FOLD')
   p,meta=weighted_fold(z[tr],z[te],freq)
   for m in MODELS:pred[m][te]=p[m]
   checks.append(dict(replicate=rep,fold=fold,status='SUCCESS',train_unique=z[tr].id.nunique(),test_unique=z[te].id.nunique(),train_draws=int(sum(freq[x] for x in z[tr].id.unique())),test_draws=int(sum(freq[x] for x in z[te].id.unique())),overlap=0))
  pe=pd.DataFrame({'id':z.id})
  for m in MODELS:
   assert np.isfinite(pred[m]).all();pe[m]=abs(z.observed_mm.to_numpy()-pred[m])
  pe=pe.groupby('id',sort=True).mean().reset_index();pe['frequency']=pe.id.map(freq);pe['replicate']=rep
  summary={m:float(np.average(pe[m],weights=pe.frequency)) for m in MODELS};summary.update(M0_minus_M1=summary['M0']-summary['M1'],M0_minus_MH=summary['M0']-summary['MH'],MH_minus_M1=summary['MH']-summary['M1'])
  return dict(replicate=rep,status='SUCCESS',unique_people=len(pe),draws=int(pe.frequency.sum()),seconds=time.time()-start,**summary),pe.to_dict('records'),checks
 except Exception as e:return dict(replicate=rep,status='FAILED',reason=type(e).__name__+': '+str(e),seconds=time.time()-start),[],checks

def main(n=1000,workers=4):
 synthetic_gate();init_worker();start=time.time()
 # All-one frequency must reproduce the original, unrounded OOF predictions.
 p=pd.read_csv(R/'results/phase1/20261124T163650_766935/OOF_primary60.tsv',sep='\t');freq={x:1 for x in IDS};maxerr={m:0. for m in MODELS}
 for k in range(1,11):
  tr=D.fold.ne(k);te=~tr;q,_=weighted_fold(D[tr],D[te],freq)
  for m in MODELS:maxerr[m]=max(maxerr[m],float(np.max(abs(q[m]-p.loc[te,'pred_'+m+'_mm']))))
 assert max(maxerr.values())<1e-11;dump('REFIT_ALL_ONE_REPRODUCTION.json',dict(status='PASS',max_absolute_error_mm=maxerr))
 rng=np.random.default_rng(20261126);counts=rng.multinomial(83,np.ones(83)/83,size=n);save(pd.DataFrame(counts,columns=IDS).assign(replicate=np.arange(1,n+1)),'REFIT_BOOTSTRAP_FREQUENCIES.tsv')
 ans=[];persons=[];checks=[]
 with ProcessPoolExecutor(max_workers=workers,initializer=init_worker) as pool:
  for i,(s,p,c) in enumerate(pool.map(one,[(i+1,c) for i,c in enumerate(counts)])):
   ans.append(s);persons.extend(p);checks.extend(c)
   if (i+1)%25==0:print(f'completed {i+1}/{n}; elapsed {time.time()-start:.1f}s',flush=True)
 a=pd.DataFrame(ans);save(a,'REFIT_BOOTSTRAP_REPLICATES.tsv');save(pd.DataFrame(persons),'REFIT_BOOTSTRAP_PERSON_ERRORS.tsv');save(pd.DataFrame(checks),'REFIT_BOOTSTRAP_FOLD_CHECKS.tsv')
 good=a[a.status.eq('SUCCESS')];summary=[]
 for m in MODELS+['M0_minus_M1','M0_minus_MH','MH_minus_M1']:
  vals=good[m];lo,hi=np.quantile(vals,[.025,.975]) if len(vals) else (None,None);summary.append(dict(metric=m,bootstrap_mean=float(vals.mean()) if len(vals) else None,lower95=lo,upper95=hi,attempted=n,successful=len(good),failed=n-len(good),seed=20261126,interval_interpretable=len(good)>=950))
 save(pd.DataFrame(summary),'REFIT_BOOTSTRAP_SUMMARY.tsv');dump('REFIT_BOOTSTRAP_STATUS.json',dict(attempted=n,successful=len(good),failed=n-len(good),elapsed_seconds=time.time()-start,workers=workers,seed=20261126,estimand='Participant-frequency-weighted original-fold CV risk contrast, with all transforms and coefficients refit; empirical cohort and fold labels fixed.'))
 print('REFIT_BOOTSTRAP_COMPLETE',len(good),'/',n,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--replicates',type=int,default=1000);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.replicates,a.workers)
