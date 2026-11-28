"""Phase0: raw outcome strings become missingness immediately; never numeric outcomes."""
from pathlib import Path
import csv,hashlib,json,sys,platform
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'data/derived'; OUT.mkdir(exist_ok=True)
PHASE0_AUTHORIZATION=True
FORMAL_OUTCOME_MODEL_AUTHORIZATION=False
MANUSCRIPT_AUTHORIZATION=False
SEED=20261124
NA={'','NA','NaN','nan','NAN','NULL','null'}
def blinded_read():
    rows=[]
    with (ROOT/'data/raw/merged_data_incl.csv').open(encoding='latin-1',newline='') as h:
        for idx,r in enumerate(csv.DictReader(h)):
            available=r.pop('diameter_3d').strip() not in NA
            rows.append({**{k:r[k] for k in ['id','sample_nr','Original file','exp_phase','age','Mel_EDI']},'pupil_available':available,'row_id':idx})
    d=pd.DataFrame(rows)
    for k in ['sample_nr','age','Mel_EDI']:d[k]=pd.to_numeric(d[k],errors='coerce')
    assert not d.duplicated(['id','sample_nr']).any()
    assert (d.groupby('id',sort=False).sample_nr.diff().dropna()==1).all()
    return d

def anchors(f,k,threshold):
    kept=[]
    for pid,g in f.groupby('id',sort=False):
        last=-np.inf; used=False; prev=None
        for r in g.to_dict('records'):
            D=r[f'D{k}']; direction=1 if D>=threshold else -1 if D<=-threshold else 0
            key=(r['segment'],direction)
            if key!=prev:used=False
            prev=key
            if direction and not used and r['pupil_available'] and r['sample_nr']-last>k:
                kept.append({**r,'direction':direction});last=r['sample_nr'];used=True
    return pd.DataFrame(kept)

def match(a,limit):
    pairs=[]
    for pid,g in a.groupby('id',sort=True):
        b=g[g.direction.eq(1)].sort_values('sample_nr');d=g[g.direction.eq(-1)].sort_values('sample_nr')
        if not len(b) or not len(d):continue
        dist=np.abs(b.x.to_numpy()[:,None]-d.x.to_numpy()[None,:]);n,m=dist.shape
        # Dummy assignments: penalty > max possible total distance, so cardinality dominates.
        penalty=(min(n,m)+1)*(limit+1)
        cost=np.full((n,m+n),penalty);cost[:,:m]=np.where(dist<=limit,dist,penalty*3)
        ri,ci=linear_sum_assignment(cost)
        optimum=cost[ri,ci].sum(); fixed_cost=0.; available=set(range(m+n)); chosen=[]
        # Lexicographic sample_nr tie break, preserving the primary cardinality/distance optimum.
        for i in range(n):
            for j in sorted(available):
                remaining=sorted(available-{j})
                sub=cost[i+1:,remaining]
                residual=0. if not sub.shape[0] else sub[linear_sum_assignment(sub)].sum()
                if abs(fixed_cost+cost[i,j]+residual-optimum)<1e-10:
                    chosen.append(j);available.remove(j);fixed_cost+=cost[i,j];break
            else:raise AssertionError('tie refinement failed')
        ri=np.arange(n);ci=np.array(chosen)
        for i,j in zip(ri,ci):
            if j>=m or dist[i,j]>limit:continue
            br=b.iloc[i];dr=d.iloc[j]
            pairs.append(dict(id=pid,bright_row_id=int(br.row_id),dark_row_id=int(dr.row_id),bright_sample=int(br.sample_nr),dark_sample=int(dr.sample_nr),bright_mEDI=br.Mel_EDI,dark_mEDI=dr.Mel_EDI,bright_x=br.x,dark_x=dr.x,distance=dist[i,j],bright_direction='brightening',dark_direction='darkening'))
    p=pd.DataFrame(pairs)
    if len(p):assert not p.bright_row_id.duplicated().any() and not p.dark_row_id.duplicated().any()
    return p

