from pathlib import Path
import json,pandas as pd,numpy as np
q=Path(__file__).resolve().parent;a=q/'project/manuscript/Building_and_Environment_V2/results';b=q/'rerun/results';checks=[]
for fn,cols,tol in [('REFIT_BOOTSTRAP_REPLICATES.tsv',['M0','MH','M1','M0_minus_M1','M0_minus_MH','MH_minus_M1'],1e-11),('OOF_BOUNDED_BASELINE.tsv',['pred_Bounded_mm'],1e-8),('BOUNDED_COMPARISON_SUMMARY.tsv',['estimate','lower95','upper95'],1e-8),('MATCHING_DISTANCE_DISTRIBUTIONS.tsv',['mean','median','minimum','maximum'],1e-12)]:
 x=pd.read_csv(a/fn,sep='\t');y=pd.read_csv(b/fn,sep='\t');assert len(x)==len(y)
 err=float(np.nanmax(np.abs(x[cols].to_numpy()-y[cols].to_numpy())));assert err<=tol,(fn,err)
 checks.append(dict(file=fn,rows=len(x),maximum_absolute_difference=err,tolerance=tol))
(q/'rerun/REPRODUCTION_CHECK.json').write_text(json.dumps(dict(status='PASS',checks=checks),indent=2));print(json.dumps(checks,indent=2))
