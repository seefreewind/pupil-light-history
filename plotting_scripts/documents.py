from figures import *
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from copy import deepcopy
from docx.table import Table
from docx.text.paragraph import Paragraph
import re
V4=P/'manuscript/Building_and_Environment_V4_Discussion';SRC=V4/'BENV_V4_Discussion_Revised_Manuscript.docx'
AI='All panels were scripted from archived data with Matplotlib 3.11.0 and ChatGPT/Codex-assisted code (OpenAI; service build unavailable), without generative scientific imagery.'
captions=[
'Figure 1. Study design, temporal exposure representation and participant-held-out validation. (a) The source cohort contains 83 adults aged 18–87 years and 16,481 Field observations. Current light and pupil are jointly valid at 10,082 points (61.2% of Field); 6,399 fail at least one current-data requirement. Complete preceding light history is available at 9,338 current-valid points (56.7% of Field), with 744 current-valid points lacking complete history. The principal directional subset comprises 57 people and 87 within-person pairs, drawn from the primary evaluation set. (b) The six past exposure samples at nominal t−60 through t−10 s exclude current exposure at t=0; the current pupil is the outcome. For mEDI E in lx, G6 = mean[log10(Epast)], Q6 = log10[mean(Epast)] and D6 = log10(Ecurrent) − G6. Past pupil diameter is not an input. (c) One outer fold is illustrated: transformations, spline supports, standardisation and model coefficients use training participants only. Test identities rotate across the original ten folds; all records from a person share one test fold. This is internal participant-held-out validation. Eligibility and the primary comparison were prespecified. '+AI,
'Figure 2. Participant-held-out prediction performance and paired improvements from recent light history. All panels use the same 83 participants and 9,338 observations. (a) Participant-equal mean absolute error (MAE, mm) for prespecified M0 (age and current mEDI), MH (age and arithmetic historical mean) and M1 (M0 plus D6), followed by post hoc MHgeo (geometric historical mean), M1arith (M0 plus arithmetic-history contrast) and the public age-corrected bounded current-mEDI baseline. Bars are archived 95% conditional participant-bootstrap intervals from 5,000 whole-person resamples of fixed out-of-fold predictions. The sole primary comparison remains M0−M1: 0.129 mm (0.109, 0.150). (b) Paired MAE differences; positive values indicate lower error in the second named model. The hollow point repeats the original primary estimate with the distinct 1,000-refit percentile interval (0.104, 0.147); dashed lines distinguish refitting from conditional uncertainty. The 0.126 mm refit replicate mean is not a replacement primary estimate or the centre of a symmetric interval. (c) Saved individual MAE(M0)−MAE(M1), ordered across participants: 77 positive, zero unchanged and six negative. Relative reduction in participant-equal MAE is 20.24%, not a clinical-benefit rate. Model differences are assessed with paired intervals. '+AI,
'Figure 3. Direction-dependent pupil prediction errors at similar current melanopic illuminance. The original 60-second matched set includes 57 participants and 87 within-person pairs, with |D6| ≥ 0.30 and absolute current log10(mEDI) distance ≤ 0.10. (a) Actual brightening and dimming endpoint mEDI (lx), on logarithmic axes. The solid line is equal exposure; dashed caliper bounds correspond to a ratio of approximately 1.259 and its reciprocal. Median absolute log10 distance is 0.050 (IQR 0.030–0.073); matching is approximate. (b) Orange circles and blue squares show brightening and dimming signed errors: observed minus predicted diameter (mm). Positive values indicate underprediction; negative values indicate overprediction. (c) Participant-equal within-person brightening-minus-dimming signed error. All bars are archived paired 95% conditional participant-bootstrap intervals. The near-zero M1 gap (−0.037 mm, interval crossing zero) coexists with positive dimming error (+0.193 mm, interval 0.063–0.316); complete bias removal is not supported. M0, MH and M1 are original models; MHgeo and M1arith are post hoc representation controls. All include age; M0 uses current mEDI, MH arithmetic history, M1 current plus D6, MHgeo geometric history and M1arith current plus arithmetic-history contrast. Direction denotes current log10(mEDI) relative to its preceding six-sample log mean, not building-space transitions or necessarily monotonic change. '+AI,
'Figure 4. Paired predictive gains from temporal context and differences between photopic and melanopic metrics. All six models share 83 participants, 9,338 observations, original outer folds, age adjustment, corresponding basis structure and participant-equal MAE. Green circles show within-metric history gains: current-only minus current-plus-history error for photopic P0−P1 and mEDI M0−M1. Blue squares show between-metric differences: photopic minus mEDI error for current exposure (P0−M0), geometric historical mean (PH−MHgeo) and current-plus-history contrast (P1−M1). Positive values favour the second model. Points, numerical labels and bars are archived paired estimates and 95% conditional participant-bootstrap intervals (5,000 resamples of fixed predictions); all comparisons use the same horizontal scale. The six-model metric comparison is post hoc; the mEDI M0−M1 row reuses the prespecified sole primary contrast. No interval for a difference between temporal gains and spectral differences is estimated or implied. These results concern pupil diameter in this cohort. '+AI,
'Figure 5. Evaluation coverage and prediction performance with a history-dependent fallback strategy. (a) All 16,481 Field records are the denominator: 9,338 have complete history and valid current light/pupil (56.7%), 744 have valid current data but incomplete history (4.5%), and 6,399 lack current light or pupil data (38.8%). Current-valid evaluation coverage is 61.2%. (b) On identical 10,082 current-valid points from 83 people, strategy S always uses a static age-plus-current-light model trained on all current-valid training points. Strategy H uses the age-plus-current-light-and-D6 model trained on complete-history training points when history is available, otherwise the identical static prediction. Participant-equal MAEs are 0.665 and 0.543 mm; paired S−H is 0.122 mm (0.104, 0.141), with 78 people improving. (c) Complete-history points (9,338) have S/H MAEs of 0.642/0.508 mm and paired gain 0.133 mm (0.112, 0.154). At the 744 incomplete-history points, both strategies have MAE 1.063 mm and identical rowwise predictions by definition; a zero strategy difference does not remove prediction uncertainty. Bars are archived 95% conditional participant-bootstrap intervals. This post hoc analysis evaluates coverage conditional on available outcomes, not independently validated deployment availability. Subset errors are not causal effects of missing history. Saturated unknown light intensities are not imputed. '+AI]
titles=['Participant-held-out performance of prespecified and supplementary prediction models.','Direction-specific signed prediction errors in within-person matched exposure episodes.','Matched evaluation of photopic and melanopic exposure representations on identical observations.']
notes=[
'All models include age. Participant-equal MAE uses the same 83 participants and 9,338 observations and original outer folds. Intervals are 95% conditional participant-bootstrap intervals from 5,000 whole-person resamples of saved out-of-fold predictions. M0−M1 is the sole prespecified primary comparison. MHgeo and M1arith are post hoc representation controls. The post hoc public bounded baseline retains source-author participant-by-light-bin median fitting units; this differs from the participant-weighted rowwise Ridge objective of the spline models. Its coefficients are estimated using outer-training participants only; it is not an external validation.',
'57 participants; 87 within-person pairs; |D6| ≥ 0.30; current log10(mEDI) caliper ≤ 0.10. Errors are observed minus predicted diameter in mm. Positive signed bias indicates underprediction. Errors are first averaged within direction and participant, then equally across contributing participants. All intervals are paired 95% conditional participant-bootstrap intervals from the saved predictions. Both direction-specific error and brightening-minus-dimming difference are signed quantities, not MAE. M0, MH and M1 are original models; MHgeo and M1arith are post hoc controls. The M1 dimming mean remains positive.',
'All rows use identical 83 participants, 9,338 observations and original participant-held-out folds. Part A differences are photopic minus melanopic MAE: positive values favour the mEDI model. Part B differences are current-only minus current-plus-history MAE: positive values favour adding history. Intervals are paired 95% conditional participant-bootstrap intervals from 5,000 fixed-prediction resamples. The metric comparison is post hoc; the mEDI history gain repeats the sole prespecified primary contrast. All models include age. PH and MHgeo use geometric historical means.']
def build_data():
 a=load(A/'A_results.tsv','Table 1');g=load(A/'B2_results.tsv','Table 1');b=load(R/'BOUNDED_COMPARISON_SUMMARY.tsv','Table 1');dire=load(E/'D_direction_mm_all.tsv','Table 2');m=load(E/'B_metric_summary.tsv','Table 3')
 rows=[select(a,'MAE_M0'),select(a,'MAE_MH'),select(a,'MAE_M1'),select(g,'MAE_MH_geo'),select(g,'MAE_M1_arith'),select(b,'Bounded')]
 definitions=['Current mEDI','Arithmetic historical mean','Current mEDI + geometric-history contrast','Geometric historical mean','Current mEDI + arithmetic-history contrast','Current mEDI']
 t1=[['Model','Light exposure input','MAE (mm)','95% conditional interval (mm)','Analysis status']]
 for i,(name,r) in enumerate(zip(['M0','MH','M1','MHgeo','M1arith','Public bounded'],rows)):t1.append([name,definitions[i],fmt(r.estimate),f'({fmt(r.lower95)}, {fmt(r.upper95)})','Prespecified' if i<3 else 'Post hoc'])
 z=dire[dire.spec.eq('60s_D0.30_cal0.10')];t2=[['Model','Brightening bias, mm (95% conditional interval)','Dimming bias, mm (95% conditional interval)','Brightening minus dimming, mm (95% conditional interval)']]
 for name,label in zip(models,labels):t2.append([label]+[ci(z[z.model.eq(name)&z.direction.eq(side)].iloc[0]) for side in ['bright','dark','gap']])
 t3=[['Part A: Exposure representation','Photopic MAE (mm)','Melanopic MAE (mm)','Paired difference (mm)','95% conditional interval (mm)']]
 trip=[('Current only','P0','M0_joint','P0_minus_M0_joint'),('Geometric historical mean','PH','MH_joint','PH_minus_MH_joint'),('Current plus history contrast','P1','M1_joint','P1_minus_M1_joint')]
 for j,(label,p,mm,d) in enumerate(trip):
  r=select(m,d);n=4 if j==0 else 3;t3.append([label,fmt(select(m,p).estimate),fmt(select(m,mm).estimate),fmt(r.estimate,n),f'({fmt(r.lower95,n)}, {fmt(r.upper95,n)})'])
 t3.append(['Part B: Within-metric history gains','Paired MAE reduction (mm)','','95% conditional interval (mm)',''])
 for label,key in [('Photopic: current only vs current + history','P0_minus_P1'),('mEDI: current only vs current + history','M0_joint_minus_M1_joint')]:
  r=select(m,key);t3.append([label,fmt(r.estimate),'',f'({fmt(r.lower95)}, {fmt(r.upper95)})',''])
 # Full-precision editable workbook rows; no differences are recomputed.
 items=[]
 items.append(dict(name='Table1_Models',title=titles[0],unit='mm',uncertainty=notes[0],stage='Prespecified M0/MH/M1; other models post hoc',source='A_results.tsv; B2_results.tsv; BOUNDED_COMPARISON_SUMMARY.tsv',columns=['Model','Light exposure input','MAE_mm','lower95_mm','upper95_mm','Analysis status','participants','observations'],rows=[[t1[i+1][0],definitions[i],float(r.estimate),float(r.lower95),float(r.upper95),t1[i+1][4],83,9338] for i,r in enumerate(rows)]))
 items.append(dict(name='Table2_Direction',title=titles[1],unit='mm; signed observed minus predicted',uncertainty=notes[1],stage='Original matched set; post hoc representation controls',source='benv_extension/results/D_direction_mm_all.tsv',columns=['Model','Brightening','Brightening_lower95','Brightening_upper95','Dimming','Dimming_lower95','Dimming_upper95','Brightening_minus_dimming','Gap_lower95','Gap_upper95','participants','pairs'],rows=[[label]+[float(z[z.model.eq(name)&z.direction.eq(side)].iloc[0][col]) for side in ['bright','dark','gap'] for col in ['estimate','lower95','upper95']]+[57,87] for name,label in zip(models,labels)]))
 rr=[]
 for label,p,mm,d in trip:
  r=select(m,d);rr.append(['A',label,float(select(m,p).estimate),float(select(m,mm).estimate),float(r.estimate),float(r.lower95),float(r.upper95),83,9338,'Photopic minus melanopic MAE'])
 for label,key in [('Photopic history gain','P0_minus_P1'),('mEDI history gain','M0_joint_minus_M1_joint')]:
  r=select(m,key);rr.append(['B',label,None,None,float(r.estimate),float(r.lower95),float(r.upper95),83,9338,'Current only minus current + history MAE'])
 items.append(dict(name='Table3_Metrics',title=titles[2],unit='mm',uncertainty=notes[2],stage='Post hoc common-point metric comparison; primary contrast reused',source='benv_extension/results/B_metric_summary.tsv',columns=['Part','Representation_or_comparison','Photopic_MAE_mm','Melanopic_MAE_mm','Paired_difference_mm','lower95_mm','upper95_mm','participants','observations','Sign_definition'],rows=rr))
 (V/'figure_source_data/main_workbook_data.json').write_text(json.dumps(items,indent=2))
 pd.DataFrame(provenance).to_csv(V/'TABLE_DATA_PROVENANCE.tsv',sep='\t',index=False)
 return [t1,t2,t3]