def run():
    assert hashlib.sha256((ROOT/'data/raw/merged_data_incl.csv').read_bytes()).hexdigest()=='8da5d1ff490b4f741e686e2903f8d16493042f4c69859ccca83e402fd9f737bd', 'STOP: input version mismatch'
    d=blinded_read();sat=pd.read_csv(ROOT/'data/raw/sat_files.csv').rename(columns={'ID':'id','File name':'Original file'})
    assert not sat.duplicated(['id','Original file']).any()
    d=d.merge(sat[['id','Original file']].assign(saturated=True),how='left',on=['id','Original file'],validate='one_to_one',sort=False).sort_values('row_id')
    d['saturated']=d.saturated.eq(True)
    d['light_valid']=np.isfinite(d.Mel_EDI)&(d.Mel_EDI>0)&~d.saturated
    d['x']=np.log10(d.Mel_EDI.where(d.light_valid))
    d['segment']=((d.id!=d.id.shift())|(d.exp_phase!=d.exp_phase.shift())|(d.sample_nr.diff()!=1)).cumsum()
    d['nominal_time']=pd.to_datetime(d['Original file'].str.replace('.csv','',regex=False),format='%Y%m%d%H%M%S')
    f=d[d.exp_phase.eq('Field')].copy()
    idx=[]
    for k in [3,6]:
        lagx=pd.concat([f.groupby('segment').x.shift(j).rename(f'lag{j}') for j in range(1,k+1)],axis=1)
        f[f'past_log_mean{k}']=lagx.mean(axis=1).where(lagx.notna().all(axis=1))
        f[f'log_past_arith_mean{k}']=np.log10((10**lagx).mean(axis=1)).where(lagx.notna().all(axis=1))
        f[f'complete{k}']=f.light_valid&lagx.notna().all(axis=1)
        f[f'D{k}']=(f.x-f[f'past_log_mean{k}']).where(f[f'complete{k}'])
        for j in range(1,k+1):
            f[f'lag{j}_row_id']=f.groupby('segment').row_id.shift(j)
        f[f'eval{k}']=f[f'complete{k}']&f.pupil_available
    f.to_csv(OUT/'window_index.tsv',sep='\t',index=False)
    # Unique affected candidate endpoints, with disjoint reasons and overlap explicitly recorded.
    f['history_sat']=pd.concat([f.groupby('segment').saturated.shift(j).fillna(False) for j in range(1,7)],axis=1).any(axis=1)
    f['history_other_invalid']=pd.concat([f.groupby('segment').apply(lambda g:(~g.light_valid&~g.saturated).shift(j),include_groups=False).reset_index(level=0,drop=True).reindex(f.index).fillna(False) for j in range(1,7)],axis=1).any(axis=1)
    f['boundary60']=f.groupby('segment').cumcount()<6
    f['current_invalid']=~f.light_valid
    f['pupil_missing']=~f.pupil_available
    reasoncols=['id','row_id','sample_nr','saturated','current_invalid','history_sat','history_other_invalid','boundary60','pupil_missing','complete6','eval6']
    f[reasoncols].to_csv(OUT/'saturation_missing.tsv',sep='\t',index=False)
    f.groupby(reasoncols[3:]).size().rename('n').reset_index().to_csv(OUT/'missing_overlap.tsv',sep='\t',index=False)
    cov=f.groupby('id').agg(field_rows=('row_id','size'),valid_current=('light_valid','sum'),pupil_available=('pupil_available','sum'),current_both=('pupil_available',lambda z:int((z&f.loc[z.index,'light_valid']).sum())),complete60=('complete6','sum'),eval60=('eval6','sum'),complete30=('complete3','sum'),eval30=('eval3','sum'),saturated=('saturated','sum'))
    cov['evaluable_fraction']=cov.eval60/cov.field_rows
    cov.to_csv(OUT/'participant_coverage.tsv',sep='\t')
    stats=dict(participants=d.id.nunique(),rows=len(d),field=len(f),valid_current=int(f.light_valid.sum()),current_both=int((f.light_valid&f.pupil_available).sum()),complete60=int(f.complete6.sum()),eval60=int(f.eval6.sum()),eval60_people=f.loc[f.eval6,'id'].nunique(),complete30=int(f.complete3.sum()),eval30=int(f.eval3.sum()),sat_list=len(sat),sat_joined=int(d.saturated.sum()),sat_field=int(f.saturated.sum()),sat_people=f.loc[f.saturated,'id'].nunique(),missing_mEDI=int(f.Mel_EDI.isna().sum()),nonpositive=int(f.Mel_EDI.le(0).sum()),sat_current_missing=int((f.saturated&~f.light_valid).sum()),history_sat_endpoints=int(f.history_sat.sum()),history_sat_currentvalid=int((f.history_sat&f.light_valid).sum()),history_sat_boundarycomplete=int((f.history_sat&~f.boundary60).sum()),history_sat_only_loss=int((f.history_sat&~f.boundary60&f.light_valid&~f.history_other_invalid).sum()),sat_current_and_history=int((f.saturated&f.history_sat).sum()),history_sat_and_other=int((f.history_sat&f.history_other_invalid).sum()),history_sat_boundary=int((f.history_sat&f.boundary60).sum()))
    stats['time_delta_field']=f.groupby('segment').nominal_time.diff().dt.total_seconds().value_counts().to_dict()
    specs=[(6,.3,.1),(6,.3,.05),(6,.3,.02),(6,.5,.1),(3,.3,.1)]
    summaries=[]
    for k,t,l in specs:
        a=anchors(f,k,t);p=match(a,l);tag=f'{k*10}s_D{t:.2f}_cal{l:.2f}'
        a[['id','row_id','sample_nr','Mel_EDI','x',f'D{k}','direction','segment']].to_csv(OUT/f'anchors_{tag}.tsv',sep='\t',index=False)
        p.to_csv(OUT/f'pairs_{tag}.tsv',sep='\t',index=False)
        counts=p.groupby('id').size().reindex(cov.index,fill_value=0)
        counts.rename('pairs').to_csv(OUT/f'pair_contributions_{tag}.tsv',sep='\t')
        summaries.append(dict(spec=tag,people=int(counts.gt(0).sum()),pairs=len(p),bright=int(a.direction.eq(1).sum()),dark=int(a.direction.eq(-1).sum()),min_all=int(counts.min()),median_all=float(counts.median()),max_all=int(counts.max()),median_contributing=float(counts[counts>0].median()),ge2=int(counts.ge(2).sum()),ge3=int(counts.ge(3).sum()),distance_min=float(p.distance.min()),distance_median=float(p.distance.median()),distance_max=float(p.distance.max())))
    pd.DataFrame(summaries).to_csv(OUT/'pair_summary.tsv',sep='\t',index=False);stats['pairs']=summaries
    # Age-stratified allocation, minimize stratum occupancy then total occupancy; random seeded ties.
    people=d[['id','age']].drop_duplicates().sort_values('id');assert len(people)==d.id.nunique()
    people['age_band']=pd.cut(people.age,[17,24,34,44,54,64,np.inf],labels=['18-24','25-34','35-44','45-54','55-64','65+'])
    rng=np.random.default_rng(SEED);total=np.zeros(10,int);fold={}
    for band,g in people.groupby('age_band',observed=True,sort=True):
        local=np.zeros(10,int)
        for pid in rng.permutation(g.id):
            best=np.flatnonzero(local==local.min());best=best[total[best]==total[best].min()];j=int(rng.choice(best));fold[pid]=j+1;local[j]+=1;total[j]+=1
    people['fold']=people.id.map(fold);people.to_csv(ROOT/'folds.tsv',sep='\t',index=False)
    stats['fold_sizes']=people.groupby('fold').size().to_dict();stats['coverage_summary']=cov.agg(['min','median','max']).to_dict()
    (OUT/'audit.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False))
    print(json.dumps(stats,indent=2,ensure_ascii=False))
    return f,stats
if __name__=='__main__':run()
