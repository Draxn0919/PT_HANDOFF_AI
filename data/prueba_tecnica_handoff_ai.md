# Prueba Técnica — AI Engineer
**Empresa:** Rappi  
**Reto:** Handoff AI (Voice-first)

---

## Objetivo

Diseñar e implementar un **agente de inteligencia artificial conversacional (voice-first)** capaz de ejecutar sesiones de Handoff con aliados (tiendas/restaurantes), replicando —y mejorando— el proceso actual realizado por humanos.

El sistema debe ser capaz de **guiar, enseñar, validar y ejecutar acciones en tiempo real**, manteniendo una experiencia fluida, estructurada y confiable.

---

## Contexto del Problema

El proceso de Handoff en Rappi implica sesiones de aproximadamente 30 minutos por videollamada (Google Meet) donde un agente humano:

- Comparte pantalla para guiar visualmente al aliado
- Explica herramientas (RappiAliados, Portal Partners) apoyándose en una presentación y en la navegación en vivo de la plataforma
- Guía configuraciones clave (horarios, menú, dirección, pagos)
- Responde dudas
- Ejecuta validaciones en vivo

Actualmente:

- Se realizan ~100 sesiones diarias
- Existe alta repetición operativa
- Hay un cuello de botella en escalabilidad

---

## FASE 0 — Preprocesamiento de Datos (ETL con Airflow)

> **Esta fase es el punto de partida del sistema.** Antes de levantar el agente, los datos de los aliados deben estar limpios y disponibles en PostgreSQL. El agente consultará esa base de datos como fuente de contexto durante las sesiones.

---

### Dataset de Entrada

Se entrega un archivo CSV (`aliados_dataset.csv`) que contiene información de aliados próximos a iniciar su proceso de Handoff. Este dataset simula datos exportados de un sistema CRM interno y **contiene intencionalmente datos sucios** que deben ser limpiados durante el ETL.

Las sesiones de Handoff se realizan principalmente por **Google Meet**. El campo `meeting_link` del CSV contiene el link correspondiente a cada reunión agendada.

#### Columnas del dataset

| Campo | Descripción |
|---|---|
| `store_id` | Identificador único del aliado (ej: `STR001`) |
| `store_name` | Nombre del establecimiento |
| `owner_name` | Nombre del propietario |
| `phone` | Teléfono de contacto (formatos inconsistentes) |
| `email` | Correo electrónico |
| `city` | Ciudad |
| `address` | Dirección física |
| `address_pin_lat` | Latitud del pin de ubicación |
| `address_pin_lng` | Longitud del pin de ubicación |
| `category` | Categoría del restaurante |
| `years_operating` | Años operando (con errores de formato: `"2;;años"`, `"8años"`, `"2,5 años"`) |
| `monthly_orders_avg` | Promedio mensual de pedidos |
| `average_ticket_usd` | Ticket promedio en USD |
| `payment_methods` | Métodos de pago aceptados (separados por `;`) |
| `schedule_open` | Hora de apertura |
| `schedule_close` | Hora de cierre |
| `schedule_days` | Días de operación (separados por `;`) |
| `menu_items_count` | Número de ítems en menú |
| `has_rappialiados_access` | ¿Tiene acceso a RappiAliados? |
| `has_portal_partners_access` | ¿Tiene acceso a Portal Partners? |
| `onboarding_status` | Estado del onboarding (`pendiente`, `en_proceso`, `completado`) |
| `meeting_date` | Fecha del Handoff agendado |
| `meeting_time` | Hora del Handoff agendado |
| `meeting_link` | Link de Google Meet para la sesión |
| `support_channel` | Canal de soporte preferido |
| `commission_rate_pct` | Porcentaje de comisión acordado |
| `notes` | Notas adicionales del aliado |

#### Ejemplos de datos sucios que deben corregirse

- `years_operating`: valores como `"2;;años"`, `"8años"`, `"3 años y 6 meses"`, `"2,5 años"` → normalizar a número decimal (`2.0`, `8.0`, `3.5`, `2.5`)
- `phone`: formatos `"57-310-9876543"`, `"310.876.5432"`, `"57 315 7654321"` → normalizar a formato estándar internacional
- `schedule_days`: días con tilde (`"miércoles"`, `"sábado"`) vs sin tilde (`"miercoles"`, `"sabado"`) → unificar
- `payment_methods`: lista separada por `;` → normalizar y guardar como array/JSON
- `meeting_date` / `meeting_time`: campos vacíos en aliados ya completados → manejar nulls correctamente

