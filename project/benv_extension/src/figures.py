from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
R=Path(__file__).resolve().parents[2];O=R/'benv_extension/results';P=R/'phase2/runs/20261124T165751_779695';D=R/'manuscript/Building_and_Environment/09_figures';D.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.titleweight':'bold','axes.labelsize':9,'legend.frameon':False})
COL=['#0072B2','#E69F00','#009E73','#7B61A8','#CC79A7'];MODELS=['M0','MH','M1','MH_geo','M1_arith'];LABELS=['Current M0','Arithmetic mean MH','Current + history M1','Geometric mean MHgeo','Arithmetic contrast M1arith']
def tab(name,root=O):return pd.read_csv(root/name,sep='\t')
def export(fig,name):
 fig.savefig(D/(name+'.pdf'),bbox_inches='tight');fig.savefig(D/(name+'.svg'),bbox_inches='tight');fig.savefig(D/(name+'.png'),dpi=600,bbox_inches='tight');plt.close(fig)
def intervals(ax,df,labels,unit='MAE (mm)',colors=None):
 x=df.estimate.to_numpy();y=np.arange(len(df));ax.errorbar(x,y,xerr=np.array([x-df.lower95,df.upper95-x]),fmt='none',ecolor='#444444',capsize=3,lw=1)
 ax.scatter(x,y,c=colors or COL[:len(df)],s=36,zorder=3);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlabel(unit);ax.grid(axis='x',alpha=.17)
def oldsummary(name):
 z=tab(name,P).rename(columns={'estimate_mm':'estimate','lower95_mm':'lower95','upper95_mm':'upper95'});return z
