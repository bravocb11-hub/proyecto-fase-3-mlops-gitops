import json,hashlib,subprocess,time,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[1]
d=json.loads((root/'deployment/desired.json').read_text()); m=json.loads((root/'models/manifest.json').read_text())
assert d['version']==m['version'] and d['sha256']==m['sha256'] and d['mode']=='human_review'
assert hashlib.sha256((root/'models/model.joblib').read_bytes()).hexdigest()==d['sha256']
subprocess.run(['docker','compose','up','-d','--build'],cwd=root,check=True)
for _ in range(60):
    try:
        with urllib.request.urlopen('http://localhost:8000/health',timeout=2) as r: assert json.load(r)['version']==d['version']
        print('Reconciliación verificada:',d['version']); break
    except Exception: time.sleep(2)
else: raise RuntimeError('Despliegue no saludable')