---

### Pipeline ETL con Apache Airflow

El candidato debe implementar un **DAG de Airflow** que ejecute el proceso ETL completo.

**Flujo esperado del DAG:**

```
[Extract CSV] → [Validate & Clean] → [Transform] → [Load to PostgreSQL] → [Upload raw CSV to S3/LocalStack]
```

#### Tareas del DAG

**1. Extract**
- Leer el CSV desde el sistema de archivos local o desde S3/LocalStack
- Registrar metadatos de la extracción (total de filas, timestamp)

**2. Validate & Clean**
- Normalizar `years_operating` a float
- Estandarizar números de teléfono
- Unificar acentos y capitalización en días de la semana
- Manejar campos vacíos/nulos correctamente
- Registrar filas con errores no recuperables en una tabla de log de errores

**3. Transform**
- Separar `payment_methods` y `schedule_days` en arrays o tablas relacionales
- Calcular campo derivado: `is_ready_for_handoff` (bool) basado en `onboarding_status` y `meeting_date`
- Formatear fechas y horas de reunión al estándar `TIMESTAMP WITH TIME ZONE`

**4. Load**
- Insertar/actualizar datos limpios en PostgreSQL (upsert por `store_id`)
- Registrar evento de carga en una tabla de log de ejecuciones

**5. Archive**
- Subir el CSV original (sin modificar) a un bucket S3 en LocalStack como respaldo

---

### Esquema de Base de Datos (PostgreSQL)

Las tablas a continuación son **un ejemplo de referencia** para orientar el diseño. El candidato tiene total libertad para estructurar el esquema como lo considere más adecuado: agregar tablas, renombrar campos, reorganizar relaciones o partir de cero. Lo que se evalúa es la solidez del diseño, no la fidelidad a este ejemplo.