def foot(fig,t):fig.text(.01,.01,t,fontsize=7,color='#444444',va='bottom')
def main():
 a=oldsummary('A_results.tsv');g=oldsummary('B2_results.tsv');b=tab('B_metric_summary.tsv');area=tab('C_area_summary.tsv');dire=tab('D_direction_mm_all.tsv');ar=tab('D_direction_mm2_all.tsv');fallback=oldsummary('E1_all10082_results.tsv')
 # Every figure is generated from archived numeric tables.
 fig,ax=plt.subplots(figsize=(7.4,4.7));ax.axis('off')
 boxes=[(.02,.72,.27,.20,'Public wearable cohort\n83 adults, 18–87 years\nNear-eye spectra\n+ pupil diameter'),(.37,.72,.25,.20,'Field records\n16,481 points\nNominal 10-s grid'),(.70,.72,.27,.20,'Current light + pupil valid\n10,082 points (61.2%)\nStatic fallback evaluable'),(.37,.37,.25,.23,'Complete prior 60 s\n9,338 points (56.7%)\nPrimary evaluation'),(.70,.37,.27,.23,'Incomplete history\n744 otherwise valid points\nUse static fallback'),(.02,.05,.60,.21,'10 participant-grouped folds\nTraining-only transforms and equal person weights\nTest participants never occur in training'),(.70,.05,.27,.21,'Matched episodes\n57 people / 87 pairs\nSimilar current mEDI')]
 for x,y,w,h,t in boxes:ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.012',fc='#EEF4F7',ec='#7194A6',lw=.8));ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=7.8)
 for aa,bb in [((.29,.82),(.37,.82)),((.62,.82),(.70,.82)),((.82,.72),(.52,.60)),((.84,.72),(.84,.60)),((.50,.37),(.50,.26)),((.62,.48),(.84,.26))]:ax.annotate('',xy=bb,xytext=aa,arrowprops={'arrowstyle':'->','color':'#526876'})
 ax.set_title('Study design and measurable coverage',loc='left');foot(fig,'Schematic, not an experimental photograph. Sensors sample near the corneal plane; spatial scene labels are unavailable.');export(fig,'Figure_1')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.4,4.2),gridspec_kw={'width_ratios':[1,1.35]});fig.subplots_adjust(left=.17,right=.98,bottom=.20,wspace=.5)
 zz=a[a.metric.str.startswith('MAE_')].copy();intervals(ax,zz,['M0','MH','M1']);ax.set_title('a  Participant-equal error',loc='left')
 per=tab('A_participant_errors.tsv',P);v=(per.M0-per.M1).sort_values().to_numpy();ay.axhline(0,c='#555555',lw=.8);ay.bar(np.arange(83),v,color=np.where(v>0,COL[2],COL[0]),width=.9);ay.set_xlabel('Participants ordered by improvement');ay.set_ylabel('MAE(M0) − MAE(M1) (mm)');ay.set_title('b  77 of 83 improved',loc='left');foot(fig,'Primary frozen result: 9,338 points / 83 people. Bars and intervals use people, not independent observations.\n95% conditional person-bootstrap intervals; 5,000 replicates, seed 20261124.');export(fig,'Figure_2')
 fig,ax=plt.subplots(figsize=(7.4,4.3));fig.subplots_adjust(left=.11,right=.98,bottom=.28)
 z=dire[dire.spec.eq('60s_D0.30_cal0.10')];ax.axhline(0,c='#555555',lw=.8)
 for j,(side,marker) in enumerate([('bright','o'),('dark','s')]):
  zz=z[z.direction.eq(side)].set_index('model').loc[MODELS];x=np.arange(5)+(j-.5)*.18;y=zz.estimate.to_numpy();ax.errorbar(x,y,yerr=np.array([y-zz.lower95,zz.upper95-y]),fmt=marker,color='#444444',ecolor='#777777',capsize=3,label='Brightening' if j==0 else 'Dimming');ax.scatter(x,y,c=COL,marker=marker,s=42,zorder=4)
 ax.set_xticks(range(5),['M0','MH','M1','MHgeo','M1arith']);ax.set_ylabel('Observed − predicted diameter (mm)');ax.set_title('Directional bias at similar current mEDI',loc='left');ax.legend(ncol=2,loc='upper right');ax.grid(axis='y',alpha=.15);foot(fig,'57 people / 87 within-person pairs; |D6| ≥ 0.30, log10 current-mEDI distance ≤ 0.10.\nModels reuse full-set out-of-fold fits. MHgeo and M1arith are supplementary; 95% conditional intervals.');export(fig,'Figure_3')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.6,4.7));fig.subplots_adjust(left=.12,right=.98,bottom=.23,wspace=.62)
 z=pd.concat([a[a.metric.str.startswith('MAE_')],g[g.metric.isin(['MAE_MH_geo','MAE_M1_arith'])]]);intervals(ax,z,['M0','MH','M1','MHgeo','M1arith']);ax.set_title('a  History summaries',loc='left')
 zz=b[b.metric.isin(['P0','PH','P1','M0_joint','MH_joint','M1_joint'])];intervals(ay,zz,['Photopic current','Photopic geo mean','Photopic + contrast','mEDI current','mEDI geo mean','mEDI + contrast'],colors=[COL[0]]*3+[COL[2]]*3);ay.set_title('b  Identical 9,338 points',loc='left');foot(fig,'83 people, original 10 folds. Panel a: protected Phase 1 and Phase 2 results.\nPanel b: POST_PHASE2_ENGINEERING_SUPPLEMENTARY; all six fixed-alpha fits on the same points.');export(fig,'Figure_4')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.6,4.5));fig.subplots_adjust(left=.13,right=.98,bottom=.24,wspace=.5)
 zz=area[area.metric.isin(MODELS)].set_index('metric').loc[MODELS];intervals(ax,zz,['M0','MH','M1','MHgeo','M1arith'],'Area MAE (mm²)');ax.set_title('a  Derived aperture area',loc='left')
 zz=ar[ar.spec.eq('60s_D0.30_cal0.10')];ay.axhline(0,c='#555555',lw=.8)
 for j,(s,mark) in enumerate([('bright','o'),('dark','s')]):
  z=zz[zz.direction.eq(s)].set_index('model').loc[MODELS];y=z.estimate.to_numpy();ay.errorbar(np.arange(5)+(j-.5)*.18,y,yerr=np.array([y-z.lower95,z.upper95-y]),fmt=mark,color='#444444',capsize=2,label=s.capitalize());ay.scatter(np.arange(5)+(j-.5)*.18,y,c=COL,marker=mark,s=30,zorder=4)
 ay.set_xticks(range(5),['M0','MH','M1','MHgeo','M1arith'],rotation=30);ay.set_ylabel('Observed − predicted area (mm²)');ay.set_title('b  Matched episodes',loc='left');ay.legend(fontsize=8);foot(fig,'Area = πd²/4 after confirming all diameters > 0; 83 people / 9,338 points; directional subset 57 / 87.\nPOST_PHASE2_ENGINEERING_SUPPLEMENTARY. Derived geometry, not independent validation or retinal illuminance.');export(fig,'Figure_5')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.4,4.4));fig.subplots_adjust(left=.11,right=.97,bottom=.24,wspace=.55)
 counts=[9338,744,16481-10082];left=0
 for n,c,t in zip(counts,[COL[2],COL[1],'#B8BEC4'],['Complete history','Incomplete history','Current data unavailable']):ax.barh([0],n,left=left,color=c,label=t,height=.35);ax.text(left+n/2,0,str(n),ha='center',va='center',fontsize=8,rotation=90 if n==744 else 0);left+=n
 ax.set_xlim(0,16481);ax.set_yticks([]);ax.set_xlabel('Field observations');ax.set_title('a  Coverage denominator',loc='left');ax.set_ylim(-.7,1.2);ax.legend(loc='upper left',fontsize=7)
 zz=fallback[fallback.metric.isin(['MAE_S','MAE_H'])];intervals(ay,zz,['Static S','History + fallback H']);ay.set_title('b  Same 10,082 points',loc='left');foot(fig,'Fallback: static model on every current-valid point; history model where complete, same static model otherwise.\n83 people. 230 saturated field samples / 63 people; their unknown light intensities are not imputed.');export(fig,'Figure_6')
 # Full supplementary figure set retains stricter matches, all robustness checks and diagnostics.
 with PdfPages(R/'manuscript/Building_and_Environment/08_Supplementary_Figures.pdf') as pdf:
  fig,axs=plt.subplots(2,3,figsize=(10.5,7.5));fig.subplots_adjust(hspace=.65,wspace=.5,bottom=.12)
  for ax,spec in zip(axs.flat,sorted(dire.spec.unique())):
   z=dire[dire.spec.eq(spec)&dire.direction.eq('gap')].set_index('model').loc[MODELS];intervals(ax,z,['M0','MH','M1','MHgeo','M1arith'],'Bright − dark error (mm)');ax.axvline(0,c='#555555',lw=.7);ax.set_title(spec+'\n'+str(z.participants.iloc[0])+' people / '+str(z.pairs.iloc[0])+' pairs',fontsize=8)
  axs.flat[-1].axis('off');axs.flat[-1].text(0,.8,'S1. Directional differences\n\n95% conditional person-bootstrap intervals.\n30-s set has 9,667 evaluation rows.\nOnly its two restricted models were\ncompleted in this engineering extension.\nAll pair identities remain frozen.',va='top',fontsize=9);pdf.savefig(fig);fig.savefig(D/'Supplementary_S1.png',dpi=600);fig.savefig(D/'Supplementary_S1.svg');fig.savefig(D/'Supplementary_S1.pdf');plt.close(fig)
  fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,5));fig.subplots_adjust(left=.10,right=.98,wspace=1.05,bottom=.20)
  rf=pd.read_csv(R/'results/phase1/20261124T163650_766935/refold_sensitivity.tsv',sep='\t');rf.to_csv(O/'plot_refold_source.tsv',sep='\t',index=False)
  # Detect the named primary delta column rather than assume a column order.
  dc=next(c for c in rf if 'delta' in c.lower());ax.plot(range(len(rf)),rf[dc],'-o',c=COL[2]);ax.axhline(.12904174623254225,c=COL[0],ls='--');ax.set_xticks(range(len(rf)),[str(x) for x in rf.seed],rotation=30);ax.set_ylabel('M0 − M1 MAE (mm)');ax.set_title('S2a. Five re-partitioned group splits')
  rr=[]
  for fn,metric,label in [('C_results.tsv','C30_minus_C60','30 s − 60 s, common set'),('D_results.tsv','D0_minus_D1','Added elapsed-time spline'),('B1_results.tsv','M0_minus_M1','Nested alpha selection')]:
   z=oldsummary(fn);v=z[z.metric.eq(metric)].iloc[0].copy();v['name']=label;rr.append(v)
  zz=pd.DataFrame(rr);intervals(ay,zz,zz.name.tolist(),'Paired MAE reduction (mm)');ay.axvline(0,c='#555555',lw=.7);ay.set_title('S2b. Existing Phase 2 robustness');foot(fig,'83 people / 9,338 points. Dashed line is original main split. These are retained secondary and supplementary analyses.');pdf.savefig(fig);fig.savefig(D/'Supplementary_S2.png',dpi=600);fig.savefig(D/'Supplementary_S2.svg');fig.savefig(D/'Supplementary_S2.pdf');plt.close(fig)
  o=tab('OOF_supplementary_common9338.tsv',P);fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,5));fig.subplots_adjust(wspace=.4,bottom=.20)
  for m,c in zip(['M0','MH','M1'],COL):ax.hist(o['pred_'+m+'_mm'],bins=np.linspace(0,9,46),histtype='step',color=c,label=m)
  ax.axvline(1,c='#555555',ls='--');ax.axvline(9,c='#555555',ls='--');ax.legend();ax.set_xlabel('Predicted diameter (mm)');ax.set_ylabel('Rows');ax.set_title('S3a. Original untruncated predictions')
  zz=oldsummary('E2_results.tsv');intervals(ay,zz[zz.metric.str.startswith('MAE_')],['M0','MH','M1']);ay.set_title('S3b. Fixed [1,9] mm output clipping');foot(fig,'M1 has eight predictions below 1 mm in five people; all are positive. [1,9] is a diagnostic range.\nClipped results are supplementary. Original untruncated predictions remain primary.');pdf.savefig(fig);fig.savefig(D/'Supplementary_S3.png',dpi=600);fig.savefig(D/'Supplementary_S3.svg');fig.savefig(D/'Supplementary_S3.pdf');plt.close(fig)
  fig,axs=plt.subplots(2,2,figsize=(10.5,8));fig.subplots_adjust(left=.15,wspace=.5,hspace=.5,bottom=.12)
  for ax,spec in zip(axs.flat,sorted(ar[ar.spec.str.startswith('60')].spec.unique())):
   z=ar[ar.spec.eq(spec)&ar.direction.eq('gap')].set_index('model').loc[MODELS];intervals(ax,z,['M0','MH','M1','MHgeo','M1arith'],'Bright − dark area error (mm²)');ax.axvline(0,c='#555555',lw=.7);ax.set_title('S4. '+spec+'\n'+str(z.participants.iloc[0])+' people / '+str(z.pairs.iloc[0])+' pairs',fontsize=9)
  foot(fig,'POST_PHASE2_ENGINEERING_SUPPLEMENTARY; all strict matching identities fixed; area is derived from positive diameters.');pdf.savefig(fig);fig.savefig(D/'Supplementary_S4.png',dpi=600);fig.savefig(D/'Supplementary_S4.svg');fig.savefig(D/'Supplementary_S4.pdf');plt.close(fig)
 print('Exported six main figures (PDF, SVG, 600 dpi PNG) and four supplementary pages.')
if __name__=='__main__':main()
