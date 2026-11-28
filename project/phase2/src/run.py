#!/usr/bin/env python3
"""One Phase 2 entry point. No Phase0/1 mutation and no manuscript/Phase3."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json,traceback,argparse,shlex
ROOT=Path(__file__).resolve().parents[2]
from analyze import run_analysis,dump,save,sha,ALPHAS,SEED,LABEL,errors,summary,direction_MH,P1
import pandas as pd

def refresh(out):
 old=pd.read_csv(P1/'OOF_primary60.tsv',sep='\t');c=pd.read_csv(out/'OOF_supplementary_common9338.tsv',sep='\t');b=pd.read_csv(out/'OOF_B1_nested.tsv',sep='\t');s=pd.read_csv(out/'OOF_E1_strategies.tsv',sep='\t');e=pd.read_csv(out/'OOF_E2_clipped.tsv',sep='\t')
 summary(errors(old,['M0','MH','M1']),[('A1_M0_minus_MH','M0','MH'),('A2_MH_minus_M1','MH','M1'),('A3_M0_minus_M1','M0','M1')],'A',out)
 summary(errors(b,['M0','MH','M1']),[('M0_minus_MH','M0','MH'),('MH_minus_M1','MH','M1'),('M0_minus_M1','M0','M1')],'B1',out)
 summary(errors(c,['M0','MH','M1','MH_geo','M1_arith']),[('M0_minus_MH_geo','M0','MH_geo'),('MH_minus_MH_geo','MH','MH_geo'),('M0_minus_M1_arith','M0','M1_arith'),('M1_arith_minus_M1','M1_arith','M1'),('MH_geo_minus_M1','MH_geo','M1'),('MH_minus_M1_arith','MH','M1_arith')],'B2',out)
 summary(errors(c,['M0','C30','M1']),[('C0_minus_C30','M0','C30'),('C0_minus_C60','M0','M1'),('C30_minus_C60','C30','M1')],'C',out)
 summary(errors(c,['D0','D1']),[('D0_minus_D1','D0','D1')],'D',out)
 for task,z in [('E1_all10082',s),('E1_9338',s[s.complete60]),('E1_744',s[~s.complete60])]:summary(errors(z,['S','H']),[('S_minus_H','S','H')],task,out)
 summary(errors(e,['M0','MH','M1']),[('M0_minus_M1','M0','M1'),('MH_minus_M1','MH','M1')],'E2',out);direction_MH(out)
 save(pd.concat([pd.read_csv(p,sep='\t') for p in sorted(out.glob('*_results.tsv')) if 'direction' not in p.name and not p.name.startswith('._')],ignore_index=True),out/'ALL_SUMMARY_RESULTS.tsv')

def manifest(out):
 paths=[p for p in (ROOT/'phase2').rglob('*') if p.is_file() and not p.name.startswith('._') and p.name not in ['SHA256_MANIFEST.tsv','output_manifest.tsv'] and '__pycache__' not in p.parts]
 paths += [ROOT/'reports'/p for p in ['PHASE2_FINAL_REPORT_CN.md','PUBLICATION_READINESS.md','CLAIM_EVIDENCE_MATRIX.tsv','MANUSCRIPT_RESULTS_INVENTORY.tsv']]
 data=pd.DataFrame(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(set(paths)))
 data.to_csv(out/'output_manifest.tsv',sep='\t',index=False);data.to_csv(ROOT/'phase2/SHA256_MANIFEST.tsv',sep='\t',index=False)
 # Do not save an additional self-referential audit that would invalidate this manifest.
 for z in data.itertuples():assert sha(ROOT/z.path)==z.sha256
 return len(data)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--resume',type=Path,help='reuse all saved OOF, independently verify, regenerate tables/figures/reports; no refits');args=parser.parse_args();stamp=datetime.now(ZoneInfo('Asia/Shanghai')).strftime('%Y%m%dT%H%M%S_%f')
 if args.resume:
  out=args.resume.resolve();assert out.is_dir() and out.is_relative_to(ROOT/'phase2/runs');assert (out/'history_baseline_hashes.json').exists();refresh(out)
 else:
  out=ROOT/'phase2/runs'/stamp;out.mkdir(parents=True)
  protocol=dict(analysis_status=LABEL,PHASE2_AUTHORIZATION=True,SUPPLEMENTARY_OUTCOME_ANALYSIS_AUTHORIZATION=True,PRIMARY_ESTIMAND_MODIFICATION_AUTHORIZATION=False,MANUSCRIPT_AUTHORIZATION=False,bootstrap_seed=SEED,bootstrap_replicates=5000,alpha_grid=ALPHAS,inner_folds=5,inner_seed_rule='2026112400+outer_fold',alpha_selection='outer training people only; mean participant MAE; ties pick smallest alpha',current_primary_unchanged=True,elapsed_time='minutes from first Field filename timestamp, no future duration',time_basis='3 uniform knots quadratic include_bias=False linear extrapolation, train-only person-weighted scaling',clip_diagnostic_range_mm=[1,9],source_phase1=str(P1.relative_to(ROOT)),status='Phase2 only, not preregistered before Phase1 unblinding',actual_command=shlex.join([sys.executable,'-B',*sys.argv]),created_at=stamp)
  dump(out/'PHASE2_AUTHORIZATION_AND_PROTOCOL.json',protocol)
  print('START',out,flush=True)
  try:run_analysis(out)
  except Exception as e:dump(out/'FAILURE.json',dict(error=str(e),traceback=traceback.format_exc()));raise
 dump(out/'B2_INTERPRETIVE_CONTRAST_DISCLOSURE.json',dict(analysis_status=LABEL,contrasts=['MH_geo_minus_M1','MH_minus_M1_arith'],first_execution='Computed after viewing planned B2 models in original Phase2 run, to report fair-summary interpretation transparently',prespecified_before_phase1=False,prespecified_in_initial_phase2_record=False,additional_fits=0,primary_replacement=False))
 from verify import verify
 from figures import generate
 from literature import build
 from report import create
 verify(out);build(out);generate(out);verdict=create(out)
 dump(out/'ACTUAL_COMMANDS.json',dict(initial_authorized_model_command='/Users/zy/.codex/tools/scientific-python/bin/python -B phase2/src/run.py',current_command=shlex.join([sys.executable,'-B',*sys.argv]),cwd=str(ROOT),finalized_at_Asia_Shanghai=stamp,resumed=bool(args.resume),commands_and_artifacts='Model launch stdout and dependency installation logs under phase2/logs; archived protocol records initial execution. Resume recomputes statistics/figures from serialized OOF.'))
 print('REPORT',ROOT/'reports/PHASE2_FINAL_REPORT_CN.md',flush=True);print('PUBLICATION',verdict,flush=True)
 z=json.loads((out/'historical_primary_verification.json').read_text());print('PHASE1_PRIMARY_UNCHANGED',json.dumps(z,ensure_ascii=False),flush=True);print('MANUSCRIPT_AUTHORIZATION = FALSE; PHASE3_NOT_STARTED; SHA256_MANIFEST = phase2/SHA256_MANIFEST.tsv',flush=True)
 # Flush stdout before hashing a redirected execution log; emit nothing afterwards.
 sys.stdout.flush();sys.stderr.flush();manifest(out)
if __name__=='__main__':main()