#### Ejemplo: tabla de aliados
```sql
CREATE TABLE stores (
    store_id        VARCHAR(20) PRIMARY KEY,
    store_name      VARCHAR(255) NOT NULL,
    owner_name      VARCHAR(255),
    phone           VARCHAR(50),
    email           VARCHAR(255),
    city            VARCHAR(100),
    address         TEXT,
    lat             DECIMAL(10, 7),
    lng             DECIMAL(10, 7),
    category        VARCHAR(100),
    years_operating DECIMAL(5, 2),
    monthly_orders_avg INTEGER,
    average_ticket_usd DECIMAL(10, 2),
    payment_methods JSONB,
    schedule_open   TIME,
    schedule_close  TIME,
    schedule_days   JSONB,
    menu_items_count INTEGER,
    has_rappialiados_access    BOOLEAN DEFAULT FALSE,
    has_portal_partners_access BOOLEAN DEFAULT FALSE,
    onboarding_status VARCHAR(50),
    commission_rate_pct DECIMAL(5, 2),
    support_channel VARCHAR(50),
    notes           TEXT,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### Ejemplo: tabla de reuniones
```sql
CREATE TABLE meetings (
    meeting_id       SERIAL PRIMARY KEY,
    store_id         VARCHAR(20) REFERENCES stores(store_id),
    scheduled_at     TIMESTAMP WITH TIME ZONE,
    meeting_link     TEXT,  -- link de Google Meet
    status           VARCHAR(50) DEFAULT 'scheduled',
    -- valores sugeridos: scheduled | in_progress | completed | cancelled | no_show
    agent_id         VARCHAR(100),
    started_at       TIMESTAMP WITH TIME ZONE,
    ended_at         TIMESTAMP WITH TIME ZONE,
    duration_minutes INTEGER,
    created_at       TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### Ejemplo: tabla de sesiones del agente
```sql
CREATE TABLE handoff_sessions (
    session_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id         INTEGER REFERENCES meetings(meeting_id),
    store_id           VARCHAR(20) REFERENCES stores(store_id),
    started_at         TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at           TIMESTAMP WITH TIME ZONE,
    checklist_progress JSONB,       -- estado por bloque del flujo
    transcript_s3_key  TEXT,        -- ruta en S3/LocalStack al transcript
    recording_s3_key   TEXT,        -- ruta al audio de la sesión (opcional)
    outcome            VARCHAR(50)  -- completed | abandoned | escalated
);
```

#### Ejemplo: log del ETL
```sql
CREATE TABLE etl_runs (
    run_id           SERIAL PRIMARY KEY,
    dag_run_id       VARCHAR(255),
    started_at       TIMESTAMP WITH TIME ZONE,
    ended_at         TIMESTAMP WITH TIME ZONE,
    rows_extracted   INTEGER,
    rows_loaded      INTEGER,
    rows_with_errors INTEGER,
    status           VARCHAR(50)  -- success | partial | failed
);

CREATE TABLE etl_errors (
    error_id      SERIAL PRIMARY KEY,
    run_id        INTEGER REFERENCES etl_runs(run_id),
    store_id      VARCHAR(20),
    field_name    VARCHAR(100),
    raw_value     TEXT,
    error_message TEXT,
    created_at    TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

### Almacenamiento en S3 con LocalStack

Se debe usar **LocalStack** para simular AWS S3 localmente. No se requieren credenciales reales de AWS.

**Credenciales ficticias estándar de LocalStack:**
```
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
AWS_DEFAULT_REGION=us-east-1
endpoint_url=http://localhost:4566
```

Más información y registro gratuito: https://app.localstack.cloud/sign-in

**Buckets sugeridos:**

| Bucket | Propósito |
|---|---|
| `rappi-handoff-raw` | CSVs originales cargados (backup del ETL) |
| `rappi-handoff-assets` | Materiales de apoyo visual: tutoriales, capturas, PDFs |
| `rappi-handoff-sessions` | Transcripts y grabaciones de sesiones del agente |

LocalStack puede levantarse como un servicio dentro del `docker-compose.yml` o montarse directamente en local según la preferencia del candidato. No se evaluará ninguna configuración que dependa de credenciales externas.

---

## (Opcional, Muy Valorado) Scheduler Automático de Sesiones

> Esta funcionalidad es **opcional pero diferenciadora**. Si se implementa, debe integrarse con el pipeline ETL y el agente.

El sistema puede incluir un **scheduler automático** que detecte reuniones próximas en la base de datos y dispare automáticamente la sesión del agente AI para ese aliado, metiéndolo directamente en la llamada de Google Meet correspondiente.

**Comportamiento esperado:**

1. Un proceso detecta reuniones con estado `scheduled` y `scheduled_at` dentro de los próximos N minutos.
2. Al detectar una reunión próxima, dispara la sesión del agente Handoff AI para ese `store_id`.
3. El agente carga el contexto del aliado desde PostgreSQL antes de iniciar la conversación.
4. Al finalizar, actualiza el estado en `meetings` y registra el resultado en `handoff_sessions`.

**Ejemplo:** hay una reunión agendada el jueves 3 de abril a las 10:00 AM. El scheduler la detecta y a las 9:58 AM inicia automáticamente la sesión del agente con el link de Google Meet del aliado.

**Opciones de implementación (el candidato elige libremente):**

- **Amazon EventBridge Scheduler**: servicio nativo de AWS para programar invocaciones basadas en tiempo o eventos. Puede usarse vía LocalStack o directamente en la nube.
- **DAG de Airflow** con un sensor que consulte la tabla `meetings` periódicamente.
- **Servicio independiente** (cron job, proceso en background, worker) dentro del docker-compose.

Cualquier enfoque es válido siempre que esté justificado en el README.

---

## Descripción del Reto (Agente AI)

Construir **Handoff AI**, un agente que:

- Se comunique principalmente por **voz** (obligatorio)
- Mantenga una conversación natural y estructurada
- Ejecute el flujo completo de Handoff
- Valide cada paso en tiempo real
- Use tools para consultar y actualizar información
- **Cargue el contexto del aliado desde PostgreSQL al inicio de cada sesión**
- Guíe visualmente (opcional pero muy valorado)
- Optimice tiempo sin perder calidad

---

## Enfoque del Sistema

Este reto es **intencionalmente abierto**. Se espera que el candidato defina arquitectura, nivel de complejidad, estrategia de agentes y diseño de experiencia conversacional. Se prioriza criterio técnico, capacidad de abstracción y trade-offs bien pensados.

---

## Interacción por Voz (Core Requirement)

El sistema debe entender lenguaje natural hablado, responder por voz (TTS), manejar interrupciones, adaptar ritmo y claridad, y confirmar entendimiento.

---

## Inteligencia Conversacional

El agente debe ser capaz de seguir un flujo estructurado (checklist de Handoff), adaptarse al usuario según su nivel técnico y ritmo, detectar confusión o fricción, y re-explicar cuando sea necesario.

---

## Flujo de Handoff (Base de Evaluación)

El agente debe cubrir —de forma natural en conversación— los siguientes bloques:

### 1. Inicio y Contexto
- Saludo formal y presentación como representante de Rappi
- Confirmación del nombre del aliado (verificar contra datos de la BD)
- Explicación del propósito de la sesión

### 2. Validaciones Iniciales
- Confirmación de número de contacto
- Verificación de canal de comunicación
- Explicación de canales de soporte

### 3. Diagnóstico
- ¿Ya opera en la plataforma?
- ¿Conoce las herramientas? (usar datos de `has_rappialiados_access` como contexto previo)

### 4. Explicación de Plataformas
- Diferencia entre RappiAliados (operativo) y Portal Partners (administrativo)
- El agente debe compartir pantalla y navegar el mockup de Portal Partners en vivo para mostrar cada sección al aliado

### 5. Capacitación Guiada en Portal Partners
El agente navega el mockup en pantalla compartida mientras explica cada sección:
- Gestión de catálogo y menú (productos, precios, toppings, imágenes)
- Pagos y finanzas (relaciones de pago, estados financieros)
- Disputas: cómo iniciarlas paso a paso
- Configuración de horarios
- Soporte técnico y verificación de acceso desde Chrome

### 6. Validaciones en Vivo
- Login exitoso
- Verificación de datos
- Orden de prueba

### 7. Beneficios y Modelo Comercial
- Explicación de inversión y condiciones comerciales (usar `commission_rate_pct` del aliado)
- Beneficios iniciales

### 8. Cierre
- Resolución de dudas finales
- Confirmación de entendimiento
- Próximos pasos
- Actualización de `onboarding_status` en la base de datos

---

## Uso de Tools

El agente debe integrar herramientas como:

- Consulta de datos del aliado desde PostgreSQL
- Actualización de horarios, menú e información de tienda
- Consulta y actualización del estado del meeting
- Subida de archivos/assets a S3 LocalStack
- Simulación de acciones (login, orden de prueba)

La forma en que el agente accede a PostgreSQL es libre: puede hacerlo mediante tools que ejecuten queries en tiempo real durante la conversación, o puede precargar los datos del aliado como contexto en el prompt al inicio de la sesión. Ambos enfoques son válidos. Lo que importa es que la información provenga de PostgreSQL y esté disponible cuando el agente la necesite.

---

## Arquitectura (Esperado)

- **Python** (obligatorio)
- **Docker** (obligatorio) — el sistema completo debe levantarse con `docker-compose up`
- **Airflow** para el pipeline ETL (puede correr en Docker o como servicio independiente)
- **PostgreSQL** como base de datos principal
- **LocalStack** para simular S3 y opcionalmente EventBridge (dentro del docker-compose)
- Frameworks sugeridos: LangGraph (preferido), LangChain

### Servicios sugeridos en docker-compose

| Servicio | Descripción |
|---|---|
| `agent` | Backend del agente AI (Python + LangGraph) |
| `postgres` | Base de datos principal |
| `localstack` | Simulación de AWS (S3, EventBridge y otros si aplica) |
| `airflow` | Orquestador del pipeline ETL |
| `frontend` | Interfaz de usuario (web, voz) |
| `scheduler` | (Opcional) Servicio de auto-disparo de sesiones |

Los servicios en la nube (STT/TTS, modelos LLM vía API, EventBridge real) son aceptables siempre que el sistema local funcione con `docker-compose up`.

---

## Memoria

**Corto plazo:** contexto de la sesión actual y estado del checklist de Handoff.

**Largo plazo (opcional pero valioso):** historial del aliado cargado desde PostgreSQL, estado previo de onboarding, notas de sesiones anteriores.

---

## Consideraciones de Costos

El diseño debe contemplar optimización de uso de tokens, estrategias de caching, uso eficiente de modelos y trade-offs entre calidad vs costo.

---

## Buenas Prácticas de AI

Se evaluará diseño de prompts, manejo de contexto (inyección de datos desde PostgreSQL), control de alucinaciones, fallbacks y evaluación de outputs.

---

## Interfaz y Experiencia Visual

El agente conduce la sesión por videollamada (Google Meet) **compartiendo pantalla**. La experiencia visual es parte central del Handoff: el aliado no solo escucha al agente, también ve lo que este le muestra. Durante la sesión, el agente debe ser capaz de presentar dos recursos visuales principales:

### 1. Presentación (Deck)

El agente debe poder mostrar una presentación de apoyo durante la sesión. Puede ser un archivo PowerPoint, Google Slides, o cualquier formato equivalente. El contenido debe ser coherente con el flujo del Handoff: bienvenida, explicación de plataformas, pasos de configuración, modelo comercial y cierre.

### 2. Portal Partners — Mockup navegable

El agente debe poder mostrar y navegar en vivo una interfaz que represente **Portal Partners**, la plataforma administrativa del aliado. No se requiere integración real con sistemas de Rappi; puede ser un mockup, una web estática o una aplicación construida con cualquier herramienta (Claude Code, Cursor, Lovable, o lo que el candidato prefiera).

**Portal Partners es la plataforma web que el aliado usa para:**

- **Gestión de catálogo y menú:** modificar productos, precios, toppings e imágenes
- **Pagos y finanzas:** verificar relaciones de pago, estados financieros y deudas
- **Disputas:** iniciar y gestionar disputas paso a paso
- **Configuración de horarios:** ajustar días y horas de operación
- **Soporte técnico:** verificar que la plataforma esté activa navegando desde Google Chrome

El mockup debe reflejar estas secciones de forma reconocible. No necesita ser funcional en su totalidad, pero sí debe permitir que el agente navegue y señale cada sección durante la sesión para guiar al aliado.

> Para inspiración sobre cómo un agente AI puede conducir este tipo de sesiones, pueden ver: [https://supersonik.ai](https://supersonik.ai)

---

**Resumen de opciones de interfaz aceptadas:**

| Componente | Requisito | Implementación sugerida |
|---|---|---|
| Videollamada con voz | Obligatorio | Google Meet u otra solución |
| Presentación (deck) | Obligatorio | PowerPoint, Google Slides, o equivalente |
| Mockup Portal Partners | Obligatorio | Web estática, app con Lovable/Cursor/Claude Code, o similar |
| Guía visual sincronizada con el agente | Muy valorado | El agente navega el mockup en tiempo real mientras habla |

---

## Entregables

1. **Repositorio (GitHub)** con código completo
2. **Dataset CSV** de aliados (se entrega con la prueba): `aliados_dataset.csv`
3. **DAG de Airflow** funcional con el pipeline ETL completo
4. **Demo funcional** del agente AI corriendo sobre datos limpios de PostgreSQL
5. **Presentación (deck)** usada durante la sesión de Handoff (PowerPoint, Google Slides o equivalente)
6. **Mockup de Portal Partners** navegable (web estática, app o similar)
7. **README** con: arquitectura general, decisiones técnicas y trade-offs, instrucciones para correr el sistema con `docker-compose up`, descripción del esquema de base de datos y de los buckets S3/LocalStack
8. **Demo en video** — obligatorio: grabación de una sesión completa de Handoff mostrando al agente en acción, con voz, compartiendo pantalla, navegando el mockup y cubriendo el flujo completo

---

## Criterios de Evaluación

### ETL & Datos — Evaluación Clave
- Calidad y robustez del pipeline Airflow
- Correctitud de la limpieza de datos
- Diseño del esquema de PostgreSQL
- Uso correcto de LocalStack/S3
- Manejo de errores y logging en el ETL

### Ejecución del Handoff
- Saludo, presentación y contexto
- Diagnóstico del aliado usando datos de la BD
- Explicación clara de herramientas
- Guía paso a paso
- Validaciones en vivo
- Resolución de dudas
- Cierre estructurado

### AI & Arquitectura
- Orquestación del agente
- Uso de tools y conexión a PostgreSQL
- Manejo de memoria
- Calidad de prompting

### Experiencia de Voz y Visual
- Naturalidad y claridad en voz
- Capacidad de adaptación al usuario
- Calidad del deck de presentación
- Fidelidad y navegabilidad del mockup de Portal Partners
- Sincronización entre lo que el agente dice y lo que muestra en pantalla

### Ingeniería
- Backend en Python
- Docker y containerización completa
- Integración de todos los componentes
- Código limpio y modular

### Eficiencia
- Uso inteligente de recursos
- Optimización de costos

---

## Consideraciones Finales

- No es necesario integrar sistemas reales de Rappi (pueden ser mocks)
- Los datos del CSV son ficticios y de uso exclusivo para esta prueba
- Se prioriza experiencia y criterio sobre complejidad
- El problema es abierto: no hay una única solución correcta
- Los servicios en la nube para STT/TTS, modelos LLM o EventBridge son aceptables; la infraestructura base (Postgres, LocalStack, Airflow, agente) debe correr localmente

---

## Nota Final

Este reto busca evaluar la capacidad de llevar la IA más allá de un chatbot, hacia un **agente operativo capaz de ejecutar procesos reales de negocio mediante voz, herramientas y razonamiento estructurado** — y de construir la infraestructura de datos que lo alimenta.
