from pathlib import Path
import pandas as pd,hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'benv_extension/results'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];before={}
for phase,p in [('Phase0',R/'freeze_manifest.tsv'),('Phase1',R/'results/phase1/20261124T163650_766935/output_manifest.tsv'),('Phase2',R/'phase2/SHA256_MANIFEST.tsv')]:
 d=pd.read_csv(p,sep='\t')
 for z in d.itertuples():
  actual=sha(R/z.path);rows.append(dict(phase=phase,path=z.path,expected=z.sha256,actual=actual,match=actual==z.sha256));before[z.path]=actual
 before[str(p.relative_to(R))]=sha(p)
for p in [R/'reports/PHASE0_REPORT_CN.md',R/'reports/PHASE1_REPORT_CN.md',R/'reports/PHASE2_FINAL_REPORT_CN.md',R/'analysis_contract.json',R/'PROJECT_RULES.json']:p.read_text();before[str(p.relative_to(R))]=sha(p)
pd.DataFrame(rows).to_csv(O/'HISTORICAL_PREFLIGHT.tsv',sep='\t',index=False)
assert all(x['match'] for x in rows)
(O/'HISTORICAL_BASELINE_HASHES.json').write_text(json.dumps(before,indent=2,ensure_ascii=False))
proto=dict(stage='BENV_FINAL_ENGINEERING_EXTENSION_AND_MANUSCRIPT',analysis_status='POST_PHASE2_ENGINEERING_SUPPLEMENTARY',ENGINEERING_SUPPLEMENT_AUTHORIZATION=True,MANUSCRIPT_AUTHORIZATION=True,PRIMARY_ESTIMAND_MODIFICATION_AUTHORIZATION=False,LARGE_SCALE_NEW_DATA_DOWNLOAD_AUTHORIZATION=False,NEW_EXPERIMENT_AUTHORIZATION=False,SUBMISSION_AUTHORIZATION=False,bootstrap_replicates=5000,bootstrap_seed=20261124,B_models=['P0','PH','P1','M0_joint','MH_joint','M1_joint'],alpha=.01,main_cohort=9338,main_people=83,primary_unchanged=True,area='pi*d^2/4, require every diameter positive, reuse saved OOF',D_30s_completion='Phase2 saved MH_geo/M1_arith cover only 9338 60s rows. To fulfill five models for all five frozen pair sets, fit only their prespecified 30s counterparts on original 9667-row 30s set with identical frozen formulas, alpha, weights, outer folds; no refit of original three models or 60s five models. Explicit supplementary implementation completion, no model selection.',photopic_gate='Only author-corrected true phot_lux, unit/source/code verified before B fits; otherwise DATA_NOT_QUALIFIED. No large spectral archive.',scene='Only joinable source labels, else UNKNOWN; never infer spatial categories from light levels',scope='Not preregistered before Phase1 or Phase2 outcome access; manuscript COMPLETE_DRAFT pending real author review')
(O/'AUTHORIZATION_AND_ENGINEERING_PROTOCOL.json').write_text(json.dumps(proto,ensure_ascii=False,indent=2));print(pd.DataFrame(rows).groupby('phase').match.agg(['count','all']).to_string())
