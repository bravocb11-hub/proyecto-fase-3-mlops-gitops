import hashlib, json, time
from pathlib import Path
import kagglehub, pandas as pd, requests
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
OUT=Path('evidencias/prueba_complementaria'); OUT.mkdir(parents=True,exist_ok=True)
root=Path(kagglehub.dataset_download('tobiasbueck/multilingual-customer-support-tickets'))
path=next(root.rglob('aa_dataset-tickets-multi-lang-5-2-50-version.csv'))
assert hashlib.sha256(path.read_bytes()).hexdigest()=='f187c090e59581c2bbf3aa1377c8db4dd647464ecf2ae51bf8966e42e0ed6bc0', 'Dataset diferente al original; detener prueba.'
raw=pd.read_csv(path); raw.columns=raw.columns.str.strip().str.lower()
df=raw.dropna(subset=['queue','priority']).copy()
df['text']=(df.subject.fillna('').astype(str)+' '+df.body.fillna('').astype(str)).str.strip()
df=df[df.text.ne('')].copy()
conflict=df.groupby('text')[['queue','priority']].nunique().max(axis=1)>1
df=df[~df.text.isin(conflict[conflict].index)].drop_duplicates('text').reset_index(drop=True)
train,temp=train_test_split(df,test_size=.4,random_state=42,stratify=df.queue)
val,test=train_test_split(temp,test_size=.5,random_state=42,stratify=temp.queue)
assert (len(train),len(val),len(test))==(17152,5717,5718)
assert not set(train.text)&set(test.text) and not set(val.text)&set(test.text)
sample=test.sample(n=100,random_state=42)
base='http://localhost:8000'; session=requests.Session(); version='20261128T033136696808Z'
r=session.get(base+'/health',timeout=10); r.raise_for_status(); assert r.json()['version']==version
rows=[]
for i,(_,t) in enumerate(sample.iterrows(),1):
    row={'id':i,'queue_real':t.queue,'priority_real':t.priority}; start=time.perf_counter()
    try:
        r=session.post(base+'/predict',json={'text':t.text},timeout=10); r.raise_for_status(); data=r.json(); assert data['version']==version
        q,p=data['result']['queue'],data['result']['priority']
        row.update(ok=True,latency_ms=(time.perf_counter()-start)*1000,queue_pred=q['label'],priority_pred=p['label'],queue_conf=q['confidence'],priority_conf=p['confidence'],queue_accepted=q['accepted'],priority_accepted=p['accepted'],eligible=bool(q['accepted'] and p['accepted']),human_review=data['human_review_required'])
    except Exception as e: row.update(ok=False,error=str(e))
    rows.append(row); print(f'{i}/100: {row["ok"]}'); time.sleep(.3)
res=pd.DataFrame(rows); res.to_csv(OUT/'resultados.csv',index=False); good=res[res.ok].copy()
assert len(good)>0,'No hubo respuestas validas; revisar resultados.csv'
good['queue_correct']=good.queue_real==good.queue_pred; good['priority_correct']=good.priority_real==good.priority_pred
eligible=good[good.eligible]; summary={'version':version,'requests':len(res),'success':len(good),'failed':len(res)-len(good),'queue_accuracy_pct':100*good.queue_correct.mean(),'priority_accuracy_pct':100*good.priority_correct.mean(),'queue_confidence_pct':100*good.queue_conf.mean(),'priority_confidence_pct':100*good.priority_conf.mean(),'queue_accepted_pct':100*good.queue_accepted.mean(),'priority_accepted_pct':100*good.priority_accepted.mean(),'eligible_pct':100*good.eligible.mean(),'actual_human_review_pct':100*good.human_review.mean(),'actual_auto_pct':100*(~good.human_review).mean(),'eligible_joint_accuracy_pct':100*(eligible.queue_correct & eligible.priority_correct).mean() if len(eligible) else None,'http_mean_ms':good.latency_ms.mean(),'http_p95_ms':good.latency_ms.quantile(.95)}
(OUT/'resumen.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps(summary,indent=2))
fig,ax=plt.subplots(figsize=(9,5)); vals=[summary[k] for k in ['queue_accepted_pct','priority_accepted_pct','eligible_pct','actual_auto_pct']]; bars=ax.bar(['Categoria','Prioridad','Ambos umbrales','Auto real'],vals); ax.bar_label(bars,fmt='%.1f%%'); ax.set_ylim(0,110); ax.set_ylabel('Porcentaje'); ax.set_title('Aceptacion por umbral y politica operativa'); fig.tight_layout(); fig.savefig(OUT/'aceptacion.png',dpi=160); plt.close(fig)
fig,ax=plt.subplots(figsize=(8,5)); ax.hist([good.queue_conf*100,good.priority_conf*100],bins=10,label=['Categoria','Prioridad']); ax.legend(); ax.set_xlabel('Confianza (%)'); ax.set_ylabel('Tickets'); fig.tight_layout(); fig.savefig(OUT/'confianza.png',dpi=160); plt.close(fig)
print('Evidencias:',OUT.resolve())
