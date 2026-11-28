from common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
F=V/'figures';P=R/'phase2/runs/20261124T165751_779695';E=R/'benv_extension/results'
C=['#0072B2','#E69F00','#009E73','#7B61A8','#CC79A7'];MODELS=['M0','MH','M1','MH_geo','M1_arith'];LABELS=['Current M0','Arithmetic mean MH','Current + history M1','Geometric mean MHgeo','Arithmetic contrast M1arith']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.titleweight':'bold','legend.frameon':False})
def tab(n,root=O):return pd.read_csv(root/n,sep='\t')
def old(n):return tab(n,P).rename(columns={'estimate_mm':'estimate','lower95_mm':'lower95','upper95_mm':'upper95'})
def footer(fig,s):fig.text(.015,.012,s,fontsize=7,color='#444444',va='bottom')
def export(fig,name,pdf=None):
 for ext in ['pdf','svg','png']:fig.savefig(F/(name+'.'+ext),dpi=600 if ext=='png' else None,bbox_inches='tight')
 if pdf:pdf.savefig(fig,bbox_inches='tight')
 plt.close(fig)
def forest(ax,z,labels,xlabel,colors=None):
 y=np.arange(len(z));v=z.estimate.to_numpy();ax.hlines(y,z.lower95,z.upper95,color='#4D4D4D',lw=1.2);ax.scatter(v,y,s=34,c=colors or C[:len(z)],zorder=3);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlabel(xlabel);ax.grid(axis='x',alpha=.15)
