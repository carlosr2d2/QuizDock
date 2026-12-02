# Documentación Funcional — QuizDock

**Versión analizada:** Implementación actual en repositorio (`apps/web`, `apps/api`)  
**Audiencia:** Usuarios funcionales, Product Owners, Equipo de Negocio, QA, Soporte y Stakeholders  
**Fecha de generación:** 1 de diciembre de 2026

---

## 1. Resumen Ejecutivo

### Nombre de la aplicación
**QuizDock**

### Propósito general
QuizDock es una plataforma SaaS híbrida **B2B y B2C** de procesamiento inteligente de documentos técnicos, normativas y material de estudio. A partir de archivos cargados por los usuarios (`PDF`, `TXT`, `MD`), la plataforma extrae y segmenta el texto de forma asíncrona, genera evaluaciones y tarjetas de estudio (flashcards) mediante Inteligencia Artificial con respaldo documental verificable, habilita un chat conversacional anclado exclusivamente a la evidencia del documento (RAG) y gestiona un flujo completo de asignación, analíticas, apelaciones auditables y facturación por créditos/suscripción.

### Público objetivo
1. **Estudiantes y profesionales (B2C):** Personas que preparan certificaciones técnicas, oposiciones o estudio autónomo mediante un *workspace personal* con herramientas de examen, repetición espaciada (SM-2) y chat con documentos.
2. **Empresas, instituciones educativas y equipos de cumplimiento/capacitación (B2B):** Organizaciones que gestionan múltiples miembros, grupos operativos, asignación obligatoria de exámenes, revisión de impugnaciones y trazabilidad de cumplimiento normativo mediante *workspaces de empresa*.
3. **Roles internos dentro de un workspace (RBAC):**
   - **Propietario (`owner`):** Control total del workspace (contenido, equipo, apelaciones, facturación, suscripciones y purga de auditoría IA).
   - **Administrador (`admin`):** Gestión operativa completa de documentos, evaluaciones, asignaciones, miembros, grupos, apelaciones, facturación y purga de auditoría IA.
   - **Miembro (`member`):** Consumo y aprendizaje: presentación de exámenes asignados o del catálogo, repaso de flashcards, chat documental, creación y seguimiento de apelaciones propias.
   - **Auditor (`auditor`):** Acceso de solo lectura a analíticas de equipo, auditoría operativa, auditoría de decisiones IA, bandeja de apelaciones y exportación JSON de intentos y apelaciones; no puede crear contenido, responder exámenes, apelar ni operar facturación.

### Beneficios principales
- **Unificación B2C/B2B sin duplicidad:** Todo usuario nace con un workspace personal y puede crear o unirse a múltiples workspaces empresariales bajo el mismo modelo de *tenancy* (`organization_id`).
- **Trazabilidad documental y mitigación de alucinaciones:** Cada pregunta generada almacena su justificación de IA, cita textual, número de página y nivel de confianza (`EvidencePanel`), mientras que el chat documental verifica citas antes de responder y se abstiene si no hay soporte textual suficiente.
- **Proceso formal de impugnaciones (Apelaciones):** Los evaluados pueden disputar correcciones aportando fragmentos reales del documento (`ChunkPicker`), adjuntar archivos de soporte y mantener un hilo bidireccional; los revisores disponen de una recomendación automática no vinculante generada por IA en segundo plano.
- **Control financiero transparente por créditos:** Cada operación de IA tiene coste unitario explícito (`1 crédito` por pregunta, flashcard, mensaje de chat o revisión IA de apelación) con libro mayor de movimientos y reembolso automático ante fallos de generación o encolamiento.
- **Ejecución no bloqueante:** Toda tarea pesada (extracción PDF, embeddings, generación de exámenes/flashcards y análisis IA de apelaciones) se ejecuta de forma asíncrona mediante Celery y Redis.

### Alcance funcional
**Incluido en la implementación real:**
- Registro, autenticación JWT con cookie BFF, recuperación y restablecimiento de contraseña vía correo/enlace.
- Selector de idioma (`ES` / `EN`) y tema (`claro` / `oscuro`) con persistencia por usuario y navegador.
- Gestión multi-workspace (`personal` y `empresa`), creación de equipos, invitaciones con expiración a 14 días, control de asientos por plan y agrupación de miembros.
- Ingesta documental (`PDF`, `TXT`, `MD`), extracción por páginas, generación automática de portada PDF (JPEG) y fragmentación (*chunking*) híbrida con embeddings vectoriales (`pgvector`).
- Chat RAG por documento con sesiones múltiples y citas verificadas.
- Generación de exámenes (1 a 50 preguntas: opción única, verdadero/falso y selección múltiple), descarga de examen en PDF sin clave de respuestas, asignación individual/por grupos/masiva, calificación inmediata e historial de intentos.
- Generación de mazos de flashcards (20 a 40 tarjetas en UI) y repaso espaciado bajo algoritmo SM-2.
- Impugnaciones con máquina de estados (`pending`, `in_review`, `needs_info`, `accepted`, `rejected`, `closed`), hilo con adjuntos (`PDF`, `PNG`, `JPG`, `TXT` hasta 5 MB, máx. 3 por comentario), análisis IA comparativo no vinculante y exportación JSON.
- Analíticas personales (`PersonalInsights`), analíticas de equipo, auditoría operativa, auditoría de decisiones IA (con retención de 90 días y purga manual) y reporte de errores del cliente.
- Planes mensuales (`free`, `individual`, `individual_plus`, `team`, `enterprise`), paquetes de créditos (`starter`, `plus`, `team`), selección de país de facturación y checkout multi-pasarela (`Wompi`, `Stripe` y `SimulatedGateway` en entornos no productivos).

**Limitaciones / funcionalidades fuera de alcance actual verificadas en código:**
- No existe procesamiento/ingesta de vídeo ni audio.
- No existe edición manual de preguntas o respuestas de un examen una vez generado por la IA.
- No existe descarga binaria directa desde la UI de archivos adjuntos en comentarios de apelación (se persisten en disco y se muestra su clave/nombre en el hilo).
- En la vista móvil (`390×844`), el menú lateral del dashboard (`Sidebar`) mantiene un ancho fijo de `240 px` sin cajón colapsable tipo *drawer*, a diferencia de la *landing page* que sí se adapta en columna única.

---

## 2. Descripción General de la Aplicación

### Qué hace la aplicación
QuizDock transforma documentos estáticos en un ecosistema interactivo de aprendizaje, evaluación y cumplimiento normativo. Un autor o administrador carga documentación técnica o regulatoria; el sistema la indexa semántica y léxicamente por fragmentos y páginas, permitiendo generar exámenes mixtos, tarjetas de repaso y resolver dudas en un chat que responde únicamente con respaldo verificable del documento. Posteriormente, el equipo responde las evaluaciones, consulta su progreso, impugna preguntas ambiguas con evidencia documental y deja un rastro completo de auditoría.

### Valor de negocio
- **Para organizaciones B2B:** Reduce drásticamente el tiempo de creación de pruebas de capacitación, *onboarding* y cumplimiento normativo; estandariza la evaluación con respaldo documental auditable; ofrece métricas de finalización y puntuación por miembro y examen; y documenta tanto las acciones humanas como las inferencias de IA (`AiDecisionEvent`).
- **Para usuarios B2C:** Centraliza el estudio activo (exámenes simulados + flashcards SM-2 + tutor documental con citas por página) bajo un esquema *freemium* accesible (`50` créditos de bienvenida) con recarga flexible por paquetes o suscripción mensual.

### Cómo interactúa el usuario
1. **Acceso y contexto de tenant:** El usuario inicia sesión en `apps/web`, que almacena el token JWT y el identificador de organización activa (`qd_org`), inyectando automáticamente la cabecera `X-Organization-Id` en cada petición a la API (`/api/v1/...`). Desde la barra lateral izquierda puede alternar instantáneamente entre su workspace personal y sus workspaces de empresa.
2. **Adaptación de interfaz según rol y tipo de workspace:**
   - En un **workspace personal**, el usuario actúa como propietario con permisos plenos de autoría, práctica, chat, apelación propia y facturación; el menú muestra la opción **Nuevo workspace** en lugar de las secciones de equipo.
   - En un **workspace empresarial**, los submenús bajo **Equipo** (`Miembros`, `Analíticas`, `Grupos`, `Invitar`, `Apelaciones`, `Auditoría`) y los menús de creación (`Documentos`, `Flashcards`) se habilitan dinámicamente según el rol (`owner`, `admin`, `member`, `auditor`).
3. **Asincronía transparente:** Al subir un documento o solicitar exámenes/flashcards/revisión IA, la API devuelve código `202 Accepted` con el estado inicial o un `job_id`, y la interfaz realiza *polling* automático hasta completar el trabajo en Celery.

### Flujo principal de uso
1. **Onboarding:** Registro de cuenta -> creación automática de workspace personal con 50 créditos -> opcionalmente creación de workspace empresarial o aceptación de invitación por correo/enlace.
2. **Preparación de contenido:** Carga de PDF/TXT/MD -> procesamiento asíncrono (extracción por página, portada JPEG, chunks y embeddings) -> estado `ready`.
3. **Generación y estudio:**
   - Generación de examen (`1 cr/pregunta`) o generación de flashcards (`1 cr/tarjeta`).
   - Consultas puntuales en el chat del documento (`1 cr/mensaje`).
4. **Evaluación y asignación:** En equipos, asignación del examen a grupos, miembros seleccionados o todo el equipo; presentación del examen (opción única, V/F, varias correctas) o descarga en PDF sin respuestas; calificación inmediata con justificación y página fuente.
5. **Repaso y mejora:** Repaso de tarjetas vencidas mediante calificación `Difícil` / `Fácil` (SM-2) y revisión de analíticas personales (`evolución de nota`, `aciertos por tipo`, `exámenes a reforzar`).
6. **Gobernanza e impugnación:** Si un evaluado discrepa con una corrección, abre una apelación adjuntando un fragmento del documento; el administrador/propietario revisa la comparación IA no vinculante, dialoga en el hilo y resuelve (`accepted` / `rejected` / `needs_info`), todo registrado en la auditoría del workspace y de IA.

### Capacidades principales
- Multi-tenancy estricto aislado a nivel de repositorio por `organization_id`.
- Motor RAG híbrido (similitud semántica vectorial con `pgvector` + ranking léxico BM25/términos) y verificación de anclas de citación.
- Máquina de estados finitos para apelaciones con transición automática al responder el estudiante desde `needs_info`.
- Catálogo de precios multi-moneda (`COP` / `USD`) dependiente del país de facturación y pasarela preferente (`Wompi` en `CO`, `Stripe` internacional, `SimulatedGateway` en desarrollo).

### Diagrama funcional general

```mermaid
flowchart TB
    subgraph ACCESO["1. Acceso y Contexto Multi-Tenant"]
        U["Usuario B2C / B2B"] --> A["Autenticación JWT e Invitaciones"]
        A --> W{"Tipo de Workspace"}
        W -->|"Personal"| P["Uso Individual"]
        W -->|"Empresa"| B["Equipo con RBAC<br/>Owner · Admin · Member · Auditor"]
    end

    subgraph INGESTA["2. Ingesta e Indexación RAG"]
        D["Carga Documental<br/>PDF · TXT · MD"] -->|"Celery: Parse + Chunks + Embeddings"| R[("Base Documental<br/>PostgreSQL + pgvector")]
    end

    subgraph APRENDIZAJE["3. Generación, Estudio y Evaluación"]
        C["Chat Documental RAG<br/>Citas Verificadas"]
        E["Exámenes IA<br/>1 a 50 Preguntas"]
        F["Flashcards<br/>Repetición SM-2"]
        AS["Asignación a Miembros y Grupos"]
        T["Presentación / PDF sin Clave"]
        EV["Calificación + Evidencia + Analíticas"]
    end

    subgraph GOBERNANZA["4. Gobernanza y Facturación"]
        AP["Apelación con Fragmento"]
        REV["Revisión Humana + Sugerencia IA"]
        AUD["Auditoría Operativa y de IA"]
        BILL["Créditos, Planes y Pasarelas"]
    end

    P --> D
    B -->|"Owner / Admin"| D
    R --> C
    R --> E
    R --> F
    E -->|"Owner / Admin"| AS
    AS --> T
    P --> T
    T --> EV
    EV -->|"Discrepancia"| AP
    AP -->|"Celery: Análisis IA"| REV
    REV --> AUD
    C -.-> AUD
    E -.-> AUD
    P --> BILL
    B -->|"Owner / Admin"| BILL
```

---

## 3. Mapa Funcional

| Módulo | Descripción | Pantallas | Servicios Relacionados |
|---|---|---|---|
| **1. Acceso, Autenticación e Identidad** | Registro, login JWT + cookie BFF, recuperación de contraseña por correo/token, gestión de perfil, idioma (`es`/`en`) y cierre de sesión. | `/` (Landing), `/login`, `/register`, `/recovery`, `/recovery/[token]`, `/account` | `AuthService`, `UserRepository`, `OrganizationRepository`, `MembershipRepository`, `SmtpMailer` / `LoggingMailer`, `/api/session` (BFF) |
| **2. Resumen y Analíticas Personales** | Panel principal con KPIs de saldo, contenido, estado SM-2, rendimiento en exámenes y gráficos de evolución individual por workspace. | `/overview` | `ExamService.progress`, `FlashcardService.progress`, `merge_personal_progress`, `CreditService` |
| **3. Ingesta y Biblioteca Documental** | Carga de archivos (`PDF`, `TXT`, `MD`), validación de duplicados, extracción por página, portada JPEG, fragmentación y borrado seguro. | `/documents` | `DocumentService`, `ingestion`, `preview` (`render_pdf_cover`), `RagService`, tarea `documents.process` |
| **4. Chat Documental (RAG)** | Sesiones de conversación por documento con recuperación híbrida, verificación estricta de citas (`CitationEngine`) y control de tasa. | `/documents/[id]/chat` | `DocumentChatService`, `RagService`, `CitationEngine`, `CreditService`, `AiAuditService`, `RateLimiter` |
| **5. Exámenes, Calificación y PDF** | Generación asíncrona (1–50 preguntas), asignación a personas/grupos, descarga PDF sin clave, presentación interactiva, historial y exportación JSON. | `/documents`, `/exams`, `/exams/[id]` | `ExamService`, `QuestionGenerator`, `exam_pdf`, `CreditService`, `AiAuditService`, `AuditService`, tarea `assessments.generate_exam` |
| **6. Flashcards y Repetición Espaciada** | Generación asíncrona de mazos (20–40 tarjetas), listado por documento y repaso interactivo con algoritmo SM-2 (`Difícil`/`Fácil`). | `/documents`, `/flashcards` | `FlashcardService`, `FlashcardGenerationService`, `CreditService`, tarea `assessments.generate_flashcards` |
| **7. Apelaciones e Impugnaciones** | Impugnación desde pregunta fallada con `ChunkPicker`, evidencia adicional, hilo con adjuntos, revisión IA no vinculante y resolución por estados. | `/exams/[id]`, `/appeals`, `/appeals/[id]`, `/team/appeals`, `/team/appeals/[id]` | `AppealService`, `AppealAiService`, `appeal_state`, `AiAuditService`, `AuditService`, `RateLimiter`, tarea `appeals.ai_review` |
| **8. Multi-Workspace, Equipos y Grupos** | Creación de organizaciones, conmutación de workspace, miembros activos, roles RBAC, grupos de asignación e invitaciones por correo/enlace. | `/team/new`, `/team/members`, `/team/groups`, `/team/invite`, `/invite/[token]` | `TeamService`, `GroupRepository`, `InvitationRepository`, `limits_for`, `AuditService`, `SmtpMailer` |
| **9. Analíticas de Equipo** | Tablero consolidado de tasa de finalización, promedio, pendientes, desglose por miembro/examen y panel de progreso individual. | `/team/analytics`, `/team/members` (`MemberProgressPanel`) | `TeamAnalyticsService`, `ExamService` |
| **10. Auditoría Operativa y Decisiones IA** | Bitácora inmutable de eventos del workspace, historial de inferencias IA (modelo, hash de prompt, confianza, chunks) y purga por retención. | `/team/audit` | `AuditService`, `AiAuditService`, tarea `audit.purge_ai_events` |
| **11. Facturación, Planes y Créditos** | Balance y libro mayor de créditos, suscripciones mensuales (`30 días`), paquetes de recarga, país de facturación y checkout/webhooks. | `/account` | `BillingService`, `CreditService`, `catalog` (`PLANS`, `PACKS`), `WompiGateway`, `StripeGateway`, `SimulatedGateway` |
| **12. Soporte y Reporte de Errores** | Captura y registro estructurado de errores de cliente desde el componente `ErrorState` hacia la tabla de soporte. | Componente transversal `ErrorState` | `SupportService` (`POST /api/v1/support/error-reports`) |

---

## 4. Arquitectura Funcional

### Diagrama de relaciones entre módulos

```mermaid
flowchart TB
    subgraph ID["Identidad y Multi-Tenancy"]
        AUTH["Autenticación y Perfil"]
        TEAM["Workspaces, Miembros, Grupos e Invitaciones"]
        BILL["Créditos, Planes y Pasarelas"]
    end

    subgraph CORE["Núcleo Documental e IA"]
        DOCS["Biblioteca Documental"]
        RAG["Indexación y Embeddings pgvector"]
        CHAT["Chat RAG Verificado"]
    end

    subgraph EVAL["Evaluación y Aprendizaje"]
        EXAMS["Exámenes y Calificación"]
        ASSIGN["Asignaciones y PDF"]
        CARDS["Flashcards SM-2"]
        OV["Resumen y Analíticas"]
    end

    subgraph GOV["Gobernanza y Auditoría"]
        APP["Apelaciones e Hilo"]
        AIREV["Sugerencia IA No Vinculante"]
        AUD["Auditoría Operativa e IA"]
    end

    AUTH --> TEAM
    TEAM -->|"organization_id + RBAC"| DOCS
    TEAM --> EXAMS
    TEAM --> BILL

    DOCS --> RAG
    RAG --> CHAT
    RAG --> EXAMS
    RAG --> CARDS
    RAG --> APP

    BILL -.->|"Débito / Reembolso"| CORE
    BILL -.->|"Débito / Reembolso"| EVAL
    BILL -.->|"1 cr. por análisis"| AIREV

    EXAMS --> ASSIGN
    EXAMS --> OV
    CARDS --> OV
    EXAMS -->|"Pregunta errónea"| APP
    APP --> AIREV
    CORE -.-> AUD
    EVAL -.-> AUD
    GOV --> AUD
```

