from fastapi.testclient import TestClient
from app import app,manifest
client=TestClient(app)
def test_health(): assert client.get('/health').json()['version']==manifest['version']
def test_prediction():
    r=client.post('/predict',json={'text':'My payment failed and I need help'}); assert r.status_code==200
    d=r.json(); assert d['human_review_required']; assert set(d['result'])=={'queue','priority'}
    for v in d['result'].values(): assert 0<=v['confidence']<=1

def test_invalid():
    for t in ['', '   ']: assert client.post('/predict',json={'text':t}).status_code==422

def test_metrics(): assert 'ticket_requests' in client.get('/metrics/').text
