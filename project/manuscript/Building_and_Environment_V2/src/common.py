from pathlib import Path
import sys,importlib.util,json,os
sys.dont_write_bytecode=True
import numpy as np,pandas as pd
V=Path(__file__).resolve().parents[1];R=V.parents[1];O=Path(os.environ.get('V2_OUTPUT_DIR',str(V/'results')));LABEL='POST_BENV_V1_SUPPLEMENTARY'
spec=importlib.util.spec_from_file_location('frozen',R/'src/synthetic.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
def data():
 w=pd.read_csv(R/'data/derived/window_index.tsv',sep='\t');p=pd.read_csv(R/'results/phase1/20261124T163650_766935/OOF_primary60.tsv',sep='\t')
 d=w.merge(p[['row_id','observed_mm','fold']],on='row_id',validate='one_to_one');assert len(d)==9338 and np.array_equal(d.row_id,p.row_id);return d

def save(d,name):
 d=d.copy()
 if 'analysis_status' not in d:d.insert(0,'analysis_status',LABEL)
 d.to_csv(O/name,sep='\t',index=False,float_format='%.17g')
def dump(n,x):(O/n).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False))
def ci(a):
 a=np.asarray(a);idx=np.random.default_rng(20261124).integers(0,len(a),(5000,len(a)));return np.quantile(a[idx].mean(1),[.025,.975])