### Flujo de navegación por pantalla y rol

```mermaid
flowchart TB
    subgraph PUB["Páginas Públicas y Acceso"]
        L["/ — Landing Pública"]
        REG["/register — Registro"]
        LOG["/login — Inicio de Sesión"]
        REC["/recovery — Recuperar Acceso"]
        RECT["/recovery/token — Nueva Contraseña"]
        INV["/invite/token — Aceptar Invitación"]
    end

    subgraph DASH["Workspace Activo"]
        OV["/overview — Resumen y KPIs"]
        DOC["/documents — Documentos<br/>(Personal · Owner · Admin)"]
        CHAT["/documents/id/chat — Chat RAG"]
        EX["/exams — Catálogo de Exámenes"]
        EXDET["/exams/id — Presentar · Asignar · Resultados"]
        FC["/flashcards — Repaso SM-2<br/>(Personal · Owner · Admin)"]
        AP["/appeals — Mis Apelaciones"]
        APDET["/appeals/id — Detalle Estudiante"]
        ACC["/account — Perfil y Facturación"]
        NEW["/team/new — Nuevo Workspace<br/>(Solo Personal)"]
    end

    subgraph B2B["Sección Equipo (Solo Workspace Empresa)"]
        TM["/team/members — Miembros"]
        TA["/team/analytics — Analíticas<br/>(Owner · Admin · Auditor)"]
        TG["/team/groups — Grupos<br/>(Owner · Admin)"]
        TI["/team/invite — Invitar<br/>(Owner · Admin)"]
        TAP["/team/appeals — Bandeja Apelaciones<br/>(Owner · Admin · Auditor)"]
        TAPDET["/team/appeals/id — Revisión y Resolución"]
        TAU["/team/audit — Auditoría Workspace e IA<br/>(Owner · Admin · Auditor)"]
    end

    L --> REG
    L --> LOG
    LOG --> REC
    REC --> RECT
    INV -->|"Sin cuenta"| REG
    INV -->|"Con cuenta"| LOG
    INV -->|"Aceptada"| OV

    REG --> OV
    LOG --> OV
    RECT --> OV

    OV --> DOC
    DOC --> CHAT
    DOC --> EXDET
    OV --> EX
    EX --> EXDET
    OV --> FC
    OV --> AP
    AP --> APDET
    OV --> ACC
    OV -->|"Personal"| NEW
    NEW --> ACC

    OV -->|"Empresa"| TM
    TM --> TA
    TM --> TG
    TM --> TI
    TM --> TAP
    TAP --> TAPDET
    TM --> TAU
```

### Ciclo de vida de documentos

```mermaid
stateDiagram-v2
    direction LR
    [*] --> uploaded: Carga POST /documents (202)
    uploaded --> processing: Worker Celery toma el archivo
    processing --> ready: Texto + Chunks + Embeddings OK
    processing --> failed: Error de extracción o sin texto
```

### Ciclo de vida de apelaciones

```mermaid
stateDiagram-v2
    [*] --> pending: Estudiante impugna respuesta
    pending --> in_review: Revisor inicia revisión
    pending --> needs_info: Revisor solicita información
    pending --> accepted: Revisor acepta
    pending --> rejected: Revisor rechaza
    pending --> closed: Cierre administrativo

    in_review --> needs_info: Solicitud de aclaración
    in_review --> accepted: Resolución favorable
    in_review --> rejected: Resolución desfavorable
    in_review --> closed: Cierre administrativo

    needs_info --> in_review: Estudiante comenta o aporta evidencia
    needs_info --> accepted: Resolución favorable
    needs_info --> rejected: Resolución desfavorable
    needs_info --> closed: Cierre administrativo

    accepted --> closed: Cierre definitivo
    rejected --> closed: Cierre definitivo
    closed --> [*]
```

### Recorrido visual de los flujos funcionales principales

A continuación se muestran las capturas reales de los flujos clave de QuizDock en ejecución (en la **Sección 5** se detalla la evidencia completa pantalla por pantalla para cada Historia de Usuario):

#### Flujo 1: Acceso y Panel Resumen
![Landing pública de QuizDock](./images/01-landing.png)
*Inicio público (`/`) con selector bilingüe `ES`/`EN`, tema visual y accesos a registro e inicio de sesión.*

![Resumen de workspace y métricas de rendimiento](./images/06-overview.png)
*Panel `/overview` con inventario del workspace, métricas SM-2 de repaso y rendimiento personal.*

#### Flujo 2: Ingesta Documental, Generación de Examen y Chat RAG
![Biblioteca documental con portada y acciones](./images/08-documents.png)
*Biblioteca `/documents` con procesamiento asíncrono completado (`listo`), portada PDF y acciones de generación y chat.*

![Chat documental con citas verificadas](./images/10-document-chat.png)
*Chat RAG (`/documents/[id]/chat`) respondiendo estrictamente sobre el documento con citas literales y páginas verificadas.*

#### Flujo 3: Exámenes, Asignación, Corrección con Evidencia y Flashcards SM-2
![Modo interactivo de presentación de examen](./images/14b-exam-taking.png)
*Presentación interactiva en `/exams/[id]` combinando opción única, verdadero/falso y selección múltiple.*

![Corrección con justificación IA y evidencia documental](./images/13-exam-results-evidence.png)
*Resultado detallado con justificación de IA, cita textual, página exacta (`Página: 33`) y enlace de apelación.*

![Carrusel de flashcards con repetición espaciada](./images/15-flashcards.png)
*Repaso de tarjetas en `/flashcards` con volteo pregunta/respuesta y calificación `Difícil` / `Fácil` (SM-2).*

#### Flujo 4: Impugnaciones (Apelaciones) y Revisión Asistida por IA
![Impugnación con ChunkPicker y contexto adyacente](./images/14-exam-appeal-chunk-picker.png)
*Selector `ChunkPicker` en `/exams/[id]` con búsqueda en vivo, texto completo y contexto anterior/siguiente.*

![Revisión de apelación con comparación IA lado a lado](./images/23-team-appeal-review.png)
*Vista de revisor `/team/appeals/[id]` comparando evidencia del sistema vs estudiante con recomendación IA no vinculante.*

#### Flujo 5: Gestión de Equipos, Auditoría y Facturación
![Analíticas consolidadas de equipo](./images/21-team-analytics.png)
*Tablero `/team/analytics` con tasa de cumplimiento, promedio y desglose por miembro y examen.*

![Auditoría de decisiones IA](./images/25-team-audit-ai.png)
*Bitácora `/team/audit` (pestaña `Decisiones IA`) mostrando modelo, resultado, confianza, chunks y purga.*

![Planes, país de facturación y créditos](./images/28-account-billing.png)
*Gestión de saldo, país de facturación y suscripciones mensuales en `/account`.*

### Matriz funcional de acceso por rol y tipo de workspace

| Capacidad / Ruta | Personal (`owner`) | Empresa `owner` | Empresa `admin` | Empresa `member` | Empresa `auditor` |
|---|---|---|---|---|---|
| Ver `/overview` y estadísticas propias | Sí | Sí | Sí | Sí | Sí |
| Subir / eliminar documentos (`/documents`) | Sí | Sí | Sí | No | No |
| Generar exámenes o flashcards | Sí | Sí | Sí | No | No |
| Usar chat documental (`/documents/[id]/chat`) | Sí | Sí | Sí | Sí | No (solo lectura) |
| Configurar `allow_pdf_download` y asignar exámenes | Sí (PDF) | Sí | Sí | No | No |
| Descargar PDF del examen | Sí | Sí | Sí | Si `allow_pdf_download=true` | Si `allow_pdf_download=true` |
| Presentar exámenes (`POST /attempts`) | Sí | Sí | Sí | Sí | No |
| Repasar flashcards (`POST /review`) | Sí | Sí | Sí | Sí | No |
| Impugnar pregunta y aportar evidencia (`/appeals`) | Sí | Sí | Sí | Sí | No |
| Revisar, pedir IA y resolver apelaciones (`/team/appeals`) | N/A | Sí | Sí | No | Solo lectura + Export JSON |
| Gestionar miembros, grupos e invitaciones (`/team/*`) | N/A (`Nuevo workspace`) | Sí | Sí (no puede remover `owner`) | Solo ver directorio básico | Solo ver directorio y progreso |
| Ver analíticas de equipo y auditoría (`/team/analytics`, `/team/audit`) | N/A | Sí | Sí | No | Sí |
| Purgar registros antiguos de auditoría IA | N/A | Sí | Sí | No | No |
| Ver créditos, cambiar país, comprar planes/paquetes (`/account`) | Sí | Sí | Sí | No | No |

### Observaciones de comportamiento responsivo
- **Páginas públicas (`/`, `/login`, `/register`, `/recovery`, `/invite/[token]`):** Diseño fluido con rejilla adaptativa (`grid-cols-1` en móvil `390×844` hasta `md:grid-cols-3` en escritorio) y cabecera superior compacta.
- **Dashboard autenticado (`/overview`, `/documents`, etc.):** El layout usa una barra lateral fija (`w-60`, `240 px`) junto al contenedor principal con scroll vertical independiente. En viewports de escritorio (`≥980 px`) la distribución es óptima; en móvil estrecho (`390 px`), la barra lateral fija reduce el área útil del contenido principal (evidenciado en `29-overview-mobile.png`), comportamiento documentado por no existir aún un cajón colapsable en la implementación actual.

---

## 5. Historias de Usuario

### HU-001 - Exploración de Propuesta de Valor, Idioma y Tema Visual

**Como**  
Visitante interesado en evaluación inteligente de documentos (perfil B2C o B2B)

**Quiero**  
Conocer la propuesta de valor de QuizDock en la página inicial, alternar entre español/inglés y cambiar entre tema claro u oscuro

**Para**  
Evaluar si la plataforma se ajusta a mis necesidades en mi idioma y preferencia visual antes de registrarme o iniciar sesión

**Descripción Funcional**  
La pantalla raíz (`/`) actúa como escaparate público y punto de entrada hacia el registro (`/register`) o el acceso (`/login`). Si el usuario ya posee una sesión válida detectada por el cliente, es redirigido automáticamente a `/overview`. La cabecera incluye el selector bilingüe (`ES` / `EN`) y el conmutador de tema (`ThemeToggle` mediante `next-themes`), además de tres tarjetas resumen: *Ingesta de documentos*, *Exámenes y flashcards*, y *Equipos e instituciones*.

**Reglas de Negocio**
- Los idiomas soportados en la interfaz son español (`es`) e inglés (`en`).
- Si el usuario ya cuenta con token de sesión activo en el navegador, la landing lo redirige a `/overview`.
- La selección de tema e idioma persiste localmente en el navegador y, una vez autenticado, el idioma del usuario se sincroniza con su perfil (`PATCH /api/v1/auth/me`).

**Pantallas Relacionadas**
- `/` (Landing pública)

**Servicios Involucrados**
- `LocaleProvider` (`apps/web/lib/i18n/provider.tsx`)
- `ThemeToggle` (`next-themes`)

**Flujo del Usuario**
1. El visitante ingresa a `http://localhost:3000/`.
2. Visualiza la propuesta de valor, los CTA *Crear cuenta gratuita* y *Ya tengo cuenta*, y las tres capacidades clave.
3. Opcionalmente alterna `ES` / `EN` o el icono de tema en la barra superior.
4. Hace clic en *Crear cuenta gratuita* (`/register`) o *Entrar* / *Ya tengo cuenta* (`/login`).

### Evidencia Visual

![Landing de QuizDock en vista escritorio](./images/01-landing.png)
*Figura 1.1: Vista escritorio de la página de inicio (`/`) en español y tema oscuro, mostrando la cabecera con selector de idioma (`ES`/`EN`), selector de tema, botones de acceso/registro y las tres tarjetas de capacidades principales.*

![Landing de QuizDock en vista móvil 390x844](./images/02-landing-mobile.png)
*Figura 1.2: Vista móvil (`390×844`) de la página de inicio, donde el contenido principal y las tarjetas de capacidades se apilan verticalmente en una sola columna sin desbordamiento horizontal.*

### Criterios de Aceptación
- ✅ La ruta `/` muestra los botones de acceso a `/register` y `/login`.
- ✅ El cambio de idioma (`ES`/`EN`) actualiza todos los textos visibles de forma inmediata.
- ✅ El cambio de tema alterna entre paleta oscura y clara sin recargar la página.
- ✅ En viewport móvil (`390×844`), los textos, botones y tarjetas se apilan en una sola columna legible.

---

### HU-002 - Registro de Usuario con Workspace Personal y Bono de Bienvenida

**Como**  
Nuevo usuario

**Quiero**  
Crear una cuenta proporcionando mi nombre, correo electrónico y contraseña (opcionalmente vinculado a una invitación)

**Para**  
Obtener acceso inmediato a QuizDock con un workspace personal preconfigurado y créditos de bienvenida para comenzar a probar la plataforma

**Descripción Funcional**  
La pantalla `/register` permite crear una cuenta enviando los datos al endpoint `POST /api/v1/auth/register`. Al completarse el registro, el backend crea el usuario (con hash `bcrypt`), genera automáticamente una organización personal (`is_personal=True`, plan `free`) con `50` créditos de bienvenida (`signup_bonus_credits`) y membresía `owner`, establece la sesión BFF (`/api/session`) y redirige a `/overview` (o acepta automáticamente invitaciones pendientes si procede de `/invite/[token]`).

**Reglas de Negocio**
- La contraseña debe tener al menos `8` caracteres.
- El correo electrónico es único en todo el sistema (en minúsculas normalizadas); si ya existe, retorna error `409 Conflict`.
- Todo usuario nuevo recibe exactamente `50` créditos iniciales en su workspace personal y un registro en el libro mayor (`signup_bonus`).
- Si existe un parámetro `invite` en la URL o invitaciones pendientes asociadas al correo, la aceptación se ejecuta de forma transparente tras el registro.

**Pantallas Relacionadas**
- `/register`
- `/invite/[token]`

**Servicios Involucrados**
- `AuthService.register` (`POST /api/v1/auth/register`)
- `UserRepository`, `OrganizationRepository`, `MembershipRepository`, `CreditService`
- `/api/session` (BFF)

**Flujo del Usuario**
1. El usuario accede a `/register`.
2. Completa `Nombre`, `Correo` y `Contraseña` (mínimo 8 caracteres).
3. Pulsa *Registrarme*.
4. El backend valida los datos, crea la cuenta y el workspace personal con 50 créditos, emite el token JWT y redirige al dashboard (`/overview`).

### Evidencia Visual

![Pantalla de registro de usuario](./images/04-register.png)
*Figura 2.1: Formulario de creación de cuenta (`/register`), donde se indica explícitamente que incluye un workspace personal con créditos de bienvenida y se solicitan nombre, correo y contraseña.*

### Criterios de Aceptación
- ✅ No se permite registrar un correo electrónico ya existente en el sistema.
- ✅ La contraseña rechaza valores menores a 8 caracteres.
- ✅ Tras registrarse, el usuario queda autenticado dentro de su workspace personal con saldo inicial de 50 créditos.

---

### HU-003 - Inicio de Sesión Multi-Workspace y Persistencia de Sesión

**Como**  
Usuario registrado (individual o perteneciente a organizaciones)

**Quiero**  
Iniciar sesión con mis credenciales y cambiar libremente entre mis workspaces desde la barra lateral

**Para**  
Trabajar de forma aislada en mi espacio personal o en cada organización a la que pertenezco

**Descripción Funcional**  
La pantalla `/login` autentica al usuario mediante `POST /api/v1/auth/login`. El backend verifica la contraseña, actualiza `last_seen_at` en la membresía activa y devuelve el token JWT (`60 minutos` de vigencia por defecto) junto con la lista de membresías y `personal_organization_id`. El frontend almacena la sesión en la cookie HttpOnly/estado local vía `/api/session` y selecciona el workspace inicial (o el solicitado tras aceptar una invitación).

**Reglas de Negocio**
- Credenciales inválidas devuelven error `401 Unauthorized` sin revelar si existe el correo.
- El usuario inactivo recibe denegación de acceso.
- El selector *Workspace* en la barra lateral cambia `qd_org` y recarga los datos filtrados por el nuevo `X-Organization-Id`, garantizando aislamiento total entre tenants.
- Si el token expira o el API responde `401`, el cliente limpia la sesión y redirige a `/login`.

**Pantallas Relacionadas**
- `/login`
- Todas las rutas del dashboard (`Sidebar`)

**Servicios Involucrados**
- `AuthService.login` (`POST /api/v1/auth/login`)
- `get_context` (`apps/api/app/api/deps.py`)
- `/api/session`

**Flujo del Usuario**
1. El usuario ingresa a `/login`.
2. Introduce su `Correo` y `Contraseña` y pulsa *Continuar*.
3. Accede a `/overview` con su workspace seleccionado.
4. En la barra lateral izquierda, utiliza el desplegable *Workspace* para alternar entre su workspace personal y sus empresas.

### Evidencia Visual

![Pantalla de inicio de sesión](./images/03-login.png)
*Figura 3.1: Formulario de acceso (`/login`) con campos de correo y contraseña, botón Continuar y enlaces a creación de cuenta y recuperación de acceso.*

![Vista móvil del panel Resumen mostrando barra lateral fija](./images/29-overview-mobile.png)
*Figura 3.2: Vista del dashboard en viewport móvil (`390×844`) evidenciando el selector de workspace y la navegación lateral fija junto al área principal comprimida (hallazgo de diseño responsivo documentado).*

### Criterios de Aceptación
- ✅ Un inicio de sesión exitoso emite token JWT válido por 60 minutos y redirige a `/overview` (o a la ruta `next` cuando proviene de una invitación).
- ✅ El selector de workspace lista todas las organizaciones del usuario diferenciando `(personal)` y `(empresa)`.
- ✅ Al cambiar de workspace, ninguna fila de documentos, exámenes, créditos o apelaciones del workspace anterior permanece visible.

---

### HU-004 - Recuperación y Restablecimiento de Contraseña por Correo