def style_doc(d):
 for name in ['Title']:
  d.styles[name].font.color.rgb=RGBColor(0,0,0)
  for el in list(d.styles[name].element.xpath('.//w:pBdr')):el.getparent().remove(el)
 for sec in d.sections:sec.left_margin=Inches(.55);sec.right_margin=Inches(.55);sec.top_margin=Inches(.6);sec.bottom_margin=Inches(.6)
 # Keep source body text style, only use readable local styles for new materials.
 return d
def table_format(t,widths,part3=False):
 t.autofit=False
 for i,w in enumerate(widths):
  t.columns[i].width=Inches(w)
  for cell in t.columns[i].cells:cell.width=Inches(w)
 pr=t._tbl.tblPr
 old=pr.find(qn('w:tblBorders'))
 if old is not None:pr.remove(old)
 borders=OxmlElement('w:tblBorders')
 for edge in ['top','bottom','left','right','insideH','insideV']:
  b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single' if edge in ['top','bottom'] else 'nil');b.set(qn('w:sz'),'6');borders.append(b)
 pr.append(borders)
 for ri,row in enumerate(t.rows):
  trpr=row._tr.get_or_add_trPr();el=OxmlElement('w:cantSplit');trpr.append(el)
  if ri==0:
   el=OxmlElement('w:tblHeader');trpr.append(el)
  for ci_,cell in enumerate(row.cells):
   tcpr=cell._tc.get_or_add_tcPr();shd=tcpr.find(qn('w:shd'))
   if shd is not None:tcpr.remove(shd)
   for p in cell.paragraphs:
    p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(5);p.paragraph_format.space_before=Pt(5);p.paragraph_format.line_spacing=1.05
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if ci_<2 or ri==0 else WD_ALIGN_PARAGRAPH.RIGHT
    for run in p.runs:run.font.name='Arial';run.font.size=Pt(9);run.bold=(ri==0 or (part3 and ri==4))
   if ri==0 or (part3 and ri==4):
    bd=OxmlElement('w:tcBorders');bt=OxmlElement('w:bottom');bt.set(qn('w:val'),'single');bt.set(qn('w:sz'),'4');bd.append(bt);tcpr.append(bd)
 if part3:
  for ri in [4,5,6]:t.cell(ri,1).merge(t.cell(ri,2));t.cell(ri,3).merge(t.cell(ri,4))
