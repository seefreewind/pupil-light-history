from common import *
import hashlib,re,zipfile,xml.etree.ElementTree as ET,csv
from PIL import Image

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 checks={};base=json.loads((O/'PROTECTED_BASELINE.json').read_text());diff=[p for p,h in base.items() if sha(R/p)!=h];assert not diff,diff;checks['protected_historical_files_unchanged']=len(base)
 raw=sha(R/'data/raw/merged_data_incl.csv');assert raw=='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd';checks['raw_csv_sha256']=raw
 p=pd.read_csv(R/'results/phase1/20261124T163650_766935/OOF_primary60.tsv',sep='\t');assert len(p)==9338 and p.id.nunique()==83 and not p.duplicated(['id','sample_nr']).any();assert p.groupby('id').fold.nunique().eq(1).all()
 q=pd.DataFrame({'id':p.id})
 for m in ['M0','MH','M1']:assert np.isfinite(p['pred_'+m+'_mm']).all();q[m]=abs(p.observed_mm-p['pred_'+m+'_mm'])
 q=q.groupby('id').mean();delta=q.M0-q.M1;ci0=ci(delta);assert abs(delta.mean()-.12904174623254225)<1e-14 and int(delta.gt(0).sum())==77;assert np.allclose(ci0,[.10880509709252835,.14967080804796398],atol=1e-14,rtol=0)
 checks['primary_preserved']=dict(people=83,rows=9338,MAE=q.mean().to_dict(),delta_mm=delta.mean(),conditional_ci95=ci0.tolist(),improved=77)
 b=pd.read_csv(O/'OOF_BOUNDED_BASELINE.tsv',sep='\t');assert np.array_equal(b[['id','sample_nr','fold','row_id']].to_numpy(),p[['id','sample_nr','fold','row_id']].to_numpy());assert np.isfinite(b.pred_Bounded_mm).all();checks['bounded_identical_keys_and_finite_rows']=len(b)
 br=pd.read_csv(O/'BOUNDED_FOLD_CHECKS.tsv',sep='\t');assert len(br)==10 and br.person_overlap.eq(0).all() and br.maximum_constraint.le(1e-7).all();checks['bounded_folds']=10
 fq=pd.read_csv(O/'REFIT_BOOTSTRAP_FREQUENCIES.tsv',sep='\t');ids=sorted(p.id.unique());assert len(fq)==1000 and fq[ids].sum(axis=1).eq(83).all() and (fq[ids].to_numpy()>=0).all();r=pd.read_csv(O/'REFIT_BOOTSTRAP_REPLICATES.tsv',sep='\t');assert len(r)==1000 and r.status.eq('SUCCESS').all();rs=pd.read_csv(O/'REFIT_BOOTSTRAP_SUMMARY.tsv',sep='\t').set_index('metric');assert np.allclose(np.quantile(r.M0_minus_M1,[.025,.975]),rs.loc['M0_minus_M1',['lower95','upper95']].to_numpy(dtype=float),atol=1e-14)
 fc=pd.read_csv(O/'REFIT_BOOTSTRAP_FOLD_CHECKS.tsv',sep='\t');assert len(fc)==10000 and fc.overlap.eq(0).all();checks['refit_successes']=1000;checks['refit_failures']=0;checks['refit_fold_checks']=10000
 # The independent packaged replay must have finished and matched all expected science values.
 rep=json.loads((V/'reproducibility_package/rerun/REPRODUCTION_CHECK.json').read_text());assert rep['status']=='PASS' and all(z['maximum_absolute_difference']<=z['tolerance'] for z in rep['checks']);checks['independent_reproduction']=rep
 t=(V/'BENV_V2_Manuscript.md').read_text();body=t.split('## References')[0];assert not re.search(r'Phase\s*[012]|POST_PHASE|POST_BENV|\bPASS\b|\bUNKNOWN\b|AUTHORIZATION|TABLE_|FIGURE[1-5]|\{\{',body);assert len(re.findall(r'!\[Figure [1-5]\.',t))==5
 for x in ['Figure 1','Figure 2','Figure 3','Figure 4','Figure 5','Table 1','Table 2','Table 3']:assert x in body
 seen=[]
 for cit in re.findall(r'\[([\d, ]+)\]',body):
  for n in map(int,cit.replace(' ','').split(',')):
   if n not in seen:seen.append(n)
 assert seen==list(range(1,51)),seen
 audit=pd.read_csv(V/'REFERENCE_VERIFICATION.tsv',sep='\t');assert len(audit)==50 and audit.present_in_V1.sum()==48 and not audit.doi.duplicated().any();checks['references_verified']=dict(V1=48,total=50,first_appearance_order=True)
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};docchecks=[]
 for name in ['Manuscript','Cover_Letter','Highlights']:
  fp=V/f'BENV_V2_{name}.docx'
  with zipfile.ZipFile(fp) as z:
   x=ET.fromstring(z.read('word/document.xml'));pics=len(x.findall('.//w:drawing',ns));tables=len(x.findall('.//w:tbl',ns));texts=' '.join(x.itertext());assert '{{' not in texts
   hf=' '.join(z.read(n).decode() for n in z.namelist() if re.match('word/(header|footer)',n));assert not re.search(r'Draft|Phase [012]|approval pending|AUTHORIZATION',hf)
   if name=='Manuscript':assert pics==5 and tables==3
   docchecks.append(dict(file=fp.name,pictures=pics,tables=tables))
 checks['editable_word']=docchecks
 figures=[]
 for png in V.glob('figures/*.png'):
  if png.name.startswith('._'):continue
  im=Image.open(png);dpi=im.info.get('dpi');assert dpi and min(dpi)>599;assert png.with_suffix('.pdf').exists() and png.with_suffix('.svg').exists();figures.append(dict(name=png.stem,dpi=dpi,size=im.size))
 assert len(figures)==14;checks['figure_exports']=figures
 inv=json.loads((V/'qa/PDF_PAGE_INVENTORY.json').read_text());assert not any(z['text_outside_page'] for z in inv);checks['rendered_pages']=len(inv)
 import openpyxl
 wb=openpyxl.load_workbook(V/'BENV_V2_Supplementary_Tables.xlsx',data_only=False);datajson=json.loads((O/'workbook_data.json').read_text());assert len(wb.sheetnames)==13
 for item in datajson:
  ws=wb[item['name']]
  for j,col in enumerate(item['columns'],1):assert ws.cell(7,j).value==col
  for i,row in enumerate(item['rows'],8):
   for j,v in enumerate(row,1):
    got=ws.cell(i,j).value
    if isinstance(v,(int,float)) and not isinstance(v,bool):assert np.isclose(got,v,atol=1e-13,rtol=1e-13),(item['name'],i,j,got,v)
    elif v is not None:assert got==v,(item['name'],i,j,got,v)
    else:assert got is None
  assert not any(c.data_type=='e' for row in ws for c in row)
 checks['workbook_verified_sheets']=13
 checks['status']='PASS';checks['human_author_review']='PENDING_NOT_AUTOMATICALLY_CERTIFIED';checks['submission_authorized']=False
 (V/'qa/FINAL_VALIDATION.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2));print('FINAL_VALIDATION_PASS:',len(base),'protected files; 1000 refits; 9338 baseline predictions; 50 references; 13 sheets; 14 figure exports.')
if __name__=='__main__':main()
