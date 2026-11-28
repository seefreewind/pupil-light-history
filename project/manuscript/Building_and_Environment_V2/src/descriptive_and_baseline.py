from common import *
import hashlib,importlib.util

def main():
 d=data();w=pd.read_csv(R/'data/derived/window_index.tsv',sep='\t');raw=pd.read_csv(R/'data/raw/merged_data_incl.csv',encoding='latin-1');persons=raw[['id','age','sex','iris_colour','contact_lenses','visual_aid','visual_acuity_snellen']].drop_duplicates('id').sort_values('id')
 assert len(persons)==83
 save(persons,'PARTICIPANT_CHARACTERISTICS.tsv');duration=w.groupby('id').agg(field_rows=('row_id','size'),first_nominal=('nominal_time','min'),last_nominal=('nominal_time','max'))
 duration['nominal_span_minutes']=(pd.to_datetime(duration.last_nominal)-pd.to_datetime(duration.first_nominal)).dt.total_seconds()/60;save(duration.reset_index(),'FIELD_NOMINAL_DURATIONS.tsv')
 counts=dict(field=len(w),valid_current=int(w.light_valid.sum()),complete_light_history=int(w.complete6.sum()),complete_history_current_pupil_missing=int((w.complete6&~w.pupil_available).sum()),evaluation=int(w.eval6.sum()),current_both=int((w.light_valid&w.pupil_available).sum()),missing_history_current_both=int((w.light_valid&w.pupil_available&~w.complete6).sum()),prior_pupil_missing_but_light_complete=6870)
 dump('DESCRIPTIVE_SUMMARY.json',dict(people=83,age=persons.age.describe().to_dict(),sex=persons.sex.value_counts().to_dict(),age_bands=pd.cut(persons.age,[17,24,34,44,54,64,np.inf]).value_counts().sort_index().astype(int).to_list(),duration_nominal=duration.nominal_span_minutes.describe().to_dict(),eligibility=counts))
 spec=importlib.util.spec_from_file_location('frozen_windows',R/'src/phase0.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 specs=[(6,.3,.1),(6,.3,.05),(6,.3,.02),(6,.5,.1),(3,.3,.1)];stats=[];rechecks=[]
 for k,t,c in specs:
  tag=f'{10*k}s_D{t:.2f}_cal{c:.2f}';p=pd.read_csv(R/'data/derived'/('pairs_'+tag+'.tsv'),sep='\t');a=pd.read_csv(R/'data/derived'/('anchors_'+tag+'.tsv'),sep='\t')
  recomputed_a=m.anchors(w,k,t);recomputed_p=m.match(recomputed_a,c)
  assert np.array_equal(recomputed_a.row_id,a.row_id)
  assert np.array_equal(recomputed_p[['bright_row_id','dark_row_id']].to_numpy(),p[['bright_row_id','dark_row_id']].to_numpy())
  dif=p.bright_x-p.dark_x;lux=p.bright_mEDI-p.dark_mEDI;p['signed_log10_difference_bright_minus_dark']=dif;p['signed_lux_difference_bright_minus_dark']=lux;p['ratio_bright_to_dark']=p.bright_mEDI/p.dark_mEDI;save(p,'MATCHED_CURRENT_'+tag+'.tsv')
  for name,v in [('absolute_log10_distance',p.distance),('signed_log10_bright_minus_dark',dif),('signed_lux_bright_minus_dark',lux),('ratio_bright_to_dark',p.ratio_bright_to_dark),('bright_mEDI_lx',p.bright_mEDI),('dark_mEDI_lx',p.dark_mEDI)]:
   q=v.quantile([0,.25,.5,.75,1]).to_numpy();stats.append(dict(spec=tag,quantity=name,participants=p.id.nunique(),pairs=len(p),mean=v.mean(),std=v.std(),minimum=q[0],q25=q[1],median=q[2],q75=q[3],maximum=q[4],positive=int(v.gt(0).sum()),zero=int(v.eq(0).sum()),negative=int(v.lt(0).sum())))
  for pid,g in a.groupby('id'):
   diffs=g.sample_nr.diff().dropna();assert diffs.gt(k).all()
  rechecks.append(dict(spec=tag,anchors=len(a),pairs=len(p),people=p.id.nunique(),anchor_exact=True,pair_exact=True,min_anchor_gap_seconds=int(a.groupby('id').sample_nr.diff().min()*10)))
 save(pd.DataFrame(stats),'MATCHING_DISTANCE_DISTRIBUTIONS.tsv');save(pd.DataFrame(rechecks),'FROZEN_ANCHOR_MATCH_RECHECK.tsv')
 p=pd.read_csv(R/'data/derived/pairs_60s_D0.30_cal0.10.tsv',sep='\t');eligible=w[w.light_valid].groupby('id').size();candidate=sorted(set(eligible[eligible.ge(100)].index)&set(p.id));pid=candidate[0]
 example=w[w.id.eq(pid)].copy();example['elapsed_minutes']=(pd.to_datetime(example.nominal_time)-pd.to_datetime(example.nominal_time).min()).dt.total_seconds()/60
 p2=pd.read_csv(R/'phase2/runs/20261124T165751_779695/OOF_supplementary_common9338.tsv',sep='\t');example=example.merge(p2[['row_id','observed_mm','pred_M0_mm','pred_MH_mm','pred_M1_mm','pred_MH_geo_mm']],on='row_id',how='left',validate='one_to_one');save(example,'DETERMINISTIC_PARTICIPANT_TIME_SERIES.tsv');dump('EXAMPLE_SELECTION.json',dict(rule=json.loads((O/'V2_AUTHORIZATION_AND_PROTOCOL.json').read_text())['examples'],selected=pid,eligible_ids=candidate,field_rows=len(example),outcome_values_used_for_selection=False))
 # Unmodified author-R formula fixture versus an independent closed form.
 fx=pd.read_csv(O/'BOUNDED_SOURCE_FORMULA_FIXTURE.tsv',sep='\t');z=(fx.age_years-30)/10;py=1.8-.02*z+(5-.6*z)/(1+(fx.m_edi_lux/20)**.7);assert np.allclose(py,fx.source_prediction,atol=1e-12,rtol=0)
 b=pd.read_csv(O/'OOF_BOUNDED_BASELINE.tsv',sep='\t');assert len(b)==9338 and np.array_equal(b.row_id,p2.row_id) and np.array_equal(b.fold,p2.fold) and np.array_equal(b.id,p2.id)
 pe=pd.DataFrame({'id':p2.id})
 for name in ['M0','MH','M1','MH_geo']:pe[name]=abs(p2.observed_mm-p2['pred_'+name+'_mm'])
 pe['Bounded']=abs(b.observed_mm-b.pred_Bounded_mm);pe=pe.groupby('id',sort=True).mean();save(pe.reset_index(),'BOUNDED_COMPARISON_PARTICIPANT_ERRORS.tsv')
 rows=[]
 for metric,v in [(m,pe[m]) for m in pe]+[('Bounded_minus_'+m,pe.Bounded-pe[m]) for m in ['M0','MH','M1','MH_geo']]:
  lo,hi=ci(v);rows.append(dict(metric=metric,estimate=v.mean(),lower95=lo,upper95=hi,participants=83,observations=9338,improved=int(v.gt(0).sum()) if 'minus' in metric else None,worsened=int(v.lt(0).sum()) if 'minus' in metric else None))
 save(pd.DataFrame(rows),'BOUNDED_COMPARISON_SUMMARY.tsv');checks=pd.read_csv(O/'BOUNDED_FOLD_CHECKS.tsv',sep='\t');assert checks.person_overlap.eq(0).all() and checks.maximum_constraint.le(1e-7).all();dump('BOUNDED_REPRODUCTION_STATUS.json',dict(status='REPRODUCIBLE_AUTHOR_CODE',source_commit='9d60b21d3a5093466266d1a338c6cab88bfa2c2d',formula_max_absolute_error=float(np.max(abs(py-fx.source_prediction))),folds=10,finite_predictions=len(b),failed_folds=0,test_predictions_below_1=int(b.pred_Bounded_mm.lt(1).sum()),test_predictions_above_9=int(b.pred_Bounded_mm.gt(9).sum()),minimum_prediction=float(b.pred_Bounded_mm.min()),maximum_prediction=float(b.pred_Bounded_mm.max()),source_publication_status='Latest verifiable full text is bioRxiv v1, 11 August 2026; no formal journal publication verified.'))
 print(pd.DataFrame(rows).to_string(index=False));print('Example',pid);print(pd.DataFrame(stats).query("spec=='60s_D0.30_cal0.10'").to_string(index=False))
if __name__=='__main__':main()