**Como**  
Usuario que olvidó su contraseña

**Quiero**  
Solicitar un enlace temporal de restablecimiento y definir una nueva clave desde dicho enlace

**Para**  
Recuperar el acceso seguro a mi cuenta sin intervención manual de soporte

**Descripción Funcional**  
La pantalla `/recovery` solicita el correo electrónico y llama a `POST /api/v1/auth/recovery`. El servidor genera un token seguro con validez de `60 minutos` (`password_reset_expire_minutes`), invalida o marca tokens previos y envía un correo mediante el servicio SMTP configurado (Mailpit en desarrollo). Al abrir `/recovery/[token]`, el cliente valida el token vía `GET /api/v1/auth/recovery/{token}` y permite guardar la nueva contraseña mediante `POST /api/v1/auth/recovery/{token}`, autenticando al usuario automáticamente al confirmar.

**Reglas de Negocio**
- Por seguridad, `POST /api/v1/auth/recovery` siempre responde con éxito neutro sin revelar si el correo está o no registrado.
- El token tiene una expiración estricta de 60 minutos y es de un solo uso.
- En `/recovery/[token]`, la nueva contraseña y su confirmación deben coincidir y tener mínimo 8 caracteres.

**Pantallas Relacionadas**
- `/recovery`
- `/recovery/[token]`

**Servicios Involucrados**
- `AuthService.request_password_reset` / `validate_password_reset` / `reset_password`
- `SmtpMailer` / `LoggingMailer`

**Flujo del Usuario**
1. Desde `/login`, el usuario pulsa *Recuperar acceso* y llega a `/recovery`.
2. Ingresa su correo y pulsa *Enviar enlace*.
3. Abre el enlace recibido en su correo (`/recovery/[token]`).
4. El sistema verifica el token, el usuario introduce la nueva contraseña dos veces y pulsa *Guardar y entrar*.

### Evidencia Visual

![Pantalla de recuperación de acceso](./images/05-recovery.png)
*Figura 4.1: Pantalla de solicitud de recuperación de contraseña (`/recovery`), informando explícitamente que no se revela si el correo existe en la base de usuarios.*

### Criterios de Aceptación
- ✅ La respuesta de solicitud nunca expone si el correo existe o no registrado.
- ✅ Un token vencido o ya consumido muestra un mensaje de enlace inválido con opción de solicitar uno nuevo.
- ✅ Tras restablecer la contraseña, el usuario inicia sesión automáticamente con el nuevo token JWT.

---

### HU-005 - Consulta de Panel Resumen, KPIs y Evolución Personal (`PersonalInsights`)

**Como**  
Usuario dentro de cualquier workspace

**Quiero**  
Visualizar un resumen consolidado con mi saldo de créditos, inventario de contenidos, estado de repaso de flashcards y analíticas de rendimiento en exámenes

**Para**  
Conocer de un vistazo mi progreso de aprendizaje, temas débiles y actividad reciente en el workspace activo

**Descripción Funcional**  
La ruta `/overview` carga el perfil del usuario, las métricas consolidadas desde `GET /api/v1/progress` (fusionando progreso en exámenes y estadísticas SM-2 de flashcards), la lista de exámenes e historial de intentos, y en roles autores/personales el saldo de créditos (`GET /api/v1/billing/credits`). El componente `PersonalInsights` calcula y grafica la evolución de calificaciones (0–100%), la variación en puntos respecto al intento anterior, los exámenes con promedio inferior al 80% (*A reforzar*) y el porcentaje de acierto desglosado por tipo de pregunta.

**Reglas de Negocio**
- Todas las métricas e intentos mostrados en `/overview` corresponden exclusivamente al workspace (`organization_id`) seleccionado y al usuario autenticado.
- Los exámenes mostrados en *A reforzar* son aquellos cuyo promedio del usuario está por debajo del `80%`.
- La tarjeta de créditos solo es consultada/mostrada a usuarios con permisos de autoría o workspace personal (`owner` / `admin` / personal).
- La sección *Racha* contabiliza días consecutivos con actividad evaluada.

**Pantallas Relacionadas**
- `/overview`

**Servicios Involucrados**
- `ExamService.progress` + `FlashcardService.progress` (`GET /api/v1/progress`)
- `merge_personal_progress`
- `CreditService` (`GET /api/v1/billing/credits`)

**Flujo del Usuario**
1. El usuario accede a `/overview` tras iniciar sesión.
2. Revisa en la parte superior los contadores de *Créditos*, *Documentos*, *Exámenes* y *Flashcards*, seguidos por el bloque *Repaso* (pendientes, repasadas, retenidas, último repaso) y *Rendimiento* (hechos, promedio, mejor nota, última nota, racha).
3. Desplaza la pantalla hacia *Tu evolución* para analizar el gráfico de barras de notas por intento, los exámenes *A reforzar*, el desglose *Por tipo de pregunta* y acceder directamente a un intento reciente.

### Evidencia Visual

![Panel Resumen superior con KPIs de workspace, repaso y rendimiento](./images/06-overview.png)
*Figura 5.1: Parte superior de `/overview` mostrando el plan activo (`Demo empresa · plan team`), tarjetas de inventario (`9988 créditos`, `1 documento`, `1 examen`, `5 flashcards`), métricas SM-2 de repaso (`4 pendientes`, `1 repasada`) y bloque inicial de rendimiento.*

![Panel Resumen inferior con gráfica de evolución personal y tipos de pregunta](./images/07-overview-insights.png)
*Figura 5.2: Sección `PersonalInsights` en `/overview` mostrando la evolución de notas entre intentos (`60%` → `80%`, incremento de 20 puntos) y la sección `A reforzar` para exámenes con promedio inferior al 80%.*

### Criterios de Aceptación
- ✅ Los KPIs reflejan exactamente los conteos del workspace actual (créditos, documentos, exámenes, flashcards y métricas SM-2).
- ✅ La gráfica de evolución compara intentos cronológicamente e informa el delta respecto al intento anterior cuando existen 2 o más intentos.
- ✅ Cada examen con promedio `< 80%` aparece listado bajo *A reforzar* con enlace directo a su detalle.

---

### HU-006 - Carga e Ingesta Asíncrona de Documentos Técnicos

**Como**  
Propietario, Administrador o Usuario en workspace personal

**Quiero**  
Subir archivos técnicos (`PDF`, `TXT`, `MD`), monitorear su procesamiento en segundo plano y visualizar su biblioteca con portada y metadatos

**Para**  
Contar con una base documental limpia, segmentada e indexada lista para generar exámenes, flashcards y consultas RAG

**Descripción Funcional**  
La pantalla `/documents` permite cargar un archivo mediante `POST /api/v1/documents` (retorna HTTP `202`). Inmediatamente, el backend guarda el archivo en `storage_dir`, genera de manera síncrona una miniatura de portada JPEG (`480×640`) si es PDF y un título heurístico provisional, registra el evento `DOCUMENT_UPLOADED` en auditoría y encola la tarea Celery `documents.process`. El worker extrae el texto por página (`pypdf`), normaliza guiones y saltos de párrafo, construye el mapa de páginas (`PageSpan`), divide en fragmentos con conciencia de oraciones (`chunk_text` con `rag_chunk_size=1200` y `rag_chunk_overlap=200`), calcula embeddings vectoriales y actualiza el estado a `ready` (o `failed` si falla). La UI hace *polling* automático cada `2.5 s` mientras existan documentos en `uploaded` o `processing`.

**Reglas de Negocio**
- Solo `owner` y `admin` (o usuario en workspace personal) pueden subir o eliminar documentos (`AUTHOR_ROLES`); un `member` o `auditor` solo puede visualizar la lista de documentos si navega a la vista correspondiente, sin botones de carga, generación ni eliminación.
- Se rechazan nombres de archivo duplicados dentro del mismo workspace (validación preventiva en UI y `409 Conflict` en backend).
- Formatos aceptados en UI: `.pdf`, `.txt`, `.md`.
- La portada JPEG se sirve de forma privada y autenticada a través del proxy BFF `/api/documents/[documentId]/cover` (`Cache-Control: private, max-age=86400`).
- Eliminar un documento (`DELETE /api/v1/documents/{id}`) borra sus registros asociados y registra `AuditAction.DOCUMENT_DELETED`.

**Pantallas Relacionadas**
- `/documents`

**Servicios Involucrados**
- `DocumentService` (`GET/POST /api/v1/documents`, `GET/HEAD /api/v1/documents/{id}/cover`, `DELETE /api/v1/documents/{id}`)
- `ingestion.extract_document`, `preview.render_pdf_cover`, `RagService`
- Celery task `documents.process`

**Flujo del Usuario**
1. El usuario con rol autorizado abre `/documents`.
2. Hace clic en *Subir documento* y selecciona un archivo `.pdf`, `.txt` o `.md`.
3. Observa la barra de progreso de subida y posteriormente el estado de procesamiento en segundo plano.
4. Cuando el documento pasa a estado `listo` (`ready`), visualiza su portada, título inferido, nombre de archivo, número de páginas y los botones de acción (`Examen`, `Chat`, `Flashcards`, `Eliminar`).

### Evidencia Visual

![Biblioteca de documentos con documento procesado y acciones disponibles](./images/08-documents.png)
*Figura 6.1: Pantalla `/documents` mostrando el saldo disponible (`9988 créditos`), el botón `Subir documento`, la tarjeta de `DevOps. Guía completa` con su portada renderizada desde la primera página del PDF, contador de páginas (`100 páginas`), estado `listo` y acciones disponibles.*

### Criterios de Aceptación
- ✅ `POST /api/v1/documents` responde `202 Accepted` sin bloquear el hilo HTTP en extracción/embeddings.
- ✅ La biblioteca realiza *polling* automático cada 2.5 segundos hasta que el documento alcanza `ready` o `failed`.
- ✅ No se permite subir un archivo con el mismo nombre exacto dentro del mismo workspace.
- ✅ Un usuario con rol `member` no visualiza el botón *Subir documento* ni botones de generación/borrado.

---

### HU-007 - Consulta Conversacional RAG sobre Documentos con Citas Verificadas

**Como**  
Usuario (propietario, administrador o miembro)

**Quiero**  
Mantener conversaciones de preguntas y respuestas sobre un documento específico recibiendo citas textuales verificadas y número de página

**Para**  
Resolver dudas concretas de estudio o normativa sin riesgo de respuestas inventadas fuera del texto fuente

**Descripción Funcional**  
Al abrir `/documents/[id]/chat`, la aplicación carga las sesiones de chat existentes (`GET /api/v1/documents/{id}/chat/sessions`) o permite iniciar una *Nueva conversación* (`POST /sessions`). Al enviar una pregunta (`POST /messages`), el `DocumentChatService` valida límite de tasa (`20 mensajes/minuto` en Redis), descuenta `1 crédito` del saldo del workspace (reembolsándolo si ocurre un fallo), recupera los fragmentos candidatos mediante búsqueda híbrida RAG (`RagService`), genera la respuesta y ejecuta el `CitationEngine` para verificar que cada cita pertenezca literalmente al documento con confianza de anclaje `>= 0.9`. Si el documento no contiene evidencia suficiente, el sistema responde explícitamente absteniéndose. Cada intercambio queda auditado en `AiDecisionEvent` (`feature="chat"`).

**Reglas de Negocio**
- Solo documentos en estado `ready` pueden consultarse por chat.
- El rol `auditor` no tiene permiso para crear sesiones ni enviar mensajes (`WRITE_ROLES`).
- Cada mensaje enviado consume `1 crédito` (`credit_cost_per_chat_message=1`).
- Límite de tasa por usuario/organización: `20 mensajes por minuto`.
- Toda respuesta exitosa adjunta el bloque *Evidencia* con el texto citado y su página (`Pág. X` o `Página no disponible` si el chunk carece de span de página).

**Pantallas Relacionadas**
- `/documents/[id]/chat`
- `/documents` (acceso mediante botón *Chat*)

**Servicios Involucrados**
- `DocumentChatService`, `RagService`, `CitationEngine`
- `CreditService`, `RateLimiter`, `AiAuditService`

**Flujo del Usuario**
1. Desde `/documents` (o acceso directo), el usuario pulsa *Chat* en un documento listo.
2. Visualiza conversaciones anteriores o hace clic en *Nueva conversación*.
3. Escribe su pregunta en el campo *Pregunta algo del documento…* y pulsa *Enviar*.
4. Recibe la respuesta fundamentada junto con la sección *Evidencia* listando los pasajes literales y páginas del documento.

### Evidencia Visual

![Chat conversacional sobre documento con citas y páginas verificadas](./images/10-document-chat.png)
*Figura 7.1: Pantalla `/documents/[id]/chat` mostrando una respuesta fundamentada sobre Despliegue Continuo y Git Flow, acompañada del bloque `EVIDENCIA` con cuatro citas textuales verificadas y sus páginas (`Pág. 41`, `Pág. 25`, `Pág. 27`), indicador de coste (`1 crédito por mensaje`) y entrada de nuevo mensaje.*

### Criterios de Aceptación
- ✅ Cada mensaje enviado descuenta 1 crédito y registra un `AiDecisionEvent` con los `chunk_ids` empleados y nivel de confianza.
- ✅ Si se supera el límite de 20 mensajes/minuto, el sistema bloquea temporalmente la petición con `429`.
- ✅ Si el documento no contiene información sobre lo consultado, el asistente informa la insuficiencia de evidencia sin alucinar.

---

### HU-008 - Generación Asíncrona de Exámenes con Control de Créditos

**Como**  
Propietario, Administrador o Usuario en workspace personal

**Quiero**  
Configurar la cantidad de preguntas y permiso de descarga PDF para generar un examen desde un documento listo

**Para**  
Obtener evaluaciones calibradas sin consumir tiempo de redacción manual ni bloquear la interfaz

**Descripción Funcional**  
Desde `/documents`, al pulsar *Examen* sobre un documento en estado `ready`, se despliega la tarjeta *Nuevo examen* con accesos rápidos (`5`, `10`, `15`, `20`, `30`), entrada numérica libre (`1` a `50`), cálculo en tiempo real del coste (`1 crédito` por pregunta frente al saldo actual) y el check *Permitir que los asignados descarguen el examen en PDF*. Al confirmar, `POST /api/v1/exams` verifica el documento y los créditos, debita atómicamente los créditos (`exam_generate`), registra el evento en auditoría, crea el examen en estado pendiente y encola la tarea Celery `assessments.generate_exam`. Si falla la generación o el encolamiento, el sistema reembolsa automáticamente los créditos (`exam_generate_refund`). La pantalla redirige a `/exams/[id]`, donde un *polling* automático muestra el progreso hasta que las preguntas quedan listas.

**Reglas de Negocio**
- Cantidad permitida: entre `1` y `50` preguntas por examen.
- Coste: `1 crédito por pregunta`; no se permite enviar la solicitud si el coste supera el balance del workspace.
- El examen generado combina automáticamente tres formatos: opción múltiple (una correcta), verdadero/falso y varias correctas (`single_choice`, `true_false`, `multiple_choice`), cada una con justificación IA y fragmento de evidencia documental.
- Ante fallo en el worker LLM o en la cola, el reembolso de créditos se realiza de forma automática en el libro mayor.

**Pantallas Relacionadas**
- `/documents` (panel *Nuevo examen*)
- `/exams/[id]` (estado de carga/generación)

**Servicios Involucrados**
- `ExamService.request_generation` (`POST /api/v1/exams`)
- `QuestionGenerator`, `CreditService`, `AuditService`, `AiAuditService`
- Celery task `assessments.generate_exam`

**Flujo del Usuario**
1. En `/documents`, el autor hace clic en *Examen* junto al documento deseado.
2. Selecciona un preset o ingresa un número entre 1 y 50 preguntas.
3. Marca o desmarca *Permitir que los asignados descarguen el examen en PDF*.
4. Pulsa *Generar examen · X cr.* y pasa a `/exams/[id]`, donde espera unos segundos hasta que finaliza la generación en segundo plano.

### Evidencia Visual

![Panel de configuración para generar un nuevo examen](./images/09-documents-generate-exam.png)
*Figura 8.1: Panel `Nuevo examen` abierto en `/documents` sobre `DevOps. Guía completa`, mostrando los botones de selección rápida (`5`, `10`, `15`, `20`, `30`), validación de rango y saldo (`Coste: 10 · saldo 9988 créditos`), opción de descarga PDF y botón `Generar examen · 10 cr.`.*

### Criterios de Aceptación
- ✅ No es posible solicitar menos de 1 o más de 50 preguntas ni superar el saldo disponible.
- ✅ El endpoint responde `202 Accepted` y la generación corre íntegramente en Celery.
- ✅ Si la generación falla, los créditos descontados se reintegran automáticamente al workspace.

---

### HU-009 - Catálogo de Exámenes y Asignación a Miembros o Grupos

**Como**  
Propietario o Administrador de un workspace de empresa

**Quiero**  
Visualizar el catálogo de evaluaciones con su tasa de cumplimiento y asignar exámenes a grupos de trabajo, miembros específicos o a todo el equipo, además de habilitar o revocar la descarga PDF

**Para**  
Orquestar planes de capacitación y evaluar fácilmente a todos los colaboradores sin duplicar asignaciones

**Descripción Funcional**  
La pantalla `/exams` muestra el catálogo de exámenes del workspace junto al indicador agregado de cumplimiento (`1 de 2 asignados completaron`) y el *Historial de intentos* del usuario actual. Al ingresar a `/exams/[id]` como `owner` o `admin`, aparece el interruptor `Permitir descarga en PDF a los asignados` (`PATCH /api/v1/exams/{id}`) y la tarjeta *Asignar a empleados*. Desde allí puede asignar por grupo (`group_ids`), por selección múltiple de miembros (`user_ids`) o a todos (`all_members=true`) mediante `POST /api/v1/exams/{id}/assignments`, así como retirar asignaciones pendientes (`DELETE /assignments/{user_id}`) o abrir los intentos completados de cada colaborador (*Ver respuestas*).

