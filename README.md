# Rumbo Urbano

## Proyecto de la Actividad Entregable – Unidad III

**Caso seleccionado:** Caso 1. Movilidad y localización de servicios urbanos  
**Integrantes:** Jefry Gualteros y Julian Ojeda  
**Contexto de uso:** Bogotá, Colombia

## 1. ¿Qué problema aborda?

Cuando una persona necesita desplazarse por la ciudad, puede requerir ayuda para identificar un recorrido, encontrar un servicio cercano o entender qué información necesita confirmar antes de salir. Rumbo Urbano es un prototipo académico que permite describir esa necesidad en lenguaje cotidiano. La aplicación analiza el pedido, consulta fuentes cartográficas y, cuando corresponde, busca información en documentos de referencia cargados por el usuario.

El caso es pertinente para el contexto urbano porque combina dos necesidades relacionadas: orientarse entre lugares y localizar servicios de uso cotidiano, como hospitales, clínicas, farmacias, cajeros, bibliotecas y parques. La respuesta busca apoyar la planeación y la toma de decisiones; debe verificarse antes de iniciar un viaje.

## 2. ¿Qué hace la aplicación?

- Recibe el motivo de la consulta y una descripción del recorrido. También permite adjuntar una imagen y compartir la ubicación del navegador, si la persona lo autoriza.
- Pide aclaraciones cuando faltan datos necesarios o la solicitud es contradictoria.
- Consulta nombres de lugares y coordenadas con Nominatim, de OpenStreetMap.
- Estima recorridos a pie, en bicicleta o en automóvil mediante OSRM.
- Busca servicios urbanos cercanos cuando la solicitud lo requiere.
- Permite cargar archivos PDF, TXT o CSV para recuperar fragmentos útiles como fuentes de consulta.
- Presenta el análisis, las fuentes y los pasos realizados. La recomendación solo se guarda en la lista de recomendaciones cuando la persona confirma esa acción.
- Conserva los casos y las recomendaciones en una base de datos SQLite local.

## 3. Arquitectura y recorrido de una consulta

La aplicación tiene una interfaz web, un servidor que coordina el trabajo, dos agentes de IA, herramientas de consulta y una base de datos local.

```mermaid
flowchart LR
    P[Persona usuaria] --> UI[Interfaz web: React y Vite]
    UI --> API[Servidor: FastAPI]
    API --> O[Orquestador]
    O --> A1[Agente 1: análisis de movilidad]
    A1 -->|decide qué consultar| H{Herramientas necesarias}
    H --> RAG[Documentos: recuperación RAG]
    H --> GEO[Nominatim: lugares y servicios]
    H --> RUTA[OSRM: estimación de recorrido]
    RAG --> A2[Agente 2: recomendación]
    GEO --> A2
    RUTA --> A2
    A1 --> A2
    A2 --> O
    O --> DB[(SQLite)]
    O --> UI
```

**En una consulta, el sistema sigue estos pasos:**

1. La interfaz envía el texto y, si se proporcionaron, la imagen o las coordenadas al servidor.
2. El agente de análisis interpreta la necesidad y devuelve campos estructurados: categoría, prioridad, origen, destino, modo de viaje, tipo de servicio, aclaraciones y herramientas que considera necesarias.
3. El orquestador revisa esa decisión y ejecuta las herramientas seleccionadas. Si el pedido requiere una ruta, primero intenta resolver los lugares; consulta OSRM solo cuando dispone de coordenadas de origen y destino. Si una herramienta falla, registra el estado en la traza.
4. El agente de recomendación recibe el diagnóstico y los resultados disponibles. Redacta la respuesta, informa limitaciones y propone guardar la recomendación.
5. El servidor guarda el caso y devuelve el análisis, las fuentes y la traza para mostrarlos en la interfaz.

## 4. Agentes y orquestación

Los agentes tienen objetivos distintos y participan en momentos diferentes del flujo. No son solamente dos instrucciones independientes: el resultado del primer agente determina qué consultas ejecuta el orquestador y qué información recibe el segundo.

