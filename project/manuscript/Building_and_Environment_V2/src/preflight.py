"""Read and protect all historical manifests; freeze the limited V2 additions."""
from pathlib import Path
import csv,hashlib,json,datetime
V=Path(__file__).resolve().parents[1];R=V.parents[1];O=V/'results'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rows=[];baseline={}
 for label,p in [('original_freeze',R/'freeze_manifest.tsv'),('original_outcomes',R/'results/phase1/20261124T163650_766935/output_manifest.tsv'),('robustness',R/'phase2/SHA256_MANIFEST.tsv'),('V1',R/'manuscript/Building_and_Environment/SHA256_MANIFEST.tsv')]:
  for z in csv.DictReader(p.open(),delimiter='\t'):
   actual=sha(R/z['path']);rows.append(dict(group=label,path=z['path'],expected=z['sha256'],actual=actual,match=actual==z['sha256']));baseline[z['path']]=actual
  baseline[str(p.relative_to(R))]=sha(p)
 for p in [*sorted((R/'reports').glob('*.md')),R/'analysis_contract.json',R/'sources_manifest.tsv',R/'folds.tsv',R/'benv_extension/SHA256_MANIFEST.tsv']:
  if p.name.startswith('._'):continue
  p.read_text();baseline[str(p.relative_to(R))]=sha(p)
 assert all(z['match'] for z in rows),'Historical hash mismatch; stop before new analysis'
 with (O/'HISTORICAL_PREFLIGHT.tsv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
 dest=O/'PROTECTED_BASELINE.json'
 if dest.exists():assert json.loads(dest.read_text())==baseline,'Do not overwrite a changed historical baseline'
 else:dest.write_text(json.dumps(baseline,indent=2))
 protocol=dict(stage='BENV_V2_MAJOR_REVISION',analysis_status='POST_BENV_V1_SUPPLEMENTARY',frozen_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),MANUSCRIPT_REVISION_AUTHORIZATION=True,LIMITED_ROBUSTNESS_ANALYSIS_AUTHORIZATION=True,PRIMARY_ESTIMAND_MODIFICATION_AUTHORIZATION=False,NEW_EXPERIMENT_AUTHORIZATION=False,SUBMISSION_AUTHORIZATION=False,primary_preserved='83 people; 9338 exact keys; original folds; M0-M1; alpha .01',published_baseline='Obtain the latest verifiable author formula/code. If reproducible, refit within each original outer training fold on its 9338-point training subset, equal person weights; report any intentional departure from source bin-level fitting. No full-cohort coefficients. Otherwise NOT_REPRODUCIBLE; no alternative search.',refit_bootstrap=dict(attempts=1000,seed=20261126,unit='83 participant IDs with replacement; frequency vector multinomial(83,1/83)',folds='Each original ID and all its multiplicity remain in the original unique outer fold. No splitting duplicate IDs.',models=['M0','MH','M1'],alpha=.01,training_weight='frequency_i / (sum_training_frequency * n_i); sums to one; unsampled people absent',evaluation='mean of held-out per-person MAE weighted by sampled frequency, divided by 83; positive M0-M1 favours history',transform='Every replicate and outer fold refits input/design standardization, spline support and all coefficients from sampled training participants only.',failures='Exactly 1000 attempted frequency draws; never replace failed draws. Empty test fold is skipped. Empty training fold, nonfinite data/prediction, failed fit or missing sampled-person prediction invalidates the entire replicate and all model contrasts, with reason recorded. Summarize successful replicates and failure fraction; with fewer than 950 successful replicates no interval interpretation, report failure evidence.',interval='2.5th and 97.5th percentiles of successful complete replicate CV contrasts; sensitivity for empirical participant resampling and refitting conditional on original fold labels and acquisition cohort, not external validation.',synthetic_gate='Before numeric refitting, verify frequency weights equal explicit duplicated-person copies, train/test identity isolation, normalized weights, and positive/negative contrast sign.'),conditional_bootstrap=dict(replicates=5000,seed=20261124,preserve_original=True),examples='Select lexicographically first participant ID with at least 100 current-valid Field exposure points and at least one frozen principal pair. Plot all that participant Field times, actual records and OOF predictions; eligibility uses light/missingness/pair identities, never outcome values or model benefit.',scope='Only the two authorized new modelling analyses; descriptive matching and representative exposure plots; no additional windows, algorithms or significance search.')
 p=O/'V2_AUTHORIZATION_AND_PROTOCOL.json'
 if not p.exists():p.write_text(json.dumps(protocol,indent=2,ensure_ascii=False))
 print('Historical preflight PASS:',len(rows),'manifest entries;',len(baseline),'unique protected files. Protocol saved.')
if __name__=='__main__':main()
