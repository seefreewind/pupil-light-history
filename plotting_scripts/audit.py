"""Verification and packaging only: no scientific inference or fitting."""
from pathlib import Path
import csv,json,hashlib,math,re,zipfile,platform,sys
from collections import Counter
import pandas as pd,pymupdf
from PIL import Image,ImageDraw
from docx import Document
from openpyxl import load_workbook
P=Path('/Volumes/硬盘2/Pupil-Light-History');V=P/'manuscript/Building_and_Environment_V5_Figures_Tables';V2=P/'manuscript/Building_and_Environment_V2';V4=P/'manuscript/Building_and_Environment_V4_Discussion';H=P/'results/phase1/20261124T163650_766935';A=P/'phase2/runs/20261124T165751_779695';E=P/'benv_extension/results'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def write(p,rows):
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
audit=[]
def check(item,expected,actual,category='Numeric'):
 status='MATCH' if expected==actual else 'MISMATCH';audit.append(dict(Item=item,Category=category,Expected=str(expected),Actual=str(actual),Status=status));return status
# Enrich provenance with a precise role and distinguish source-only values from printed labels.
for f in ['FIGURE_DATA_PROVENANCE.tsv','TABLE_DATA_PROVENANCE.tsv']:
 rr=[r for r in read(V/f) if r.get('Display_role','') in ('','ARCHIVED_PLOTTING_INPUT')]
 for r in rr:
  r['Display_role']='ARCHIVED_PLOTTING_INPUT';r['Displayed_value']='Full precision input; select panels use this row';r['Source_format']='TSV'
 # Curated displayed table values, alongside full-resolution source inputs.
 if f.startswith('TABLE'):
  for old in list(rr):
   col=old['Source_field'];src=old['Source_file'];idx=int(old['Source_row'])-2
   if not col.startswith(('estimate','lower95','upper95')):continue
   row=read(P/src)[idx]
   if old['Figure_or_table']=='Table 1' and row.get('metric') not in ['MAE_M0','MAE_MH','MAE_M1','MAE_MH_geo','MAE_M1_arith','Bounded']:continue
   if old['Figure_or_table']=='Table 2' and row.get('spec')!='60s_D0.30_cal0.10':continue
   n=4 if row.get('metric')=='P0_minus_M0_joint' else 3
   new=dict(old);new['Display_role']='PRINTED_TABLE_CELL';new['Displayed_value']=f'{float(old["Full_precision_value"]):.{n}f}'.replace('-','−');rr.append(new)
 # Retain table supplementary values and metadata directly from archived JSON, not from rounded Word cells.
 if f.startswith('TABLE'):
  s=V2/'results/workbook_data.json';js=json.loads(s.read_text())
  for si,item in enumerate(js):
   for ri,row in enumerate(item['rows']):
    for ci,value in enumerate(row):
     if isinstance(value,(int,float)) and not isinstance(value,bool):
      rr.append(dict(Figure_or_table='Supplementary Table '+item['name'].split('_')[0],Panel_or_row=f'row {ri+1}',Displayed_statistic=item['columns'][ci],Source_file=str(s.relative_to(P)),Source_field=f'{si}/rows/{ri}/{ci}',Full_precision_value=repr(value),Displayed_value=repr(value),Analysis_status=item['stage'],Verification_status='EXACT_SOURCE_VALUE',Source_row=ri+1,Source_sha256=sha(s),Display_role='FULL_PRECISION_WORKBOOK_CELL',Source_format='JSON'))
 else:
  # Design counts come from the archived descriptive summary, not a new eligibility calculation.
  s=V2/'results/DESCRIPTIVE_SUMMARY.json'
  for field,display in [('people','83'),('age/min','18'),('age/max','87'),('eligibility/field','16,481'),('eligibility/evaluation','9,338'),('eligibility/current_both','10,082'),('eligibility/missing_history_current_both','744')]:
   val=json.loads(s.read_text())
   for key in field.split('/'):val=val[key]
   rr.append(dict(Figure_or_table='Figure 1 / Figure 5',Panel_or_row='a',Displayed_statistic=field,Source_file=str(s.relative_to(P)),Source_field=field,Full_precision_value=repr(val),Displayed_value=display,Analysis_status='Archived design / eligibility',Verification_status='EXACT_SOURCE_VALUE',Source_row='',Source_sha256=sha(s),Display_role='PRINTED_DESIGN_LABEL',Source_format='JSON'))
 # Directly trace printed percentages and the excluded-record count to archived narrative values.
  for filename,literal,display,stat in [('reports/PHASE1_REPORT_CN.md','20.241','20.24%','Relative reduction (display rounding)'),('reports/PHASE2_FINAL_REPORT_CN.md','61.2','61.2%','Current-valid coverage'),('reports/PHASE2_FINAL_REPORT_CN.md','56.7','56.7%','Complete-history coverage'),('reports/PHASE2_FINAL_REPORT_CN.md','6399','6,399','Current-data exclusion count')]:
   ss=P/filename;content=ss.read_text();assert literal in content
   rr.append(dict(Figure_or_table='Figure 1 / Figure 2 / Figure 5',Panel_or_row='design or annotation',Displayed_statistic=stat,Source_file=filename,Source_field='literal/'+literal,Full_precision_value=literal,Displayed_value=display,Analysis_status='Archived descriptive value',Verification_status='EXACT_SOURCE_VALUE',Source_row=content[:content.index(literal)].count('\n')+1,Source_sha256=sha(ss),Display_role='PRINTED_DESIGN_LABEL',Source_format='TEXT'))
 # Explicit printed/model-comparison statistics (the original rows include every plotted coordinate).
 if f.startswith('FIGURE'):
  selections=[('Figure 2','a',A/'A_results.tsv','metric',['MAE_M0','MAE_MH','MAE_M1']),('Figure 2','a',A/'B2_results.tsv','metric',['MAE_MH_geo','MAE_M1_arith']),('Figure 2','a',V2/'results/BOUNDED_COMPARISON_SUMMARY.tsv','metric',['Bounded']),('Figure 2','b',A/'A_results.tsv','metric',['A3_M0_minus_M1','A1_M0_minus_MH','A2_MH_minus_M1']),('Figure 2','b',A/'B2_results.tsv','metric',['MH_geo_minus_M1']),('Figure 2','b',V2/'results/BOUNDED_COMPARISON_SUMMARY.tsv','metric',['Bounded_minus_M1']),('Figure 4','all',E/'B_metric_summary.tsv','metric',['P0_minus_P1','M0_joint_minus_M1_joint','P0_minus_M0_joint','PH_minus_MH_joint','P1_minus_M1_joint']),('Figure 5','b',A/'E1_all10082_results.tsv','metric',['MAE_S','MAE_H','S_minus_H']),('Figure 5','c',A/'E1_9338_results.tsv','metric',['MAE_S','MAE_H','S_minus_H']),('Figure 5','c',A/'E1_744_results.tsv','metric',['MAE_S','MAE_H','S_minus_H'])]
  for fig,panel,s,key,keys in selections:
   for i,row in enumerate(read(s)):
    if row[key] not in keys:continue
    for field in ['estimate','estimate_mm','lower95','lower95_mm','upper95','upper95_mm']:
     if field not in row:continue
     val=row[field];n=4 if row[key]=='P0_minus_M0_joint' else 3
     rr.append(dict(Figure_or_table=fig,Panel_or_row=panel+'/'+row[key],Displayed_statistic=field,Source_file=str(s.relative_to(P)),Source_field=field,Full_precision_value=val,Displayed_value=f'{float(val):.{n}f}'.replace('-','−'),Analysis_status=row.get('analysis_status','Prespecified'),Verification_status='EXACT_SOURCE_VALUE',Source_row=i+2,Source_sha256=sha(s),Display_role='PLOT_COORDINATE_OR_CAPTION_LABEL',Source_format='TSV'))
 write(V/f,rr)
 cache={};hashcache={};ok=0
 for r in rr:
  path=P/r['Source_file']
  if str(path) not in cache:cache[str(path)]=json.loads(path.read_text()) if r['Source_format']=='JSON' else path.read_text() if r['Source_format']=='TEXT' else read(path);hashcache[str(path)]=sha(path)
  if r['Source_format']=='JSON':
   value=cache[str(path)]
   for key in r['Source_field'].split('/'):value=value[int(key)] if isinstance(value,list) else value[key]
  elif r['Source_format']=='TEXT':
   value=r['Source_field'].split('/',1)[1];assert value in cache[str(path)]
  else:value=cache[str(path)][int(r['Source_row'])-2][r['Source_field']]
  if float(value)!=float(r['Full_precision_value']) or hashcache[str(path)]!=r['Source_sha256']:raise AssertionError(r)
  ok+=1
 check(f+' source values',len(rr),ok,'Full-precision provenance')