**Reglas de Negocio**
- La asignación es idempotente: si un usuario ya tiene asignado el examen (individualmente o por otro grupo), no se duplica.
- En workspaces de empresa, los miembros (`member`) solo ven los exámenes que tienen asignados; los roles `owner`, `admin` y `auditor` ven todo el catálogo del workspace.
- No se puede quitar una asignación si el colaborador ya completó el examen; en cambio, se habilita el acceso *Ver respuestas* hacia su intento.
- Los grupos vacíos muestran el botón deshabilitado con etiqueta de grupo vacío.
- Tanto la asignación como la revocación quedan registradas en el historial de auditoría del workspace.

**Pantallas Relacionadas**
- `/exams`
- `/exams/[id]`

**Servicios Involucrados**
- `ExamService` (`GET /api/v1/exams`, `GET/PATCH /api/v1/exams/{id}`, `GET/POST /api/v1/exams/{id}/assignments`, `DELETE /api/v1/exams/{id}/assignments/{user_id}`)
- `TeamService` / `GroupRepository`
- `AuditService`

**Flujo del Usuario**
1. El administrador entra a `/exams` y observa el avance de cumplimiento por examen.
2. Pulsa *Asignar* para abrir `/exams/[id]`.
3. Activa o ajusta la descarga PDF y asigna el examen a un grupo (p. ej. *Equipo DevOps*), a personas concretas o mediante *Asignar a todos*.
4. Monitorea el estado (`pendiente` vs porcentaje obtenido) y hace clic en *Ver respuestas* para revisar el detalle de un colaborador.

### Evidencia Visual

![Catálogo de exámenes e historial de intentos](./images/11-exams-catalog.png)
*Figura 9.1: Vista `/exams` mostrando el catálogo con portada, tipo, número de preguntas, contador `1 de 2 asignados completaron` (`1/2 hechos`), botones `Asignar` y `Ver historial`, y debajo el `Historial de intentos` del usuario.*

![Panel de asignación de examen a grupos y personas con ajuste de descarga PDF](./images/12-exam-assign-and-summary.png)
*Figura 9.2: Vista superior de `/exams/[id]` mostrando el check `Permitir descarga en PDF a los asignados`, botón `Descargar PDF`, lista de asignados (`Carlos Ruiz` pendiente con botón `Quitar`; `Ana Gomez` con `70%` y `Ver respuestas`), asignación rápida por grupo (`Equipo DevOps`) o por personas, y resumen del último intento propio (`80%`).*

### Criterios de Aceptación
- ✅ Asignar un grupo asigna a todos sus integrantes activos sin duplicar asignaciones existentes.
- ✅ Al asignar o retirar un usuario, se actualiza la tabla de asignaciones y se registra un `AuditEvent`.
- ✅ Solo `owner` y `admin` pueden modificar `allow_pdf_download` o gestionar asignaciones.

---

### HU-010 - Presentación de Exámenes Interactivos y Descarga PDF Imprimible

**Como**  
Evaluado (miembro, administrador, propietario o usuario personal)

**Quiero**  
Responder un examen interactivo con preguntas de selección única, verdadero/falso y varias correctas, o descargarlo en PDF sin la clave de respuestas cuando esté permitido

**Para**  
Demostrar mis conocimientos o practicar en formato impreso sin restricciones de consumo adicional de créditos al reintentar

**Descripción Funcional**  
Cuando el usuario abre un examen sin intentos previos o pulsa *Rehacer* en `/exams/[id]`, la interfaz presenta todas las preguntas numeradas con controles nativos diferenciados (`radio` para opción única y verdadero/falso; `checkbox` con indicación *Selecciona todas las correctas* para opción múltiple). El envío (`POST /api/v1/exams/{id}/attempts`) evalúa todas las preguntas de forma determinista y devuelve la puntuación porcentual (`0–100%`) e inmediata corrección. Además, si `allow_pdf_download` está activo (o el usuario es autor), el botón *Descargar PDF* invoca `GET /api/v1/exams/{id}/pdf`, generando un documento PDF maquetado con `reportlab` que contiene las preguntas sin revelar las respuestas correctas.

**Reglas de Negocio**
- Reintentar/rehacer un examen ya generado **no consume créditos adicionales**.
- El rol `auditor` tiene prohibido enviar intentos (`WRITE_ROLES` excluye `auditor`).
- Un usuario `member` (o `auditor`) solo puede descargar el PDF si `allow_pdf_download=true`; de lo contrario, el endpoint devuelve `403 Forbidden`.
- El PDF generado nunca incluye la clave de respuestas ni las explicaciones para evitar filtración en exámenes asignados.
- Si el usuario ya completó el examen asignado, su `ExamAssignment` se marca como `completed` con referencia al último intento y nota.

**Pantallas Relacionadas**
- `/exams/[id]`

**Servicios Involucrados**
- `ExamService.submit_attempt` (`POST /api/v1/exams/{id}/attempts`)
- `ExamService.download_pdf` (`GET /api/v1/exams/{id}/pdf`)
- `exam_pdf` (`reportlab`)

**Flujo del Usuario**
1. El evaluado ingresa al examen asignado o pulsa *Rehacer* desde un resultado previo.
2. Lee cada pregunta, selecciona las opciones según su tipo (radio o casillas múltiples) y opcionalmente descarga el PDF de estudio.
3. Pulsa *Enviar* / *Enviar de nuevo*.
4. El sistema calcula la nota al instante y muestra la pantalla de resultados detallados.

### Evidencia Visual

![Modo de presentación de examen con los tres tipos de pregunta](./images/14b-exam-taking.png)
*Figura 10.1: Modo interactivo de presentación en `/exams/[id]`, donde se distinguen visualmente los tres formatos generados: pregunta 1 (`Opción múltiple` con selección única), pregunta 2 (`Falso / Verdadero`) y pregunta 3 (`Varias correctas` con casillas de verificación múltiples).*

### Criterios de Aceptación
- ✅ Todas las preguntas de opción múltiple permiten seleccionar múltiples respuestas y requieren coincidencia exacta del conjunto correcto para puntuar.
- ✅ El PDF descargado incluye título, preguntas y opciones en el idioma del usuario sin revelar la respuesta correcta.
- ✅ Rehacer el examen crea un nuevo `ExamAttempt` sin debitar créditos.

---

### HU-011 - Revisión de Resultados, Historial de Intentos y Evidencia Documental

**Como**  
Evaluado o revisor autorizado (`owner`, `admin`, `auditor`)

**Quiero**  
Consultar la corrección detallada de cada pregunta de un intento, navegar entre intentos históricos y ver la justificación de IA junto con el fragmento y página del documento fuente

**Para**  
Comprender por qué una respuesta fue correcta o incorrecta con total transparencia documental y exportar el registro si se requiere auditoría

**Descripción Funcional**  
Al consultar un intento en `/exams/[id]`, la vista muestra la nota global, el *Historial de intentos* (permitiendo alternar entre el Intento 1, Intento 2, etc.) y una tarjeta por cada pregunta con: etiqueta `Correcto` / `Incorrecto`, respuesta enviada, respuesta correcta (cuando se falla), tarjeta `Justificación IA` y el componente `EvidencePanel`, que expone la cita textual (`quote`), el título del documento, la página exacta (`Página: 33`), el porcentaje de confianza y la fecha de generación. Los revisores también pueden inspeccionar intentos de cualquier miembro asignado. Desde la API existe además `GET /api/v1/exams/{id}/attempts/{attempt_id}/export` para descargar el intento completo en JSON con su trazabilidad.

**Reglas de Negocio**
- Un `member` solo puede visualizar sus propios intentos; `owner`, `admin` y `auditor` pueden consultar intentos de otros miembros dentro de la misma organización.
- Si existe una apelación previa sobre una pregunta del intento, la tarjeta muestra el estado actual de la impugnación (p. ej. `Estado: Pendiente`) y el enlace `Ver apelación` en lugar de permitir duplicarla.
- En preguntas incorrectas sin apelación abierta, se habilita el botón `No estoy de acuerdo`.

**Pantallas Relacionadas**
- `/exams/[id]`

**Servicios Involucrados**
- `ExamService.get_attempt` (`GET /api/v1/exams/{id}/attempts/{attempt_id}`)
- `AiAuditService.export_attempt` (`GET /api/v1/exams/{id}/attempts/{attempt_id}/export`)
- Componente `EvidencePanel`

**Flujo del Usuario**
1. Tras enviar un examen o pulsar *Ver resultado* en el historial, se carga el intento seleccionado.
2. El usuario cambia entre intentos desde *Historial de intentos* si desea comparar evaluaciones pasadas.
3. Revisa pregunta por pregunta la respuesta correcta, la justificación de IA y la evidencia documental (documento, página y confianza).

### Evidencia Visual

![Resultados detallados de examen con justificación IA, evidencia documental y estado de apelación](./images/13-exam-results-evidence.png)
*Figura 11.1: Vista de corrección detallada en `/exams/[id]`, mostrando la pregunta 6 (`Incorrecto`, respuesta enviada vs correcta, `JUSTIFICACIÓN IA`, `EVIDENCIA DOCUMENTAL` con `Página: 33`, `Confianza: 95%` y el cuadro de apelación activa `Estado: Pendiente` + `Ver apelación`) y la pregunta 7 (`Correcto`).*

### Criterios de Aceptación
- ✅ Cada pregunta corregida expone su justificación IA y el panel de evidencia con documento, página y confianza cuando están disponibles.
- ✅ No se permite abrir una segunda apelación sobre una pregunta que ya tiene una apelación registrada en ese intento.
- ✅ Un `member` recibe `403/404` si intenta consultar un `attempt_id` perteneciente a otro miembro.

---

### HU-012 - Estudio con Flashcards y Repetición Espaciada (SM-2)

**Como**  
Usuario (personal, propietario, administrador)

**Quiero**  
Generar mazos de flashcards desde mis documentos y repasar las tarjetas pendientes volteándolas y calificándolas como *Difícil* o *Fácil*

**Para**  
Consolidar la retención a largo plazo mediante intervalos de repetición espaciada adaptativos

**Descripción Funcional**  
Desde `/documents`, el autor puede pulsar `Flashcards · 20 cr.` (con opciones entre `20` y `40` tarjetas, coste `1 cr/tarjeta`) para lanzar `POST /api/v1/flashcards/generate` (`202` + tarea Celery `assessments.generate_flashcards`, con seguimiento mediante `/api/v1/jobs/{job_id}`). En `/flashcards`, la aplicación muestra el carrusel horizontal de tarjetas pendientes junto con el listado inferior de mazos por documento (*4 pendientes · 5 tarjetas*). El primer clic sobre una tarjeta la selecciona y el segundo clic la voltea entre *Pregunta* y *Respuesta*. Al pulsar *Difícil* (`quality=1`) o *Fácil* (`quality=5`), `POST /api/v1/flashcards/{id}/review` aplica el algoritmo **SM-2**, actualizando `ease_factor`, `interval_days`, `repetitions` y `next_review_at` para el par usuario-tarjeta.

**Reglas de Negocio**
- Rango configurable en UI para generación de flashcards: `20` a `40` tarjetas por solicitud (`presets`: `20`, `30`, `40`), a `1 crédito por tarjeta`.
- Si el worker Celery falla al generar el mazo, los créditos se reembolsan automáticamente (`flashcard_generate_refund`).
- Reglas SM-2 implementadas (`FlashcardService.review`):
  - Si `quality < 3` (*Difícil* = `1`), se reinician las repeticiones (`repetitions = 0`) y `interval_days = 1`.
  - Si `quality >= 3` (*Fácil* = `5`), la secuencia de intervalos es: `1 día` (rep. 1), `6 días` (rep. 2) y posteriormente `round(interval_days * ease_factor)`.
  - Se considera tarjeta *Retenida* (`mastered`) en el resumen cuando `interval_days >= 21`.
- Las tarjetas repasadas en la sesión permanecen visibles en el carrusel con etiqueta `REPASADA` para evitar saltos bruscos de interfaz hasta recargar pendientes.

**Pantallas Relacionadas**
- `/documents` (disparo de generación)
- `/flashcards` (carrusel de repaso y lista de mazos)

**Servicios Involucrados**
- `FlashcardService` (`GET/POST /api/v1/flashcards`, `GET /decks`, `POST /{id}/review`)
- `FlashcardGenerationService` (`POST /api/v1/flashcards/generate`, `GET /api/v1/jobs/{id}`)
- `CreditService`

**Flujo del Usuario**
1. El usuario accede a `/flashcards` (o filtra un mazo pulsando *Repasar*).
2. Hace clic en una tarjeta del carrusel para seleccionarla y vuelve a hacer clic para voltearla y leer la *Respuesta*.
3. Evalúa su dominio pulsando *Difícil* o *Fácil*.
4. El sistema calcula la próxima fecha de repaso con SM-2 y marca la tarjeta como *Repasada*.

### Evidencia Visual

![Carrusel de flashcards con tarjeta volteada y listado de mazos](./images/15-flashcards.png)
*Figura 12.1: Pantalla `/flashcards` mostrando tarjetas en estado `REPASADA`, una tarjeta volteada mostrando `RESPUESTA` (modelo Git Flow) con botones `Difícil`/`Fácil`, tarjetas en `PREGUNTA` con desplazamiento horizontal, y el mazo inferior con portada y conteo `4 pendientes · 5 tarjetas`.*

### Criterios de Aceptación
- ✅ Las tarjetas muestran progresivamente las caras `Pregunta` y `Respuesta` al interactuar con ellas.
- ✅ Calificar con *Difícil* (`quality=1`) reinicia el intervalo a 1 día; calificar con *Fácil* (`quality=5`) incrementa repeticiones e intervalo según SM-2.
- ✅ Si falla el job asíncrono de generación, el libro mayor registra la devolución íntegra de créditos.

---

### HU-013 - Impugnación de Pregunta desde Intento con Selector de Fragmentos (`ChunkPicker`)

**Como**  
Evaluado (`member`, `admin`, `owner`)

**Quiero**  
Impugnar una pregunta marcada como incorrecta explicando mi argumento y seleccionando exactamente el fragmento del documento original con su contexto previo y posterior

**Para**  
Sustentar objetivamente por qué mi respuesta coincide con el material de referencia y solicitar una revisión formal

**Descripción Funcional**  
En la vista de intento de `/exams/[id]`, al hacer clic en *No estoy de acuerdo* sobre una pregunta incorrecta, se despliega `AppealCta` junto con el componente `ChunkPicker`, el cual consulta `GET /api/v1/documents/{id}/chunks?limit=100`. El usuario puede buscar en tiempo real por palabra, página o capítulo, leer el contenido completo del fragmento (sin truncados), activar o inspeccionar los fragmentos adyacentes (*Anterior (contexto)* y *Siguiente (contexto)*) y seleccionarlo como evidencia, lo que autocompleta la cita a enviar junto con su explicación escrita (`POST /api/v1/appeals`).

**Reglas de Negocio**
- El rol `auditor` no puede crear apelaciones.
- Se requiere un argumento escrito del estudiante de al menos `8` caracteres y opcionalmente un `chunk_id` o `quote` de al menos 8 caracteres.
- Cada intento y pregunta admite únicamente una apelación por estudiante (evita duplicados).
- El backend guarda una instantánea (`system_evidence_snapshot`) de la evidencia original del sistema al momento de abrir el caso.

**Pantallas Relacionadas**
- `/exams/[id]` (componente `AppealCta` + `ChunkPicker`)

**Servicios Involucrados**
- `AppealService.create` (`POST /api/v1/appeals`)
- `AppealService.list_document_chunks` (`GET /api/v1/documents/{id}/chunks`)
- `AuditService`

**Flujo del Usuario**
1. En un intento corregido en `/exams/[id]`, el evaluado pulsa *No estoy de acuerdo* en una pregunta fallada.
2. Redacta el motivo en *Mi respuesta coincide con…*.
3. Escribe una palabra clave (p. ej. `"Git Flow"`) en *Buscar en el documento…* dentro de *Fragmento del documento*.
4. Selecciona uno de los fragmentos filtrados, revisa el texto completo y sus bloques *Anterior (contexto)* / *Siguiente (contexto)*, y pulsa *Enviar apelación*.

### Evidencia Visual

![Formulario de impugnación de pregunta con ChunkPicker filtrado y contexto adyacente](./images/14-exam-appeal-chunk-picker.png)
*Figura 13.1: Componente `AppealCta` y `ChunkPicker` desplegados en `/exams/[id]`, mostrando la búsqueda en vivo `"Git Flow"` (`3 de 100 coinciden`), la tarjeta de texto completo (`PÁG. 25–26`) y el `Fragmento seleccionado` con el recuadro `Anterior (contexto)`.*

### Criterios de Aceptación
- ✅ La búsqueda del `ChunkPicker` filtra los fragmentos por contenido y número de página de forma instantánea.
- ✅ Al elegir un fragmento se despliega el texto completo y los bloques de contexto anterior/siguiente cuando existen.
- ✅ Al enviar, la apelación nace en estado `pending` con el `system_evidence_snapshot` congelado.

---

### HU-014 - Seguimiento, Aporte de Evidencia Adicional y Exportación del Estudiante

**Como**  
Estudiante que presentó una impugnación

**Quiero**  
Listar todas mis apelaciones con su estado, añadir fragmentos o comentarios con archivos de respaldo cuando el caso esté abierto y exportar el expediente en JSON

**Para**  
Dar seguimiento transparente a mis reclamos y aportar nueva evidencia si el revisor solicita más información

**Descripción Funcional**  
La vista `/appeals` muestra las impugnaciones creadas por el propio usuario en el workspace (`GET /api/v1/appeals`) con el título del examen, la pregunta, fecha y badge de estado (`Pendiente`, `En revisión`, `Necesita información`, `Aceptada`, `Rechazada`, `Cerrada`). Al ingresar a `/appeals/[id]`, el estudiante visualiza su argumento, la evidencia original del sistema, las evidencias aportadas, el hilo de comentarios (`AppealThread`) con opción de adjuntar archivos (`POST /attachments` + `POST /comments`), la bitácora de acciones y, si el estado es `pending`, `in_review` o `needs_info`, el selector `ChunkPicker` para adjuntar nueva evidencia (`POST /evidence`). Adicionalmente dispone del botón *Exportar JSON* (`GET /api/v1/appeals/{id}/export`).

**Reglas de Negocio**
- Cuando una apelación se encuentra en `needs_info` y el estudiante envía un comentario o añade nueva evidencia, el sistema **transiciona automáticamente el estado a `in_review`** para reincorporarla a la cola activa del revisor.
- Adjuntos permitidos en comentarios: `PDF`, `PNG`, `JPG/JPEG` o `TXT`, máximo `5 MB` por archivo y hasta `3 adjuntos` por comentario.
- En estado `closed`, el hilo y el formulario de nueva evidencia quedan bloqueados.

