"""Render archived statistics only. No fitting, resampling, testing or new effect estimation."""
from pathlib import Path
import json,csv,hashlib,shutil
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
P=Path('/Volumes/硬盘2/Pupil-Light-History');V=P/'manuscript/Building_and_Environment_V5_Figures_Tables';V2=P/'manuscript/Building_and_Environment_V2';R=V2/'results';A=P/'phase2/runs/20261124T165751_779695';E=P/'benv_extension/results';H=P/'results/phase1/20261124T163650_766935'
S='#527EAB';G='#278878';Y='#D4A045';O='#D17C3B';B='#407BAA';GRAY='#BFC6CD';models=['M0','MH','M1','MH_geo','M1_arith'];labels=['M0','MH','M1','MHgeo','M1arith'];provenance=[];art=[];registry={}
plt.rcParams.update({'font.family':'Arial','font.size':8.5,'axes.labelsize':8.5,'axes.titlesize':9,'xtick.labelsize':8,'ytick.labelsize':8.5,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'lines.linewidth':1,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','legend.frameon':False,'axes.titleweight':'bold'})
def fmt(x,n=3):return f'{float(x):.{n}f}'.replace('-','−')
def ci(r,n=3):return f'{fmt(r.estimate,n)} ({fmt(r.lower95,n)}, {fmt(r.upper95,n)})'
def load(path,fig,panel='all'):
 path=Path(path);raw=pd.read_csv(path,sep='\t',dtype=str,keep_default_na=False);sha=hashlib.sha256(path.read_bytes()).hexdigest();dest=V/'figure_source_data'/path.name
 if not dest.exists():shutil.copy2(path,dest)
 registry[str(path.relative_to(P))]=sha
 for i,row in raw.iterrows():
  for col,val in row.items():
   try:
    f=float(val)
    if not np.isfinite(f):continue
   except ValueError:continue
   provenance.append(dict(Figure_or_table=fig,Panel_or_row=f'{panel}/source row {i+2}',Displayed_statistic=str(row.get('metric',row.get('model',row.get('id','design'))))+'/'+col,Source_file=str(path.relative_to(P)),Source_field=col,Full_precision_value=val,Displayed_value=fmt(f,4 if col.startswith('estimate') and abs(f)<.001 and f!=0 else 3),Analysis_status=row.get('analysis_status','Prespecified / archived'),Verification_status='EXACT_SOURCE_VALUE',Source_row=i+2,Source_sha256=sha))
 d=pd.read_csv(path,sep='\t');return d.rename(columns={'estimate_mm':'estimate','lower95_mm':'lower95','upper95_mm':'upper95'})
def select(d,key):return d.set_index('metric').loc[key]
def panel(ax,s):ax.set_title(s,loc='left',pad=10)
def zero(ax):ax.axvline(0,color='#555555',lw=.8,zorder=0)
def forest(ax,rows,ls,xlabel,colors=None,ys=None,markers=None,values=False,precision=3):
 ys=np.arange(len(rows)) if ys is None else np.array(ys)
 for j,(_,r) in enumerate(rows.iterrows()):
  c=(colors or [G]*len(rows))[j];m=(markers or ['o']*len(rows))[j]
  ax.plot([r.lower95,r.upper95],[ys[j],ys[j]],color=c,lw=1.3);ax.plot(r.estimate,ys[j],m,ms=5.3,color=c)
  if values:ax.text(1.015,ys[j],ci(r,precision),transform=ax.get_yaxis_transform(),va='center',fontsize=8)
 ax.set_yticks(ys,ls);ax.set_ylim(max(ys)+.6,min(ys)-.6);ax.set_xlabel(xlabel);ax.grid(axis='x',color='#ededed',lw=.5);ax.set_axisbelow(True)
def export(fig,name,pdf=None,main=False):
 # No tight bounding box: fixed physical size is retained for reproducible final typography.
 for ext in ['pdf','svg','png']:
  fig.savefig(V/'figures'/f'{name}.{ext}',dpi=600 if ext=='png' else None,facecolor='white')
 if main:fig.savefig(V/'figures'/f'{name}.tiff',dpi=1000,pil_kwargs={'compression':'tiff_lzw'},facecolor='white')
 fig.savefig(V/'qa'/f'{name}_preview.png',dpi=155)
 if pdf:pdf.savefig(fig)
 art.append(dict(name=name,width_inches=fig.get_figwidth(),height_inches=fig.get_figheight(),font='Arial',base_font_pt=8.5,png_dpi=600,tiff_dpi=1000 if main else '',scientific_source='Archived results; no new inference'))
 plt.close(fig)
def note(fig,text):fig.text(.06,.025,text,fontsize=8,va='bottom',linespacing=1.4)
def box(ax,xy,w,h,text,color='#F4F7F8',fs=8.3):
 x,y=xy;ax.add_patch(FancyBboxPatch(xy,w,h,boxstyle='round,pad=0.008',fc=color,ec='#8797A0',lw=.7));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs)
def arrow(ax,p,q):ax.annotate('',xy=q,xytext=p,arrowprops={'arrowstyle':'->','lw':.9,'color':'#53616B'})
def main():
 a=load(A/'A_results.tsv','Figure 2','a,b');g=load(A/'B2_results.tsv','Figure 2','a,b');bounded=load(R/'BOUNDED_COMPARISON_SUMMARY.tsv','Figure 2','a,b');rf=load(R/'REFIT_BOOTSTRAP_SUMMARY.tsv','Figure 2','b');pe=load(H/'participant_errors_primary60.tsv','Figure 2','c')
 # Figure 1: sourced design information, not simulated physiological data.
 desc=json.loads((R/'DESCRIPTIVE_SUMMARY.json').read_text());shutil.copy2(R/'DESCRIPTIVE_SUMMARY.json',V/'figure_source_data/DESCRIPTIVE_SUMMARY.json')
 fig=plt.figure(figsize=(7.45,6.7));gs=fig.add_gridspec(3,1,height_ratios=[2.05,1.05,1.35],hspace=.45,left=.055,right=.975,top=.95,bottom=.07)
 ax=fig.add_subplot(gs[0]);ax.axis('off');ax.set_xlim(-.025,1.025);ax.set_ylim(-.055,1.03);panel(ax,'(a) Observation eligibility')
 box(ax,(.00,.67),.29,.24,'83 participants, age 18–87\n16,481 Field records');box(ax,(.37,.67),.29,.24,'Current light + pupil valid\n10,082 / 16,481 (61.2%)');box(ax,(.72,.67),.27,.24,'Current light or pupil\nunavailable: 6,399',color='#F1F2F3')
 arrow(ax,(.29,.79),(.37,.79));ax.plot([.14,.14,.85],[.91,.99,.99],color='#53616B',lw=.9);arrow(ax,(.85,.99),(.85,.91));box(ax,(.37,.28),.29,.24,'Complete 60-s light history\n9,338 / 16,481 (56.7%)',color='#E8F3EF');box(ax,(.72,.28),.27,.24,'History incomplete\n744 current-valid points',color='#FAF3E4');arrow(ax,(.51,.67),(.51,.52));arrow(ax,(.59,.67),(.84,.52));box(ax,(.37,-.02),.62,.18,'Directional subset of 9,338 points: 57 participants / 87 pairs');arrow(ax,(.51,.28),(.51,.16))
 ax=fig.add_subplot(gs[1]);panel(ax,'(b) Past-only exposure window');t=np.arange(-60,1,10);ax.plot([-60,-10],[1,1],color=Y);ax.scatter(t[:-1],np.ones(6),c=Y,s=30,label='Past exposure');ax.scatter([0],[1],c=S,s=37,marker='s',label='Current exposure');ax.scatter([0],[.65],c='#333333',s=35,marker='D',label='Current pupil');ax.set_xticks(t,['t−60','t−50','t−40','t−30','t−20','t−10','t = 0']);ax.set_yticks([]);ax.set_ylim(.42,1.3);ax.set_xlim(-65,6);ax.set_xlabel('Nominal time (s); current exposure excluded from historical mean');ax.legend(loc='upper left',ncol=3,bbox_to_anchor=(.01,1.03));ax.spines['left'].set_visible(False)
 ax=fig.add_subplot(gs[2]);ax.axis('off');ax.set_xlim(-.025,1.025);panel(ax,'(c) Participant-held-out prediction: one outer fold, rotated across 10 folds')
 box(ax,(.00,.45),.25,.35,'Outer training participants\nAll their eligible records');box(ax,(.34,.45),.31,.35,'Training-only transformations\nSpline supports + standardisation\nModel fitting');box(ax,(.75,.45),.24,.35,'Held-out participants\nOut-of-fold prediction',color='#E8F3EF');arrow(ax,(.25,.62),(.34,.62));arrow(ax,(.65,.62),(.75,.62));ax.text(.5,.16,'One test fold per participant; all observations stay together.\nPast pupil diameter is never a predictor. No external cohort is implied.',ha='center',va='center',fontsize=8.5)
 export(fig,'Figure_01_Study_Design',main=True)
 # Figure 2
 rows=pd.DataFrame([select(a,'MAE_M0'),select(a,'MAE_MH'),select(a,'MAE_M1'),select(g,'MAE_MH_geo'),select(g,'MAE_M1_arith'),select(bounded,'Bounded')]);deltas=pd.DataFrame([select(a,'A3_M0_minus_M1'),select(a,'A1_M0_minus_MH'),select(a,'A2_MH_minus_M1'),select(g,'MH_geo_minus_M1'),select(bounded,'Bounded_minus_M1')])
 fig=plt.figure(figsize=(7.45,6.4));gs=fig.add_gridspec(2,2,height_ratios=[1.3,1],left=.15,right=.97,bottom=.11,top=.91,hspace=.67,wspace=.78);ax=fig.add_subplot(gs[0,0]);forest(ax,rows,['M0','MH','M1','MHgeo','M1arith','Public bounded'],'Participant-equal MAE (mm)',[S,Y,G,Y,G,S],ys=[0,1,2,4,5,6]);ax.axhline(3,color='#bbbbbb',lw=.7);ax.text(.02,.99,'Prespecified',transform=ax.transAxes,va='top',fontsize=8);ax.text(.02,.45,'Post hoc',transform=ax.transAxes,fontsize=8);panel(ax,'(a) Absolute prediction error');ax.set_xlim(.44,.71)
 ax=fig.add_subplot(gs[0,1]);forest(ax,deltas,['M0 − M1 (primary)','M0 − MH','MH − M1','MHgeo − M1','Bounded − M1'],'Paired MAE difference (mm)',[G,Y,G,'#777777',S]);zero(ax);r=select(rf,'M0_minus_M1');ax.plot([r.lower95,r.upper95],[5.5,5.5],color=G,ls='--',lw=1.2);ax.plot(select(a,'A3_M0_minus_M1').estimate,5.5,'o',mfc='white',mec=G,ms=5.5);ax.set_yticks([0,1,2,3,4,5.5],['M0 − M1 (primary)','M0 − MH','MH − M1','MHgeo − M1','Bounded − M1','Primary: refit interval']);ax.set_ylim(6.1,-.6);ax.set_xlim(-.03,.19);panel(ax,'(b) Paired improvements');ax.text(.01,-.32,'Open point: original primary estimate.\nRefit replicate mean: 0.126 mm.',transform=ax.transAxes,fontsize=8)
 ax=fig.add_subplot(gs[1,:]);v=pe.sort_values('delta_MAE_mm').delta_MAE_mm.to_numpy();ax.bar(np.arange(1,84),v,color=np.where(v>0,G,O),width=.85);ax.axhline(0,color='#444444',lw=.8);ax.set_xlim(0,84);ax.set_xlabel('Participants ordered by saved individual improvement');ax.set_ylabel('MAE(M0) − MAE(M1) (mm)');panel(ax,'(c) 77 of 83 participants improved; 6 worsened; 0 unchanged');ax.text(.02,.88,'20.24% relative reduction in participant-equal mean MAE',transform=ax.transAxes,fontsize=8.5)
 export(fig,'Figure_02_Primary_Performance',main=True)
 dire=load(E/'D_direction_mm_all.tsv','Figure 3','b,c');p=load(R/'MATCHED_CURRENT_60s_D0.30_cal0.10.tsv','Figure 3','a');dist=load(R/'MATCHING_DISTANCE_DISTRIBUTIONS.tsv','Figure 3','a');z=dire[dire.spec.eq('60s_D0.30_cal0.10')]
 fig=plt.figure(figsize=(7.45,6.5));gs=fig.add_gridspec(2,2,left=.12,right=.97,bottom=.11,top=.94,hspace=.65,wspace=.7,height_ratios=[1,1]);ax=fig.add_subplot(gs[0,:]);ax.scatter(p.bright_mEDI,p.dark_mEDI,s=17,c=G,alpha=.75);xx=np.geomspace(5,10000,100);ax.plot(xx,xx,color='#555555',lw=.9,label='Equal current mEDI');ax.plot(xx,xx*10**.1,color='#777777',ls='--',lw=.7);ax.plot(xx,xx/10**.1,color='#777777',ls='--',lw=.7,label='±0.10 log10 caliper');ax.set(xscale='log',yscale='log',xlim=(8,10000),ylim=(8,10000),xlabel='Brightening endpoint current mEDI (lx)',ylabel='Dimming endpoint current mEDI (lx)');ax.legend(loc='upper left');ax.text(.985,.04,'57 participants / 87 pairs\nMedian |log10 distance|: 0.050\nIQR: 0.030–0.073',transform=ax.transAxes,ha='right',fontsize=8.5);panel(ax,'(a) Similar, rather than identical, current exposure')
 ax=fig.add_subplot(gs[1,0]);zero(ax)
 for k,(side,c,m,label) in enumerate([('bright',O,'o','Brightening'),('dark',B,'s','Dimming')]):
  zz=z[z.direction.eq(side)].set_index('model').loc[models];yy=np.arange(5)+(k-.5)*.22;ax.hlines(yy,zz.lower95,zz.upper95,color=c,lw=1.2);ax.scatter(zz.estimate,yy,c=c,marker=m,s=25,label=label,zorder=3)
 ax.set_yticks(range(5),labels);ax.invert_yaxis();ax.set_xlabel('Observed − predicted diameter (mm)');fig.legend(*ax.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.30,.012),ncol=2);panel(ax,'(b) Direction-specific signed error');ax.set_xlim(-1.15,1.6)
 ax=fig.add_subplot(gs[1,1]);zz=z[z.direction.eq('gap')].set_index('model').loc[models];forest(ax,zz,labels,'Brightening − dimming error (mm)',[S,Y,G,Y,G]);zero(ax);panel(ax,'(c) Within-participant directional gap');ax.set_xlim(-.45,2.6)
 export(fig,'Figure_03_Directional_Errors',main=True)
 b=load(E/'B_metric_summary.tsv','Figure 4','all');keys=['P0_minus_P1','M0_joint_minus_M1_joint','P0_minus_M0_joint','PH_minus_MH_joint','P1_minus_M1_joint'];zz=b.set_index('metric').loc[keys]
 fig,ax=plt.subplots(figsize=(7.45,4.7));fig.subplots_adjust(left=.32,right=.65,top=.86,bottom=.18);ys=[0,1,3,4,5];forest(ax,zz,['Photopic: P0 − P1','mEDI: M0 − M1','Current: P0 − M0','Geometric mean: PH − MHgeo','Current + history: P1 − M1'],'Paired MAE difference (mm)',[G,G,S,S,S],ys=ys,markers=['o','o','s','s','s']);zero(ax);ax.set_xlim(-.02,.16)
 for j,(_,r) in enumerate(zz.iterrows()):ax.text(1.07,ys[j],ci(r,4 if j==2 else 3),transform=ax.get_yaxis_transform(),va='center',fontsize=8)
 ax.text(-.85,1.08,'Within-metric history gains',transform=ax.transAxes,weight='bold',fontsize=9);ax.text(-.85,.63,'Between-metric differences',transform=ax.transAxes,weight='bold',fontsize=9);fig.text(.06,.05,'Identical 83 participants, 9,338 points and outer folds; positive values favour the second model.',fontsize=8)
 export(fig,'Figure_04_Temporal_Spectral_Comparison',main=True)
 fallback=load(A/'E1_all10082_results.tsv','Figure 5','b');complete=load(A/'E1_9338_results.tsv','Figure 5','c');missing=load(A/'E1_744_results.tsv','Figure 5','c')
 fig=plt.figure(figsize=(7.45,6.7));gs=fig.add_gridspec(3,1,left=.24,right=.94,top=.94,bottom=.19,height_ratios=[.9,1,1.3],hspace=1.15);ax=fig.add_subplot(gs[0]);left=0
 for n,c in zip([9338,744,6399],[G,'#D6A347',GRAY]):ax.barh(0,n,left=left,color=c,height=.32);left+=n
 ax.text(4669,0,'9,338 complete (56.7%)',color='white',ha='center',va='center',fontsize=8.5);ax.text(13281,0,'6,399 unavailable\n(38.8%)',ha='center',va='center',fontsize=8);ax.annotate('744 incomplete (4.5%)',xy=(9710,.16),xytext=(.55,.98),textcoords='axes fraction',arrowprops={'arrowstyle':'-','color':'#666666'},ha='center',fontsize=8);ax.set_xlim(0,16481);ax.set_ylim(-.35,.72);ax.set_yticks([]);ax.set_xlabel('All Field records (denominator: 16,481)');panel(ax,'(a) Current-valid evaluation coverage: 10,082 / 16,481 = 61.2%')
 ax=fig.add_subplot(gs[1]);zz=fallback.set_index('metric').loc[['MAE_S','MAE_H']];forest(ax,zz,['Always static S','History + fallback H'],'Participant-equal MAE (mm)',[S,G],values=False);ax.set_xlim(.43,.76);panel(ax,'(b) Same 10,082 current-valid points');r=select(fallback,'S_minus_H');ax.text(0,-.6,'Paired S − H: '+ci(r)+' mm; 78 participants improved',transform=ax.transAxes,fontsize=8.5)
 ax=fig.add_subplot(gs[2]);zz=pd.DataFrame([select(complete,'MAE_S'),select(complete,'MAE_H'),select(missing,'MAE_S'),select(missing,'MAE_H')]);forest(ax,zz,['Complete: S','Complete: H','Incomplete: S','Incomplete: H'],'Participant-equal MAE (mm)',[S,G,S,G],ys=[0,1,3,4]);ax.set_xlim(.4,1.25);panel(ax,'(c) By history availability: 9,338 complete / 744 incomplete');ax.axhline(2,color='#bbbbbb',lw=.7);fig.text(.24,.025,'Complete: paired gain 0.133 (0.112, 0.154) mm.\nIncomplete: identical S and H predictions by strategy definition.',fontsize=8.2)
 export(fig,'Figure_05_Coverage_Fallback',main=True)
 # Supplementary plots: preserve numbering and archived result breadth.
 with PdfPages(V/'BENV_V5_Supplementary_Figures.pdf') as pdf:
  p=load(R/'MATCHED_CURRENT_60s_D0.30_cal0.10.tsv','Supplementary Figure S1');fig,axs=plt.subplots(1,3,figsize=(10.5,4.1));fig.subplots_adjust(left=.07,right=.97,bottom=.25,top=.83,wspace=.5)
  bins=np.linspace(np.log10(min(p.bright_mEDI.min(),p.dark_mEDI.min())),np.log10(max(p.bright_mEDI.max(),p.dark_mEDI.max())),15)
  for side,c in [('bright',O),('dark',B)]:axs[0].hist(np.log10(p[side+'_mEDI']),bins=bins,histtype='step',color=c,label='Brightening' if side=='bright' else 'Dimming',lw=1.3)
  axs[0].set(xlabel='Current log10(mEDI / lx)',ylabel='Matched endpoints');axs[0].legend();panel(axs[0],'(a) Actual exposure distributions');axs[1].hist(p.signed_log10_difference_bright_minus_dark,bins=np.linspace(-.1,.1,14),color=S,edgecolor='white');zero(axs[1]);axs[1].set(xlabel='Brightening − dimming log10(mEDI)',ylabel='Pairs');panel(axs[1],'(b) Signed exposure differences');axs[2].scatter(p.bright_mEDI,p.dark_mEDI,s=16,c=G);axs[2].plot(xx,xx,color='#555555',ls='--');axs[2].set(xscale='log',yscale='log',xlabel='Brightening mEDI (lx)',ylabel='Dimming mEDI (lx)');panel(axs[2],'(c) Matching correspondence');note(fig,'S1. 57 participants / 87 within-person pairs. Signed log10 distance: median 0.011; mean 0.005.\nAbsolute log10 distance: median 0.050; IQR 0.030–0.073. No rematching or independent-endpoint inference.');export(fig,'Supplementary_S1_matching',pdf)
  s=load(R/'DETERMINISTIC_PARTICIPANT_TIME_SERIES.tsv','Supplementary Figure S2');fig,axs=plt.subplots(3,1,figsize=(10.5,7),sharex=True);fig.subplots_adjust(left=.09,right=.97,bottom=.17,top=.93,hspace=.3)
  valid=s.light_valid.astype(str).str.lower().eq('true');light=s.Mel_EDI.where(valid);past=10**s.past_log_mean6
  # Explicit NaN at existing missing or invalid exposure times; no interpolation.
  axs[0].plot(s.elapsed_minutes,light,color=S,label='Current mEDI');axs[0].plot(s.elapsed_minutes,past,color=Y,label='Previous geometric mean');axs[0].set(yscale='log',ylabel='mEDI (lx)');axs[0].legend(ncol=2);panel(axs[0],'(a) S2. Participant SP001, chosen by an outcome-independent archived rule');axs[1].plot(s.elapsed_minutes,s.D6,color='#666666');axs[1].axhline(.3,color=O,ls='--');axs[1].axhline(-.3,color=B,ls='--');axs[1].set_ylabel('D6 (log10 units)')
  for side,c,m in [('bright',O,'o'),('dark',B,'s')]:
   ss=s[s.row_id.isin(p.loc[p.id.eq('SP001'),side+'_row_id'])];axs[1].scatter(ss.elapsed_minutes,ss.D6,c=c,marker=m,s=28)
  panel(axs[1],'(b) History contrast and frozen matched anchors');axs[2].scatter(s.elapsed_minutes,s.observed_mm,c='#333333',s=9,label='Observed',zorder=5)
  for m,c in [('M0',S),('M1',G),('MH_geo',Y)]:axs[2].plot(s.elapsed_minutes,s['pred_'+m+'_mm'],color=c,label=m)
  axs[2].set(ylabel='Diameter (mm)',xlabel='Nominal minutes since Field start');axs[2].legend(ncol=4);panel(axs[2],'(c) Actual outcomes and archived out-of-fold predictions');note(fig,'S2. First eligible participant ID with ≥100 current-valid light points and a principal frozen pair; no pupil value or model gain entered selection.\nInvalid/saturated light is masked; actual missing positions retained. Pupil/predictions appear only at frozen evaluation rows.\nNo indoor/outdoor or scene-transition labels are inferred.');export(fig,'Supplementary_S2_person',pdf)
  bb=load(R/'BOUNDED_COMPARISON_SUMMARY.tsv','Supplementary Figure S3');fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.4));fig.subplots_adjust(left=.13,right=.97,bottom=.23,top=.87,wspace=.9);forest(ax,bb.set_index('metric').loc[['M0','MH','M1','MH_geo','Bounded']],['M0','MH','M1','MHgeo','Bounded'],'Participant-equal MAE (mm)',[S,Y,G,Y,S]);zz=bb[bb.metric.str.contains('minus')];forest(ay,zz,['Bounded − M0','Bounded − MH','Bounded − M1','Bounded − MHgeo'],'Paired MAE difference (mm)',[S]*4);zero(ay);panel(ax,'(a) S3. Public bounded baseline');panel(ay,'(b) Paired baseline comparisons');note(fig,'S3. Post hoc baseline refit inside original outer training folds; 83 participants / 9,338 points.\nAuthor participant-by-light-bin median fitting units retained, unlike the rowwise Ridge objective. Conditional participant-bootstrap intervals.');export(fig,'Supplementary_S3_bounded',pdf)
  reps=load(R/'REFIT_BOOTSTRAP_REPLICATES.tsv','Supplementary Figure S4');fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.4));fig.subplots_adjust(left=.12,right=.96,top=.87,bottom=.26,wspace=.65);ax.hist(reps.M0_minus_M1,bins=30,histtype='step',color=G,lw=1.5);ax.axvline(select(a,'A3_M0_minus_M1').estimate,color=S,ls='--');ax.set(xlabel='Refit replicate M0 − M1 MAE (mm)',ylabel='Archived replicates');panel(ax,'(a) S4. 1,000 saved refit estimates');zz=pd.DataFrame([select(a,'A3_M0_minus_M1'),select(a,'A3_M0_minus_M1')]);zz.loc[zz.index[1] if zz.index.is_unique else zz.index[0]:] if False else None
  prim=select(a,'A3_M0_minus_M1');ref=select(rf,'M0_minus_M1');ay.hlines(0,prim.lower95,prim.upper95,color=S,lw=1.5);ay.plot(prim.estimate,0,'o',color=S);ay.hlines(1,ref.lower95,ref.upper95,color=G,ls='--',lw=1.5);ay.plot(prim.estimate,1,'o',mfc='white',mec=G);ay.set(yticks=[0,1],yticklabels=['Fixed OOF','Refitting'],ylim=(1.8,-.7),xlabel='Primary MAE difference (mm)');panel(ay,'(b) Two archived interval types');note(fig,'S4. Fixed-OOF: 5,000 conditional whole-person resamples, 0.109–0.150 mm. Refit: 1,000/1,000 successful draws, 0.104–0.147 mm.\nBoth displayed points are the original 0.129 mm primary estimate. Refit replicate mean is 0.126 mm.\nOnly archived replicates and interval endpoints are used; no new bootstrap is executed. Neither interval is external validation.');export(fig,'Supplementary_S4_refit',pdf)
  def matching_plot(data,name,area=False):
   fig,axs=plt.subplots(2,3,figsize=(10.5,7.2));fig.subplots_adjust(left=.075,right=.975,bottom=.15,top=.92,wspace=.65,hspace=.7)
   for ax,spec in zip(axs.flat,sorted(data.spec.unique())):
    zz=data[data.spec.eq(spec)&data.direction.eq('gap')].set_index('model').loc[models];forest(ax,zz,labels,'Brightening − dimming ('+('mm²' if area else 'mm')+')',[S,Y,G,Y,G]);zero(ax);panel(ax,spec.replace('_',' ')+'\n'+f'{int(zz.participants.iloc[0])} participants / {int(zz.pairs.iloc[0])} pairs')
   axs.flat[-1].axis('off');axs.flat[-1].text(0,1,('S9. Derived area sensitivities' if area else 'S5. Matching sensitivities')+'\n\n95% conditional participant-\nbootstrap intervals.\nOriginal frozen pairs unchanged.\n30-s set uses 9,667 points,\nnot the common-point 9,338 set.',va='top',fontsize=9)
   note(fig,('Derived circular area is computed from the same diameter; it is not an independent measurement or validation.\n' if area else '')+'All specifications and weak results retained, including the 13-person / 16-pair strictest set. No new matching or inference.');export(fig,name,pdf)
  load(E/'D_direction_mm_all.tsv','Supplementary Figure S5');matching_plot(dire,'Supplementary_S5_matching')
  refold=load(H/'refold_sensitivity.tsv','Supplementary Figure S6');rows=[]
  for fn,k,l in [('C_results.tsv','C30_minus_C60','30 s − 60 s; same 9,338 points'),('D_results.tsv','D0_minus_D1','Elapsed-time adjusted'),('B1_results.tsv','M0_minus_M1','Nested alpha selection')]:
   row=select(load(A/fn,'Supplementary Figure S6'),k).copy();row['label']=l;rows.append(row)
  fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.5));fig.subplots_adjust(left=.09,right=.97,bottom=.26,top=.87,wspace=1.1);ax.plot(range(5),refold.delta_MAE_mm,'o-',color=G);ax.axhline(prim.estimate,color=S,ls='--');ax.set(xticks=range(5),xticklabels=refold.seed.astype(str),xlabel='Archived partition seed',ylabel='MAE(M0) − MAE(M1) (mm)');ax.tick_params(axis='x',rotation=25);panel(ax,'(a) S6. Five alternative grouped folds');zz=pd.DataFrame(rows);forest(ay,zz,zz.label.tolist(),'Paired MAE reduction (mm)',[G]*3);zero(ay);panel(ay,'(b) Retained robustness results');note(fig,'S6. Original primary partition is unchanged. Sensitivities use 83 people and 9,338 identical points.\nThe common-point window comparison differs from the separate 30-s directional set (9,667 points).\nIntervals are archived conditional participant-bootstrap intervals; partition estimates are not pooled as independent replicates.');export(fig,'Supplementary_S6_robustness',pdf)
  oo=load(A/'OOF_supplementary_common9338.tsv','Supplementary Figure S7');low=load(A/'E2_original_M1_below1.tsv','Supplementary Figure S7');clip=load(A/'E2_results.tsv','Supplementary Figure S7');fig,axs=plt.subplots(1,3,figsize=(10.5,4.7));fig.subplots_adjust(left=.07,right=.97,bottom=.26,top=.86,wspace=.65)
  for m,c in [('M0',S),('MH',Y),('M1',G)]:axs[0].hist(oo['pred_'+m+'_mm'],bins=np.linspace(0,9,46),histtype='step',color=c,label=m)
  axs[0].axvline(1,color='#666666',ls='--');axs[0].axvline(9,color='#666666',ls='--');axs[0].set(xlabel='Predicted diameter (mm)',ylabel='Evaluation points');axs[0].legend();panel(axs[0],'(a) S7. Original prediction ranges');axs[1].scatter(low.pred_M1_mm,range(8),color=G);axs[1].set(yticks=range(8),yticklabels=[f'{r.id} / {r.sample_nr}' for r in low.itertuples()],xlabel='Original M1 prediction (mm)');panel(axs[1],'(b) All eight predictions <1 mm');forest(axs[2],clip[clip.metric.str.startswith('MAE_')],['M0','MH','M1'],'Clipped MAE (mm)',[S,Y,G]);panel(axs[2],'(c) Fixed [1,9] mm truncation');note(fig,'S7. Eight positive M1 predictions below 1 mm in five participants; every record is shown. 83 participants / 9,338 points.\n[1,9] mm is a diagnostic output range, not an absolute physiological limit. Original unclipped results remain primary.\nClipped MAEs and their conditional intervals are archived supplementary results.');export(fig,'Supplementary_S7_range',pdf)
  area=load(E/'C_area_summary.tsv','Supplementary Figure S8');ar=load(E/'D_direction_mm2_all.tsv','Supplementary Figure S8');fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.5));fig.subplots_adjust(left=.13,right=.97,bottom=.26,top=.87,wspace=.75);forest(ax,area.set_index('metric').loc[models],labels,'Equivalent area MAE (mm²)',[S,Y,G,Y,G]);panel(ax,'(a) S8. Derived circular area error');zz=ar[ar.spec.eq('60s_D0.30_cal0.10')]
  for k,(side,c,m,l) in enumerate([('bright',O,'o','Brightening'),('dark',B,'s','Dimming')]):
   rr=zz[zz.direction.eq(side)].set_index('model').loc[models];ys=np.arange(5)+(k-.5)*.22;ay.hlines(ys,rr.lower95,rr.upper95,color=c);ay.scatter(rr.estimate,ys,color=c,marker=m,label=l,s=25)
  ay.set(yticks=range(5),yticklabels=labels,xlabel='Observed − predicted area (mm²)');ay.invert_yaxis();zero(ay);ay.legend(loc='upper right');panel(ay,'(b) Direction-specific area errors');note(fig,'S8. Post hoc area = πd²/4, derived rowwise from the same diameter measurements; no independent measurement or validation.\nAbsolute errors: 83 people / 9,338 points. Directional errors: 57 people / 87 pairs. Conditional participant-bootstrap intervals.');export(fig,'Supplementary_S8_area',pdf)
  load(E/'D_direction_mm2_all.tsv','Supplementary Figure S9');matching_plot(ar,'Supplementary_S9_area_matching',True)
 pd.DataFrame(provenance).to_csv(V/'FIGURE_DATA_PROVENANCE.tsv',sep='\t',index=False)
 (V/'figure_source_data/ARCHIVED_SOURCES.json').write_text(json.dumps(registry,indent=2))
 (V/'qa/ARTWORK_SPECIFICATIONS.json').write_text(json.dumps(art,indent=2))
 print('Rendered 5 main + 9 supplementary figures; no model fitting or new resampling.',flush=True)
if __name__=='__main__':main()