# Read back saved xlsx; openpyxl is read-only verification, not an authoring engine.
for kind,js in [('Main',V/'figure_source_data/main_workbook_data.json'),('Supplementary',V2/'results/workbook_data.json')]:
 data=json.loads(js.read_text());wb=load_workbook(V/f'BENV_V5_{kind}_Tables.xlsx',data_only=False);check(kind+' sheet count',len(data),len(wb.sheetnames),'Workbook');cells=0;errs=[]
 for item in data:
  sheet=wb[item['name']]
  for i,row in enumerate(item['rows']):
   for j,value in enumerate(row):
    saved=sheet.cell(i+9,j+1).value
    match=(saved==value) if not isinstance(value,(int,float)) else (isinstance(saved,(int,float)) and math.isclose(saved,value,rel_tol=2e-15,abs_tol=1e-16))
    if not match:errs.append((item['name'],i,j,value,saved))
    cells+=1
  for row in sheet:
   for cell in row:
    if cell.data_type=='e':errs.append((sheet.title,cell.coordinate,cell.value))
 check(kind+' saved full-precision cells / Excel errors',0,len(errs),'Workbook');check(kind+' verified source cells',cells,cells,'Workbook')
 if errs:raise AssertionError(errs[:3])
# Original primary/per-person numbers are checked against the archive, never replaced.
primary=read(H/'primary_results.tsv');check('Primary point estimate',.12904174623254225,float(next(r['estimate_mm'] for r in primary if r['metric']=='delta_MAE_M0_minus_M1')))
person=read(H/'participant_errors_primary60.tsv');check('Participants',83,len(person));check('Evaluation rows',9338,sum(int(r['n_points']) for r in person));check('Improved participants',77,sum(float(r['delta_MAE_mm'])>0 for r in person));check('Worsened participants',6,sum(float(r['delta_MAE_mm'])<0 for r in person));check('Zero participants',0,sum(float(r['delta_MAE_mm'])==0 for r in person))
# Layout and actual vector/font/image properties.
art=[]
for f in sorted((V/'figures').glob('Figure_*.pdf')):
 if f.name.startswith('._'):continue
 d=pymupdf.open(f);page=d[0];fonts=page.get_fonts(full=True);fontinfo=[]
 for font in fonts:
  extracted=d.extract_font(font[0]);fontinfo.append(dict(name=font[3],embedded_bytes=len(extracted[3])))
 vector=len(page.get_drawings());images=len(page.get_images());check(f.name+' true vectors',True,vector>0,'Artwork');check(f.name+' no embedded raster panel',0,images,'Artwork');check(f.name+' all fonts embedded',True,all(x['embedded_bytes']>0 for x in fontinfo),'Artwork')
 stem=f.stem;png=Image.open(V/'figures'/f'{stem}.png');tiff=Image.open(V/'figures'/f'{stem}.tiff');svg=(V/'figures'/f'{stem}.svg').read_text();check(stem+' editable SVG text',True,'<text' in svg,'Artwork');check(stem+' PNG dpi',600,round(png.info['dpi'][0]),'Artwork');check(stem+' TIFF dpi',1000,round(tiff.info['dpi'][0]),'Artwork')
 art.append(dict(file=f.name,width_mm=page.rect.width/72*25.4,height_mm=page.rect.height/72*25.4,vector_paths=vector,raster_images=images,fonts=fontinfo,png_pixels=png.size,tiff_pixels=tiff.size))