**Pantallas Relacionadas**
- `/appeals`
- `/appeals/[id]`

**Servicios Involucrados**
- `AppealService.list` / `get_detail` / `add_evidence` / `add_comment` / `store_attachment`
- `AiAuditService.export_appeal` (`GET /api/v1/appeals/{id}/export`)

**Flujo del Usuario**
1. El usuario accede a *Apelaciones* (`/appeals`) desde el menú lateral.
2. Pulsa *Abrir* en el caso deseado (`/appeals/[id]`).
3. Revisa las respuestas del revisor en el hilo, adjunta un nuevo fragmento o archivo si aplica, o descarga el expediente JSON.

### Evidencia Visual

![Listado de apelaciones del estudiante](./images/16-appeals-list.png)
*Figura 14.1: Pantalla `/appeals` mostrando el listado de impugnaciones presentadas por el usuario autenticado, su estado (`Pendiente`) y el acceso `Abrir`.*

![Detalle de apelación desde la vista del estudiante](./images/17-appeal-student-detail.png)
*Figura 14.2: Detalle `/appeals/[id]` para el estudiante, con botón `Exportar JSON`, pregunta y argumento, bloque `EVIDENCIA DEL SISTEMA`, evidencia documental aportada y el selector de fragmentos abierto para adjuntar soporte adicional.*

### Criterios de Aceptación
- ✅ `/appeals` lista únicamente las apelaciones propias del usuario autenticado dentro del workspace.
- ✅ Si el caso está en `needs_info`, un nuevo comentario o evidencia del estudiante cambia el estado automáticamente a `in_review`.
- ✅ Se bloquean archivos adjuntos que excedan 5 MB, superen 3 por comentario o no sean PDF/PNG/JPG/TXT.

---

### HU-015 - Bandeja de Revisión de Apelaciones y Análisis Comparativo Asistido por IA

**Como**  
Propietario, Administrador o Auditor de un workspace de empresa

**Quiero**  
Filtrar la bandeja global de apelaciones del equipo y solicitar un análisis comparativo automático entre la evidencia del sistema y la evidencia del estudiante

**Para**  
Priorizar los reclamos abiertos y contar con un diagnóstico técnico imparcial antes de emitir una resolución humana

**Descripción Funcional**  
La pantalla `/team/appeals` consulta `GET /api/v1/appeals?inbox=true` con filtros por estado (`Todas`, `Pendientes`, `En revisión`, `Necesita información`). Al abrir un caso en `/team/appeals/[id]`, los revisores (`owner`/`admin`) y auditores (`auditor`) acceden a `AppealAiCard`, que muestra lado a lado la *Evidencia del sistema* y la *Evidencia del estudiante*. Si el rol es `owner` o `admin` y el caso está abierto, pueden pulsar *Analizar con IA* / *Volver a analizar* (`POST /api/v1/appeals/{id}/ai-review`, `202 Accepted`), descontando `1 crédito`, aplicando *rate limit* (`30/hora`) y ejecutando `appeals.ai_review` en Celery. Al completarse, se muestra una recomendación (`Aceptada`, `Rechazada` o `Necesita información`), indicador de ambigüedad detectada, porcentaje de confianza y justificación con aviso explícito de que es **sugerencia no vinculante**.

**Reglas de Negocio**
- Solo `owner`, `admin` y `auditor` pueden abrir la bandeja `/team/appeals` (en workspaces personales no aplica).
- El rol `auditor` puede ver el análisis IA y exportar JSON, pero **no puede** disparar un nuevo análisis IA ni cambiar estados/resolver.
- Solicitar análisis IA descuenta `1 crédito` (`credit_cost_per_appeal_review=1`) y está limitado a `30` solicitudes por hora por organización.
- Toda ejecución registra eventos en la auditoría de la apelación (`ai_review_requested`, `ai_review_ready`) y en `AiDecisionEvent` (`feature="appeal_review"`).
- La recomendación de la IA **nunca cambia automáticamente la calificación ni cierra el caso**; solo asesora al revisor humano.

**Pantallas Relacionadas**
- `/team/appeals`
- `/team/appeals/[id]`

**Servicios Involucrados**
- `AppealService.list(inbox=True)` / `get_detail`
- `AppealAiService.request_review` (`POST /api/v1/appeals/{id}/ai-review`)
- Celery task `appeals.ai_review`, `CreditService`, `RateLimiter`, `AiAuditService`

**Flujo del Usuario**
1. El administrador o auditor accede a *Equipo → Apelaciones* (`/team/appeals`).
2. Filtra por estado (p. ej. *Pendientes* o *En revisión*) y pulsa *Abrir* en un caso.
3. En `/team/appeals/[id]`, contrasta la evidencia del sistema frente a la del estudiante y pulsa *Analizar con IA* (o *Volver a analizar*).
4. Lee la sugerencia resultante (recomendación, bandera de ambigüedad, confianza y explicación).

### Evidencia Visual

![Bandeja de apelaciones del equipo con filtros por estado](./images/22-team-appeals-inbox.png)
*Figura 15.1: Bandeja `/team/appeals` mostrando las pestañas de filtrado (`Todas`, `Pendientes`, `En revisión`, `Necesita información`) y casos de distintos miembros del workspace con su estado.*

![Vista de revisión de apelación con comparación de evidencias y sugerencia IA](./images/23-team-appeal-review.png)
*Figura 15.2: Vista `/team/appeals/[id]` exponiendo la sección `SUGERENCIA IA` con comparación lado a lado (`EVIDENCIA DEL SISTEMA` vs `EVIDENCIA DEL ESTUDIANTE`), badges de recomendación (`Necesita información`, `Ambigüedad detectada`, `Confianza 50%`) y el razonamiento del modelo.*

### Criterios de Aceptación
- ✅ Los botones de filtro de `/team/appeals` consultan correctamente la bandeja según el parámetro `status`.
- ✅ La tarjeta de IA muestra las dos columnas de evidencia y aclara que la recomendación no es vinculante.
- ✅ Un `member` recibe rechazo de acceso en `/team/appeals` y un `auditor` no ve botones de ejecución o resolución.

---

### HU-016 - Hilo de Comunicación, Adjuntos y Resolución Humana de Apelaciones

**Como**  
Propietario o Administrador revisor

**Quiero**  
Intercambiar comentarios con archivos adjuntos con el estudiante, reutilizar la justificación IA si lo deseo y emitir una resolución definitiva o solicitar más datos

**Para**  
Cerrar formalmente las impugnaciones dejando constancia de los motivos y del historial completo de acciones

**Descripción Funcional**  
En la mitad inferior de `/team/appeals/[id]`, el revisor dispone del panel *Resolver* (`Usar justificación IA`, `Marcar en revisión` si está pendiente, y botones `Aceptar`, `Rechazar`, `Pedir información` que requieren un motivo mínimo de 4 caracteres y llaman a `POST /api/v1/appeals/{id}/resolve` o `PATCH /status`), seguido del componente `AppealThread` (mensajes cronológicos del revisor y estudiante + carga de adjuntos vía `POST /attachments`) y el listado inmutable de *Historial* de acciones (`created`, `evidence_added`, `commented`, `status_changed`, `ai_review_requested`, `ai_review_ready`, `resolved`).

**Reglas de Negocio**
- Las transiciones de estado siguen estrictamente la tabla `TRANSITIONS` de `appeal_state.py`:
  - `pending` → `in_review`, `needs_info`, `accepted`, `rejected`, `closed`
  - `in_review` → `needs_info`, `accepted`, `rejected`, `closed`
  - `needs_info` → `in_review`, `accepted`, `rejected`, `closed`
  - `accepted` / `rejected` → `closed`
  - `closed` → estado terminal (no admite nuevas transiciones ni comentarios).
- El motivo de resolución debe tener al menos 4 caracteres antes de habilitar los botones de decisión.
- El botón *Usar justificación IA* copia el texto sugerido por la IA al campo de motivo cuando está vacío, agilizando la redacción sin obligar a aceptarla.

**Pantallas Relacionadas**
- `/team/appeals/[id]`

**Servicios Involucrados**
- `AppealService.update_status` / `resolve` / `add_comment` / `store_attachment`
- `appeal_state.assert_transition`

**Flujo del Usuario**
1. El revisor consulta los mensajes previos del hilo y responde si necesita aclaraciones, adjuntando opcionalmente archivos (`PDF`, `PNG`, `JPG`, `TXT` hasta 5 MB).
2. Para resolver, opcionalmente pulsa *Usar justificación IA* o redacta el *Motivo de la decisión…*.
3. Pulsa *Aceptar*, *Rechazar* o *Pedir información*.
4. La resolución y el evento correspondiente quedan grabados en el bloque *Historial*.

### Evidencia Visual

![Panel de resolución, hilo bidireccional con adjuntos e historial de apelación](./images/23b-team-appeal-thread.png)
*Figura 16.1: Sección inferior de `/team/appeals/[id]` mostrando los controles `Resolver` (`Usar justificación IA`, `Aceptar`, `Rechazar`, `Pedir información`), el `HILO` bidireccional entre revisor y estudiante, selector `Adjuntar archivo (PDF, PNG, JPG o TXT · máx. 5 MB · hasta 3)` y la traza `HISTORIAL`.*

### Criterios de Aceptación
- ✅ No se permiten transiciones de estado prohibidas (p. ej. reabrir una apelación `closed` devuelve `409 Conflict`).
- ✅ El botón de resolución permanece deshabilitado si el motivo tiene menos de 4 caracteres.
- ✅ Tanto comentarios como resoluciones quedan registrados cronológicamente en `actions`.

---

### HU-017 - Creación de Workspace Empresarial Independiente

**Como**  
Usuario autenticado en su workspace personal (o empresa)

**Quiero**  
Crear un nuevo workspace de tipo organización indicando su nombre

**Para**  
Separar completamente documentos, créditos, exámenes y miembros corporativos o de una institución respecto a mi cuenta personal

**Descripción Funcional**  
Accesible desde `/team/new` (visible en el menú principal cuando el usuario está en su workspace personal), la tarjeta `CreateWorkspaceCard` invoca `POST /api/v1/organizations`. El backend crea una `Organization` con `is_personal=False`, `plan=PlanTier.FREE`, `credit_balance=0`, `billing_country="CO"`, genera un slug único y asigna al creador como `MembershipRole.OWNER`. Posteriormente, el frontend actualiza la sesión activa hacia el nuevo `organization_id` y redirige a `/account?workspace=created` para que el usuario pueda adquirir un plan de equipo o créditos si desea invitar colaboradores.

**Reglas de Negocio**
- El nombre del equipo requiere mínimo `2` caracteres.
- Los workspaces nuevos comienzan en plan `free` (1 asiento, sin permisos de invitación hasta contratar `team` o `enterprise`) y `0` créditos (el bono de 50 créditos aplica únicamente al registro inicial personal).
- Los recursos (documentos, créditos, exámenes, miembros) nunca se mezclan entre el workspace personal y los workspaces de empresa.

**Pantallas Relacionadas**
- `/team/new`

**Servicios Involucrados**
- `TeamService.create_organization` (`POST /api/v1/organizations`)
- `AuditService` (`ORGANIZATION_CREATED`)

**Flujo del Usuario**
1. Desde su workspace personal, el usuario pulsa *Nuevo workspace* en el menú lateral.
2. Lee las diferencias entre plan gratuito y planes de equipo/Enterprise.
3. Escribe el nombre (p. ej. *Academia Norte*) y pulsa *Crear workspace*.
4. La aplicación cambia la sesión al nuevo workspace y redirige a `/account?workspace=created`.

### Evidencia Visual

![Pantalla de creación de nuevo workspace empresarial](./images/26-team-new-workspace.png)
*Figura 17.1: Pantalla `/team/new` detallando el aislamiento de documentos/créditos frente al workspace personal, la comparativa de planes Free vs Equipo/Enterprise y el formulario `Nombre del workspace`.*

### Criterios de Aceptación
- ✅ Al crear un workspace empresarial, el creador recibe el rol `owner` y el slug generado es único.
- ✅ El nuevo workspace inicia aislado con saldo de 0 créditos y plan `free`.
- ✅ Se registra el evento `organization_created` en la auditoría de la nueva organización.

---

### HU-018 - Gestión de Miembros Activos, Roles y Progreso Individual del Equipo

**Como**  
Propietario, Administrador o Auditor de un workspace de empresa

**Quiero**  
Consultar el listado de miembros activos, su rol, su última actividad y sus exámenes asignados/completados, así como remover colaboradores cuando sea administrador

**Para**  
Controlar quién accede al workspace, supervisar la actividad individual y mantener actualizado el uso de asientos

**Descripción Funcional**  
La pantalla `/team/members` consume `GET /api/v1/organizations/current/team` y despliega la ocupación de asientos (p. ej. `4 de 25 asientos`), la lista de *Miembros activos* con badge de rol (`propietario`, `miembro`, `auditor`), fecha relativa de último acceso (`last_seen_at`) y el panel `MemberProgressPanel` al hacer clic sobre un miembro (`GET /api/v1/members/{user_id}/progress`). Para roles `owner` y `admin` muestra además el botón *Quitar* (`DELETE /members/{user_id}`) y la sección de *Invitaciones pendientes* con botones *Reenviar* y *Copiar enlace*.

**Reglas de Negocio**
- Los asientos ocupados contabilizan tanto miembros activos como invitaciones pendientes (`seat_used = miembros + invitaciones pendientes`).
- Nadie puede eliminarse a sí mismo ni remover al `owner` desde la interfaz (`!isSelf && member.role !== "owner"`).
- Solo `owner`, `admin` y `auditor` pueden abrir el detalle de progreso de otros miembros; un `member` solo ve su propio progreso.
- Al remover un miembro, se registra `AuditAction.MEMBER_REMOVED` en auditoría.

**Pantallas Relacionadas**
- `/team/members`
- Componente `MemberProgressPanel`

**Servicios Involucrados**
- `TeamService.snapshot` (`GET /api/v1/organizations/current/team`)
- `TeamService.remove_member` (`DELETE /api/v1/organizations/current/members/{user_id}`)
- `TeamAnalyticsService.member_progress` (`GET /api/v1/members/{user_id}/progress`)

**Flujo del Usuario**
1. El usuario abre *Equipo → Miembros* (`/team/members`).
2. Revisa los miembros activos, sus roles y tiempos desde el último acceso.
3. Pulsa sobre un miembro para inspeccionar su panel de exámenes asignados y calificaciones.
4. Si requiere liberar un asiento (siendo `owner`/`admin`), pulsa *Quitar* sobre un miembro no propietario.

### Evidencia Visual

![Directorio de miembros activos, roles, asientos e invitaciones pendientes](./images/18-team-members.png)
*Figura 18.1: Pantalla `/team/members` mostrando el contador de ocupación (`4 de 25 asientos`), los tres miembros activos con sus roles (`propietario`, `miembro`, `auditor`), último acceso relativo, botón `Quitar` restringido a miembros no propietarios y la invitación pendiente inferior con acciones rápidas.*

### Criterios de Aceptación
- ✅ El rol `owner` no muestra botón *Quitar* y el usuario actual aparece etiquetado como `tú`.
- ✅ El conteo de asientos suma miembros activos más invitaciones pendientes.
- ✅ Pulsar sobre un miembro despliega su historial real de asignaciones y resultados cuando el rol lo permite.

---

### HU-019 - Invitación de Colaboradores por Correo o Enlace con Control de Asientos

**Como**  
Propietario o Administrador de un workspace con plan de equipo

**Quiero**  
Invitar colaboradores asignándoles un rol (`member`, `admin` o `auditor`), reenviar o revocar invitaciones y compartir el enlace directo de aceptación

**Para**  
Incorporar nuevos usuarios al equipo de forma segura respetando el cupo de asientos del plan contratado

**Descripción Funcional**  
La pantalla `/team/invite` gestiona el ciclo completo de invitaciones (`POST /api/v1/organizations/current/invitations`, `POST /invitations/{id}/resend`, `DELETE /invitations/{id}`). Al crear una invitación, se genera un token con caducidad a `14 días` (`INVITE_DAYS = 14`), se envía correo vía SMTP y, si el envío falla (o cuando el administrador lo requiera), la UI copia/expone el enlace `/invite/[token]`. Al abrir dicho enlace (`/invite/[token]`), el invitado verifica el estado, crea cuenta o inicia sesión con el correo exacto invitado y acepta automáticamente la membresía (`POST /api/v1/invitations/{token}/accept`).

**Reglas de Negocio**
- Planes `free`, `individual` e `individual_plus` tienen `can_invite=False`: la pantalla oculta el formulario e indica actualizar a plan Equipo o Enterprise.
- Plan `team` permite hasta `25` asientos; plan `enterprise` ofrece asientos ilimitados. Si `seat_used >= seat_limit`, se bloquea el formulario por cupo lleno.
- Roles invitables: `member`, `admin` y `auditor` (no se puede invitar directamente como `owner`).
- Toda invitación caduca a los `14 días`.
- Si quien abre `/invite/[token]` está autenticado con un correo distinto al invitado, la pantalla bloquea la aceptación y ofrece entrar con el correo correcto.

**Pantallas Relacionadas**
- `/team/invite`
- `/invite/[token]`

**Servicios Involucrados**
- `TeamService.invite` / `resend` / `revoke` / `accept` / `preview_public`
- `limits_for`, `SmtpMailer`, `AuditService`

**Flujo del Usuario**
1. El administrador entra en *Equipo → Invitar* (`/team/invite`).
2. Verifica la disponibilidad de asientos (`4 de 25 asientos`).
3. Introduce el correo del colaborador, elige su rol (`miembro`, `admin` o `auditor`) y pulsa *Invitar*.
4. Puede *Reenviar*, *Copiar enlace* (`/invite/[token]`) o *Anular* cualquier invitación pendiente desde la lista inferior.

### Evidencia Visual

