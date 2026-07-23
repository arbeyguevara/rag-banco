# Asistente Virtual RAG · BBVA Colombia

Sistema RAG (Retrieval-Augmented Generation) conversacional para atención al cliente basado en el sitio público de **BBVA Colombia**. El asistente responde preguntas sobre productos y servicios financieros del banco usando exclusivamente información scrapeada del sitio oficial.

Prueba técnica para el rol de **Machine Learning Engineer**.

---

## Características

- Chat conversacional con contexto de sesión.
- Web scraping con Playwright (navegador real) que evade la protección anti-bot del sitio.
- Retrieval semántico multilingüe + reranking con cross-encoder.
- Historial persistente en SQLite por sesión.
- Panel de analítica en tiempo real (uso, calidad, temas frecuentes).
- Fuentes clicables con URL real del sitio de BBVA.
- Interfaz corporativa con identidad visual BBVA.
- Restringido al dominio del banco: rechaza preguntas fuera de tema.

---

## Arquitectura

```
Usuario
   │
   ▼
Streamlit (interfaz)
   │
   ▼
RAGPipeline ──► ConversationRepository (SQLite: historial + métricas)
   │
   ├─► Retriever ──► ChromaDB (embeddings) ──► CrossEncoder (reranker)
   │
   ├─► PromptBuilder (contexto + fragmentos)
   │
   └─► LLMFactory ──► GroqProvider (Llama 3.3 70B)
                         │
                         ▼
                     Respuesta
```

### Flujo de una consulta

1. Se recupera el historial reciente de la sesión (SQLite).
2. **Retrieval:** la pregunta se convierte en embedding y se buscan 25 candidatos en Chroma.
3. **Reranking:** un cross-encoder puntúa cada candidato y se queda con los mejores.
4. **PromptBuilder** ensambla el prompt del sistema con el contexto.
5. El LLM genera la respuesta.
6. Se persiste la interacción (pregunta, respuesta, latencia, score, etc.).
7. La UI muestra respuesta + URLs de las fuentes consultadas.

---

## Patrones de diseño aplicados

Se implementan **4 patrones** , cada uno con propósito real:

| Patrón | Ubicación | Rol |
|---|---|---|
| **Strategy** | `src/llm/base.py`, `src/llm/groq_provider.py` | Interfaz común para cualquier proveedor de LLM; permite cambiar Groq por Ollama u otro sin tocar el pipeline. |
| **Factory** | `src/llm/factory.py` | `crear_llm()` decide qué implementación instanciar según el `.env`. |
| **Builder** | `src/rag/prompt_builder.py` | Construye el prompt paso a paso con encadenamiento fluido. |
| **Repository** | `src/memory/repository.py` | Aísla la persistencia SQLite del historial y las métricas. |

---

## Decisiones técnicas clave

### Playwright con navegador visible para el scraping
El sitio de BBVA usa protección anti-bot **Akamai** que bloquea `requests` con 403 y detecta también Chromium headless (devuelve página de error con status 200). Se resolvió con Playwright en modo `headless=False`, `--disable-blink-features=AutomationControlled` y validación posterior del contenido para detectar la página de bloqueo.

Consecuencia: el scraper corre **localmente una sola vez**, no dentro del contenedor Docker (los contenedores no tienen pantalla). El contenedor sirve la app con el índice ya construido.

### Reranking con Cross-Encoder
La búsqueda vectorial sola con ~8.400 fragmentos confundía productos parecidos (nómina vs pensional). Se recuperan 25 candidatos y se reordenan con `cross-encoder/ms-marco-MiniLM-L-6-v2`. El costo (+1-2 seg por consulta) se justifica por el salto de calidad en la precisión.

### Groq (free tier) como LLM por defecto
Se pidió no gastar dinero. Groq ofrece un free tier generoso con inferencia rápida sobre Llama 3.3 70B. El patrón Strategy deja intercambiar por Ollama con un modelo open source local con una sola variable de entorno.

### ChromaDB embebido
Corre en modo `PersistentClient` guardando en disco. No agrega un servicio adicional al `docker-compose`, simplifica el despliegue.

### Crawler BFS con descubrimiento automático
El scraper es un crawler BFS que parte de 18 URLs semilla y descubre enlaces siguiendo el grafo del sitio, con filtros por dominio y exclusiones. Descargó ~600 páginas del sitio público de BBVA.