| Elemento | Objetivo | Entradas | Decisiones y herramientas | Resultado |
|---|---|---|---|---|
| **Agente 1: análisis de movilidad** | Entender qué necesita la persona y preparar el caso para las consultas. | Tema, descripción y, si existe, imagen. Las coordenadas compartidas también se entregan al flujo. | Decide si hace falta pedir una aclaración y si conviene consultar documentos, geocodificación, ubicación, servicios cercanos o rutas. | Diagnóstico estructurado con origen, destino, modo de viaje, categoría, prioridad y herramientas seleccionadas. |
| **Orquestador** | Coordinar el orden de trabajo y reunir evidencia. | Diagnóstico del agente 1 y datos originales del caso. | Ejecuta únicamente las herramientas seleccionadas, aplica condiciones —por ejemplo, requiere coordenadas antes de solicitar una ruta— y registra éxitos o errores. | Resultados y traza de los pasos realizados, que se entregan al agente 2. |
| **Agente 2: recomendación de movilidad** | Convertir el diagnóstico y la evidencia disponible en una respuesta comprensible. | Diagnóstico, fragmentos recuperados y resultados geográficos. | Considera las fuentes que recibió; si faltan datos o hubo fallos, debe comunicarlo y señalar limitaciones. | Recomendación, alternativas, limitaciones y propuesta de guardado para que la persona confirme. |

La aplicación usa Gemini para interpretar el texto, analizar imágenes y producir respuestas estructuradas. Las instrucciones de los agentes indican que no deben inventar datos de rutas; el contenido de una imagen se usa como evidencia para analizar la solicitud. En el chat, los mensajes y documentos se tratan como datos de consulta.

## 5. IA, RAG, geolocalización y herramientas

### Análisis de texto e imagen

El servidor envía la solicitud a Gemini con instrucciones que definen la tarea y el formato esperado. El agente de análisis solicita una respuesta estructurada; esto facilita que el servidor identifique lugares, modo de viaje, aclaraciones y herramientas sugeridas. Si se adjunta una imagen compatible (PNG, JPEG o WebP, de hasta 5 MB), se incluye como parte de la consulta multimodal.

### Recuperación de documentos (RAG)

RAG permite que la respuesta consulte contenido proporcionado para el proyecto. Al cargar un PDF, TXT o CSV, el servidor extrae el texto, lo divide en fragmentos con cierto solapamiento y calcula embeddings con Gemini. Guarda los fragmentos y sus vectores en SQLite. Cuando una consulta necesita esa información, calcula un vector para la pregunta, compara su similitud coseno con los fragmentos guardados y entrega hasta cuatro fragmentos relevantes al agente de recomendación. La interfaz permite revisar las fuentes y los pasos del análisis.

El archivo `documentos/guia_movilidad_urbana.txt` es un ejemplo local que se puede cargar desde la sección **Agregar una guía local** de la aplicación. La recuperación depende de que el documento se haya indexado y de que Gemini esté configurado.

### Geolocalización y rutas

- **Nominatim** busca coordenadas para lugares escritos en la solicitud y puntos de interés cercanos. Si la persona comparte su ubicación, también se consulta una dirección aproximada asociada a esas coordenadas.
- **OSRM** recibe las coordenadas resueltas y devuelve un recorrido estimado para automóvil, bicicleta o peatón. La respuesta incluye distancia, duración calculada e instrucciones disponibles.
- Las herramientas son llamadas por el backend cuando el diagnóstico indica que son pertinentes. Las decisiones y estados se muestran en **Ver fuentes y pasos del análisis**.

## 6. Persistencia, trazabilidad y acciones

El backend utiliza `backend/rumbo_urbano.sqlite3`, que crea automáticamente al iniciar. Allí guarda los casos analizados, los fragmentos indexados, los mensajes del chat y las recomendaciones confirmadas. El chat recupera hasta los 12 mensajes previos más recientes de ese caso como contexto.