![Formulario de invitación de miembros con selector de rol y lista de pendientes](./images/20-team-invite.png)
*Figura 19.1: Pantalla `/team/invite` mostrando la capacidad ocupada (`4 de 25 asientos`), formulario de envío por correo y selector de rol (`miembro`, `admin`, `auditor`), junto a la invitación pendiente con acciones `Reenviar`, `Copiar enlace` y `Anular`.*

### Criterios de Aceptación
- ✅ No se permiten invitaciones si el plan actual no incluye invitaciones o si se alcanzó el límite de asientos.
- ✅ Si la entrega SMTP falla, el token sigue generado y el enlace se copia automáticamente al portapapeles.
- ✅ El invitado solo puede aceptar con una cuenta cuyo correo coincida con el de la invitación.

---

### HU-020 - Organización de Miembros en Grupos para Asignaciones Masivas

**Como**  
Propietario o Administrador de un equipo

**Quiero**  
Crear grupos temáticos o por área (p. ej. *Equipo DevOps*), asignar o quitar integrantes mediante casillas de verificación y eliminar grupos obsoletos

**Para**  
Simplificar la asignación de exámenes a múltiples personas en un solo clic

**Descripción Funcional**  
La pantalla `/team/groups` utiliza el componente `GroupsCard` conectado a los endpoints `POST /api/v1/organizations/current/groups`, `PUT /groups/{group_id}/members` y `DELETE /groups/{group_id}`. Permite crear nuevos grupos por nombre, desplegar cada grupo existente para marcar/desmarcar qué miembros del equipo pertenecen a él y guardar los cambios atómicamente. Un mismo usuario puede pertenecer simultáneamente a múltiples grupos.

**Reglas de Negocio**
- Solo `owner` y `admin` con plan que habilite invitaciones/equipos (`can_invite !== false`) pueden crear, editar o eliminar grupos.
- Una misma persona puede formar parte de varios grupos sin restricción.
- Crear grupos, cambiar sus integrantes y eliminarlos quedan registrados en el log de auditoría (`GROUP_CREATED`, `GROUP_MEMBERS_UPDATED`, `GROUP_DELETED`).

**Pantallas Relacionadas**
- `/team/groups`
- `/exams/[id]` (consumo de grupos al asignar exámenes)

**Servicios Involucrados**
- `TeamService` (CRUD de grupos y membresía)
- `GroupRepository`, `AuditService`

**Flujo del Usuario**
1. El administrador ingresa a *Equipo → Grupos* (`/team/groups`).
2. Escribe el nombre de un nuevo grupo (p. ej. *Turno mañana*) y pulsa *Crear grupo*, o expande un grupo existente (*Equipo DevOps*).
3. Marca o desmarca las casillas de los miembros del workspace y pulsa *Guardar integrantes*.

### Evidencia Visual

![Gestión de grupos de equipo e integrantes](./images/19-team-groups.png)
*Figura 20.1: Pantalla `/team/groups` mostrando el formulario de creación de grupo y la tarjeta expandida de `Equipo DevOps` (`1 integrante`), con casillas para seleccionar entre `Demo Tester`, `Ana Gomez` (marcada) y `Carlos Ruiz`.*

### Criterios de Aceptación
- ✅ Crear un grupo lo hace inmediatamente disponible en la asignación de `/exams/[id]`.
- ✅ Actualizar los integrantes persiste la lista exacta marcada al pulsar *Guardar integrantes*.
- ✅ Los eventos de creación y actualización de miembros de grupo aparecen en `/team/audit`.

---

### HU-021 - Analíticas Consolidadas del Equipo

**Como**  
Propietario, Administrador o Auditor de un workspace empresarial

**Quiero**  
Visualizar métricas agregadas de finalización, promedio general, asignaciones pendientes, ranking por miembro, promedio por examen y actividad reciente

**Para**  
Medir la efectividad de la capacitación, detectar rezagos por miembro o tema y auditar los resultados recientes

**Descripción Funcional**  
La pantalla `/team/analytics` consulta `GET /api/v1/organizations/current/analytics` y renderiza `TeamAnalyticsPanel`: cuatro tarjetas KPI (`Miembros`, `Completado %`, `Promedio %`, `Pendientes`), la sección interactiva *Por miembro* (que al hacer clic abre `MemberProgressPanel`), la sección *Por examen* (con tasa de completitud y nota media por evaluación, enlazada a `/exams/[id]`) y la lista *Actividad reciente* (enlazada directamente al intento concreto `/exams/[id]?attempt=[attempt_id]`).

**Reglas de Negocio**
- Acceso estrictamente restringido a roles `owner`, `admin` y `auditor`; el rol `member` recibe rechazo de acceso.
- No está disponible para workspaces personales (muestra `PersonalWorkspaceHint`).
- Todas las métricas consolidan exclusivamente intentos y asignaciones pertenecientes a la organización actual.

**Pantallas Relacionadas**
- `/team/analytics`

**Servicios Involucrados**
- `TeamAnalyticsService` (`GET /api/v1/organizations/current/analytics`)
- `MemberProgressPanel`

**Flujo del Usuario**
1. El propietario, administrador o auditor accede a *Equipo → Analíticas* (`/team/analytics`).
2. Observa los cuatro KPIs globales del workspace.
3. Revisa el detalle *Por miembro* y *Por examen*, pudiendo abrir cualquier colaborador o intento reciente desde *Actividad reciente*.

### Evidencia Visual

![Panel de analíticas consolidadas del equipo](./images/21-team-analytics.png)
*Figura 21.1: Pantalla `/team/analytics` mostrando los indicadores globales (`3 miembros`, `50% completado — 1 de 2 asignaciones`, `Promedio 70% — 3 intentos`, `1 pendiente`), el desglose `Por miembro` (Carlos Ruiz, Ana Gomez, Demo Tester) y el rendimiento `Por examen` (`DevOps. Guía completa` 70%).*

### Criterios de Aceptación
- ✅ Las métricas de completitud y promedio coinciden con las asignaciones e intentos completados del workspace.
- ✅ El rol `auditor` puede consultar las analíticas en modo lectura y navegar a los intentos recientes.
- ✅ Un usuario con rol `member` no ve el enlace ni puede consultar el endpoint de analíticas de equipo (`403`).

---

### HU-022 - Auditoría Operativa del Workspace y Trazabilidad de Decisiones IA

**Como**  
Propietario, Administrador o Auditor

**Quiero**  
Inspeccionar cronológicamente todos los eventos operativos del workspace y el registro técnico de cada decisión de la IA (generación, evidencia, chat, revisión de apelación), pudiendo purgar registros IA antiguos

**Para**  
Cumplir con requisitos de auditoría corporativa, transparencia algorítmica y retención controlada de datos

**Descripción Funcional**  
La pantalla `/team/audit` ofrece dos pestañas:
1. **Workspace (`GET /api/v1/organizations/current/audit`):** Registra en orden descendente acciones de negocio (subida/borrado de documentos, solicitud de generación de examen/flashcards, creación/actualización/borrado de grupos, invitaciones, uniones/bajas de miembros, asignaciones, creación de empresa y apelaciones) mostrando resumen, actor y fecha/hora.
2. **Decisiones IA (`GET /api/v1/organizations/current/audit/ai`):** Registra cada invocación de IA (`generation`, `evidence`, `chat`, `appeal_review`), con filtros por funcionalidad, resultado (`answered`, `needs_info`, `exam_ready`, `verified`, etc.), nivel de confianza, nombre del modelo (`gemini-2.5-flash`), hash truncado del prompt, cantidad de chunks utilizados, actor y fecha. Incluye el botón *Purgar antiguos* (`POST /audit/ai/purge`) para `owner` y `admin` con base en `ai_audit_retention_days = 90`.

**Reglas de Negocio**
- Visibilidad para `owner`, `admin` y `auditor`; **solo `owner` y `admin`** ven y pueden ejecutar *Purgar antiguos*.
- Retención configurada por defecto: `90 días` (`ai_audit_retention_days`), truncando payloads largos a `8000 bytes` (`ai_decision_payload_max_bytes`).
- La paginación de UI solicita lotes de `50` eventos (`PAGE_SIZE = 50`).
- La purga se ejecuta también mediante tarea programable Celery (`audit.purge_ai_events`).

**Pantallas Relacionadas**
- `/team/audit`

**Servicios Involucrados**
- `AuditService` (`GET /api/v1/organizations/current/audit`)
- `AiAuditService` (`GET /api/v1/organizations/current/audit/ai`, `POST /api/v1/organizations/current/audit/ai/purge`)
- Celery task `audit.purge_ai_events`

**Flujo del Usuario**
1. El auditor o administrador entra a *Equipo → Auditoría* (`/team/audit`).
2. En la pestaña *Workspace*, revisa quién subió documentos, invitó miembros, creó grupos o asignó exámenes.
3. Cambia a la pestaña *Decisiones IA*, filtra por tipo de operación (`Generación`, `Evidencia`, `Chat`, `Revisión de apelación`) y verifica modelo, confianza y chunks empleados.
4. Si es administrador/propietario, puede ejecutar *Purgar antiguos* para limpiar trazas anteriores a 90 días.

### Evidencia Visual

![Bitácora de auditoría operativa del workspace](./images/24-team-audit-workspace.png)
*Figura 22.1: Pestaña `Workspace` en `/team/audit` listando cronológicamente las acciones de negocio en `Demo empresa` (generación de flashcards/exámenes, asignación, creación/actualización de grupo, invitaciones, uniones al equipo y subida documental).*

![Bitácora de auditoría de decisiones de Inteligencia Artificial](./images/25-team-audit-ai.png)
*Figura 22.2: Pestaña `Decisiones IA` en `/team/audit` con filtros por funcionalidad, botón `Purgar antiguos` y tarjetas detallando modelo (`gemini-2.5-flash`), resultado (`answered`, `needs_info`, `exam_ready`, `verified`), hash de prompt, cantidad de chunks, confianza y actor.*

### Criterios de Aceptación
- ✅ Todas las operaciones críticas de equipo, contenido y evaluación generan su correspondiente registro de auditoría.
- ✅ El rol `auditor` puede inspeccionar ambas pestañas pero no ve el botón *Purgar antiguos*.
- ✅ Cada evento IA enlaza modelo, resultado, `prompt_hash`, confianza (cuando aplica) y `chunk_ids`.

---

### HU-023 - Gestión de Perfil, Contraseña, País de Facturación y Libro Mayor de Créditos

**Como**  
Usuario autenticado (y administrador en su componente de créditos)

**Quiero**  
Actualizar mi nombre completo, cambiar mi contraseña, consultar mi saldo y libro mayor de movimientos de créditos y definir el país de facturación del workspace

**Para**  
Mantener mis datos personales seguros, auditar cada consumo o reembolso de créditos y habilitar la pasarela de pago adecuada para mi país

**Descripción Funcional**  
La ruta `/account` combina el perfil personal (disponible para todos los roles) con la gestión financiera del workspace (visible únicamente cuando `canBuy` es verdadero: workspace personal o rol `owner`/`admin` en empresa). El usuario puede editar su nombre (`PATCH /api/v1/auth/me`) y actualizar su contraseña validando la actual (`PATCH /api/v1/auth/me` o endpoint de cambio de clave). En el bloque *Créditos*, se muestra el balance actual, el plan vigente, el selector de *País de facturación* (`CO`, `US`, `MX`, `AR`, `CL`, `PE`, `ES` vía `PATCH /api/v1/billing/country`), el historial de *Compras* (`GET /api/v1/billing/orders`) y los *Movimientos de créditos* (`GET /api/v1/billing/transactions`) con detalle de consumo y reembolsos.

**Reglas de Negocio**
- El correo electrónico en el perfil es de solo lectura.
- El cambio de contraseña exige la contraseña actual válida y que la nueva tenga mínimo 8 caracteres y coincida con la confirmación.
- Los miembros (`member`) y auditores (`auditor`) de un workspace empresarial no ven las secciones de créditos, país, planes, compras ni movimientos.
- Cambiar el país de facturación actualiza el orden de pasarelas recomendadas: en `CO` prioriza `wompi` (con nota informativa sobre tarjetas locales colombianas), `simulated` (si está activo) y `stripe`; en el resto de países prioriza `stripe` y `simulated`.

**Pantallas Relacionadas**
- `/account`

**Servicios Involucrados**
- `AuthService` (`GET/PATCH /api/v1/auth/me`)
- `BillingService` (`GET /api/v1/billing/credits`, `PATCH /country`, `GET /orders`, `GET /transactions`)
- `CreditService`

**Flujo del Usuario**
1. El usuario abre *Mi cuenta* (`/account`).
2. Actualiza su nombre o cambia su contraseña desde las tarjetas superiores.
3. Si tiene permisos financieros, revisa su saldo de créditos, selecciona su país de facturación y consulta los débitos/reembolsos en *Movimientos de créditos*.

### Evidencia Visual

![Tarjetas de perfil y cambio de contraseña en Mi cuenta](./images/27-account-profile.png)
*Figura 23.1: Parte superior de `/account` mostrando la tarjeta `Perfil` (nombre editable y correo de solo lectura) y `Contraseña` (actual, nueva y confirmación).*

![Paquetes de créditos, compras y libro mayor de movimientos](./images/28b-account-ledger.png)
*Figura 23.2: Parte inferior de `/account` mostrando los paquetes de compra única (`Plus 200 créditos`, `Equipo 1000 créditos`), sección `Compras` y el historial `Movimientos de créditos` con trazabilidad real de débitos (`-10 exam_generate`, `-1 appeal_ai_review`, `-1 document_chat`, `-20 flashcard_generate`) y devolución automática (`+20 flashcard_generate_refund`).*

### Criterios de Aceptación
- ✅ Un `member` o `auditor` en un workspace empresarial solo visualiza *Perfil* y *Contraseña*.
- ✅ Cambiar el país de facturación actualiza de inmediato los precios/pasarelas sugeridas en planes y paquetes.
- ✅ Cada consumo o reembolso de créditos queda reflejado con signo (`+`/`-`), motivo y fecha en *Movimientos de créditos*.

---

### HU-024 - Suscripción a Planes Mensuales y Compra de Paquetes de Créditos

**Como**  
Propietario o Administrador de workspace (o usuario personal)

**Quiero**  
Contratar o cambiar de plan de suscripción mensual y adquirir paquetes de recarga puntual a través de la pasarela configurada (Wompi, Stripe o Simulada en pruebas)

**Para**  
Escalar la capacidad de créditos mensuales y el número máximo de asientos de mi organización

**Descripción Funcional**  
En `/account`, el catálogo (`GET /api/v1/billing/catalog`) presenta cuatro planes mensuales renovables cada 30 días (`Individual`: 80 cr/mes, solo personal; `Individual Plus`: 200 cr/mes, solo personal; `Equipo`: 1000 cr/mes y hasta 25 asientos; `Enterprise`: 5000 cr/mes y asientos ilimitados) y tres paquetes de compra única (`Inicial`: 50 cr; `Plus`: 200 cr; `Equipo`: 1000 cr). Al pulsar un botón de pago (`POST /api/v1/billing/checkout`), se crea una orden pendiente y se redirige al checkout del proveedor (`Stripe` / `Wompi`) o, en entorno de desarrollo con `payment_allow_simulated=true`, al simulador (`POST /api/v1/billing/orders/{id}/simulate`). Solo al confirmarse el pago (webhook `POST /api/v1/billing/webhooks/{provider}` o simulación aprobada) se acreditan los créditos y se actualiza el plan/asientos. Además permite cancelar la renovación automática (`POST /api/v1/billing/subscription/cancel`).

**Reglas de Negocio**
- Los planes `individual` e `individual_plus` solo pueden contratarse en workspaces personales (`personal_only=True`); los planes `team` y `enterprise` en workspaces de empresa (`personal_only=False`).
- Precios de planes/paquetes configurados en catálogo:
  - **Paquetes:** `starter` (50 cr: USD 9.00 / COP 36.000), `plus` (200 cr: USD 19.00 / COP 76.000), `team` (1000 cr: USD 199.00 / COP 799.000).
  - **Planes:** `individual` (80 cr/mes, 1 asiento: USD 9.00 / COP 36.000), `individual_plus` (200 cr/mes, 1 asiento: USD 19.00 / COP 76.000), `team` (1000 cr/mes, 25 asientos: USD 199.00 / COP 799.000), `enterprise` (5000 cr/mes, ilimitado: USD 499.00 / COP 1.999.000).
- QuizDock nunca acredita saldo al iniciar el checkout; únicamente acredita tras validación criptográfica del webhook o confirmación de la orden.
- `SimulatedGateway` solo está disponible cuando `payment_allow_simulated=True` (entornos no productivos).

**Pantallas Relacionadas**
- `/account`

**Servicios Involucrados**
- `BillingService` (`GET /catalog`, `POST /checkout`, `POST /subscription/cancel`, `POST /orders/{id}/simulate`, `POST /webhooks/{provider}`)
- `catalog`, `WompiGateway`, `StripeGateway`, `SimulatedGateway`, `CreditService`

