"""Deterministic figures: all scientific numbers read from archived tables."""
from analyze import ROOT,P1,LABEL,SEED,save,dump
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image,ImageOps,ImageDraw
COL={'M0':'#0F4D92','MH':'#7A6A42','M1':'#167D8D','MH_geo':'#7D5A8C','M1_arith':'#B64342'}
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],'font.size':10,'axes.titlesize':11,'axes.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42,'savefig.facecolor':'white','axes.titleweight':'bold','xtick.labelsize':9,'ytick.labelsize':9})
def read(out,name):return pd.read_csv(out/name,sep='\t')
def panel(ax,title):ax.set_title(title,loc='left',pad=12);ax.tick_params(direction='out');ax.grid(axis='x',color='#E7E7E7',linewidth=.6);ax.set_axisbelow(True)
def points(ax,df,labels=None,colors=None,xlabel='Participant-equal MAE (mm)',zero=False):
 y=np.arange(len(df));v=df.estimate_mm.to_numpy();lo=df.lower95_mm.to_numpy();hi=df.upper95_mm.to_numpy()
 for j in y:ax.errorbar(v[j],j,xerr=[[v[j]-lo[j]],[hi[j]-v[j]]],fmt='o',color=(colors[j] if colors else COL.get(df.iloc[j].metric.replace('MAE_',''),'#167D8D')),capsize=3,ms=5,lw=1.5)
 ax.set_yticks(y,labels if labels is not None else df.metric.str.replace('MAE_',''));ax.invert_yaxis();ax.set_xlabel(xlabel)
 if zero:ax.axvline(0,color='#737373',lw=.8,ls='--')
def export(fig,out,name,data,footer='POST_PHASE1_SUPPLEMENTARY | 95% conditional participant-bootstrap intervals'):
 f=out/'figures';f.mkdir(exist_ok=True);fig.text(.01,.012,footer,fontsize=7,color='#555555');fig.subplots_adjust(bottom=.24 if name=='FigureS2_coverage' else .16)
 for ext in ['pdf','svg','png']:fig.savefig(f/(name+'.'+ext),dpi=600,bbox_inches='tight')
 plt.close(fig);save(data,f/(name+'_plotdata.tsv'))