La interfaz separa el registro de un caso del guardado de una recomendación: analizar crea el registro del caso; guardar una recomendación requiere confirmación explícita. La traza permite revisar qué agente participó, qué herramienta se ejecutó y si la consulta terminó correctamente o presentó un error.

## 7. Tecnologías

- **Interfaz:** React 19 y Vite.
- **Servidor y API:** Python, FastAPI y Pydantic.
- **IA generativa y embeddings:** Gemini, mediante la biblioteca `google-genai`. El modelo se configura en `GEMINI_MODEL`; el modelo de embeddings se configura en `GEMINI_EMBEDDING_MODEL`.
- **Mapas y geolocalización:** OpenStreetMap/Nominatim.
- **Estimación de rutas:** FOSSGIS OSRM.
- **Base de datos:** SQLite.

## 8. Requisitos

- Python 3.11 o posterior.
- Node.js 20 o posterior y npm.
- Una clave de Gemini para utilizar los agentes, el análisis de imágenes, la indexación/recuperación RAG y el chat contextual.
- Conexión a internet para Gemini y los servicios públicos de geolocalización y rutas.

## 9. Instalación y ejecución en Windows (PowerShell)

Abre dos terminales en la carpeta `Rumbo Urbano`: una para el servidor y otra para la interfaz.

### Terminal 1: servidor backend

```powershell
cd backend
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Abre `backend/.env` y reemplaza `GEMINI_API_KEY` por tu clave. Comprueba que el valor de `GEMINI_MODEL` corresponda a un modelo habilitado para esa clave. No publiques ni compartas el archivo `.env`, porque contiene una credencial privada. Luego inicia el servidor:

```powershell
python -m uvicorn main:app --reload
```

La API queda disponible en `http://127.0.0.1:8000`; su documentación interactiva está en `http://127.0.0.1:8000/docs`.

### Terminal 2: interfaz web

```powershell
cd frontend
npm install
npm run dev
```

Abre en el navegador la dirección local que muestre Vite, normalmente `http://localhost:5173`. Para usar la ubicación del navegador, autoriza el permiso cuando este lo solicite. `localhost` es válido para la geolocalización del navegador.

Para detener los servidores, usa `Ctrl+C` en cada terminal.

### Modo demostración

Si no están configurados `GEMINI_API_KEY` y `GEMINI_MODEL`, el backend puede registrar un caso con una respuesta básica. En ese modo no se ejecutan los dos agentes ni se consultan Gemini, RAG, rutas o geolocalización; el chat y el análisis de imágenes tampoco están disponibles. Para demostrar las fases completas, configura Gemini y verifica que `GET /api/health` indique `gemini_configured`.

## 10. Cómo probar el flujo para una demostración

1. Inicia backend y frontend siguiendo los pasos anteriores.
2. En la página principal, escribe un tema y una solicitud concreta. Para una ruta, especifica el origen, el destino y el modo deseado; por ejemplo: “Desde la Universidad Minuto de Dios, sede principal, hasta el Hospital San Ignacio, caminando”. Usa nombres de lugares precisos para reducir ambigüedades.
3. Selecciona **Buscar orientación** y espera la respuesta.
4. Abre **Ver fuentes y pasos del análisis** para mostrar el diagnóstico, agentes, herramientas, fuentes y posibles errores.
5. Si deseas demostrar RAG, abre **Agregar una guía local**, carga `documentos/guia_movilidad_urbana.txt` y vuelve a realizar una consulta relacionada con su contenido.
6. Para demostrar la persistencia, confirma guardar una recomendación y consulta la sección de historial. Los casos quedan registrados aunque no se confirme el guardado de recomendación.
7. Si el análisis no funciona, revisa el terminal del backend y la configuración de `backend/.env`. Gemini puede responder temporalmente con errores de servicio o límites de uso; la aplicación muestra el estado y lo registra en la traza.

