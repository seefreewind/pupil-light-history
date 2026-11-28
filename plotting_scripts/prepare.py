from pathlib import Path
import json,csv,hashlib,shutil,zipfile
import fitz
P=Path('/Volumes/硬盘2/Pupil-Light-History');V=P/'manuscript/Building_and_Environment_V5_Figures_Tables';V4=P/'manuscript/Building_and_Environment_V4_Discussion';V2=P/'manuscript/Building_and_Environment_V2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(rows,p):
 if not rows:return
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
base=json.loads((V4/'evidence/PROTECTED_BASELINE.json').read_text())
for p in V4.rglob('*'):
 if p.is_file() and not p.name.startswith('._') and '__pycache__' not in p.parts:base[str(p.relative_to(P))]=sha(p)
(V/'evidence/PROTECTED_BASELINE.json').write_text(json.dumps(base,indent=2,ensure_ascii=False))
checks=[]
for path,h in base.items():
 p=P/path;actual=sha(p) if p.exists() else 'MISSING';checks.append(dict(scope='historical_baseline',path=path,expected=h,actual=actual,status='MATCH' if actual==h else 'MISMATCH'))
manifest_files=[P/'freeze_manifest.tsv',P/'results/phase1/20261124T163650_766935/output_manifest.tsv',P/'phase2/runs/20261124T165751_779695/output_manifest.tsv',P/'benv_extension/SHA256_MANIFEST.tsv']+[P/f'manuscript/{s}/SHA256_MANIFEST.tsv' for s in ['Building_and_Environment_V2','Building_and_Environment_V3_Introduction','Building_and_Environment_V4_Discussion']]
for m in manifest_files:
 if not m.exists():
  checks.append(dict(scope=str(m.relative_to(P)),path='',expected='',actual='MANIFEST_MISSING',status='MISSING'));continue
 for r in csv.DictReader(m.open(),delimiter='\t'):
  path=r.get('path',r.get('file',r.get('relative_path','')));h=r.get('sha256',r.get('SHA256',''))
  if not path or not h:raise ValueError((str(m),r))
  opts=[P/path,m.parent/path];p=next((p for p in opts if p.exists()),opts[0]);a=sha(p) if p.is_file() else 'MISSING'
  checks.append(dict(scope=str(m.relative_to(P)),path=path,expected=h,actual=a,status='MATCH' if a==h else 'MISMATCH'))
write(checks,V/'evidence/HISTORICAL_HASH_AUDIT.tsv')
print('hashes',len(checks),'mismatches',sum(r['status']!='MATCH' for r in checks));assert all(r['status']=='MATCH' for r in checks)
# MinerU CLI was attempted twice: legacy flags rejected; current CLI requires an unavailable local server.
(V/'evidence/PDF_EXTRACTION_NOTE.md').write_text('MinerU was attempted first. Installed CLI rejects legacy -p syntax; current parse command reports local server is not running. No PDF content was returned. Fallback: PyMuPDF text extraction and page rendering of the born-digital nine-page supplement. No scientific statistic is recomputed.\n')
src=V2/'BENV_V2_Supplementary_Figures.pdf';d=fitz.open(src)
(V/'evidence/EXISTING_SUPPLEMENTARY_FIGURES.md').write_text('\n\n'.join(f'## Page {i+1}\n'+p.get_text() for i,p in enumerate(d)))
for i,page in enumerate(d):page.get_pixmap(matrix=fitz.Matrix(1,1)).save(V/f'qa/input_supp_{i+1:02d}.png')
(V/'evidence/input_supp_pages.json').write_text(json.dumps({'pages':len(d),'source':str(src),'sha256':sha(src)}))
print('supplementary pages',len(d))