def make_table(d,data,i):
 t=d.add_table(rows=len(data),cols=len(data[0]))
 for r,vals in zip(t.rows,data):
  for c,x in zip(r.cells,vals):c.text=x
 table_format(t,[[.75,2.5,.65,1.7,1.5],[.75,2.1,2.1,2.15],[2.15,1.0,1.0,1.15,1.8]][i],i==2);return t
def sync_markdown(d,names):
 txt=[];figid=0;tableid=0
 def mdtable(rows):
  return '\n'.join(['| '+' | '.join(rows[0])+' |','| '+' | '.join(['---']*len(rows[0]))+' |']+['| '+' | '.join(r)+' |' for r in rows[1:]])
 for el in d.element.body.iterchildren():
  if el.tag==qn('w:p'):
   pp=Paragraph(el,d)
   if pp._p.xpath('.//w:drawing'):
    txt.append(f'![Figure {figid+1}]({V}/figures/{names[figid]}.png)');figid+=1
   if pp.text:
    st=pp.style.name;prefix='# ' if st=='Title' else '## ' if st=='Heading 1' else '### ' if st=='Heading 2' else '';txt.append(prefix+pp.text)
  elif el.tag==qn('w:tbl'):
   t=Table(el,d);rows=[[c.text.replace('\n',' / ') for c in row.cells] for row in t.rows]
   if tableid==2:
    txt.append('**Part A. Between-metric comparison**');txt.append(mdtable(rows[:4]))
    txt.append('**Part B. Within-metric history gains**');txt.append(mdtable([['Comparison','Paired MAE reduction (mm)','95% conditional interval (mm)']]+[[r[0],r[1].strip(' /'),r[3].strip(' /')] for r in rows[5:]]))
   else:txt.append(mdtable(rows))
   tableid+=1
 (V/'BENV_V5_Figures_Tables_Revised_Manuscript.md').write_text('\n\n'.join(txt)+'\n')
