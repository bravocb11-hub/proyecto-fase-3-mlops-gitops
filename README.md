# Fase III | MLOps y GitOps para clasificación inteligente de tickets

**Proyecto académico — Gestión de Proyectos de Inteligencia Artificial**

Prototipo de apoyo al personal de soporte que sugiere la cola responsable y la prioridad de un ticket a partir de su texto. Integra un modelo de aprendizaje automático versionado, una API de inferencia, pruebas automatizadas, despliegue reproducible y monitoreo. **Toda predicción requiere revisión humana.**

[Repositorio](https://github.com/bravocb11-hub/proyecto-fase-3-mlops-gitops) · [Ejecuciones CI/CD](https://github.com/bravocb11-hub/proyecto-fase-3-mlops-gitops/actions)

## 1. Objetivo y alcance

Transformar el experimento de clasificación de tickets en un servicio reproducible, trazable y observable. La Fase III conserva el modelo original entrenado en Colab; no realiza reentrenamiento automático. El despliegue es académico, local o efímero dentro de GitHub Actions, no productivo.

## 2. Arquitectura

```mermaid
flowchart TD
    A[Dataset de tickets] --> B[Notebook: preparación y entrenamiento]
    B --> C[MLflow: registro experimental]
    B --> D[Modelo joblib y manifiesto SHA-256]
    D --> E[Repositorio Git]
    F[Estado deseado] --> E
    E --> G[GitHub Actions]
    G --> H[Pruebas pytest]
    H --> I[Reconciliación y verificación]
    I --> J[Docker Compose]
    J --> K[FastAPI]
    J --> L[Prometheus]
    K --> L
    K --> M[Auditoría JSONL]
    N[Ticket de soporte] --> K
    K --> O[Sugerencia de cola y prioridad]
    O --> P[Revisión humana obligatoria]
```

| Componente | Tecnología y función |
|---|---|
| Experimentación | Python, scikit-learn, TF-IDF y regresión logística |
| Registro experimental | MLflow y SQLite |
| Versionado | Git, manifiesto y SHA-256 |
| Integración continua | GitHub Actions y pytest |
| Despliegue | Docker Compose y reconciliador Python |
| Inferencia | FastAPI y Uvicorn |
| Observabilidad | Prometheus y auditoría JSONL |

## 3. Datos y metodología

Se utilizó [Multilingual Customer Support Tickets](https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets), archivo `aa_dataset-tickets-multi-lang-5-2-50-version.csv`. Se concatenaron asunto y cuerpo, se verificaron textos vacíos, duplicados y conflictos de etiquetas. Se excluyó la respuesta del agente como variable predictora para evitar fuga de información posterior a la decisión.

| Partición | Registros |
|---|---:|
| Entrenamiento | 17,152 |
| Validación | 5,717 |
| Prueba | 5,718 |
| Total | 28,587 |

Semilla 42, estratificación por cola y comprobación de ausencia de solapamiento de textos entre particiones. Existe desequilibrio entre las diez colas; por ello se utiliza F1 macro además de exactitud.

Se compararon dos alternativas de regresión logística: TF-IDF de palabras (baseline) y TF-IDF combinado de palabras y caracteres (`word_char`). La selección se efectuó sobre validación, reservando la prueba para evaluación final.

## 4. Resultados predictivos

| Objetivo / modelo | Accuracy validación | F1 macro validación | Accuracy prueba | F1 macro prueba |
|---|---:|---:|---:|---:|
| Cola / baseline | 45.85% | 44.03% | 45.24% | 43.22% |
| Cola / word_char | 52.62% | 52.90% | 52.17% | 50.57% |
| Prioridad / baseline | 55.61% | 54.63% | 56.52% | 55.61% |
| Prioridad / word_char | 57.65% | 56.63% | 58.80% | 57.55% |

El modelo combinado mejoró la exactitud en prueba en 6.93 puntos porcentuales para cola y 2.27 para prioridad (antes de redondear). El entrenamiento tomó 113.78 s para cola y 45.35 s para prioridad, frente a 29.15 s y 6.98 s del baseline. El recall de prioridad alta fue 63.09% (1,419 de 2,249); los 830 restantes fueron clasificados en otros niveles. Estos resultados no justifican automatización autónoma.

### Matrices de confusión

![Matriz de cola](evidencias/queue_confusion.png)

![Matriz de prioridad](evidencias/priority_confusion.png)

## 5. MLOps, GitOps y control de versiones

Versión del modelo: `20261128T033136696808Z`.

El notebook genera el artefacto `models/model.joblib` y su manifiesto. MLflow conserva el historial experimental; las rutas originales de artefactos pueden requerir reubicación. El archivo `deployment/desired.json` declara versión, hash y modo `human_review`. El reconciliador verifica la correspondencia con el manifiesto, la integridad del modelo y el modo requerido, construye e inicia los servicios y comprueba la versión expuesta por `/health`.

```mermaid
flowchart LR
    A[Push o evento del workflow] --> B[Instalar dependencias]
    B --> C[pytest]
    C --> D[Verificar estado deseado]
    D --> E[Construir e iniciar servicios]
    E --> F[Health check y versión]
    F --> G[Bitácora y artefacto CI]
```

La reconciliación se activa por eventos; no existe un controlador permanente. El rollback es un procedimiento manual propuesto: revertir el commit de release y reconciliar nuevamente. No se ha probado entre dos versiones reales.

## 6. Estructura principal del repositorio

```text
.
├── .github/workflows/ci_cd.yml
├── .dockerignore
├── .gitignore
├── app.py
├── compose.yaml
├── Dockerfile
├── requirements.txt
├── README.md
├── Prueba_Complementaria_Fase_III.py
├── deployment/
│   ├── desired.json
│   ├── reconcile.py
│   └── prometheus.yml
├── models/
│   ├── manifest.json
│   └── model.joblib
├── tests/test_api.py
└── evidencias/
```

## 7. Reproducción local

Requisitos: Git, Python 3.13 y Docker con Compose para el despliegue en contenedores. Cargar únicamente artefactos joblib de origen confiable; el hash verifica integridad, no autenticidad por sí solo.

```powershell
git clone https://github.com/bravocb11-hub/proyecto-fase-3-mlops-gitops.git
cd proyecto-fase-3-mlops-gitops
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe .\deployment\reconcile.py
docker compose ps
Invoke-RestMethod http://localhost:8000/health
```

Alternativa sin Docker (no ejecutar simultáneamente en el mismo puerto):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app
```

| Servicio | Dirección local |
|---|---|
| Swagger | http://localhost:8000/docs |
| Salud | http://localhost:8000/health |
| Métricas | http://localhost:8000/metrics/ |
| Prometheus (Docker) | http://localhost:9090 |

Ejemplo de inferencia con un ticket ficticio:

```powershell
$body = @{ text = 'No puedo acceder a mi cuenta y necesito ayuda.' } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/predict -Method Post -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 8
```

La respuesta contiene versión, etiquetas, confianza, aceptación individual y `human_review_required: true`. El ejemplo no presupone una etiqueta ni una confianza concreta.

Pruebas dentro del contenedor:

```powershell
docker compose exec -e PYTHONPATH=/app api python -m pytest /app/tests/test_api.py -v
```

Para detener los servicios: `docker compose down`.

## 8. Validación técnica y CI/CD

| Prueba | Resultado observado |
|---|---|
| test_health | Aprobada |
| test_prediction | Aprobada |
| test_invalid | Aprobada |
| test_metrics | Aprobada |

4/4 pruebas aprobadas en Docker (0.97 s) y en la tercera ejecución de GitHub Actions (2.07 s). El notebook registró además cinco verificaciones satisfactorias: integridad, recarga, esquema de predicción, entrada inválida y ausencia de solapamiento.

| Commit | Resultado CI/CD | Duración total |
|---|---|---:|
| `18c4a89` | Éxito | 1 min 9 s |
| `59e0391` | Éxito | 1 min 10 s |
| `e42851c` | Éxito | 1 min 15 s |

La tercera ejecución produjo `deployment-evidence` (1.45 KB) y confirmó `status: ok` con la versión esperada. Se observaron advertencias no bloqueantes de AnyIO/Starlette y acciones dirigidas a Node.js 20; se recomienda actualizar dependencias en una rama separada y repetir pruebas.

## 9. Monitoreo y auditoría

Consultas PromQL de ejemplo después de generar solicitudes:

```promql
ticket_requests_total
```

```promql
histogram_quantile(0.95, sum by (le) (rate(ticket_latency_seconds_bucket[5m])))
```

El registro JSONL incluye identificador, fecha UTC, versión, resultado, confianza, estado y latencia, sin guardar el texto del ticket. La métrica de latencia instrumentada corresponde a inferencia, no necesariamente al tiempo HTTP extremo a extremo.

| Indicador de simulación local | Resultado |
|---|---:|
| Solicitudes / errores | 200 / 0 |
| Latencia p50 / p95 | 7.59 / 9.31 ms |
| PSI normal | 0.0021 |
| PSI con cambio simulado | 8.4177 |
| Cobertura conjunta de umbrales | 0.5% |

![Simulación de drift](evidencias/drift.png)

El PSI compara distribuciones de longitud del texto. El escenario alterado truncó textos a 20 caracteres; muestra sensibilidad a un cambio inducido, no una pérdida demostrada de exactitud.

## 10. Prueba complementaria HTTP

Se enviaron 100 tickets de la partición de prueba al servicio desplegado, verificando la versión en cada respuesta. No constituye un conjunto externo independiente.

| Indicador | Cola | Prioridad |
|---|---:|---:|
| Exactitud | 50% | 55% |
| Confianza media | 43.32% | 62.71% |
| Umbral | 65% | 95% |
| Aceptación individual | 12% | 3% |

| Indicador del servicio | Resultado |
|---|---:|
| Solicitudes exitosas | 100/100 |
| Latencia HTTP media | 70.93 ms |
| Latencia HTTP p95 | 87.75 ms |
| Elegibilidad conjunta | 0% |
| Revisión humana efectiva | 100% |
| Automatización efectiva | 0% |

![Aceptación complementaria](evidencias/prueba_complementaria/aceptacion.png)

![Confianza complementaria](evidencias/prueba_complementaria/confianza.png)

No puede calcularse exactitud conjunta selectiva cuando no hay casos elegibles. La meta experimental de 90% de exactitud selectiva con al menos 30 casos aceptados no es una garantía de producción.

## 11. Gobernanza y preparación para industria

La política de revisión humana es fija, incluso cuando se superan los umbrales individuales. Se propone un piloto en modo sombra para medir tiempo de asignación, reasignaciones, recall de urgencias y aceptación de sugerencias sin modificar la atención real. No se dispone de evidencia operativa para estimar ahorros.

Antes de producción se requieren validación externa, revisión de sesgos por idioma, calibración, pruebas de carga, autenticación, controles de acceso y retención de bitácoras, alertas aprobadas y pruebas de recuperación. No se implementa reentrenamiento automático, dashboard Streamlit ni reconciliación continua.

## 12. Evidencias y revisión académica

- [Comparación de validación](evidencias/validation_comparison.csv) y [prueba](evidencias/test_comparison.csv).
- [Calidad de datos](evidencias/quality.json), [particiones](evidencias/splits.json) y [verificaciones](evidencias/checks.json).
- [Manifiesto](models/manifest.json), [estado deseado](deployment/desired.json) y [workflow](.github/workflows/ci_cd.yml).
- [Monitoreo](evidencias/monitoring.json) y [umbrales](evidencias/thresholds.csv).
- [GitHub Actions](https://github.com/bravocb11-hub/proyecto-fase-3-mlops-gitops/actions): consultar ejecuciones y descargar `deployment-evidence` mientras esté disponible.

Los resultados históricos del notebook y las mediciones HTTP complementarias corresponden a experimentos distintos. No deben compararse como si midieran exactamente la misma operación.

## 13. Conclusiones

La Fase III demuestra que el modelo puede integrarse en un servicio reproducible, con versionado, pruebas, despliegue y observabilidad. La estabilidad técnica no implica suficiente calidad predictiva para decisiones autónomas. El valor inmediato está en proporcionar sugerencias trazables al analista y establecer una base para futuras mejoras bajo supervisión humana.

## 14. Referencias técnicas

- [Dataset: Multilingual Customer Support Tickets](https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets).
- [Scikit-learn](https://scikit-learn.org/stable/user_guide.html).
- [MLflow](https://mlflow.org/docs/latest/).
- [FastAPI](https://fastapi.tiangolo.com/).
- [Docker Compose](https://docs.docker.com/compose/).
- [GitHub Actions](https://docs.github.com/en/actions).
- [Prometheus](https://prometheus.io/docs/).

Fuentes de resultados: notebook maestro ejecutado, evidencias de Fase III, prueba complementaria HTTP y capturas de las ejecuciones CI/CD.
