import hashlib,json,time,uuid,os
from pathlib import Path
from datetime import datetime,timezone
import joblib
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from prometheus_client import Counter,Histogram,make_asgi_app
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'models/manifest.json').read_text())
artifact=ROOT/'models/model.joblib'
assert hashlib.sha256(artifact.read_bytes()).hexdigest()==manifest['sha256']
bundle=joblib.load(artifact)
assert bundle['version']==manifest['version']
app=FastAPI(title='Tickets IA - Fase III')
requests=Counter('ticket_requests','Solicitudes',['status'])
latency=Histogram('ticket_latency_seconds','Latencia de inferencia')
app.mount('/metrics',make_asgi_app())
class Ticket(BaseModel):
    text:str=Field(min_length=1,max_length=20000)
@app.get('/health')
def health(): return {'status':'ok','version':bundle['version']}
@app.post('/predict')
def predict(ticket:Ticket):
    if not ticket.text.strip(): raise HTTPException(422,'Texto vacío')
    start=time.perf_counter(); event={'id':str(uuid.uuid4()),'timestamp':datetime.now(timezone.utc).isoformat(),'version':bundle['version']}
    try:
        result={}
        for target,model in bundle['models'].items():
            p=model.predict_proba([ticket.text])[0]; i=int(p.argmax()); result[target]={'label':str(model.classes_[i]),'confidence':float(p[i]),'accepted':bool(p[i]>=bundle['thresholds'][target])}
        event.update(status='ok',result=result); return {'version':bundle['version'],'result':result,'human_review_required':True}
    except Exception:
        event['status']='error'; raise HTTPException(500,'Error de inferencia')
    finally:
        elapsed=time.perf_counter()-start; latency.observe(elapsed); requests.labels(event['status']).inc(); event['latency_ms']=elapsed*1000
        path=Path(os.getenv('AUDIT_PATH','runtime/audit.jsonl')); path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('a',encoding='utf8') as f: f.write(json.dumps(event)+'\n')
