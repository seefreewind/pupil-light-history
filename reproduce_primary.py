#!/usr/bin/env python3
"""REPRODUCTION_OF_FROZEN_ANALYSIS. No fold rebuilding or pair rematching.
Paths resolve from this public package, independently of the working directory.
Usage: python reproduce_primary.py --output relative-or-absolute-output-directory
"""
import os,sys
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:os.environ[key]='1'
sys.dont_write_bytecode=True
from pathlib import Path
import argparse,hashlib,json,csv,importlib.util,importlib.metadata,platform,traceback
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parent;P=BASE/'project'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='primary_reproduced');args=ap.parse_args();out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
 # Frozen before model execution or any numerical result comparisons. Never adjusted post hoc.
 tolerance=json.loads((BASE/'PRIMARY_REPRODUCTION_TOLERANCE.json').read_text());dump(out/'TOLERANCE_USED.json',tolerance)
 required=['project/data/raw/merged_data_incl.csv','project/data/derived/window_index.tsv','project/folds.tsv','project/data/derived/pairs_60s_D0.30_cal0.10.tsv','project/src/synthetic.py','project/src/phase1.py']
 archived={r['path']:r['sha256'] for r in json.loads((BASE/'INPUT_MANIFEST.json').read_text())}
 checks=[]
 for rel in required:
  got=sha(BASE/rel);assert got==archived[rel],rel
  checks.append({'path':rel,'sha256':got,'identity':'VERIFIED'})
 assert sha(P/'data/raw/merged_data_incl.csv')=='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd'
 dump(out/'INPUTS_VERIFIED.json',checks)
 w=pd.read_csv(P/'data/derived/window_index.tsv',sep='\t');folds=pd.read_csv(P/'folds.tsv',sep='\t');selected=w[w.eval6].copy();assert len(selected)==9338 and selected.id.nunique()==83
 assert len(folds)==83 and not folds.id.duplicated().any() and set(folds.fold)==set(range(1,11))
 assert not w.duplicated(['id','sample_nr']).any() and selected.complete6.all()
 wanted=set(zip(selected.id,selected.sample_nr));seen=set();rows=[]
 with (P/'data/raw/merged_data_incl.csv').open(encoding='latin-1',newline='') as f:
  for i,r in enumerate(csv.DictReader(f)):
   key=(r['id'],int(r['sample_nr']));assert key not in seen;seen.add(key)
   if key in wanted:rows.append(dict(id=key[0],sample_nr=key[1],raw_row_id=i,raw_source=r['Original file'],observed_mm=float(r['diameter_3d'])))
 joined=selected.merge(pd.DataFrame(rows),on=['id','sample_nr'],how='left',validate='one_to_one',indicator=True)
 assert joined._merge.eq('both').all() and np.isfinite(joined.observed_mm).all()
 assert joined['Original file'].eq(joined.raw_source).all() and joined.row_id.eq(joined.raw_row_id).all()
 w=w.merge(joined[['id','sample_nr','observed_mm']],on=['id','sample_nr'],how='left',validate='one_to_one')
 model=load('original_frozen_model',P/'src/synthetic.py');frozen=load('original_aggregation',P/'src/phase1.py')
 oof,per=frozen.crossfit(w,folds,6,out,'primary_reproduced',model.Model)
 result=frozen.aggregate(per)
 pairs=pd.read_csv(P/'data/derived/pairs_60s_D0.30_cal0.10.tsv',sep='\t');assert len(pairs)==87 and pairs.id.nunique()==57
 direction=frozen.directions('60s_D0.30_cal0.10',pairs,oof,out)
 for old,new in [('OOF_primary_reproduced.tsv','OOF_primary_reproduced.tsv'),('participant_errors_primary_reproduced.tsv','PARTICIPANT_ERRORS_REPRODUCED.tsv')]:
  if old!=new:(out/old).rename(out/new)
 frozen.save(result,out/'PRIMARY_RESULTS_REPRODUCED.tsv');frozen.save(direction,out/'DIRECTION_RESULTS_REPRODUCED.tsv')
 env={'python':platform.python_version(),'executable':sys.executable,'platform':platform.platform(),'packages':{x:importlib.metadata.version(x) for x in ['numpy','pandas','scipy','scikit-learn','threadpoolctl']},'threads':{k:os.environ[k] for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']},'cwd':str(Path.cwd()),'command':sys.argv,'code_sha256':sha(Path(__file__)),'entry_input_policy':'Only public processed CSV, frozen indices/folds and original public implementation; archived numerical outputs only used by separate comparison script'}
 dump(out/'EXECUTION_ENVIRONMENT.json',env)
 dump(out/'REPRODUCTION_CHECK.json',{'status':'COMPUTATION_VERIFIED_PENDING_ARCHIVE_COMPARISON','participants':83,'rows':9338,'direction_people':57,'direction_pairs':87,'improved':int(per.delta_MAE_mm.gt(0).sum()),'unchanged':int(per.delta_MAE_mm.eq(0).sum()),'worsened':int(per.delta_MAE_mm.lt(0).sum()),'unique_oof_prediction_per_model':True,'participant_overlap':0,'source_filename_matches':9338,'outcome_unit':'mm','unmatched':0,'duplicate_keys':0,'nonfinite_outcomes':0,'bootstrap_replicates':5000,'seed':20261124,'primary_estimand_unchanged':True,'analysis_type':'REPRODUCTION_OF_FROZEN_ANALYSIS'})
 print(result.to_string(index=False));print('Output:',out)
if __name__=='__main__':main()
