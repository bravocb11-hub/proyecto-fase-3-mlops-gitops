# Fase III — clasificación y priorización de tickets
Modelo original de Colab, sin reentrenamiento. El manifiesto verifica su SHA-256. Solo cargar artefactos confiables. Toda predicción requiere revisión humana.

## Ejecución local
Python 3.13: `pip install -r requirements.txt`, `python -m pytest -q`, `uvicorn app:app`. Abrir http://localhost:8000/docs. Para Docker: `python deployment/reconcile.py`. Prometheus: http://localhost:9090; consultar `ticket_requests_total` y `histogram_quantile(0.95,sum by(le)(rate(ticket_latency_seconds_bucket[5m])))`.

## GitHub
Crear repositorio privado vacío y subir todos los archivos, incluyendo .github. `git init -b main`, `git add .`, `git commit -m "Fase III"`, `git remote add origin URL`, `git push -u origin main`. Revisar Actions y descargar deployment-evidence. El despliegue es efímero en el runner, no producción. La reconciliación se dispara por cambios en Git; no hay controlador permanente. Rollback manual: revertir el commit de release y ejecutar reconciliación nuevamente. No se ha probado rollback entre dos versiones reales.

## Evidencias
Capturar Actions, Swagger /predict, /health y Prometheus después de generar solicitudes. Los archivos en evidencias provienen del notebook; MLflow SQLite conserva registros históricos, sus rutas originales de artefactos pueden requerir reubicación. No confundir métricas locales históricas con latencia HTTP. No se implementa reentrenamiento automático ni dashboard Streamlit en esta versión.