### Configuración externalizada
Todo lo variable vive en `.env` (proveedor LLM, modelos, número de resultados, rutas). `src/config.py` centraliza el acceso y `.env.example` documenta la plantilla.

---

## Estructura del proyecto

```
rag-banco/
├── app/streamlit_app.py       # Interfaz Streamlit
├── src/
│   ├── config.py              # Configuración centralizada
│   ├── scraping/scraper.py    # Crawler BFS con Playwright
│   ├── ingestion/
│   │   ├── chunker.py         # Fragmentación con solapamiento
│   │   └── indexer.py         # Embeddings + índice Chroma
│   ├── llm/
│   │   ├── base.py            # LLMProvider (Strategy)
│   │   ├── groq_provider.py   # Implementación Groq
│   │   └── factory.py         # Factory
│   ├── rag/
│   │   ├── retriever.py       # Retrieval + reranking
│   │   ├── prompt_builder.py  # Builder
│   │   └── pipeline.py        # Orquestador RAG
│   ├── memory/repository.py   # Repository de conversaciones
│   └── analytics/metrics.py   # Métricas del histórico
├── data/                      # HTML crudo, texto limpio, SQLite (no versionado)
├── chroma_db/                 # Índice vectorial (no versionado)
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Cómo levantar el sistema

### Requisitos
- Python 3.10+
- Docker Desktop (para Opción A)
- API key gratuita de [Groq](https://console.groq.com)

### Opción A — Docker

```bash
# 1. Configurar credenciales
cp .env.example .env
# Editar .env y pegar la GROQ_API_KEY real

# 2. Levantar
docker-compose up --build

# 3. Abrir http://localhost:8501
```

Requiere que `chroma_db/` esté construido previamente. Si es la primera vez, ejecuta primero los pasos 4-5 de la Opción B, y luego `docker-compose up`.

### Opción B — Local (recomendado para desarrollo)

```bash
# 1. Entorno virtual
python -m venv venv
venv\Scripts\Activate.ps1     # Windows
# source venv/bin/activate    # Linux/Mac

# 2. Dependencias
pip install -r requirements.txt
playwright install chromium

# 3. Configurar credenciales
cp .env.example .env
# Editar y poner GROQ_API_KEY

# 4. Scraping (primera vez, ~10-15 min)
python src/scraping/scraper.py

# 5. Indexación (~5-10 min)
python -m src.ingestion.indexer

# 6. Lanzar app
streamlit run app/streamlit_app.py
```

Abre `http://localhost:8501`.

---

## Variables de entorno

Plantilla en `.env.example`. Principales:

| Variable | Descripción | Default |
|---|---|---|
| `LLM_PROVIDER` | Proveedor LLM | `groq` |
| `GROQ_API_KEY` | API key Groq (obligatoria) | — |
| `GROQ_MODEL` | Modelo Groq | `llama-3.3-70b-versatile` |
| `EMBEDDING_MODEL` | Modelo de embeddings | `paraphrase-multilingual-MiniLM-L12-v2` |
| `RERANKER_MODEL` | Modelo cross-encoder | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| `N_RESULTADOS` | Fragmentos finales al LLM | `8` |
| `N_CANDIDATOS` | Candidatos previos al rerank | `25` |
| `HISTORIAL_N_MENSAJES` | Turnos de contexto conversacional | `6` |

---

## Analítica del histórico

Panel lateral en Streamlit con métricas en vivo:

- **Uso:** interacciones, sesiones, % preguntas dentro del dominio BBVA.
- **Calidad:** latencia promedio, score promedio del reranker.
- **Temas frecuentes:** palabras más comunes en preguntas (con stopwords filtrados).

Se calcula desde la tabla `interacciones` en SQLite, poblada en cada consulta con métricas técnicas.

---

## Limitaciones conocidas

- **El scraper no corre dentro de Docker** por necesitar navegador con pantalla; decisión consciente por el anti-bot del sitio.
- **Corpus fijo:** el índice se construye una vez; no hay actualización incremental automática.
- **Reconstrucción de URLs:** el crawler guarda un mapa `filename → URL real`, pero algunas páginas antiguas usan URL aproximada. La UI filtra links malformados.
- **LLM en la nube:** Groq requiere internet. Para on-premise, la interfaz `LLMProvider` permite conectar Ollama local.

---

## Historial de desarrollo

Commits pequeños y descriptivos que reflejan la progresión (ver `git log --oneline`). Cada fase relevante (scraper, indexación, LLM, historial, analítica, interfaz) tiene commits independientes.