## 11. Pruebas automatizadas

Las pruebas locales no requieren conexión a Gemini ni a los servicios de mapas. Desde la carpeta `backend`, ejecuta:

```powershell
.\venv\Scripts\python.exe -m unittest test_flujo -v
```

La batería revisa el registro de un caso, la solicitud de aclaraciones ante datos insuficientes o contradictorios, el guardado y consulta de recomendaciones, y el registro de un error geográfico en la traza. Estas pruebas validan el flujo local; no prueban disponibilidad de servicios externos ni la calidad de cada respuesta generada.

## 12. Endpoints principales

| Método | Endpoint | Para qué se utiliza |
|---|---|---|
| `GET` | `/api/health` | Consultar si el backend está activo y si Gemini está configurado. |
| `POST` | `/api/analyze` | Analizar una solicitud de texto. |
| `POST` | `/api/multimodal` | Analizar texto con imagen y/o coordenadas opcionales. |
| `GET` | `/api/reportes` | Consultar los casos registrados. |
| `POST` | `/api/documentos` | Cargar e indexar PDF, TXT o CSV para RAG. |
| `POST` | `/api/chat/{case_id}` | Hacer una pregunta de seguimiento sobre un caso. |
| `POST` | `/api/recomendaciones/{case_id}` | Guardar una recomendación del caso tras confirmación. |
| `GET` | `/api/recomendaciones` | Consultar las recomendaciones guardadas. |

## 13. Alcance, límites y mejoras posibles

Rumbo Urbano es un prototipo académico de apoyo. Las rutas y duraciones son estimaciones y no incluyen tráfico en tiempo real. La búsqueda de servicios depende de los datos disponibles en OpenStreetMap y no confirma horarios, disponibilidad, seguridad ni accesibilidad. La distancia a los puntos de interés se calcula aproximadamente en línea recta. Un nombre ambiguo puede resolverse a un lugar distinto del esperado; por eso se recomienda revisar la fuente y confirmar el sitio antes de desplazarse.

> Nominatim y OSRM son servicios públicos cuyo funcionamiento puede variar. Nominatim se consulta sin autocompletado, con una pausa entre solicitudes y caché local en memoria para consultas repetidas; OSRM también puede no estar disponible. Los servicios reciben los datos geográficos necesarios para procesar la búsqueda o el recorrido. La aplicación muestra errores cuando no logra consultar un servicio y no debe interpretarse como sistema de emergencia.

> Como mejoras futuras se propone incorporar una interfaz cartográfica para revisar visualmente el trayecto, validar accesibilidad con fuentes especializadas, añadir horarios y transporte público desde fuentes oficiales y ampliar las pruebas con escenarios de respuestas ambiguas y errores de red.

## 14. Archivos relevantes del proyecto

| Archivo o carpeta | Contenido |
|---|---|
| `backend/main.py` | API, validación de solicitudes, persistencia y endpoints. |
| `backend/agentes.py` | Agentes especializados y lógica de orquestación. |
| `backend/inteligencia.py` | Integración con Gemini, RAG, Nominatim y OSRM. |
| `backend/almacen.py` | Creación y operaciones de la base de datos SQLite. |
| `backend/test_flujo.py` | Pruebas locales del flujo principal. |
| `backend/.env.example` | Ejemplo de configuración; no contiene una clave real. |
| `frontend/src/` | Interfaz web y componentes de la aplicación. |
| `documentos/guia_movilidad_urbana.txt` | Documento de ejemplo para indexar y consultar con RAG. |

## 15. Créditos y entrega

Los datos cartográficos se consultan a través de [OpenStreetMap](https://www.openstreetmap.org/copyright), [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) y [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html), sujetos a sus políticas y disponibilidad.

Antes de compartir el repositorio, verifica que no contenga `backend/.env`, claves de API ni la base SQLite local. Incluye el código del proyecto, este README y `backend/.env.example`; luego publica el repositorio y entrega su enlace según las instrucciones de la actividad.