def main():
 a=old('A_results.tsv');g=old('B2_results.tsv');dire=tab('D_direction_mm_all.tsv',E);b=tab('B_metric_summary.tsv',E);fallback=old('E1_all10082_results.tsv');ar=tab('D_direction_mm2_all.tsv',E)
 # Five core figures, with all numerical content from archived full-precision tables.
 fig=plt.figure(figsize=(8.0,5.7));gs=fig.add_gridspec(2,2,height_ratios=[1.35,1],hspace=.42,wspace=.38);ax=fig.add_subplot(gs[0,:]);ax.axis('off')
 boxes=[(.00,.62,.28,.29,'Wearable cohort\n83 adults, 18–87 years\nNear-eye spectra and pupil images'),(.36,.62,.27,.29,'16,481 field observations\nNominal 10-second grid\n10,082 current-valid points'),(.72,.62,.27,.29,'9,338 complete-history points\n56.7% of field observations\nPrimary model comparison'),(.03,.08,.59,.30,'Original ten participant-grouped folds\nEstimate transformations and coefficients in training people\nExactly one held-out prediction per eligible point'),(.72,.08,.27,.30,'Matched directional subset\n57 participants / 87 pairs\nSimilar current mEDI')]
 for x,y,w,h,t in boxes:ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.008',fc='#EFF4F7',ec='#7894A3',lw=.8));ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=8)
 for u,v in [((.28,.76),(.36,.76)),((.63,.76),(.72,.76)),((.86,.62),(.86,.38)),((.72,.76),(.51,.38))]:ax.annotate('',xy=v,xytext=u,arrowprops={'arrowstyle':'->','color':'#526876'})
 ax.set_title('a  Eligibility and validation',loc='left')
 ax=fig.add_subplot(gs[1,0]);x=np.arange(-60,1,10);ax.scatter(x[:-1],np.ones(6),color=C[0],s=34);ax.scatter([0],[1],color=C[2],s=45);ax.plot([-60,-10],[1,1],color=C[0],lw=1);ax.set_xticks(x);ax.set_ylim(.5,1.5);ax.set_yticks([]);ax.set_xlabel('Nominal seconds relative to prediction');ax.set_title('b  Past-only six-sample history',loc='left');ax.text(-35,1.18,'Previous six exposure values',ha='center',fontsize=8);ax.text(0,.77,'Current\nlight and pupil',ha='center',fontsize=8)
 ay=fig.add_subplot(gs[1,1]);fold=tab('folds.tsv',R).groupby('fold').size();ay.bar(fold.index,fold,color=C[0],width=.7);ay.set_xticks(range(1,11));ay.set_yticks([0,3,6,9]);ay.set_ylabel('Participants');ay.set_xlabel('Original outer fold');ay.set_title('c  Every person stays in one fold',loc='left');fig.subplots_adjust(left=.09,right=.98,bottom=.14,top=.94)
 footer(fig,'Prespecified primary evaluation. Exposure history excludes the current measurement; pupil history is not a predictor.');export(fig,'Figure_1')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.8,4.2),gridspec_kw={'width_ratios':[1,1.25]});fig.subplots_adjust(left=.14,right=.98,bottom=.21,wspace=.48)
 z=a[a.metric.str.startswith('MAE_')];forest(ax,z,['M0','MH','M1'],'Participant-equal MAE (mm)');ax.set_title('a  Held-out prediction',loc='left')
 pe=tab('A_participant_errors.tsv',P);v=(pe.M0-pe.M1).sort_values().to_numpy();ay.axhline(0,color='#444444',lw=.8);ay.bar(np.arange(83),v,color=np.where(v>0,C[2],C[0]),width=.9);ay.set_xlabel('Participants ordered by improvement');ay.set_ylabel('MAE(M0) − MAE(M1) (mm)');ay.set_title('b  Error fell in 77 of 83 people',loc='left')
 footer(fig,'83 participants / 9,338 identical points. Prespecified primary contrast: 0.129 mm (95% conditional interval 0.109–0.150).\nIntervals resample whole participants; observations within a person are not independent replicates.');export(fig,'Figure_2')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(8.0,4.4),gridspec_kw={'width_ratios':[1.3,1]});fig.subplots_adjust(left=.10,right=.98,bottom=.24,wspace=.45)
 z=dire[dire.spec.eq('60s_D0.30_cal0.10')];ax.axhline(0,color='#555555',lw=.8)
 for j,(side,marker) in enumerate([('bright','o'),('dark','s')]):
  zz=z[z.direction.eq(side)].set_index('model').loc[MODELS];x=np.arange(5)+(j-.5)*.18;y=zz.estimate.to_numpy();ax.errorbar(x,y,yerr=[y-zz.lower95,zz.upper95-y],fmt=marker,color='#555555',capsize=3,label='Brightening' if j==0 else 'Dimming');ax.scatter(x,y,c=C,marker=marker,s=34,zorder=4)
 ax.set_xticks(range(5),['M0','MH','M1','MHgeo','M1arith'],rotation=25);ax.set_ylabel('Observed − predicted diameter (mm)');ax.set_title('a  Bias in each direction',loc='left');ax.legend(fontsize=8);ax.grid(axis='y',alpha=.15)
 zz=z[z.direction.eq('gap')].set_index('model').loc[MODELS];forest(ay,zz,['M0','MH','M1','MHgeo','M1arith'],'Brightening − dimming bias (mm)');ay.axvline(0,color='#555555',lw=.8);ay.set_title('b  Within-person directional gap',loc='left')
 footer(fig,'57 participants / 87 pairs; |D6| ≥ 0.30 and current log10(mEDI) distance ≤ 0.10. Positive bias means underprediction.\nOriginal M0/MH/M1 fits and post hoc representation controls; all intervals are conditional 95% whole-person intervals.');export(fig,'Figure_3')
 fig,ax=plt.subplots(figsize=(8.0,4.9));fig.subplots_adjust(left=.42,right=.98,bottom=.20,top=.90)
 names=['P0_minus_P1','M0_joint_minus_M1_joint','P0_minus_M0_joint','PH_minus_MH_joint','P1_minus_M1_joint'];z=b.set_index('metric').loc[names];labels=['Photopic history gain: P0 − P1','mEDI history gain: M0 − M1','Current metrics: P0 − M0','Historical means: PH − MHgeo','Current + history: P1 − M1'];forest(ax,z,labels,'Paired participant-equal MAE difference (mm)',[C[0],C[2],'#666666','#7B61A8','#CC79A7']);ax.axvline(0,color='#555555',lw=.8);ax.set_title('Temporal information and spectral weighting',loc='left')
 for i,r in enumerate(z.itertuples()):ax.annotate(f'{r.estimate:.3f} [{r.lower95:.3f}, {r.upper95:.3f}]',(r.upper95,i),xytext=(5,-3),textcoords='offset points',fontsize=7)
 ax.set_xlim(-.025,.205);footer(fig,'Post hoc six-model comparison on the same 83 participants / 9,338 points and original folds.\nPositive differences favour the second named model. All intervals are paired conditional 95% person-bootstrap intervals.');export(fig,'Figure_4')
 fig,(ax,ay)=plt.subplots(1,2,figsize=(7.8,4.5));fig.subplots_adjust(left=.10,right=.98,bottom=.23,wspace=.55)
 counts=[9338,744,6399];left=0
 for n,c,l in zip(counts,[C[2],C[1],'#B8BEC4'],['Complete history','Incomplete history','Current data unavailable']):ax.barh([0],n,left=left,color=c,label=l,height=.35);ax.text(left+n/2,0,f'{n:,}',ha='center',va='center',fontsize=8,rotation=90 if n==744 else 0);left+=n
 ax.set_xlim(0,16481);ax.set_ylim(-.65,1.2);ax.set_yticks([]);ax.set_xlabel('Field observations');ax.set_title('a  Evaluation coverage',loc='left');ax.legend(loc='upper left',fontsize=7)
 z=fallback[fallback.metric.isin(['MAE_S','MAE_H'])];forest(ay,z,['Static S','History with fallback H'],'Participant-equal MAE (mm)',C[:2]);ay.set_title('b  Same 10,082 points',loc='left');fig.text(.56,.10,'Paired gain: 0.122 mm; 95% interval 0.104–0.141',fontsize=7)
 footer(fig,'83 people. Complete-history coverage is 56.7%; fallback evaluation covers 61.2%. The 744 fallback predictions are identical.\nPost hoc strategy analysis; unknown intensities from 230 saturated field samples (63 people) are not reconstructed.');export(fig,'Figure_5')
 with PdfPages(V/'BENV_V2_Supplementary_Figures.pdf') as pdf:
  fig,axs=plt.subplots(1,3,figsize=(10.8,4.4));fig.subplots_adjust(left=.07,right=.98,bottom=.23,wspace=.45)
  p=tab('MATCHED_CURRENT_60s_D0.30_cal0.10.tsv');ax,ay,az=axs
  bins=np.linspace(np.log10(min(p.bright_mEDI.min(),p.dark_mEDI.min())),np.log10(max(p.bright_mEDI.max(),p.dark_mEDI.max())),15)
  ax.hist(np.log10(p.bright_mEDI),bins=bins,histtype='step',color=C[1],label='Brightening',lw=1.5);ax.hist(np.log10(p.dark_mEDI),bins=bins,histtype='step',color=C[0],label='Dimming',lw=1.5);ax.set_xlabel('Current log10(mEDI / lx)');ax.set_ylabel('Pair endpoints');ax.legend(fontsize=7);ax.set_title('a  Actual current exposure',loc='left')
  ay.hist(p.signed_log10_difference_bright_minus_dark,bins=np.linspace(-.1,.1,14),color=C[0],edgecolor='white');ay.axvline(0,color='#555555',ls='--');ay.set_xlabel('Bright − dark current log10(mEDI)');ay.set_ylabel('Pairs');ay.set_title('b  Signed matching difference',loc='left')
  az.scatter(p.dark_mEDI,p.bright_mEDI,s=16,alpha=.65,c=C[2]);az.plot([10,9000],[10,9000],color='#555555',ls='--',lw=.8);az.set_xscale('log');az.set_yscale('log');az.set_xlabel('Dimming current mEDI (lx)');az.set_ylabel('Brightening current mEDI (lx)');az.set_title('c  Pairwise correspondence',loc='left')
  footer(fig,'S1. Prespecified 57-person / 87-pair set. Distributions describe actual pairs without treating 174 endpoints as independent people.\nSigned log-distance median 0.011; absolute log-distance median 0.050 (range 0.002–0.100). Matching is approximate.');export(fig,'Supplementary_S1_matching',pdf)
  s=tab('DETERMINISTIC_PARTICIPANT_TIME_SERIES.tsv');pid=s.id.iloc[0];fig,axs=plt.subplots(3,1,figsize=(10.5,7),sharex=True);fig.subplots_adjust(hspace=.30,left=.09,right=.98,bottom=.14)
  axs[0].plot(s.elapsed_minutes,s.Mel_EDI,color=C[0],lw=.9,label='Current mEDI');axs[0].plot(s.elapsed_minutes,10**s.past_log_mean6,color=C[1],lw=.9,label='Prior geometric mean');axs[0].set_yscale('log');axs[0].set_ylabel('mEDI (lx)');axs[0].legend(ncol=2,fontsize=8);axs[0].set_title(f'S2. Deterministically selected participant {pid}',loc='left')
  axs[1].plot(s.elapsed_minutes,s.D6,color='#555555',lw=.8);axs[1].axhline(.3,color=C[1],ls='--',lw=.8);axs[1].axhline(-.3,color=C[0],ls='--',lw=.8);axs[1].set_ylabel('D6 (log10 units)')
  for side,marker,c in [('bright','^',C[1]),('dark','v',C[0])]:
   ids=p.loc[p.id.eq(pid),side+'_row_id'];ss=s[s.row_id.isin(ids)];axs[1].scatter(ss.elapsed_minutes,ss.D6,marker=marker,c=c,s=35)
  axs[2].scatter(s.elapsed_minutes,s.observed_mm,s=12,c='#222222',label='Observed',zorder=5)
  for m,c in [('M0',C[0]),('M1',C[2]),('MH_geo',C[3])]:axs[2].plot(s.elapsed_minutes,s['pred_'+m+'_mm'],lw=.8,c=c,label=m)
  axs[2].set_ylabel('Diameter (mm)');axs[2].set_xlabel('Nominal minutes since field start');axs[2].legend(ncol=4,fontsize=8)
  footer(fig,'First participant ID with ≥100 current-valid light points and a frozen principal pair; selection did not use pupil values or gain.\nAll field exposure times are shown; diameter and predictions appear only at original evaluation points. Gaps are retained; no scene labels.');export(fig,'Supplementary_S2_person',pdf)
  zz=tab('BOUNDED_COMPARISON_SUMMARY.tsv');fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.7));fig.subplots_adjust(left=.14,right=.98,wspace=.65,bottom=.20)
  forest(ax,zz[zz.metric.isin(['M0','MH','M1','MH_geo','Bounded'])],['M0','MH','M1','MHgeo','Bounded'],'Participant-equal MAE (mm)',C)
  z=zz[zz.metric.str.contains('minus')];forest(ay,z,['Bounded − M0','Bounded − MH','Bounded − M1','Bounded − MHgeo'],'Paired MAE difference (mm)',C[:4]);ay.axvline(0,color='#555555',lw=.8)
  ax.set_title('S3a. Public bounded-model baseline',loc='left');ay.set_title('S3b. Original models as comparators',loc='left');footer(fig,'Post hoc: 83 people / 9,338 identical points. Unmodified author formula and fitting code, refit inside each original outer fold.\nBounded training retains source participant-by-light-bin medians; evaluation uses individual held-out points. Conditional paired intervals.');export(fig,'Supplementary_S3_bounded',pdf)
  bb=tab('REFIT_BOOTSTRAP_REPLICATES.tsv');pe=tab('A_participant_errors.tsv',P);v=(pe.M0-pe.M1).to_numpy();ix=np.random.default_rng(20261124).integers(0,83,(5000,83));conditional=v[ix].mean(1);fig,ax=plt.subplots(figsize=(8,4.6));fig.subplots_adjust(bottom=.22)
  ax.hist(conditional,bins=35,density=True,histtype='step',color=C[0],lw=1.5,label='5,000 fixed-OOF resamples');ax.hist(bb.M0_minus_M1,bins=30,density=True,histtype='step',color=C[2],lw=1.5,label='1,000 full-refit resamples');ax.axvline(v.mean(),color='#555555',ls='--');ax.set_xlabel('MAE(M0) − MAE(M1) (mm)');ax.set_ylabel('Density');ax.legend();ax.set_title('S4. Participant resampling with and without refitting',loc='left')
  footer(fig,'Post hoc refitting: 1,000/1,000 successful; frequency-weighted training and evaluation; each original person stays in one original fold.\nRefit percentile range 0.104–0.147 mm; fixed-OOF range 0.109–0.150 mm. Neither is an independent external-validation interval.');export(fig,'Supplementary_S4_refit',pdf)
  fig,axs=plt.subplots(2,3,figsize=(10.5,7.3));fig.subplots_adjust(hspace=.6,wspace=.6,left=.1,bottom=.12)
  for ax,spec in zip(axs.flat,sorted(dire.spec.unique())):
   z=dire[dire.spec.eq(spec)&dire.direction.eq('gap')].set_index('model').loc[MODELS];forest(ax,z,['M0','MH','M1','MHgeo','M1arith'],'Bright − dark bias (mm)');ax.axvline(0,color='#555555',lw=.8);ax.set_title(f'{spec}\n{z.participants.iloc[0]} people / {z.pairs.iloc[0]} pairs',fontsize=8)
  axs.flat[-1].axis('off');axs.flat[-1].text(0,.85,'S5. Frozen matching sensitivities\n\nSame pair identities and full-set OOF fits.\n30-second set: 9,667 points.\nPrespecified original models;\npost hoc representation controls.\n95% conditional person intervals.',va='top',fontsize=9);export(fig,'Supplementary_S5_matching',pdf)
  fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.8));fig.subplots_adjust(left=.09,right=.98,wspace=1.1,bottom=.22)
  rf=tab('refold_sensitivity.tsv',R/'results/phase1/20261124T163650_766935');dc=next(x for x in rf if 'delta' in x.lower());ax.plot(range(5),rf[dc],'-o',color=C[2]);ax.axhline(.12904174623254225,color=C[0],ls='--');ax.set_xticks(range(5),[f'Partition {i+1}' for i in range(5)],rotation=25);ax.set_ylabel('M0 − M1 MAE (mm)');ax.set_title('S6a. Alternative grouped partitions',loc='left')
  rows=[]
  for fn,metric,label in [('C_results.tsv','C30_minus_C60','30 s − 60 s, same points'),('D_results.tsv','D0_minus_D1','With elapsed-time spline'),('B1_results.tsv','M0_minus_M1','Nested alpha tuning')]:
   z=old(fn);r=z[z.metric.eq(metric)].iloc[0].copy();r['label']=label;rows.append(r)
  z=pd.DataFrame(rows);forest(ay,z,z.label.tolist(),'Paired MAE improvement (mm)');ay.axvline(0,color='#555555',lw=.8);ay.set_title('S6b. Retained sensitivity analyses',loc='left');footer(fig,'83 people / 9,338 points. Refolding is prespecified; window, elapsed-time and tuning comparisons are post hoc.\nThe five partition values are separate refits, not independent observations for a pooled confidence interval.');export(fig,'Supplementary_S6_robustness',pdf)
  o=tab('OOF_supplementary_common9338.tsv',P);fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.7));fig.subplots_adjust(wspace=.55,bottom=.20)
  for m,c in zip(['M0','MH','M1'],C):ax.hist(o['pred_'+m+'_mm'],bins=np.linspace(0,9,46),histtype='step',label=m,color=c)
  ax.axvline(1,color='#555555',ls='--');ax.axvline(9,color='#555555',ls='--');ax.legend();ax.set_xlabel('Original predicted diameter (mm)');ax.set_ylabel('Evaluation points');ax.set_title('S7a. Prediction range',loc='left')
  z=old('E2_results.tsv');forest(ay,z[z.metric.str.startswith('MAE_')],['M0','MH','M1'],'MAE after [1,9] mm clipping');ay.set_title('S7b. Diagnostic output truncation',loc='left');footer(fig,'Post hoc diagnostic on 83 people / 9,338 points. M1 has eight predictions below 1 mm in five people; all are positive.\n[1,9] mm is a diagnostic range, not an absolute physiological limit. Unclipped predictions remain primary.');export(fig,'Supplementary_S7_range',pdf)
  area=tab('C_area_summary.tsv',E);fig,(ax,ay)=plt.subplots(1,2,figsize=(10.5,4.8));fig.subplots_adjust(left=.12,wspace=.55,bottom=.22)
  z=area[area.metric.isin(MODELS)].set_index('metric').loc[MODELS];forest(ax,z,['M0','MH','M1','MHgeo','M1arith'],'Equivalent area MAE (mm²)');ax.set_title('S8a. Derived circular aperture',loc='left')
  z=ar[ar.spec.eq('60s_D0.30_cal0.10')];ay.axhline(0,color='#555555',lw=.8)
  for j,(side,marker) in enumerate([('bright','o'),('dark','s')]):
   zz=z[z.direction.eq(side)].set_index('model').loc[MODELS];y=zz.estimate.to_numpy();x=np.arange(5)+(j-.5)*.18;ay.errorbar(x,y,yerr=[y-zz.lower95,zz.upper95-y],fmt=marker,color='#555555',capsize=3,label=side);ay.scatter(x,y,c=C,s=30,marker=marker,zorder=4)
  ay.set_xticks(range(5),['M0','MH','M1','MHgeo','M1arith'],rotation=25);ay.set_ylabel('Observed − predicted area (mm²)');ay.legend();ay.set_title('S8b. Directional area errors',loc='left');footer(fig,'Post hoc area = πd²/4, computed rowwise after checking positive diameters. Main set 83/9,338; direction set 57/87.\nGeometry derived from the same diameters, not an independent measurement, retinal illuminance or comfort outcome.');export(fig,'Supplementary_S8_area',pdf)
  fig,axs=plt.subplots(2,3,figsize=(10.5,7.5));fig.subplots_adjust(left=.10,wspace=.6,hspace=.55,bottom=.12)
  for ax,spec in zip(axs.flat,sorted(ar.spec.unique())):
   z=ar[ar.spec.eq(spec)&ar.direction.eq('gap')].set_index('model').loc[MODELS];forest(ax,z,['M0','MH','M1','MHgeo','M1arith'],'Bright − dark area bias (mm²)');ax.axvline(0,color='#555555',lw=.8);ax.set_title(f'{spec}\n{z.participants.iloc[0]} people / {z.pairs.iloc[0]} pairs',fontsize=8)
  axs.flat[-1].axis('off');axs.flat[-1].text(0,.8,'S9. Derived area sensitivity\n\nPost hoc transformation.\nOriginal frozen pair identities.\n95% conditional person intervals.\nNarrowest set: 13 people / 16 pairs.\nNo independent validation claim.',va='top');export(fig,'Supplementary_S9_area_matching',pdf)
 # Exact plotting inputs are archived rather than manually transcribed values.
 for n,root in [('A_results.tsv',P),('A_participant_errors.tsv',P),('B2_results.tsv',P),('B_metric_summary.tsv',E),('D_direction_mm_all.tsv',E),('E1_all10082_results.tsv',P),('C_area_summary.tsv',E),('D_direction_mm2_all.tsv',E)]:tab(n,root).to_csv(O/('PLOT_SOURCE_'+n),sep='\t',index=False,float_format='%.17g')
 print('Exported five core and nine supplementary figures, PDF/SVG/600 DPI PNG.')
if __name__=='__main__':main()