**Flujo del Usuario**
1. En `/account`, el propietario revisa su saldo, su *Plan actual* y su *País de facturación*.
2. Compara los planes disponibles según el tipo de workspace (personal vs empresa) o elige un paquete de recarga en *Comprar créditos*.
3. Selecciona la pasarela disponible/recomendada (p. ej. *Pagar con Simulación · Recomendada* o *Wompi*/*Stripe*).
4. Completa el pago en la pasarela o simulador; al confirmarse, el sistema acredita el saldo y actualiza el plan/asientos del workspace.

### Evidencia Visual

![Sección de créditos, país de facturación y catálogo de planes de suscripción](./images/28-account-billing.png)
*Figura 24.1: Sección `Créditos` y `Plan` en `/account`, evidenciando el saldo (`9988 créditos`), el plan actual (`Equipo`), el selector `País de facturación: CO` con recomendación de Wompi, la restricción de `Individual`/`Individual Plus` a workspace personal y los botones de checkout para `Equipo` (`799.000 COP`) y `Enterprise`.*

### Criterios de Aceptación
- ✅ Los planes individuales aparecen bloqueados informativamente dentro de un workspace de empresa.
- ✅ Iniciar un checkout genera una orden pendiente sin acreditar saldo hasta recibir confirmación del proveedor o simulación aprobada.
- ✅ Cancelar una suscripción renovable desactiva la renovación sin retirar los créditos ya acreditados.

---

## 6. Casos de Uso

### CU-001 — Registro e Inicialización de Workspace Personal

- **Actor:** Visitante / Nuevo Usuario.
- **Precondiciones:** El usuario no posee una cuenta registrada con el correo ingresado.
- **Flujo principal:**
  1. El actor ingresa a `/register` y completa nombre, correo y contraseña (`>= 8` caracteres).
  2. El sistema valida unicidad de correo, cifra la contraseña con `bcrypt`, crea el usuario y una organización personal (`is_personal=True`, plan `free`).
  3. Asigna membresía `owner` y acredita `50` créditos de bienvenida registrando el movimiento `signup_bonus`.
  4. Emite JWT y establece la sesión en el navegador redirigiendo a `/overview`.
- **Flujos alternativos:**
  - *FA1:* Correo ya registrado → retorna `409 Conflict` y muestra mensaje de error en pantalla.
  - *FA2:* Proviene de `/invite/[token]` → tras crear la cuenta acepta automáticamente la invitación pendiente al equipo correspondiente.
- **Resultado esperado:** Usuario autenticado en `/overview` dentro de su workspace personal con 50 créditos disponibles.

### CU-002 — Inicio de Sesión y Conmutación de Workspace (Multi-Tenancy)

- **Actor:** Usuario registrado.
- **Precondiciones:** Cuenta activa en QuizDock.
- **Flujo principal:**
  1. El actor ingresa credenciales en `/login` y pulsa *Continuar*.
  2. El API verifica credenciales, actualiza `last_seen_at` y responde el JWT junto al árbol de membresías.
  3. El usuario navega al dashboard y selecciona otro workspace en el selector lateral.
  4. La interfaz actualiza la cookie/storage `qd_org` y recarga las consultas enviando `X-Organization-Id`.
- **Flujos alternativos:**
  - *FA1:* Contraseña incorrecta o correo inexistente → retorna `401 Unauthorized` y permanece en `/login`.
  - *FA2:* Token expirado durante la navegación → al recibir `401`, limpia la sesión y redirige a `/login`.
- **Resultado esperado:** Entorno aislado estrictamente al workspace seleccionado y menú adaptado al rol del usuario en dicha organización.

### CU-003 — Recuperación y Restablecimiento de Contraseña

- **Actor:** Usuario con cuenta existente.
- **Precondiciones:** Servicio de correo (SMTP/Mailpit) operativo.
- **Flujo principal:**
  1. El actor accede a `/recovery`, ingresa su correo y envía el formulario.
  2. El backend genera un token temporal válido por 60 minutos y envía un correo con la ruta `/recovery/[token]`.
  3. El actor abre el enlace; el cliente verifica validez mediante `GET /api/v1/auth/recovery/{token}`.
  4. El actor ingresa y confirma su nueva contraseña (`>= 8` caracteres) y envía `POST /api/v1/auth/recovery/{token}`.
- **Flujos alternativos:**
  - *FA1:* Correo no existente → la API responde de forma neutra sin enviar correo ni revelar existencia.
  - *FA2:* Token expirado o ya utilizado → la pantalla muestra aviso de enlace inválido y ofrece solicitar uno nuevo.
- **Resultado esperado:** Contraseña actualizada, token invalidado y sesión iniciada automáticamente en `/overview`.

### CU-004 — Carga e Indexación Asíncrona de Documentos

- **Actor:** Propietario, Administrador o usuario personal.
- **Precondiciones:** Rol autorizado (`AUTHOR_ROLES`) y archivo válido (`.pdf`, `.txt`, `.md`).
- **Flujo principal:**
  1. El actor selecciona un archivo desde `/documents`.
  2. La UI valida que no exista otro archivo con el mismo nombre en el workspace y lo envía vía `POST /api/v1/documents`.
  3. El API guarda el binario, genera portada JPEG y título heurístico para PDFs, registra `document_uploaded` en auditoría, encola `documents.process` y responde `202 Accepted`.
  4. El worker Celery extrae texto y mapa de páginas, segmenta en chunks con solapamiento, genera embeddings vectoriales y marca el documento como `ready`.
- **Flujos alternativos:**
  - *FA1:* Archivo con nombre duplicado → error `409 Conflict`.
  - *FA2:* PDF sin texto extraíble o corrupto → el worker marca el documento como `failed` y expone error descriptivo.
- **Resultado esperado:** Documento visible en `/documents` en estado `listo`, con portada e índice RAG disponible.

### CU-005 — Consulta Conversacional RAG con Citas Verificadas

- **Actor:** Propietario, Administrador o Miembro.
- **Precondiciones:** Documento en estado `ready` y al menos `1 crédito` disponible en el workspace.
- **Flujo principal:**
  1. El actor abre `/documents/[id]/chat` y selecciona o crea una sesión de chat.
  2. Envía una pregunta (`POST /messages`).
  3. El servicio valida límite de tasa (`20/min`), descuenta `1 crédito`, recupera chunks relevantes por búsqueda híbrida (semántica + léxica) y solicita respuesta al LLM.
  4. `CitationEngine` valida que cada cita tenga coincidencia anclada (`>= 0.9`) con los fragmentos reales y persiste la respuesta con citas, páginas y `AiDecisionEvent`.
- **Flujos alternativos:**
  - *FA1:* Evidencia insuficiente en el documento → el asistente responde indicando que el documento no sustenta la respuesta sin inventar citas.
  - *FA2:* Límite de tasa excedido → devuelve `429 Too Many Requests`.
  - *FA3:* Error técnico en el proveedor LLM → se reembolsa el crédito automáticamente.
- **Resultado esperado:** Respuesta precisa acompañada de pasajes verificados y página exacta de referencia.

### CU-006 — Generación Asíncrona de Exámenes con Reembolso Automático

- **Actor:** Propietario, Administrador o usuario personal.
- **Precondiciones:** Documento `ready` y saldo `>= question_count` (`1` a `50` créditos).
- **Flujo principal:**
  1. En `/documents`, el actor abre *Nuevo examen*, elige número de preguntas (`1–50`) y configura `allow_pdf_download`.
  2. Envía `POST /api/v1/exams`; el servicio debita atómicamente los créditos, registra `AuditAction` y encola `assessments.generate_exam` retornando `202 Accepted`.
  3. El worker Celery genera preguntas balanceadas (`single_choice`, `true_false`, `multiple_choice`), valida calidad y ancla evidencias documentales con `AiDecisionEvent` (`generation` y `evidence`).
  4. La UI en `/exams/[id]` refresca hasta habilitar el examen.
- **Flujos alternativos:**
  - *FA1:* Créditos insuficientes → rechaza la operación con `402/400` antes de crear trabajo.
  - *FA2:* Fallo de generación en el worker → el sistema acredita un reembolso (`exam_generate_refund`) por el total debitado.
- **Resultado esperado:** Examen listo para asignación, descarga PDF y presentación.

### CU-007 — Asignación de Exámenes a Grupos y Colaboradores

- **Actor:** Propietario o Administrador en workspace empresarial.
- **Precondiciones:** Examen creado y al menos un miembro o grupo en la organización.
- **Flujo principal:**
  1. El actor accede a `/exams/[id]` desde `/exams`.
  2. Opcionalmente actualiza el permiso de descarga PDF (`PATCH /api/v1/exams/{id}`).
  3. Selecciona un grupo (*Asignar grupo*), miembros individuales (*Asignar seleccionados*) o todo el equipo (*Asignar a todos*).
  4. `POST /api/v1/exams/{id}/assignments` crea las asignaciones faltantes sin duplicar y registra `AuditAction.EXAM_ASSIGNED`.
- **Flujos alternativos:**
  - *FA1:* Todos los integrantes de un grupo ya tienen asignado el examen → no se duplican registros.
  - *FA2:* Asignación pendiente innecesaria → el actor pulsa *Quitar* (`DELETE /assignments/{user_id}`), eliminándola y auditando la acción.
- **Resultado esperado:** Colaboradores asignados con el examen visible en su catálogo `/exams` y seguimiento en tiempo real para el administrador.

### CU-008 — Presentación, Calificación y Descarga PDF de Exámenes

- **Actor:** Evaluado (`owner`, `admin`, `member` o usuario personal).
- **Precondiciones:** Examen en estado listo (y asignado al actor si es `member` en empresa).
- **Flujo principal:**
  1. El actor abre `/exams/[id]` (o pulsa *Rehacer* si ya tiene intentos).
  2. Opcionalmente descarga el PDF sin clave mediante *Descargar PDF* (`GET /api/v1/exams/{id}/pdf`).
  3. Responde las preguntas y envía `POST /api/v1/exams/{id}/attempts`.
  4. El backend califica todas las respuestas, calcula el porcentaje (`0–100%`), marca la asignación como `completed` y retorna el intento corregido con justificación IA y `EvidencePanel`.
- **Flujos alternativos:**
  - *FA1:* Rol `auditor` intenta enviar respuestas o `member` solicita PDF cuando `allow_pdf_download=false` → el servidor responde `403 Forbidden`.
  - *FA2:* El evaluado revisa intentos pasados desde *Historial de intentos* o exporta JSON desde API (`/export`).
- **Resultado esperado:** Intento calificado almacenado, KPIs personales/de equipo actualizados y corrección documentada visible.

### CU-009 — Generación y Repaso Espaciado de Flashcards (SM-2)

- **Actor:** Usuario autorizado para generar (`owner`/`admin`/personal) y para repasar (`WRITE_ROLES`).
- **Precondiciones:** Documento `ready` y créditos suficientes para generación (`20–40` en UI).
- **Flujo principal:**
  1. El autor solicita tarjetas desde `/documents` (`POST /api/v1/flashcards/generate`, `202`) y monitorea el trabajo en `/flashcards?job=...`.
  2. Una vez disponibles en el carrusel de `/flashcards`, el usuario hace clic dos veces sobre una tarjeta para voltearla de *Pregunta* a *Respuesta*.
  3. Califica su recuerdo con *Difícil* (`quality=1`) o *Fácil* (`quality=5`) vía `POST /api/v1/flashcards/{id}/review`.
  4. El backend aplica SM-2 calculando `repetitions`, `ease_factor`, `interval_days` y `next_review_at`.
- **Flujos alternativos:**
  - *FA1:* Fallo del worker en generación → reembolso automático (`flashcard_generate_refund`) visible en `/account`.
  - *FA2:* No hay tarjetas vencidas → muestra mensaje de mazo al día junto al listado de mazos.
- **Resultado esperado:** Programación de próximo repaso actualizada y estadísticas SM-2 reflejadas en `/overview`.

### CU-010 — Impugnación de Pregunta con Evidencia del Documento (`ChunkPicker`)

- **Actor:** Evaluado (`member`, `admin`, `owner`).
- **Precondiciones:** Intento completado con al menos una pregunta incorrecta sin apelación previa.
- **Flujo principal:**
  1. En `/exams/[id]`, el actor pulsa *No estoy de acuerdo* debajo de la pregunta disputada.
  2. Redacta su argumento (`>= 8` caracteres).
  3. En el `ChunkPicker`, busca por término o página, lee el fragmento completo y su contexto adyacente y selecciona la evidencia.
  4. Envía `POST /api/v1/appeals`; el sistema congela `system_evidence_snapshot`, adjunta la evidencia seleccionada y crea la apelación en estado `pending`.
- **Flujos alternativos:**
  - *FA1:* Intento de apelar dos veces la misma pregunta en el mismo intento → el sistema bloquea la duplicidad (`409 Conflict`).
  - *FA2:* Posteriormente el estudiante ingresa a `/appeals/[id]` para aportar un segundo fragmento (`POST /evidence`) o exportar el JSON.
- **Resultado esperado:** Apelación creada en estado `pending` visible tanto en `/appeals` del estudiante como en `/team/appeals` del equipo.

### CU-011 — Revisión IA No Vinculante, Hilo con Adjuntos y Resolución de Apelación

- **Actor:** Revisor (`owner` o `admin`) y Estudiante (para hilo).
- **Precondiciones:** Workspace empresarial con apelación abierta (`pending`, `in_review` o `needs_info`).
- **Flujo principal:**
  1. El revisor filtra `/team/appeals` y abre `/team/appeals/[id]`.
  2. Solicita análisis automático mediante `POST /api/v1/appeals/{id}/ai-review` (`202`, `1 crédito`, máx. `30/hora`).
  3. Celery ejecuta `appeals.ai_review`, compara evidencia del sistema vs evidencia del estudiante y genera una sugerencia no vinculante (`accepted`/`rejected`/`needs_info`, confianza y bandera de ambigüedad).
  4. El revisor interactúa en `AppealThread` (pudiendo adjuntar hasta 3 archivos `PDF`/`PNG`/`JPG`/`TXT` <= 5 MB por comentario) y finalmente emite su decisión en *Resolver* (`POST /resolve`).
- **Flujos alternativos:**
  - *FA1:* Revisor elige *Pedir información* (`needs_info`) → cuando el estudiante responde en `/appeals/[id]`, la apelación vuelve automáticamente a `in_review`.
  - *FA2:* Rol `auditor` abre el caso → puede leer la sugerencia IA y exportar JSON, sin poder ejecutar análisis ni resolver.
- **Resultado esperado:** Apelación resuelta con motivo registrado, evento `resolved` en historial y registro `AiDecisionEvent` auditado.

### CU-012 — Gestión de Workspaces, Miembros, Grupos e Invitaciones

- **Actor:** Propietario o Administrador.
- **Precondiciones:** Workspace empresarial con plan `team` o `enterprise` para invitar/agrupar.
- **Flujo principal:**
  1. El usuario crea un equipo en `/team/new` (`POST /api/v1/organizations`) o selecciona uno existente.
  2. Desde `/team/invite`, envía una invitación especificando correo y rol (`member`, `admin`, `auditor`), verificando el límite de asientos (`25` en `team`, ilimitados en `enterprise`).
  3. El invitado abre `/invite/[token]`, inicia sesión o se registra con el correo invitado y acepta la invitación (`14 días` de vigencia).
  4. El administrador agrupa miembros en `/team/groups` para habilitar asignaciones rápidas de exámenes.
- **Flujos alternativos:**
  - *FA1:* Plan `free` o asientos agotados → bloquea el formulario de invitación y enlaza a `/account`.
  - *FA2:* Fallo en entrega de correo SMTP → la invitación se crea igualmente y el administrador copia el enlace directo desde UI.
- **Resultado esperado:** Miembros incorporados bajo su rol RBAC y organizados en grupos operativos.

### CU-013 — Supervisión de Analíticas de Equipo y Auditoría Operativa/IA

- **Actor:** Propietario, Administrador o Auditor.
- **Precondiciones:** Workspace empresarial (`is_personal=False`) y rol en `{owner, admin, auditor}`.
- **Flujo principal:**
  1. El actor consulta `/team/analytics` para revisar tasa de finalización, promedio general, progreso por miembro (`MemberProgressPanel`), rendimiento por examen e intentos recientes.
  2. Accede a `/team/audit` para revisar la bitácora operativa (*Workspace*) y las trazas algorítmicas (*Decisiones IA*) filtrando por funcionalidad (`generation`, `evidence`, `chat`, `appeal_review`).
  3. Opcionalmente (`owner` o `admin`), ejecuta *Purgar antiguos* (`POST /audit/ai/purge`) para eliminar trazas IA mayores a 90 días.
- **Flujos alternativos:**
  - *FA1:* Rol `member` intenta navegar a `/team/analytics` o `/team/audit` → acceso restringido (`403` / mensaje de permiso denegado).
  - *FA2:* Workspace personal activo → muestra indicación de cambiar o crear un workspace empresarial.
- **Resultado esperado:** Visibilidad completa de cumplimiento operativo y gobernanza de IA sin comprometer el aislamiento entre tenants.

### CU-014 — Gestión de Suscripciones, Paquetes de Créditos y Facturación Multi-Pasarela

- **Actor:** Propietario, Administrador o usuario personal.
- **Precondiciones:** Acceso financiero en `/account` (`canBuy`).
- **Flujo principal:**
  1. El actor selecciona su *País de facturación* (`PATCH /api/v1/billing/country`, p. ej. `CO` → orden `wompi, simulated, stripe`).
  2. Elige un plan mensual (`Individual`, `Individual Plus`, `Equipo`, `Enterprise`) o paquete (`Inicial`, `Plus`, `Equipo`) y pulsa el botón de pago de la pasarela preferida (`POST /api/v1/billing/checkout`).
  3. Completa el checkout en Wompi/Stripe (o simula la orden mediante `POST /orders/{id}/simulate` en desarrollo).
  4. Al confirmarse el webhook (`POST /webhooks/{provider}`), se acredita el saldo en `CreditTransaction`, se registra la compra en `orders` y se actualiza el plan/límite de asientos del workspace.
- **Flujos alternativos:**
  - *FA1:* Usuario intenta comprar plan `individual` dentro de una organización empresarial → la UI lo deshabilita y el backend lo rechaza.
  - *FA2:* Suscripción activa cancelada mediante `POST /subscription/cancel` → detiene la renovación al cierre del período de 30 días conservando créditos actuales.
- **Resultado esperado:** Saldo de créditos y capacidades de asientos actualizados tras confirmación verificada del pago.

---

## 7. Matriz de Trazabilidad

| Historia | Pantalla | Servicio | Caso de Uso |
|---|---|---|---|
| HU-001 | `/` | `LocaleProvider`, `ThemeToggle` | CU-001, CU-002 |
| HU-002 | `/register`, `/invite/[token]` | `AuthService.register`, `CreditService`, `/api/session` | CU-001 |
| HU-003 | `/login`, Dashboard (`Sidebar`) | `AuthService.login`, `get_context`, `/api/session` | CU-002 |
| HU-004 | `/recovery`, `/recovery/[token]` | `AuthService` (password reset), `SmtpMailer` | CU-003 |
| HU-005 | `/overview` | `ExamService.progress`, `FlashcardService.progress`, `CreditService` | CU-002, CU-008, CU-009 |
| HU-006 | `/documents` | `DocumentService`, `ingestion`, `preview`, `RagService`, `documents.process` | CU-004 |
| HU-007 | `/documents/[id]/chat` | `DocumentChatService`, `RagService`, `CitationEngine`, `RateLimiter`, `CreditService` | CU-005 |
| HU-008 | `/documents`, `/exams/[id]` | `ExamService.request_generation`, `QuestionGenerator`, `CreditService`, `assessments.generate_exam` | CU-006 |
| HU-009 | `/exams`, `/exams/[id]` | `ExamService` (list/assign/unassign/settings), `TeamService`, `AuditService` | CU-007 |
| HU-010 | `/exams/[id]` | `ExamService.submit_attempt`, `ExamService.download_pdf`, `exam_pdf` | CU-008 |
| HU-011 | `/exams/[id]` | `ExamService.get_attempt`, `AiAuditService.export_attempt` | CU-008 |
| HU-012 | `/documents`, `/flashcards` | `FlashcardService`, `FlashcardGenerationService`, `CreditService`, `assessments.generate_flashcards` | CU-009 |
| HU-013 | `/exams/[id]` (`ChunkPicker`) | `AppealService.create`, `AppealService.list_document_chunks` | CU-010 |
| HU-014 | `/appeals`, `/appeals/[id]` | `AppealService` (list/detail/evidence/comments/attachments), `AiAuditService.export_appeal` | CU-010, CU-011 |
| HU-015 | `/team/appeals`, `/team/appeals/[id]` | `AppealService.list(inbox)`, `AppealAiService.request_review`, `appeals.ai_review`, `RateLimiter` | CU-011 |
| HU-016 | `/team/appeals/[id]` | `AppealService.resolve`, `update_status`, `add_comment`, `store_attachment`, `appeal_state` | CU-011 |
| HU-017 | `/team/new` | `TeamService.create_organization`, `AuditService` | CU-012 |
| HU-018 | `/team/members` | `TeamService.snapshot`, `remove_member`, `TeamAnalyticsService.member_progress` | CU-012, CU-013 |
| HU-019 | `/team/invite`, `/invite/[token]` | `TeamService.invite`, `resend`, `revoke`, `accept`, `limits_for`, `SmtpMailer` | CU-012 |
| HU-020 | `/team/groups` | `TeamService` (CRUD groups & members), `GroupRepository`, `AuditService` | CU-012 |
| HU-021 | `/team/analytics` | `TeamAnalyticsService` | CU-013 |
| HU-022 | `/team/audit` | `AuditService`, `AiAuditService`, `audit.purge_ai_events` | CU-013 |
| HU-023 | `/account` | `AuthService`, `BillingService` (credits/country/orders/transactions), `CreditService` | CU-014 |
| HU-024 | `/account` | `BillingService` (catalog/checkout/cancel/simulate/webhooks), `WompiGateway`, `StripeGateway` | CU-014 |

---

## 8. Requisitos Funcionales

Formato estándar de especificación funcional derivada directamente de la implementación verificada:

### Identidad, Acceso y Multi-Tenancy
- **RF-001 — Registro de usuarios y workspace personal:** El sistema debe permitir el registro mediante nombre, correo único y contraseña (`>= 8` caracteres), creando automáticamente una organización personal (`is_personal=true`, plan `free`), asignando rol `owner` y acreditando `50` créditos iniciales (`signup_bonus`). *(HU-002 / CU-001)*
- **RF-002 — Autenticación JWT y sesión BFF:** El sistema debe autenticar usuarios por correo y contraseña devolviendo un token JWT con expiración configurable (`60 min` por defecto) y lista de membresías organizacionales. *(HU-003 / CU-002)*
- **RF-003 — Aislamiento estricto multi-tenant:** Toda consulta o mutación sobre recursos de dominio debe resolverse y filtrarse a nivel de repositorio mediante `organization_id` (cabecera `X-Organization-Id` o workspace personal por defecto), impidiendo fugas de datos entre organizaciones. *(HU-003 / CU-002)*
- **RF-004 — Control de acceso basado en roles (RBAC):** El sistema debe hacer cumplir los permisos diferenciados para los cuatro roles `owner`, `admin`, `member` y `auditor` tanto en la API como en la visibilidad de navegación del frontend. *(HU-003, HU-009, HU-021 / CU-002)*
- **RF-005 — Recuperación de contraseña sin enumeración:** El sistema debe emitir enlaces temporales de recuperación (`60 min`, un solo uso) vía correo electrónico sin revelar en la respuesta HTTP si el correo existe en la base de datos. *(HU-004 / CU-003)*
- **RF-006 — Gestión de perfil, idioma y tema:** El sistema debe permitir editar el nombre de usuario, cambiar contraseña validando la clave vigente, y conmutar idioma (`es` / `en`) y tema (`claro` / `oscuro`). *(HU-001, HU-023)*

### Documentos e Indexación RAG
- **RF-007 — Carga asíncrona de documentos:** Los roles `owner`, `admin` o usuario personal deben poder subir archivos `.pdf`, `.txt` y `.md` mediante respuesta `202 Accepted`, rechazando nombres de archivo duplicados en el mismo workspace. *(HU-006 / CU-004)*
- **RF-008 — Generación de portada y título heurístico:** Para archivos PDF, el backend debe renderizar una portada JPEG (`480×640`) servida de forma privada con caché de 24 h e inferir el título legible del documento. *(HU-006 / CU-004)*
- **RF-009 — Extracción, mapa de páginas y chunking con embeddings:** El worker Celery (`documents.process`) debe normalizar el texto extraído, preservar spans por página, fragmentar en chunks (`1200` caracteres, solapamiento `200`) respetando límites de oración y almacenar embeddings vectoriales (`pgvector`) antes de marcar el documento como `ready`. *(HU-006 / CU-004)*
- **RF-010 — Eliminación de documentos:** Los roles `AUTHOR_ROLES` deben poder eliminar documentos del workspace, registrando la acción en auditoría. *(HU-006 / CU-004)*

### Chat Documental RAG
- **RF-011 — Sesiones de chat por documento:** Los usuarios con permisos de escritura (`owner`, `admin`, `member`) deben poder crear y consultar sesiones conversacionales vinculadas a un documento `ready`. *(HU-007 / CU-005)*
- **RF-012 — Respuestas ancladas con verificación de citas (`CitationEngine`):** Cada mensaje del asistente debe generarse sobre los chunks recuperados mediante búsqueda híbrida RAG, validando que las citas literales correspondan al texto fuente (`confianza >= 0.9`) y absteniéndose explícitamente si no hay evidencia suficiente. *(HU-007 / CU-005)*
- **RF-013 — Control de tasa y consumo en chat:** El chat debe consumir `1 crédito` por mensaje y limitar el envío a `20 mensajes por minuto` por usuario/organización. *(HU-007 / CU-005)*

### Exámenes, Asignaciones y Flashcards
- **RF-014 — Generación asíncrona de exámenes:** Los roles `AUTHOR_ROLES` deben poder solicitar exámenes de `1` a `50` preguntas sobre un documento `ready` (`202 Accepted`, tarea `assessments.generate_exam`), debitando `1 crédito` por pregunta. *(HU-008 / CU-006)*
- **RF-015 — Tipos mixtos de pregunta y evidencia documental:** Cada examen generado debe combinar preguntas de opción única, verdadero/falso y varias correctas, incorporando justificación IA y evidencia documental (cita y página) para su posterior revisión. *(HU-008, HU-011 / CU-006)*
- **RF-016 — Reembolso automático ante fallo de generación:** Si el encolamiento o el worker Celery de generación de examen o flashcards falla, el sistema debe reintegrar automáticamente los créditos debitados en el libro mayor. *(HU-008, HU-012 / CU-006, CU-009)*
- **RF-017 — Asignación idempotente de exámenes:** `owner` y `admin` deben poder asignar exámenes a miembros individuales, grupos o a todo el equipo sin duplicar asignaciones existentes, así como revocar asignaciones pendientes. *(HU-009 / CU-007)*
- **RF-018 — Descarga PDF controlada sin respuestas:** El sistema debe generar un PDF imprimible con las preguntas del examen sin clave de respuestas, habilitado para todos los asignados únicamente cuando `allow_pdf_download=true` (y siempre para `AUTHOR_ROLES`). *(HU-009, HU-010 / CU-008)*
- **RF-019 — Presentación ilimitada y calificación inmediata:** Los usuarios permitidos (`WRITE_ROLES`) deben poder presentar y rehacer exámenes sin coste extra de créditos, obteniendo calificación instantánea (`0–100%`), actualización de su asignación a `completed` e historial navegable de intentos. *(HU-010, HU-011 / CU-008)*
- **RF-020 — Exportación de intento en JSON:** Los usuarios autorizados (`owner`, `admin`, `auditor` o dueño del intento) deben poder exportar el detalle y trazabilidad del intento en formato JSON. *(HU-011 / CU-008)*
- **RF-021 — Generación y repaso SM-2 de flashcards:** Los roles `AUTHOR_ROLES` deben poder generar mazos (`20–40` tarjetas en UI, `1 cr/tarjeta`, `202` + `assessments.generate_flashcards`), y los usuarios (`WRITE_ROLES`) repasar tarjetas vencidas volteándolas y calificándolas (`quality` 0–5, UI `1` Difícil / `5` Fácil) bajo el algoritmo SM-2. *(HU-012 / CU-009)*
- **RF-022 — Resumen y métricas personales (`PersonalInsights`):** La pantalla `/overview` debe consolidar saldo, conteos, métricas SM-2 (pendientes, repasadas, retenidas >= 21 días), racha, evolución de notas entre intentos, exámenes a reforzar (`< 80%`) y aciertos por tipo de pregunta. *(HU-005 / CU-002)*

### Apelaciones y Revisión Asistida por IA
- **RF-023 — Creación de apelaciones con selector de fragmentos:** Los evaluados deben poder impugnar preguntas falladas adjuntando un argumento (`>= 8` caracteres) y opcionalmente un fragmento seleccionado desde `ChunkPicker` con búsqueda y contexto anterior/siguiente, congelando la evidencia original del sistema. *(HU-013 / CU-010)*
- **RF-024 — Evidencia adicional e hilo con adjuntos:** Mientras la apelación esté abierta, el estudiante puede añadir nuevos fragmentos (`POST /evidence`) y tanto estudiante como revisor pueden comentar adjuntando hasta `3` archivos (`PDF`, `PNG`, `JPG`, `TXT` de máx. `5 MB` c/u). *(HU-014, HU-016 / CU-011)*
- **RF-025 — Máquina de estados de apelaciones:** El sistema debe restringir las transiciones entre `pending`, `in_review`, `needs_info`, `accepted`, `rejected` y `closed`, reabriendo automáticamente a `in_review` cuando el estudiante responde desde `needs_info` y bloqueando modificaciones en `closed`. *(HU-014, HU-016 / CU-011)*
- **RF-026 — Revisión IA comparativa no vinculante:** Los roles `owner` y `admin` deben poder solicitar análisis IA (`202`, `1 crédito`, máx. `30/hora`, tarea `appeals.ai_review`) obteniendo comparación lado a lado, confianza, indicador de ambigüedad y recomendación puramente asesora. *(HU-015 / CU-011)*
- **RF-027 — Bandeja filtrable y exportación de apelación:** La bandeja `/team/appeals` debe filtrar por estado para `owner`, `admin` y `auditor`, y las vistas de detalle deben permitir exportar el expediente completo en JSON. *(HU-014, HU-015 / CU-011)*

### Equipos, Grupos, Analíticas y Auditoría
- **RF-028 — Creación de organizaciones empresariales:** Todo usuario autenticado debe poder crear nuevos workspaces de empresa independientes que inicien en plan `free` y saldo `0` bajo su propiedad (`owner`). *(HU-017 / CU-012)*
- **RF-029 — Invitaciones con control de asientos y expiración:** `owner` y `admin` con planes habilitados (`team`, `enterprise`) deben poder invitar por correo asignando rol (`member`, `admin`, `auditor`), reenviar, copiar enlace `/invite/[token]` o revocar invitaciones con validez de `14 días`, validando `seat_used < seat_limit`. *(HU-018, HU-019 / CU-012)*
- **RF-030 — Gestión de grupos:** `owner` y `admin` con plan habilitado deben poder crear, editar integrantes y eliminar grupos de usuarios para asignaciones masivas. *(HU-020 / CU-012)*
- **RF-031 — Analíticas de equipo y progreso por miembro:** `owner`, `admin` y `auditor` deben poder consultar métricas consolidadas de cumplimiento, promedio, desglose por miembro/examen y actividad reciente del equipo. *(HU-018, HU-021 / CU-013)*
- **RF-032 — Auditoría operativa y de decisiones IA con purga:** El sistema debe registrar inmutablemente eventos de negocio (`AuditEvent`) y trazas de inferencia IA (`AiDecisionEvent` con modelo, hash de prompt, confianza y chunks), permitiendo a `owner` y `admin` purgar registros IA anteriores a `90 días`. *(HU-022 / CU-013)*

### Facturación, Créditos y Soporte
- **RF-033 — Catálogo multi-moneda y país de facturación:** El workspace debe poder configurar su país de facturación para ordenar las pasarelas disponibles (`CO → wompi, simulated, stripe`; por defecto `stripe, simulated`) y validar elegibilidad de planes personales vs empresariales. *(HU-023, HU-024 / CU-014)*
- **RF-034 — Checkout y acreditación tras confirmación:** El sistema debe generar órdenes de pago en pasarela (o simulador dev) acreditando créditos o activando planes (`30 días`) únicamente tras confirmación por webhook verificado o simulación aprobada, permitiendo cancelar la renovación de suscripción. *(HU-024 / CU-014)*
- **RF-035 — Libro mayor de créditos y reporte de errores:** El sistema debe conservar todos los movimientos de crédito (`CreditTransaction`) y disponer de un endpoint (`POST /api/v1/support/error-reports`) invocado ante errores en interfaz (`ErrorState`) para soporte. *(HU-023, Sección 3)*

---

## 9. Dependencias Externas

De acuerdo con la inspección real de `docker-compose.yml`, `apps/api/requirements.txt`, `apps/web/package.json` y `apps/api/app/core/config.py`:

| Categoría | Dependencia / Servicio | Uso en QuizDock |
|---|---|---|
| **Base de Datos y Vector Store** | **PostgreSQL 16 + `pgvector` (`0.4.1`)** | Persistencia relacional transaccional (SQLAlchemy 2 async + `asyncpg` + migraciones Alembic) y almacenamiento/búsqueda vectorial de embeddings de chunks. |
| **Caché, Broker y Rate Limit** | **Redis 7** (`db 0`, `1`, `2`) | Limitación de tasa por ventana deslizante (`rate_limit.py`), broker de mensajes y backend de resultados para Celery. |
| **Procesamiento Asíncrono** | **Celery `5.5.1` + Flower** | Ejecución en segundo plano de `documents.process`, `assessments.generate_exam`, `assessments.generate_flashcards`, `appeals.ai_review` y `audit.purge_ai_events`; monitoreo en puerto `:5555`. |
| **Proveedor LLM y Embeddings** | **Google Gemini (`gemini-2.5-flash`, `gemini-embedding-001`) / API compatible OpenAI** | Generación de preguntas, flashcards, chat documental, embeddings semánticos y revisión comparativa de apelaciones. Incluye modo de respaldo determinista (`HeuristicClient` y `hashed_embedding`) cuando `llm_api_key` no está configurada. |
| **Pasarelas de Pago** | **Wompi (COP / CO), Stripe (USD / global) y `SimulatedGateway` (no prod)** | Procesamiento de checkout para planes mensuales y paquetes de créditos, con validación de webhooks (`POST /api/v1/billing/webhooks/{provider}`). |
| **Correo Electrónico (SMTP)** | **Servidor SMTP / Mailpit (entorno local `:1025` / `:8025`)** | Envío de enlaces de recuperación de contraseña e invitaciones a equipos mediante `SmtpMailer` (o `LoggingMailer` cuando `smtp_host` está vacío). |
| **Procesamiento PDF y Gráficos** | **`pypdf`, `pypdfium2`, `Pillow`, `reportlab`** | Extracción de texto y metadatos por página (`pypdf`), renderizado de primera página a portada JPEG (`pypdfium2` + `Pillow`) y generación de exámenes imprimibles PDF (`reportlab`). |
| **Frontend & UI** | **Next.js `16.3.1` (App Router), React `19.2.8`, TanStack React Query `5.101`, Tailwind CSS v4, `lucide-react`, `next-themes`** | Renderizado híbrido RSC + cliente interactivo, gestión de caché/polling, iconografía, diseño y conmutador claro/oscuro. |

---

## 10. Conclusiones

1. **Arquitectura sólida y coherente con el modelo unificado B2B/B2C:** La separación en capas (`api/` → `services/` → `repositories/` → `tasks/`) y el filtrado sistemático por `organization_id` aseguran un modelo único donde tanto el estudiante individual como la organización corporativa operan sobre las mismas entidades y garantías de seguridad sin bifurcaciones de código.
2. **Diferenciación fuerte en trazabilidad de IA y gobernanza:** A diferencia de generadores genéricos de cuestionarios, QuizDock integra evidencia verificable en cada fase: `PageSpan` en la extracción, `CitationEngine` en el chat RAG, `EvidencePanel` en exámenes, `ChunkPicker` con contexto adyacente en impugnaciones y auditoría técnica de inferencias (`AiDecisionEvent`).
3. **Resiliencia financiera y operativa demostrada:** El patrón `202 Accepted` con Celery evita bloqueos HTTP en operaciones costosas y el acoplamiento con `CreditService` garantiza devoluciones automáticas cuando un job de generación falla (evidenciado en el libro mayor real de pruebas con `flashcard_generate_refund`).
4. **Brechas u oportunidades identificadas directamente en el código actual (útiles para roadmap y QA):**
   - **Responsividad móvil dentro del dashboard:** Mientras la vista pública (`/`) responde correctamente en `390×844`, el layout del dashboard mantiene una barra lateral fija de `240 px` sin menú colapsable para pantallas pequeñas (`29-overview-mobile.png`).
   - **Edición manual de contenido generado:** Actualmente los exámenes y flashcards generados por IA se publican directamente sin pantalla de edición manual de enunciados o alternativas por parte del autor.
   - **Descarga de adjuntos en comentarios de apelación:** El sistema valida, almacena y muestra los nombres de archivo adjuntos en el hilo de apelación, pero carece aún de un endpoint dedicado de descarga desde el historial de comentarios.
   - **Confirmaciones destructivas:** La acción *Eliminar* en `/documents` ejecuta directamente la petición sin un modal intermedio de confirmación en UI.