def main():
 tables=build_data();d=Document(SRC);style_doc(d);changes=[]
 def change(idx,new,kind):
  p=d.paragraphs[idx];old=p.text;p.text=new;changes.append(dict(Paragraph_index=idx,Change_type=kind,Original_sentence=old,Revised_sentence=new,Reason='Figure/table presentation only; scientific results unchanged'))
 for idx,cap in zip([48,56,65,73,81],captions):change(idx,cap,'Figure caption')
 for i,(titleidx,noteidx) in enumerate([(52,54),(61,63),(69,71)]):change(titleidx,f'Table {i+1}. '+titles[i],'Table title');change(noteidx,notes[i],'Table note')
 # Necessary consistency change: S4 no longer regenerates the conditional bootstrap histogram.
 old=d.paragraphs[76].text
 change(76,old.replace('Supplementary Figure S4 shows both uncertainty distributions', 'Supplementary Figure S4 shows the archived refit distribution and distinguishes the fixed-prediction and refitting intervals'),'Results cross-reference sentence')
 # Introduction, Methods, Discussion and reference sentences remain unchanged.
 for i,t in enumerate(list(d.tables)):
  new=make_table(d,tables[i],i);t._tbl.addprevious(new._tbl);t._tbl.getparent().remove(t._tbl)
 names=['Figure_01_Study_Design','Figure_02_Primary_Performance','Figure_03_Directional_Errors','Figure_04_Temporal_Spectral_Comparison','Figure_05_Coverage_Fallback']
 for i,shape in enumerate(d.inline_shapes):
  rid=shape._inline.graphic.graphicData.pic.blipFill.blip.embed;d.part.related_parts[rid]._blob=(V/'figures'/f'{names[i]}.png').read_bytes();shape.width=Inches(7.1);shape.height=Inches(7.1*plt.imread(V/'qa'/f'{names[i]}_preview.png').shape[0]/plt.imread(V/'qa'/f'{names[i]}_preview.png').shape[1])
  p=Paragraph(shape._inline.getparent().getparent().getparent(),d);p.paragraph_format.page_break_before=False;p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(2)
 for idx in [52,61,69]:d.paragraphs[idx].paragraph_format.page_break_before=False;d.paragraphs[idx].paragraph_format.keep_with_next=True
 for idx in [48,56,65,73,81]:
  pp=d.paragraphs[idx];pp.paragraph_format.keep_with_next=False;pp.paragraph_format.keep_together=True;pp.paragraph_format.space_before=Pt(4);pp.paragraph_format.line_spacing=1.02
  for rr in pp.runs:rr.font.size=Pt(9);rr.bold=False
 out=V/'BENV_V5_Figures_Tables_Revised_Manuscript.docx';d.save(out)
 td=style_doc(Document());td.add_heading('Main tables',0)
 for i,t in enumerate(tables):
  if i:td.add_page_break()
  pp=td.add_paragraph(f'Table {i+1}. '+titles[i]);pp.paragraph_format.keep_with_next=True;make_table(td,t,i);pp=td.add_paragraph(notes[i]);pp.paragraph_format.keep_together=True
  for rr in pp.runs:rr.font.size=Pt(9);rr.bold=False
 td.save(V/'BENV_V5_Main_Tables.docx')
 ld=style_doc(Document());ld.add_heading('Figure legends',0)
 for i,c in enumerate(captions):
  if i:ld.add_page_break()
  ld.add_paragraph(c)
 ld.save(V/'BENV_V5_Figure_Legends.docx')
 pd.DataFrame(changes).to_csv(V/'MANUSCRIPT_CHANGELOG.tsv',sep='\t',index=False)
 sync_markdown(d,names)
 (V/'figure_source_data/captions_and_table_notes.json').write_text(json.dumps(dict(captions=captions,titles=titles,notes=notes),indent=2))
 # Paragraph-level content preservation, excluding the authorised eleven presentation paragraphs.
 source=Document(SRC);dest=Document(out);allowed={48,56,65,73,81,52,54,61,63,69,71,76};checks=[]
 for i,(p,q) in enumerate(zip(source.paragraphs,dest.paragraphs)):
  checks.append(dict(paragraph=i,style=p.style.name,allowed_edit=i in allowed,text_unchanged=p.text==q.text,status='AUTHORISED_PRESENTATION_EDIT' if i in allowed else 'PRESERVED' if p.text==q.text else 'UNEXPECTED_CHANGE'))
 assert len(source.paragraphs)==len(dest.paragraphs)
 assert all(r['status']!='UNEXPECTED_CHANGE' for r in checks)
 pd.DataFrame(checks).to_csv(V/'qa/CONTENT_PROTECTION.tsv',sep='\t',index=False)
 print('DOCX updated; 11 presentation paragraphs and one Results cross-reference sentence changed; other text preserved.')
if __name__=='__main__':main()