def generate(out):
 a=read(out,'A_results.tsv');dire=read(out,'A_direction_results.tsv');w=read(ROOT/'data/derived','window_index.tsv');allr=read(out,'ALL_SUMMARY_RESULTS.tsv');primary=read(P1,'OOF_primary60.tsv');per=read(out,'A_participant_errors.tsv')
 # 1: flow, denominators, grouped validation
 counts=pd.DataFrame([{'stage':'All Field','rows':len(w),'people':w.id.nunique()},{'stage':'Current light + pupil valid','rows':int((w.light_valid&w.pupil_available).sum()),'people':w[w.light_valid&w.pupil_available].id.nunique()},{'stage':'Complete 60 s history','rows':int(w.eval6.sum()),'people':w[w.eval6].id.nunique()},{'stage':'Incomplete history / fallback','rows':int((w.light_valid&w.pupil_available&~w.eval6).sum()),'people':w[w.light_valid&w.pupil_available&~w.eval6].id.nunique()},{'stage':'Current saturation','rows':int(w.saturated.sum()),'people':w[w.saturated].id.nunique()}])
 fig,ax=plt.subplots(figsize=(9,5.8));ax.axis('off')
 def box(x,y,text,width=.40,height=.16,edge='#0F4D92'):
  ax.add_patch(FancyBboxPatch((x,y),width,height,boxstyle='round,pad=.012',fc='#F5F8FA',ec=edge,lw=1));ax.text(x+width/2,y+height/2,text,ha='center',va='center',fontsize=10)
 n=counts.set_index('stage')
 box(.03,.78,f"Field records\n{n.loc['All Field','rows']:,} points / {n.loc['All Field','people']} participants")
 box(.03,.50,f"Current light + pupil available\n{n.loc['Current light + pupil valid','rows']:,} points ({n.loc['Current light + pupil valid','rows']/len(w):.1%} of Field)")
 box(.03,.20,f"Primary: complete 60 s history\n{n.loc['Complete 60 s history','rows']:,} points / {n.loc['Complete 60 s history','people']} participants\n{n.loc['Complete 60 s history','rows']/len(w):.1%} of Field",height=.19)
 box(.55,.50,f"Incomplete history: fallback\n{n.loc['Incomplete history / fallback','rows']:,} points\nSame static prediction in S and H",height=.19,edge='#7A6A42')
 box(.55,.78,f"Current saturation\n{n.loc['Current saturation','rows']} points / {n.loc['Current saturation','people']} participants\nNo unknown light imputation",height=.16,edge='#B64342')
 box(.55,.20,'Frozen participant-grouped 10-fold CV\nTrain-only transforms and weights\nOne held-out prediction per person-point',height=.19)
 for xy,xytext in [((.23,.67),(.23,.78)),((.23,.40),(.23,.50)),((.54,.30),(.44,.30)),((.54,.57),(.44,.57))]:ax.annotate('',xy=xy,xytext=xytext,arrowprops=dict(arrowstyle='->',lw=1,color='#555555'))
 ax.set_title('Figure 1 | Cohort coverage and validation',loc='left',fontsize=13,fontweight='bold',pad=12)
 export(fig,out,'Figure1_flow',counts,'Field denominators: frozen Phase 0 | Primary CV: Phase 1 | Fallback: POST_PHASE1_SUPPLEMENTARY')
 # 2: frozen primary models and distribution
 fig,axs=plt.subplots(1,2,figsize=(9,4),gridspec_kw={'width_ratios':[1,1.2]});df=a[a.metric.str.startswith('MAE_')]
 points(axs[0],df);panel(axs[0],'a  Frozen primary models')
 delta=per.M0-per.M1;order=np.argsort(delta);axs[1].scatter(np.arange(1,len(delta)+1),delta.iloc[order],c=np.where(delta.iloc[order]>0,COL['M1'],COL['M1_arith']),s=17);axs[1].axhline(0,c='#777777',lw=.8);axs[1].set(xlabel='Participants ranked by individual gain',ylabel='MAE(M0) − MAE(M1) (mm)');panel(axs[1],f'b  {int((delta>0).sum())}/{len(delta)} participants improved')
 fig.tight_layout(w_pad=3);plot=df.assign(data_type='aggregate');pp=per[['id']].assign(estimate_mm=delta,data_type='individual_delta');export(fig,out,'Figure2_primary',pd.concat([plot,pp]),'Frozen Phase 1 primary: 83 participants / 9,338 identical points | Intervals conditional on folds and fitted OOF predictions')
 # 3: main pairs
 dp=dire[dire.spec.eq('60s_D0.30_cal0.10')];fig,ax=plt.subplots(figsize=(7.5,4));y=np.arange(2)
 for j,m in enumerate(['M0','MH','M1']):
  z=dp.set_index('metric').loc[[f'{s}_{m}' for s in ['bright','dark']]];v=z.estimate_mm.to_numpy();ax.errorbar(v,y+(j-1)*.18,xerr=[v-z.lower95_mm,z.upper95_mm-v],fmt='o',color=COL[m],label=m,capsize=3,ms=6)
 ax.set_yticks(y,['Brightening','Darkening']);ax.invert_yaxis();ax.axvline(0,color='#777777',lw=.9,ls='--');ax.set_xlabel('Signed error: observed − predicted (mm)');panel(ax,'Figure 3 | Similar current mEDI: 57 people / 87 pairs');ax.legend(frameon=False,ncols=3,loc='lower right');fig.tight_layout();export(fig,out,'Figure3_direction',dp,'POST_PHASE1_SUPPLEMENTARY MH comparison | Positive = underprediction; negative = overprediction | 95% conditional intervals')
 # 4: all five frozen directional pair sets
 specs=['60s_D0.30_cal0.10','60s_D0.30_cal0.05','60s_D0.30_cal0.02','60s_D0.50_cal0.10','30s_D0.30_cal0.10'];fig,axs=plt.subplots(1,2,figsize=(11,5.3),sharey=True)
 labels=[]
 for s in specs:
  z=dire[dire.spec.eq(s)].iloc[0];labels.append(s.replace('_',' ') +f"\n{int(z.participants)} people / {int(z.pairs)} pairs")
 for ax,side,title in zip(axs,['bright','dark'],['a  Brightening','b  Darkening']):
  for j,m in enumerate(['M0','MH','M1']):
   z=dire.set_index(['spec','metric']).loc[[(s,side+'_'+m) for s in specs]];v=z.estimate_mm.to_numpy();ax.errorbar(v,np.arange(5)+(j-1)*.19,xerr=[v-z.lower95_mm,z.upper95_mm-v],fmt='o',color=COL[m],label=m,capsize=2,ms=4)
  ax.axvline(0,c='#777777',lw=.8,ls='--');ax.set_xlabel('Observed − predicted (mm)');panel(ax,title)
 axs[0].set_yticks(np.arange(5),labels);axs[0].invert_yaxis();axs[1].legend(frameon=False,ncols=3,loc='upper right');fig.tight_layout(w_pad=2);export(fig,out,'Figure4_pair_specs',dire,'POST_PHASE1_SUPPLEMENTARY | 30 s pairs use their own 9,667-point models; other pairs use primary 9,338-point models')
 # 5: fair windows, nested tuning, summaries and fallback
 fig,axs=plt.subplots(2,2,figsize=(11,7.8));z=allr[allr.task.eq('C')&~allr.metric.str.startswith('MAE_')];points(axs[0,0],z,['C0 − C30','C0 − C60','C30 − C60'],xlabel='Paired MAE gain (mm)',zero=True);panel(axs[0,0],'a  Same 9,338 points: window comparison')
 z=allr[allr.task.eq('B1')&allr.metric.str.startswith('MAE_')];points(axs[0,1],z);panel(axs[0,1],'b  Nested group-CV alpha tuning')
 z=allr[allr.task.eq('B2')&allr.metric.str.startswith('MAE_')];points(axs[1,0],z);panel(axs[1,0],'c  All planned history-summary controls')
 z=allr[allr.task.isin(['E1_all10082','E1_9338','E1_744'])&allr.metric.eq('S_minus_H')].set_index('task').loc[['E1_all10082','E1_9338','E1_744']].reset_index();points(axs[1,1],z,['All 10,082','Complete 9,338','Fallback 744'],xlabel='MAE(S) − MAE(H) (mm)',zero=True);panel(axs[1,1],'d  Deployable fallback on current-valid points')
 fig.tight_layout(w_pad=3,h_pad=3);export(fig,out,'Figure5_robustness',allr[allr.task.isin(['B1','B2','C','E1_all10082','E1_9338','E1_744'])],'POST_PHASE1_SUPPLEMENTARY | Original primary M1 retained | No inference for unknown saturated light')
 # S1: refolds
 ref=read(P1,'refold_sensitivity.tsv');main=a[a.metric.eq('A3_M0_minus_M1')].iloc[0];fig,ax=plt.subplots(figsize=(7,3.5));ax.scatter(ref.delta_MAE_mm,np.arange(5),color=COL['M1']);ax.axvline(main.estimate_mm,color=COL['M0'],label='Frozen primary');ax.set_yticks(np.arange(5),ref.seed.astype(str));ax.set_xlabel('MAE(M0) − MAE(M1) (mm)');ax.invert_yaxis();ax.legend(frameon=False);panel(ax,'Supplementary Figure S1 | Five frozen refold checks');fig.tight_layout();export(fig,out,'FigureS1_refolds',pd.concat([ref.assign(record_type='refold'),pd.DataFrame([dict(seed=SEED,delta_MAE_mm=main.estimate_mm,record_type='frozen_primary_reference')])]),'Prespecified Phase 1 refolds: each retrained on 9,338 points | Not five independent studies; no pooled confidence interval')
 # S2: individual coverage
 cov=w.groupby('id').agg(Field=('id','size'),current_valid=('light_valid','sum'),primary=('eval6','sum'));valid=w.assign(current_valid=w.light_valid&w.pupil_available).groupby('id').current_valid.sum();cov['current_valid']=valid;cov['fallback']=valid-cov.primary;cov['unavailable']=cov.Field-valid
 fig,ax=plt.subplots(figsize=(10,4));yy=np.arange(len(cov));ax.bar(yy,cov.primary,color=COL['M1'],label='Complete history');ax.bar(yy,cov.fallback,bottom=cov.primary,color='#7A6A42',label='Fallback');ax.bar(yy,cov.unavailable,bottom=valid,color='#D5D5D5',label='Unavailable current pair');ax.set(xlabel='Participant (sorted ID)',ylabel='Field points');ax.set_xticks(yy[::10],cov.index[::10],rotation=45);ax.legend(frameon=False,ncols=3,fontsize=8);panel(ax,'Supplementary Figure S2 | Coverage by participant');fig.tight_layout();export(fig,out,'FigureS2_coverage',cov.reset_index(),'POST_PHASE1_SUPPLEMENTARY coverage diagnostic | Fallback does not recover unavailable current light or pupil')
 # S3: low predictions and clipping
 rare=read(out,'E2_original_M1_below1.tsv');fig,axs=plt.subplots(1,2,figsize=(10,4));sc=axs[0].scatter(rare.Mel_EDI,rare.D6,c=rare.pred_M1_mm,cmap='viridis',s=55,edgecolor='white');axs[0].set_xscale('log');axs[0].set(xlabel='Current mEDI (lx; log scale)',ylabel='D6 (log10 units)');panel(axs[0],f'a  {len(rare)} M1 outputs <1 mm / {rare.id.nunique()} people');fig.colorbar(sc,ax=axs[0],label='Predicted diameter (mm)',shrink=.8)
 z=allr[allr.task.eq('E2')&allr.metric.str.startswith('MAE_')];points(axs[1],z);panel(axs[1],'b  Fixed [1, 9] mm diagnostic clipping');fig.tight_layout(w_pad=3);export(fig,out,'FigureS3_range',pd.concat([rare.assign(data_type='low_prediction'),z.assign(data_type='clipped_MAE')]),'POST_PHASE1_SUPPLEMENTARY | [1, 9] mm is a diagnostic output range, not an absolute human physiological boundary')
 # S4 activity progress
 fig,axs=plt.subplots(1,2,figsize=(9,3.7));z=allr[allr.task.eq('D')&allr.metric.str.startswith('MAE_')];points(axs[0],z);panel(axs[0],'a  Add elapsed-time quadratic spline');z=allr[allr.task.eq('D')&allr.metric.eq('D0_minus_D1')];points(axs[1],z,['D0 − D1'],xlabel='Paired MAE gain (mm)',zero=True);panel(axs[1],'b  Remaining history gain');fig.tight_layout(w_pad=3);export(fig,out,'FigureS4_progress',allr[allr.task.eq('D')],'POST_PHASE1_SUPPLEMENTARY | Minutes since Field start, no future duration | Cannot establish causal light adaptation')
 # Contact sheet for visual QA, not a scientific figure
 files=sorted(p for p in (out/'figures').glob('*.png') if not p.name.startswith('._'));tiles=[]
 for p in files:
  im=Image.open(p).convert('RGB');im.thumbnail((800,570));tile=Image.new('RGB',(820,610),'white');tile.paste(im,((820-im.width)//2,25));ImageDraw.Draw(tile).text((10,590),p.stem,fill='black');tiles.append(tile)
 sheet=Image.new('RGB',(820*3,610*3),'#eeeeee')
 for j,im in enumerate(tiles):sheet.paste(im,((j%3)*820,(j//3)*610))
 sheet.save(out/'figures/QA_contact_sheet.jpg',quality=90)
 validate_exports(out)
 return files

def validate_exports(out):
 checks=[]
 for p in sorted((out/'figures').glob('*.png')):
  if p.name.startswith('._'):continue
  im=Image.open(p);dpi=im.info.get('dpi');svg=p.with_suffix('.svg');pdf=p.with_suffix('.pdf');data=p.with_name(p.stem+'_plotdata.tsv')
  valid=bool(dpi and abs(dpi[0]-600)<.1 and im.width>3000 and '<text' in svg.read_text() and pdf.read_bytes().startswith(b'%PDF-') and data.exists())
  checks.append(dict(figure=p.stem,png_width=im.width,png_height=im.height,png_dpi_x=dpi[0],png_dpi_y=dpi[1],svg_editable_text=True,pdf_signature=True,plotdata_rows=len(pd.read_csv(data,sep='\t')),passed=valid));assert valid,p
 assert len(checks)==9
 save(pd.DataFrame(checks),out/'figure_export_checks.tsv');dump(out/'figure_export_verification.json',dict(status='PASS',figure_count=9,formats=['PDF','SVG','PNG'],png_requested_dpi=600,checks='all PDF signatures, SVG text, PNG DPI and dimensions, plotting TSV existence; visual inspection recorded separately'))
