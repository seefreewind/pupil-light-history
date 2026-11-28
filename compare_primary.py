"""Compare frozen primary replay with public full-precision archived outputs by real keys."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();O=Path(a.output).resolve();t=json.loads((BASE/'PRIMARY_REPRODUCTION_TOLERANCE.json').read_text());rows=[]
def compare(name,a,b,keys,cols):
 assert not a.duplicated(keys).any() and not b.duplicated(keys).any()
 m=a.merge(b,on=keys,how='outer',suffixes=('_new','_old'),indicator=True,validate='one_to_one');assert m._merge.eq('both').all(),name+' key mismatch'
 for c in cols:
  x=m[c+'_new'].to_numpy();y=m[c+'_old'].to_numpy();ok=bool(np.allclose(x,y,atol=t['absolute_tolerance'],rtol=t['relative_tolerance'],equal_nan=False))
  rows.append(dict(table=name,column=c,rows=len(m),max_abs_difference=float(np.max(abs(x-y))),pass_tolerance=ok));assert ok,(name,c,rows[-1])
 return m
read=lambda p:pd.read_csv(p,sep='\t')
oof=read(O/'OOF_primary_reproduced.tsv');arch=read(BASE/'project/results/phase1/20261124T163650_766935/OOF_primary60.tsv')
m=compare('OOF',oof,arch,['id','sample_nr'],['observed_mm','pred_M0_mm','pred_MH_mm','pred_M1_mm'])
for c in ['row_id','Original file','fold','prediction_count_M0','prediction_count_MH','prediction_count_M1']:assert m[c+'_new'].eq(m[c+'_old']).all(),c
compare('participants',read(O/'PARTICIPANT_ERRORS_REPRODUCED.tsv'),read(BASE/'figure_source_data/participant_errors_primary60.tsv'),['id'],['n_points','MAE_M0','MAE_MH','MAE_M1','delta_MAE_mm'])
old=read(BASE/'figure_source_data/A_results.tsv');old['metric']=old.metric.replace({'A3_M0_minus_M1':'delta_MAE_M0_minus_M1'});new=read(O/'PRIMARY_RESULTS_REPRODUCED.tsv');compare('primary',new,old[old.metric.isin(new.metric)],['metric'],['estimate_mm','lower95_mm','upper95_mm'])
d=read(O/'DIRECTION_RESULTS_REPRODUCED.tsv');old=read(BASE/'figure_source_data/D_direction_mm_all.tsv');old=old[(old.spec=='60s_D0.30_cal0.10')&old.model.isin(['M0','M1'])].copy();old['metric']=old.direction+'_'+old.model
# Direction gap naming in engineering archive uses bright_minus_dark, checked below.
old['metric']=old.metric.str.replace('gap_','bright_minus_dark_',regex=False)
old=old.rename(columns={'estimate':'estimate_mm','lower95':'lower95_mm','upper95':'upper95_mm'})
common=d[d.metric.isin(old.metric)];assert len(common)==6,(list(d.metric),list(old.metric))
compare('direction',common,old,['metric'],['estimate_mm','lower95_mm','upper95_mm'])
pd.DataFrame(rows).to_csv(O/'ARCHIVE_COMPARISON.tsv',sep='\t',index=False,float_format='%.17g')
j=json.loads((O/'REPRODUCTION_CHECK.json').read_text());j.update(status='VERIFIED',archive_comparison='PASS',tolerance=t,max_abs_difference=max(r['max_abs_difference'] for r in rows),comparison_rows=rows);(O/'REPRODUCTION_CHECK.json').write_text(json.dumps(j,indent=2));print(json.dumps(j,indent=2))
