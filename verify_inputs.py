from pathlib import Path
import hashlib,json
q=Path(__file__).resolve().parent
rows=json.loads((q/'INPUT_MANIFEST.json').read_text())
for r in rows:
 p=q/r['path'];assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'],r['path']
print('Verified',len(rows),'packaged input identities.')