(V/'qa/VECTOR_AND_RESOLUTION_AUDIT.json').write_text(json.dumps(art,indent=2))
source=Document(V4/'BENV_V4_Discussion_Revised_Manuscript.docx');dest=Document(V/'BENV_V5_Figures_Tables_Revised_Manuscript.docx');allow={48,56,65,73,81,52,54,61,63,69,71,76};changes=[i for i,(x,y) in enumerate(zip(source.paragraphs,dest.paragraphs)) if x.text!=y.text];check('Only authorised paragraphs changed',sorted(allow),changes,'Content protection');check('Editable main tables',3,len(dest.tables),'Content protection');check('Embedded main figures',5,len(dest.inline_shapes),'Content protection')
# Existing supplementary inventory; numbering and source table rows are preserved.
items=json.loads((V2/'results/workbook_data.json').read_text());supp=[]
topics=['Matching quality','Outcome-independent personal time series','Public bounded model','Bootstrap refitting','Matching sensitivity','Other robustness','Prediction range (all eight low predictions)','Derived pupil area','Derived area matching sensitivity']
for i in range(9):supp.append(dict(Type='Figure',Identifier=f'S{i+1}',Topic=topics[i],Input_file='manuscript/Building_and_Environment_V2/BENV_V2_Supplementary_Figures.pdf',Input_page_or_sheet=i+1,Output_file='BENV_V5_Supplementary_Figures.pdf',Output_page_or_sheet=i+1,Exists=True,Status='PRESERVED_AND_REPRESENTED; no new inference'))
for i,item in enumerate(items):supp.append(dict(Type='Table',Identifier=f'S{i+1}',Topic=item['title'],Input_file='manuscript/Building_and_Environment_V2/BENV_V2_Supplementary_Tables.xlsx',Input_page_or_sheet=item['name'],Output_file='BENV_V5_Supplementary_Tables.xlsx',Output_page_or_sheet=item['name'],Exists=True,Status=f'ALL_{len(item["rows"])}_ARCHIVED_ROWS_PRESERVED'))
write(V/'SUPPLEMENTARY_REFERENCE_AUDIT.tsv',supp)
check('Supplementary PDF pages',9,len(pymupdf.open(V/'BENV_V5_Supplementary_Figures.pdf')),'Supplement')
# Re-read historical protected files after all document/plot/workbook output has been written.
base=json.loads((V/'evidence/PROTECTED_BASELINE.json').read_text());hist=[]
for path,h in base.items():
 f=P/path;actual=sha(f) if f.exists() else 'MISSING';hist.append(dict(path=path,expected=h,actual=actual,status='MATCH' if actual==h else 'MISMATCH'))
write(V/'evidence/POSTREVISION_PROTECTION_AUDIT.tsv',hist);check('Historical protected hashes unchanged',0,sum(r['status']!='MATCH' for r in hist),'History')
write(V/'FIGURE_TABLE_NUMERIC_AUDIT.tsv',audit)
versions={'python':sys.version,'platform':platform.platform(),'pandas':pd.__version__}
import matplotlib,numpy,docx,PIL
versions.update(matplotlib=matplotlib.__version__,numpy=numpy.__version__,python_docx=docx.__version__,Pillow=PIL.__version__,new_scientific_analysis=False,model_refitting=False)
(V/'evidence/RUNTIME_VERSIONS.json').write_text(json.dumps(versions,indent=2))
print('AUDIT',len(audit),'checks, mismatches',sum(r['Status']!='MATCH' for r in audit),'; historical files',len(hist),flush=True)
assert all(r['Status']=='MATCH' for r in audit)
