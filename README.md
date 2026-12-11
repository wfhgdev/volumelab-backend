# VolumeLab — Backend API

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-14%2B-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Alembic](https://img.shields.io/badge/Alembic-Migrations-6BA81E)](https://alembic.sqlalchemy.org/)
[![Modelo de Datos](https://img.shields.io/badge/Esquema_BD-v4_(20--11--2026)-16a34a)](#modelo-de-datos)
[![RGPD](https://img.shields.io/badge/RGPD-Art._17_Derecho_de_Supresi%C3%B3n-2563eb)](#auditor%C3%ADa-autom%C3%A1tica-y-cumplimiento-rgpd)
[![Tests](https://github.com/wfhgdev/volumelab-backend/actions/workflows/tests.yml/badge.svg)](https://github.com/wfhgdev/volumelab-backend/actions/workflows/tests.yml)

API REST y capa de negocio del proyecto **VolumeLab** (Proyecto Deloitte), construida con **Python**, **FastAPI**, **PostgreSQL** y **Alembic**: plataforma de registro, planificación y análisis cuantitativo de entrenamiento de fuerza e hipertrofia.

Este repositorio centraliza la autenticación y autorización por roles, la gestión del catálogo de ejercicios (con imágenes) y grupos musculares, la planificación por mesociclos y semanas, el registro granular de series (`1 fila = 1 serie`), el cálculo automático de métricas por serie, las valoraciones comunitarias, la exportación de sesiones (CSV/Excel), la auditoría y el cumplimiento del RGPD.

El cliente web que consume esta API está en [`wfhgdev/volumelab-frontend`](https://github.com/wfhgdev/volumelab-frontend).

---

## Tabla de contenidos

0. [Estado de los tests](#estado-de-los-tests)
1. [Inicio rápido](#inicio-r%C3%A1pido)
2. [Resumen del dominio](#resumen-del-dominio)
3. [Estado de implementación](#estado-de-implementación)
   - [Limitaciones técnicas conocidas](#limitaciones-t%C3%A9cnicas-conocidas)
4. [Stack tecnológico](#stack-tecnol%C3%B3gico)
5. [Seguridad, autenticación y autorización](#seguridad-autenticaci%C3%B3n-y-autorizaci%C3%B3n)
6. [Roles y matriz detallada de permisos](#roles-y-matriz-detallada-de-permisos)
7. [Requisitos funcionales (RF-01 a RF-17)](#requisitos-funcionales-rf-01-a-rf-17)
8. [Reglas de negocio (RN-01 a RN-19)](#reglas-de-negocio-rn-01-a-rn-19)
9. [Motor de cálculo y responsabilidades del backend](#motor-de-c%C3%A1lculo-y-responsabilidades-del-backend)
10. [Modelo de datos](#modelo-de-datos)
   - [Diagrama Entidad-Relación](#diagrama-entidad-relaci%C3%B3n)
   - [Tipos enumerados (ENUM)](#tipos-enumerados-enum)
   - [Tablas principales](#tablas-principales)
   - [Vistas SQL](#vistas-sql)
   - [Triggers de integridad y negocio](#triggers-de-integridad-y-negocio)
11. [Auditoría automática y cumplimiento RGPD](#auditor%C3%ADa-autom%C3%A1tica-y-cumplimiento-rgpd)
12. [Imágenes de ejercicios (Cloudinary)](#im%C3%A1genes-de-ejercicios-cloudinary)
13. [Exportación de sesiones (CSV / Excel)](#exportaci%C3%B3n-de-sesiones-csv--excel)
14. [Estructura del repositorio](#estructura-del-repositorio)
15. [Manejo global de errores HTTP](#manejo-global-de-errores-http)
16. [Catálogo de entidades y endpoints API (CRUD)](#cat%C3%A1logo-de-entidades-y-endpoints-api-crud)
17. [Instalación, migraciones, seeders y ejecución local](#instalaci%C3%B3n-migraciones-seeders-y-ejecuci%C3%B3n-local)
18. [Pruebas e integración continua](#pruebas-e-integraci%C3%B3n-continua)
19. [Despliegue](#despliegue)
20. [Solución de problemas](#soluci%C3%B3n-de-problemas)
21. [Atribuciones](#atribuciones)
22. [Equipo](#equipo)

---

## Estado de los tests

> Esta sección se **actualiza automáticamente** al finalizar cada ejecución de GitHub Actions sobre `main`, `feature/**` y `fix/**` (ver [Pruebas e integración continua](#pruebas-e-integraci%C3%B3n-continua)). No la edites a mano: los cambios entre los marcadores se sobrescriben. La fecha de «Última actualización» se muestra en hora de Madrid (`Europe/Madrid`, con CET/CEST según la época del año).

<!-- TEST-RESULTS:START -->
[![Tests](https://github.com/wfhgdev/volumelab-backend/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/wfhgdev/volumelab-backend/actions/workflows/tests.yml)

| Resultado | Total | ✅ Passed | ❌ Failed | 💥 Errores | ⏭️ Skipped | ⏱️ Duración |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **✅ Correcto** | 849 | 737 | 0 | 0 | 112 | 19 min 48 s |

- **Rama:** `main` · **Commit:** [`3d5b4eb`](https://github.com/wfhgdev/volumelab-backend/commit/3d5b4eb9741a4a2b1dd5b750285120ca0d72ed1b) · **Ejecución:** [#48751038858](https://github.com/wfhgdev/volumelab-backend/actions/runs/48751038858)
- **Última actualización:** 11/12/2026 10:27 CET

<details>
<summary><strong>Resultados por módulo de test (56)</strong></summary>

| Módulo | Passed | Failed | Errores | Skipped | Duración |
| --- | ---: | ---: | ---: | ---: | ---: |
| `test_admin_seeder` | 3 | 0 | 0 | 0 | 26.6 s |
| `test_app_user_controller` | 6 | 0 | 0 | 0 | 10.7 s |
| `test_app_user_feature` | 9 | 0 | 0 | 0 | 16.5 s |
| `test_app_user_permissions` | 11 | 0 | 0 | 0 | 19.9 s |
| `test_app_user_routes` | 4 | 0 | 0 | 0 | 5.0 s |
| `test_app_user_schema` | 14 | 0 | 0 | 0 | 0.0 s |
| `test_audit_automatic` | 18 | 0 | 0 | 0 | 1 min 12 s |
| `test_audit_controller` | 7 | 0 | 0 | 0 | 0.0 s |
| `test_audit_feature` | 7 | 0 | 0 | 0 | 6.5 s |
| `test_audit_routes` | 11 | 0 | 0 | 0 | 0.1 s |
| `test_audit_schema` | 18 | 0 | 0 | 0 | 0.0 s |
| `test_auth_feature` | 17 | 0 | 0 | 0 | 17.9 s |
| `test_auth_routes` | 19 | 0 | 0 | 0 | 9.4 s |
| `test_config` | 8 | 0 | 0 | 0 | 0.0 s |
| `test_full_seeders` | 2 | 0 | 0 | 0 | 1 min 2 s |
| `test_mesocycle_bdd` | 7 | 0 | 0 | 0 | 14.8 s |
| `test_mesocycle_delete` | 2 | 0 | 0 | 0 | 8.7 s |
| `test_mesocycle_unit` | 19 | 0 | 0 | 0 | 29.6 s |
| `test_muscle_group_controller` | 14 | 0 | 0 | 0 | 0.0 s |
| `test_muscle_group_feature` | 14 | 0 | 0 | 0 | 33.8 s |
| `test_muscle_group_postgres` | 0 | 0 | 0 | 13 | 0.0 s |
| `test_muscle_group_routes` | 30 | 0 | 0 | 0 | 1 min 8 s |
| `test_muscle_group_schema` | 18 | 0 | 0 | 0 | 0.0 s |
| `test_muscle_workout_controller` | 14 | 0 | 0 | 0 | 0.1 s |
| `test_muscle_workout_feature` | 16 | 0 | 0 | 0 | 1 min 7 s |
| `test_muscle_workout_postgres` | 0 | 0 | 0 | 14 | 0.0 s |
| `test_muscle_workout_routes` | 31 | 0 | 0 | 0 | 1 min 50 s |
| `test_muscle_workout_schema` | 20 | 0 | 0 | 0 | 0.0 s |
| `test_permissions` | 46 | 0 | 0 | 0 | 26.9 s |
| `test_rating_trigger_migrations` | 0 | 0 | 0 | 74 | 0.0 s |
| `test_security` | 23 | 0 | 0 | 0 | 0.5 s |
| `test_session_export_service` | 9 | 0 | 0 | 0 | 0.0 s |
| `test_session_rate_controller` | 11 | 0 | 0 | 0 | 26.9 s |
| `test_session_rate_feature` | 12 | 0 | 0 | 0 | 30.7 s |
| `test_session_rate_routes` | 5 | 0 | 0 | 0 | 8.2 s |
| `test_session_rate_schema` | 12 | 0 | 0 | 0 | 0.0 s |
| `test_training_week_bdd` | 8 | 0 | 0 | 0 | 21.3 s |
| `test_training_week_unit` | 23 | 0 | 0 | 0 | 45.7 s |
| `test_weight_history_controller` | 12 | 0 | 0 | 0 | 20.4 s |
| `test_weight_history_feature` | 10 | 0 | 0 | 0 | 22.4 s |
| `test_weight_history_routes` | 11 | 0 | 0 | 0 | 13.9 s |
| `test_weight_history_schema` | 13 | 0 | 0 | 0 | 0.0 s |
| `test_workout_controller` | 11 | 0 | 0 | 0 | 0.0 s |
| `test_workout_feature` | 14 | 0 | 0 | 0 | 39.5 s |
| `test_workout_images` | 8 | 0 | 0 | 0 | 20.8 s |
| `test_workout_postgres` | 0 | 0 | 0 | 11 | 0.0 s |
| `test_workout_rate_crud` | 6 | 0 | 0 | 0 | 10.5 s |
| `test_workout_routes` | 25 | 0 | 0 | 0 | 1 min 3 s |
| `test_workout_schema` | 25 | 0 | 0 | 0 | 0.0 s |
| `test_workout_session_controller` | 22 | 0 | 0 | 0 | 37.4 s |
| `test_workout_session_export` | 19 | 0 | 0 | 0 | 1 min 13 s |
| `test_workout_session_feature` | 4 | 0 | 0 | 0 | 8.6 s |
| `test_workout_session_routes` | 20 | 0 | 0 | 0 | 42.4 s |
| `test_workout_session_schema` | 22 | 0 | 0 | 0 | 0.0 s |
| `test_workout_set_bdd` | 6 | 0 | 0 | 0 | 23.3 s |
| `test_workout_set_crud` | 21 | 0 | 0 | 0 | 1 min 11 s |

</details>
<!-- TEST-RESULTS:END -->

---

## Inicio rápido

Para tener la API funcionando en local en cinco comandos (requiere Python 3.11+ y un PostgreSQL accesible):

```bash
python -m venv env && source env/bin/activate     # Windows: .\env\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                               # edita DB_* y SECRET_KEY
alembic upgrade heads                              # crea el esquema
python -m seeders.run --entity admin               # crea el usuario administrador
uvicorn app.main:app --reload                      # http://localhost:8000/docs
```

> ¿No tienes PostgreSQL instalado? Una base de datos desechable con Docker:
> `docker run --name volumelab-db -e POSTGRES_PASSWORD=qwerty -e POSTGRES_DB=volumelab -p 5432:5432 -d postgres:16`
> (coincide con los valores de `.env.example`).

Más detalle en [Instalación, migraciones, seeders y ejecución local](#instalación-migraciones-seeders-y-ejecución-local).

---

## Resumen del dominio

**VolumeLab** permite a los usuarios planificar bloques de entrenamiento (*mesociclos* divididos en *semanas*), registrar sesiones con precisión serie a serie (tanto para ejercicios dinámicos como isométricos) y analizar su progresión real separando estrictamente **volumen**, **intensidad** y **series semanales ponderadas por grupo muscular**.

Principios clave del diseño backend:

- **Modelo v4 (`1 fila de workout_set = 1 serie`):** cada serie individual almacena sus datos de ejecución y sus métricas calculadas (`effective_weight_kg`, `one_rm_kg`, `one_rm_percentage`, `volume_load`).
- **Integridad histórica:** las sesiones almacenan una instantánea del peso corporal vigente en la fecha del entrenamiento (`current_bodyweight_kg`), los ejercicios usados nunca se borran físicamente y las sesiones cerradas quedan bloqueadas frente a ediciones.
- **Defensa en profundidad:** las validaciones de entrada y negocio se aplican en **Pydantic / controladores FastAPI** y se refuerzan a nivel de **PostgreSQL** (`CHECK`, `UNIQUE`, `DEFERRABLE`, `FOR UPDATE` y triggers PL/pgSQL).
- **Arquitectura por capas:** `api` (routers) → `controllers` (lógica de negocio) → `models` (ORM), con `schemas` (DTO Pydantic), `services` (exportación y medios) y `core` (configuración, seguridad, permisos y errores).

---

## Estado de implementación

Este README describe tanto lo **implementado** como el alcance **definido en los requisitos**. Para evitar ambigüedades, esta tabla resume qué está operativo en el código actual:

| Área | Estado | Observaciones |
| --- | --- | --- |
| Autenticación JWT, registro, login, `/auth/me` | ✅ Implementado | RF-01, RN-17 |
| CRUD de las 12 entidades + permisos por rol y propietario | ✅ Implementado | RF-02 a RF-06, RF-08 |
| Cálculo automático por serie (peso efectivo, 1RM, %1RM, volumen) | ✅ Implementado | RF-12. Fórmula de 1RM **fija** (ver [Motor de cálculo](#motor-de-c%C3%A1lculo-y-responsabilidades-del-backend)) |
| Bloqueo de sesiones cerradas, cuotas de públicos, triggers PL/pgSQL | ✅ Implementado | RN-07, RN-17 |
| Valoraciones (`session_rate`, `workout_rate`) con *upsert*, media y recuento | ✅ Implementado | RF-17. La media se calcula con consultas agregadas (no con vistas SQL) |
| Auditoría automática `INSERT` / `UPDATE` / `DELETE` / `EXPORT` | ✅ Implementado | RF-16 |
| Exportación de **una sesión** a CSV / XLSX | ✅ Implementado | `GET /workout-sessions/{id}/export` (RF-15 parcial) |
| Subida y borrado de imágenes de ejercicios (Cloudinary) | ✅ Implementado | `POST/DELETE /workouts/{id}/images` |
| Seeders (admin, usuarios demo, catálogo 601 ejercicios, planificación, entrenamiento, valoraciones, auditoría) | ✅ Implementado | `python -m seeders.run` |
| Analítica y progresión del usuario (RF-13), estadísticas globales de `ADMIN` (RF-14) | ⏳ Pendiente | Sin endpoints todavía |
| Parametrización de fórmulas/límites por `ADMIN` (RF-07), alertas de cambios bruscos de carga (RF-11), duplicado de sesiones (RF-09) | ⏳ Pendiente | Sin endpoints todavía |

### Limitaciones técnicas conocidas

- **Sin búsqueda por texto en los listados:** los filtros disponibles son por identificador, estado o visibilidad (ver [Paginación y filtros de listado](#paginación-y-filtros-de-listado)). Los clientes que buscan por nombre o título deben recorrer la paginación completa y filtrar por su cuenta; un parámetro de búsqueda en servidor lo evitaría.
- **`static/favicon.png` no se sirve:** `app/main.py` no monta archivos estáticos, por lo que el favicon no se entrega.

---

## Stack tecnológico

| Capa | Tecnología | Rol |
| --- | --- | --- |
| **Lenguaje** | Python 3.11+ (CI en 3.11) | Runtime principal del backend |
| **Framework API** | FastAPI + Uvicorn | Endpoints REST, inyección de dependencias y documentación OpenAPI (`/docs`, `/redoc`) |
| **Seguridad / Criptografía** | PyJWT + `pwdlib[argon2]` | Tokens de acceso JWT Bearer (HS256) y hasheo robusto de contraseñas con Argon2id |
| **Validación / Serialización** | Pydantic v2 + `pydantic-settings` | Validación de esquemas DTO de entrada/salida y configuración tipada desde `.env` |
| **Base de datos** | PostgreSQL 14+ | Persistencia relacional (`UTF8`, `LC_CTYPE = 'es-ES'`), `ENUM` y triggers PL/pgSQL |
| **ORM / Driver** | SQLAlchemy 2.x + `psycopg` 3 | Mapeo relacional síncrono y gestión transaccional |
| **Migraciones** | Alembic | Versionado reproducible del esquema DDL, tipos `ENUM` y triggers |
| **Almacenamiento de imágenes** | Cloudinary | Imágenes de posición inicial/final de los ejercicios |
| **Exportación** | `csv` (stdlib) + `openpyxl` | Exportación de sesiones a CSV y Excel con trazabilidad en `audit` |
| **Testing** | `pytest` + `pytest-bdd` + `httpx2` | Pruebas unitarias, de integración, de seguridad/autorización y escenarios BDD (Gherkin) |

Las versiones exactas están fijadas en [`requirements.txt`](requirements.txt).

---

## Seguridad, autenticación y autorización

El backend implementa un modelo de seguridad por capas conforme a las especificaciones de **RF-01**, **RF-16** y **RN-17**:

### 1. Autenticación JWT (Bearer Token)
- **Estándar:** Tokens firmados mediante **HMAC-SHA256 (HS256)** con librería `PyJWT`, transmitidos en la cabecera `Authorization: Bearer <token>`.
- **Sin estado en cliente:** Sin cookies ni refresh tokens; tiempo de expiración configurable vía `ACCESS_TOKEN_EXPIRE_MINUTES` (por defecto 60 minutos).
- **Estructura de Claims del JWT:**
  - `sub`: Identificador único del usuario (cadena numérica, ej. `"42"`).
  - `role`: Rol del usuario en el momento de emisión (`ADMIN` o `CLIENTE`, meramente informativo).
  - `iat`: Timestamp Unix de emisión.
  - `exp`: Timestamp Unix de caducidad.
  - Los claims `sub`, `iat` y `exp` son **obligatorios** al decodificar.
- **Validación en tiempo real:** Aunque el token contenga el claim `role`, el sistema **siempre consulta en base de datos el estado y rol real** del usuario en cada petición entrante (`get_current_user`). Esto garantiza que cambios de rol, desactivaciones o bloqueos de cuenta surtan efecto de forma inmediata sin esperar a que el token expire.

### 2. Criptografía y contraseñas
- **Hasheo seguro:** Implementado con **`pwdlib[argon2]`** utilizando `PasswordHash.recommended()`.
- **Compatibilidad de esquema:** Los hashes generados se alojan en la columna `app_user.password_hash` (`VARCHAR(255)`).
- **Políticas de complejidad:** Longitud obligatoria de 8 a 128 caracteres, preservando espacios interiores sin aplicar `strip` destructivo.
- **Sanitización de respuestas:** Ningún endpoint ni esquema de respuesta expone jamás el campo `password` ni `password_hash`. Además, SQLAlchemy mantiene `echo=False` por defecto (`DB_ECHO`) para prevenir fugas de contraseñas, hashes o tokens en logs de consola.

### 3. Endpoints de autenticación pública (`/auth`)
- **`POST /auth/register`:** Registro de autoservicio para nuevos clientes.
  - Crea **siempre** un usuario con rol `CLIENTE` y estado `ACTIVO`.
  - Esquema estricto (`extra="forbid"`): si el cliente intenta enviar campos privilegiados como `role`, `status` o `password_hash`, la petición es rechazada inmediatamente con `422 Unprocessable Entity`.
- **`POST /auth/login`:** Generación de token JWT.
  - Mitigación contra enumeración de usuarios: responde exactamente el mismo código `401 Unauthorized` y el mismo mensaje en español tanto si el email no existe como si la contraseña es incorrecta.
  - Si el usuario existe pero su estado es `BLOQUEADO`, responde `403 Forbidden` informando "Usuario bloqueado".
- **`GET /auth/me`:** Devuelve el perfil del usuario autenticado actual (`ADMIN` o `CLIENTE`).

### 4. Códigos de respuesta de seguridad y control de acceso
- **`401 Unauthorized`:** Falta la cabecera `Authorization`, el token es inválido, ha expirado, o el usuario emisor ya no existe o no está `ACTIVO`.
- **`403 Forbidden`:** Usuario autenticado que no posee los privilegios requeridos por su rol (ej. un `CLIENTE` intentando acceder a rutas de administración o crear recursos a nombre de otro usuario).
- **`404 Not Found`:** Cuando un `CLIENTE` intenta acceder por ID a un recurso privado perteneciente a otro usuario (ocultamiento intencionado de existencia).

### 5. CORS
- Orígenes permitidos configurables con `CORS_ORIGINS` (por defecto `http://localhost:5173`). Admite lista JSON (`["https://a.com","https://b.com"]`) o cadena separada por comas; se eliminan espacios y la barra final.
- `allow_credentials=False`: la autenticación es solo por cabecera `Authorization`.

---

## Roles y matriz detallada de permisos

El sistema diferencia entre dos roles de usuario: **`ADMIN`** y **`CLIENTE`**:

| Recurso / Endpoint | `ADMIN` | `CLIENTE` |
| --- | --- | --- |
| `/auth/register`, `/auth/login` | Público | Público |
| `/auth/me` | Consulta su perfil | Consulta su perfil |
| `/app-users/` | CRUD completo; puede fijar `role` y `status` | `POST`: `403`. `GET` lista: `403`. `GET/PUT/DELETE /{id}`: solo su propia cuenta (otro ID → `404`). Intento de modificar `role` o `status` → `403`. |
| `/muscle-groups/` | CRUD completo (**exclusivo**) | Solo lectura (`GET` listado y detalle). `POST`, `PUT`, `DELETE` → `403`. |
| `/audits/` | **Solo lectura:** `GET /` y `GET /{id}` | `403 Forbidden` en todas las operaciones. |
| `/workouts/` | Acceso y gestión total (incluye imágenes) | Crear (`created_by` forzado a su ID; máx. 20 públicos). `GET`: propios + públicos. `PUT`/`DELETE`/imágenes: solo ejercicios propios. |
| `/muscle-workouts/` | Acceso total | Crear/borrar asociaciones únicamente sobre ejercicios propios. `GET`: ejercicios visibles. |
| `/weight-history/` | Consulta y gestión global | Solo sus propios registros de peso. |
| `/mesocycles/` | Consulta y supervisión global | Solo sus propios mesociclos. |
| `/training-weeks/` | Consulta y supervisión global | Solo semanas de mesociclos propios (`training_week` → `mesocycle.user_id`). |
| `/workout-sessions/` | Acceso y gestión total | Crear con su `user_id` (máx. 20 públicas). `GET`: propias + públicas. `PUT`/`DELETE`: solo sesiones propias. Exportar: sesiones que puede ver. |
| `/workout-sets/` | Supervisión total | Crear/editar/borrar solo en sesiones propias abiertas (`ABIERTO`). `GET`: en sesiones que tiene permiso de ver (`workout_set` → `workout_session.user_id`). |
| `/session-rates/`, `/workout-rates/` | Acceso y gestión total | Crear, upsert, editar y borrar **únicamente su propia valoración** (1 voto actualizable por recurso). Consultar puntuaciones agregadas y notas medias. |

### Reglas de visibilidad y propiedad
1. **Recursos privados vs. públicos:** Un recurso privado (`public = FALSE`) solo es accesible por su dueño o por un `ADMIN`. Un recurso público (`public = TRUE`) puede ser leído por cualquier usuario autenticado, pero **solo su creador original o un `ADMIN` pueden modificarlo o eliminarlo**.
2. **Resolución automática de propietario (`resolve_owner_id`):** En todos los esquemas `*Create`, los campos `user_id` y `created_by` son opcionales:
   - Para un `CLIENTE`: Si se omite, el sistema asigna automáticamente el ID del usuario autenticado. Si el cliente envía un ID distinto al suyo, se rechaza con `403 Forbidden`.
   - Para un `ADMIN`: Permite especificar un ID de usuario destino para crear recursos a nombre de otros usuarios; si se omite, se asigna a sí mismo.
3. **Filtros en listados:** En consultas de listado (`GET /`), para un `CLIENTE` el filtro de propietario se fuerza automáticamente al suyo (más recursos públicos donde corresponda). Para un `ADMIN`, el filtro de usuario es opcional para permitir auditoría global.
4. **Ocultación de existencia:** `ensure_owner_or_admin` devuelve `404` para recursos privados ajenos y `403` para recursos públicos ajenos que se intentan modificar.

---

## Requisitos funcionales (RF-01 a RF-17)

> La columna **Estado** remite a la tabla de [Estado de implementación](#estado-de-implementación).

### Autenticación, Usuarios y Perfiles

| ID | Requisito | Descripción | Estado |
| --- | --- | --- | --- |
| **RF-01** | Autenticación y aislamiento de datos | Inicio de sesión seguro con email único insensible a mayúsculas/minúsculas. Aislamiento estricto: cada `CLIENTE` accede solo a sus datos privados y a ejercicios/sesiones marcados como `public = TRUE`. | ✅ |
| **RF-02** | Gestión administrativa de usuarios | El `ADMIN` puede crear, editar, bloquear (`BLOQUEADO`) o eliminar cuentas, además de gestionar credenciales y roles (`ADMIN`, `CLIENTE`). | ✅ |
| **RF-03** | Perfil e histórico de peso | El `CLIENTE` registra y actualiza altura, fecha de nacimiento, género y peso corporal. Cada registro de peso genera una entrada fechada en `weight_history`, consultable por el usuario y el administrador. | ✅ |

### Catálogo de Ejercicios, Músculos y Parametrización

| ID | Requisito | Descripción | Estado |
| --- | --- | --- | --- |
| **RF-04** | Gestión del catálogo de ejercicios | Alta de ejercicios indicando nombre, descripción, tipo (`DINAMICO` / `ISOMETRICO`), uso de peso corporal (`is_bodyweight`), lastre positivo, lastre negativo/asistencia, visibilidad (`public`) e imágenes de posición inicial/final. `ADMIN` sin límite; `CLIENTE` ilimitado privado y máx. 20 públicos. Solo `ADMIN` crea grupos musculares. | ✅ |
| **RF-05** | Prevención de duplicados y desactivación lógica | Impide nombres duplicados en `workout` y `muscle_group`. Permite desactivar ejercicios (`state = FALSE`) preservando intacto el historial de entrenamientos. | ✅ |
| **RF-06** | Asignación muscular ponderada | Asociación `N:M` entre ejercicios y grupos musculares (`muscle_workout`) con rol y ponderación fija: `PRIMARIO` (`100` / ×1,0), `SECUNDARIO` (`50` / ×0,5) y `TERCIARIO` (`10` / ×0,1). | ✅ |
| **RF-07** | Parametrización de fórmulas y validaciones | El `ADMIN` define y documenta la fórmula de estimación de 1RM (en función de peso, repeticiones y RIR), reglas para isométricos y límites mínimos/máximos de peso, repeticiones, RIR, duración y asistencia. | ⏳ (fórmula y límites fijos en código) |

### Planificación, Registro de Entrenamientos y Comunidad

| ID | Requisito | Descripción | Estado |
| --- | --- | --- | --- |
| **RF-08** | Gestión de mesociclos y semanas | Creación y mantenimiento de mesociclos (`PLANIFICADO`, `ACTIVO`, `FINALIZADO`) y semanas numeradas (`week_order`) para comparar periodos de entrenamiento. | ✅ |
| **RF-09** | Gestión y reutilización de sesiones | Alta de sesiones de entrenamiento (privadas sin límite; `CLIENTE` máx. 20 públicas), duplicación de sesiones previas y reutilización de ejercicios recientes. | ✅ alta · ⏳ duplicado |
| **RF-10** | Registro y edición de series | Inserción, edición, reordenación y borrado de series individuales en `workout_set` mientras la sesión esté en estado `ABIERTO`: dinámicas (`added_weight_kg`, `reps`, `rir`, `note`) e isométricas (`duration_second`, carga/asistencia, `rir`, `note`). | ✅ |
| **RF-11** | Alertas y validaciones | Validación en FastAPI/Pydantic y PostgreSQL para rechazar datos incompletos o incoherentes y emitir alertas ante cambios bruscos de carga respecto al historial del usuario. | ✅ validaciones · ⏳ alertas |
| **RF-17** | Valoraciones públicas | Puntuación de 1 a 5 (un voto actualizable por usuario) sobre sesiones públicas (`session_rate`) y ejercicios públicos activos (`workout_rate`), exponiendo media y recuento (`GET /workout-rates/workout/{id}/score` y `GET /session-rates/session/{id}/score`). | ✅ |

### Motor de Cálculo, Analítica, Exportación, Auditoría y RGPD

| ID | Requisito | Descripción | Estado |
| --- | --- | --- | --- |
| **RF-12** | Cálculo automático de métricas por serie | Al crear/actualizar una serie, el backend calcula `effective_weight_kg`, `one_rm_kg` (dinámicos), `one_rm_percentage` (dinámicos) y `volume_load`. La distribución de series y volumen ponderado por músculo queda para la capa analítica (RF-13). | ✅ por serie · ⏳ distribución |
| **RF-13** | Analítica y progresión del usuario | Endpoints de evolución de 1RM, carga/lastre, reps, RIR y volumen; historial y PR vigente (`v_personal_record_history`, `v_current_personal_record`); histórico de sesiones; comparativa semanal de volumen por músculo y distribución por mesociclo, filtrables por fecha, ejercicio, músculo, sesión, semana y mesociclo. | ⏳ |
| **RF-14** | Estadísticas globales (`ADMIN`) | Métricas globales agregadas filtrables por ejercicio, músculo, usuario, semana y mesociclo. | ⏳ |
| **RF-15** | Exportación de datos | Exportación de registros y analíticas a **CSV** y **Excel**, registrando el evento `EXPORT` en `audit`. | ✅ sesión · ⏳ analíticas |
| **RF-16** | Trazabilidad, seguridad y RGPD | Log de auditoría (`INSERT`, `UPDATE`, `DELETE`, `EXPORT`), control de acceso, copias de seguridad y derecho de supresión (RGPD art. 17) eliminando en cascada todos los datos personales del usuario sin romper el catálogo compartido. | ✅ (las copias de seguridad dependen de la infraestructura) |

---

## Reglas de negocio (RN-01 a RN-19)

| ID | Regla | Descripción resumida | Nivel de control |
| --- | --- | --- | --- |
| **RN-01** | Peso corporal histórico | Todo cálculo dependiente del peso corporal usa la instantánea de la sesión (`workout_session.current_bodyweight_kg > 0`), sin recalcular sesiones pasadas ante cambios posteriores. | Backend + `CHECK` |
| **RN-02** | Peso total movilizado | Si `is_bodyweight = TRUE`, `effective_weight_kg = current_bodyweight_kg + added_weight_kg` (sumando lastre positivo si `allow_positive_ballast` o restando asistencia si `allow_negative_ballast`). Si `is_bodyweight = FALSE`, equivale a `added_weight_kg`. | Backend |
| **RN-03** | Carga de volumen y ponderación muscular | Dinámicos: `volume_load = effective_weight_kg * reps`. Series y volumen se ponderan por músculo con `weighing`: `100` (`PRIMARIO`), `50` (`SECUNDARIO`), `10` (`TERCIARIO`). | Backend + `CHECK` |
| **RN-04** | Dinámicos vs. Isométricos | `DINAMICO` exige `reps` para 1RM, %1RM y `volume_load`; `ISOMETRICO` usa `duration_second`. | Backend + Trigger |
| **RN-05** | Separación de dimensiones analíticas | Mantener estrictamente separadas las métricas de **volumen**, **intensidad** (%1RM / RIR) y **series semanales por músculo**, sin fusionarlas en una métrica compuesta. En la exportación, los volúmenes dinámico (`kg·rep`) e isométrico (`kg·s`) se totalizan por separado. | Backend (API / Servicios) |
| **RN-06** | Integridad del catálogo e historial | `workout.name` único. No se puede eliminar físicamente un ejercicio con series registradas (`ON DELETE RESTRICT`); debe desactivarse con `state = FALSE`. | BD (`UNIQUE`, `FK`) + Backend |
| **RN-07** | Bloqueo por cierre de sesión | Solo se pueden insertar, editar o borrar filas de `workout_set` cuando `workout_session.status = 'ABIERTO'`. Además `closed_at IS NOT NULL` ⇔ `status = 'CERRADO'`. No bloquea borrados en cascada. | BD (Trigger + `CHECK`) + Backend |
| **RN-08** | Límites paramétricos y de dominio | `birth_date <= CURRENT_DATE`; `height_cm` entre `50` y `300`; `weight_kg > 0`; `current_bodyweight_kg > 0`; `exercise_order >= 1`; `set_number >= 1`; `reps >= 1`; `duration_second >= 1`; `rir` entre `0` y `10`; `effective_weight_kg > 0`; `one_rm_percentage >= 0`. | BD (`CHECK`) + Pydantic/Backend |
| **RN-09** | Exclusión mutua `reps` / `duration_second` | Una serie debe informar exactamente uno de los dos campos, nunca ambos ni ninguno: `(reps IS NULL) <> (duration_second IS NULL)`. | BD (`CHECK`) + Pydantic |
| **RN-10** | Duración obligatoria en isométricos | Si el ejercicio es `ISOMETRICO`, `duration_second` es obligatorio. | BD (Trigger) + Backend |
| **RN-11** | Unicidad de posición y orden coherente | `UNIQUE (session_id, exercise_order, set_number) DEFERRABLE INITIALLY IMMEDIATE` (permite intercambiar órdenes en un único `UPDATE`) y cada `exercise_order` de una sesión solo admite un único `exercise_id`. | BD (`UNIQUE` + Trigger `AFTER`) |
| **RN-12** | Exclusión de 1RM en isométricos | En ejercicios `ISOMETRICO`, `one_rm_kg` y `one_rm_percentage` deben ser siempre `NULL`. | BD (Trigger) + Backend |
| **RN-13** | Cálculo dinámico de récords personales (PR) | Sin columna booleana persistida: calculado por usuario y ejercicio en orden `(session_date, session_id, exercise_order, set_number, id)`. Es PR si supera estrictamente (`>`) el máximo `volume_load` previo (empatar no es PR; la primera serie sí). *Definido en el esquema canónico mediante vistas; pendiente de exponer en la API (RF-13).* | BD (Vistas SQL) |
| **RN-14** | Email único insensible a mayúsculas | No pueden coexistir dos usuarios con el mismo email independientemente de mayúsculas/minúsculas (`UNIQUE INDEX` sobre `LOWER(email)`). | BD (Índice único) + Backend |
| **RN-15** | Coherencia de asistencia | `allow_negative_ballast = TRUE` exige obligatoriamente `is_bodyweight = TRUE`. | BD (`CHECK`) + Pydantic |
| **RN-16** | Coherencia temporal y conservación de sesiones | `end_date >= start_date` en `mesocycle` y `training_week` (`400` si no se cumple); `week_order >= 1` único por mesociclo (`409` si se repite). Borrar una semana o mesociclo conserva las sesiones con `week_id = NULL`. | BD (`CHECK`, `UNIQUE`, `FK`) + Backend |
| **RN-17** | Permisos y límites por rol | Solo `ADMIN` crea `muscle_group`. `CLIENTE`: máx. 20 `workout` públicos y máx. 20 `workout_session` públicas (privados sin límite). `ADMIN` sin límite. Control concurrente mediante `SELECT ... FOR UPDATE` sobre `app_user`. | BD (Triggers) + FastAPI Deps |
| **RN-18** | Valoraciones públicas | `rate` entero entre `1` y `5`; 1 voto por usuario y recurso (`UNIQUE`, actualizable vía `UPDATE`/*upsert*). Solo sesiones `public = TRUE` y ejercicios `public = TRUE AND state = TRUE`. | BD (`CHECK`, `UNIQUE`, Triggers) + Backend |
| **RN-19** | Derecho de supresión (RGPD, art. 17) | `DELETE FROM app_user` elimina en cascada `weight_history`, `mesocycle`, `training_week`, `workout_session`, `workout_set`, `session_rate`, `workout_rate` y `audit`; conserva `workout` y `muscle_group` con `created_by = NULL`. | BD (`ON DELETE CASCADE` / `SET NULL`) |

---

## Motor de cálculo y responsabilidades del backend

### Campos calculados por la capa de controladores

Al crear o modificar series, `workout_set_controller` calcula y persiste los siguientes valores dentro de la misma transacción (lo implementado se indica tal cual en el código):

1. **Instantánea de peso corporal (`workout_session.current_bodyweight_kg`):**
   - Se almacena en la sesión y se utiliza como base para todas sus series (**RN-01**). Actualmente el valor se recibe en el payload de la sesión (introducido desde el frontend); el cálculo automático desde `weight_history` (registro más reciente con `created_at <= session_date`, aprovechando `idx_weight_history_user_date`) es una evolución prevista.

2. **Peso efectivo (`workout_set.effective_weight_kg`):**
   - Si `workout.is_bodyweight = TRUE`:
     $$\text{effective\_weight\_kg} = \text{current\_bodyweight\_kg} + \text{added\_weight\_kg}$$
     validando que `added_weight_kg > 0` solo se permita si `allow_positive_ballast = TRUE`, que `added_weight_kg < 0` solo se permita si `allow_negative_ballast = TRUE`, y que el resultado sea estrictamente `> 0` (**RN-02**, **RN-08**).
   - Si `workout.is_bodyweight = FALSE`:
     $$\text{effective\_weight\_kg} = \text{added\_weight\_kg}$$

3. **Carga de volumen de la serie (`workout_set.volume_load`):**
   - **Ejercicio `DINAMICO`:**
     $$\text{volume\_load} = \text{effective\_weight\_kg} \times \text{reps}$$
   - **Ejercicio `ISOMETRICO`:**
     $$\text{volume\_load} = \text{effective\_weight\_kg} \times \text{duration\_second}$$

4. **Estimación de 1RM e intensidad relativa (`one_rm_kg`, `one_rm_percentage`):**
   - **Ejercicio `DINAMICO`** (fórmula tipo Epley con repeticiones en reserva; `rir` es **obligatorio**):
     $$\text{one\_rm\_kg} = \text{effective\_weight\_kg} \times \left(1 + \frac{\text{reps} + \text{rir}}{30}\right)$$
     $$\%1RM = \frac{\text{effective\_weight\_kg}}{\text{one\_rm\_kg}} \times 100$$
   - **Ejercicio `ISOMETRICO`:** `one_rm_kg = None` y `one_rm_percentage = None` (**RN-12**).
   - Precisión de redondeo: `volume_load` a 3 decimales; `one_rm_kg` y `one_rm_percentage` a 2 decimales.

5. **Distribución muscular ponderada (capa analítica, pendiente de exponer — RF-13):**
   - Para cada músculo asociado en `muscle_workout`: series ponderadas `1 × (weighing / 100)` y volumen ponderado `volume_load × (weighing / 100)`.
   - Devolver siempre **volumen**, **intensidad** y **series semanales** como dimensiones separadas (**RN-05**).

### Notas de implementación en FastAPI + SQLAlchemy + Alembic

- **Reordenación de ejercicios en una sesión:** la restricción `uq_workout_set_position` es `DEFERRABLE INITIALLY IMMEDIATE` y el trigger `trg_workout_set_order_exercise` es `AFTER`. El backend puede intercambiar `exercise_order` de dos ejercicios en una única sentencia `UPDATE` con `CASE` (sin colisiones intermedias).
- **Mapeo de excepciones de PostgreSQL a HTTP:** los `IntegrityError` y `DBAPIError` (incluidas las excepciones `RAISE EXCEPTION` de triggers PL/pgSQL) se traducen en handlers globales de FastAPI (ver [Manejo global de errores HTTP](#manejo-global-de-errores-http)).
- **Concurrencia en cuotas de `CLIENTE`:** los triggers de límite bloquean la fila del usuario en `app_user` con `SELECT ... FOR UPDATE`; mantener las transacciones breves al publicar ejercicios o sesiones.
- **Migraciones con Alembic:** `alembic revision --autogenerate` no detecta automáticamente vistas SQL (`CREATE VIEW`) ni funciones/triggers PL/pgSQL (`CREATE FUNCTION`, `CREATE TRIGGER`). Gestionar dichos objetos en migraciones explícitas con `op.execute(...)` (tanto en `upgrade()` como en `downgrade()`), tomando el script SQL v4 del equipo como referencia canónica del esquema.

---

## Modelo de datos

Versión del esquema: **`v4` (20/11/2026)** — **12 tablas**, **16 relaciones**, **8 tipos `ENUM`**, **4 vistas SQL** (definidas en el esquema canónico) y **8 triggers** (creados por las migraciones).

### Diagrama Entidad-Relación

![Diagrama DER](static/modeloDER.png)

### Tipos enumerados (`ENUM`)

| Tipo SQL | Valores | Columna |
| --- | --- | --- |
| `user_gender` | `HOMBRE`, `MUJER`, `PREFIERO NO DECIR` | `app_user.gender` |
| `user_status` | `ACTIVO`, `BLOQUEADO` | `app_user.status` |
| `role_user` | `ADMIN`, `CLIENTE` | `app_user.role` |
| `exercise_type` | `DINAMICO`, `ISOMETRICO` | `workout.type` |
| `muscle_role` | `PRIMARIO`, `SECUNDARIO`, `TERCIARIO` | `muscle_workout.role_muscular` |
| `mesocycle_status` | `PLANIFICADO`, `ACTIVO`, `FINALIZADO` | `mesocycle.status` |
| `session_status` | `ABIERTO`, `CERRADO` | `workout_session.status` |
| `audit_action` | `INSERT`, `UPDATE`, `DELETE`, `EXPORT` | `audit.action` |

### Tablas principales

| Módulo | Tabla | Propósito y claves clave |
| --- | --- | --- |
| **Usuarios** | `app_user` | Cuentas, credenciales (`password_hash`), rol, estado y perfil base. Índice único `LOWER(email)`. |
| **Usuarios** | `weight_history` | Histórico cronológico de peso corporal (`weight_kg > 0`). Índice `(user_id, created_at DESC)`. |
| **Catálogo** | `muscle_group` | Catálogo maestro de grupos musculares (`name` único; creación exclusiva `ADMIN`). |
| **Catálogo** | `workout` | Catálogo de ejercicios (`name` único, tipo, flags de peso corporal/lastre, `public`, `state`, `image_start_url`, `image_end_url`). |
| **Catálogo** | `muscle_workout` | Relación `N:M` ejercicio-músculo con `role_muscular` y `weighing` (`100` / `50` / `10`). |
| **Planificación** | `mesocycle` | Bloques macro de entrenamiento con rango de fechas y `status`. |
| **Planificación** | `training_week` | Semanas numeradas (`week_order >= 1`, único por mesociclo) dentro de un mesociclo. |
| **Entrenamiento** | `workout_session` | Sesiones de entrenamiento con `session_date`, snapshot `current_bodyweight_kg`, `public`, `status` y `closed_at`. |
| **Entrenamiento** | `workout_set` | **1 fila = 1 serie.** Orden `(exercise_order, set_number)`, datos de ejecución y campos calculados (`effective_weight_kg`, `one_rm_kg`, `one_rm_percentage`, `volume_load`). |
| **Valoraciones** | `session_rate` | Puntuación `1..5` por usuario sobre sesiones públicas (`UNIQUE (id_workout_session, user_id)`). |
| **Valoraciones** | `workout_rate` | Puntuación `1..5` por usuario sobre ejercicios públicos activos (`UNIQUE (id_workout, user_id)`). |
| **Auditoría** | `audit` | Trazabilidad de acciones (`INSERT`, `UPDATE`, `DELETE`, `EXPORT`) con `entity`, `record_id`, `endpoint` y `created_at`. |

### Vistas SQL

> ⚠️ **Estado actual:** estas vistas forman parte del diseño del esquema canónico v4, pero **no las crea ninguna migración de Alembic** y la API aún no las consume. Las puntuaciones de `GET /session-rates/session/{id}/score` y `GET /workout-rates/workout/{id}/score` se calculan con consultas agregadas equivalentes (`ROUND(AVG(rate), 2)` y `COUNT`) en `_rate_controller_base.py`. Si se desea materializarlas en base de datos, deben añadirse en una migración explícita con `op.execute(...)`.

| Vista | Columnas expuestas | Propósito |
| --- | --- | --- |
| `v_session_score` | `id_workout_session`, `avg_rate`, `total_rates` | Nota media (`ROUND(AVG(rate), 2)`) y total de votos por sesión. |
| `v_workout_score` | `id_workout`, `avg_rate`, `total_rates` | Nota media (`ROUND(AVG(rate), 2)`) y total de votos por ejercicio. |
| `v_personal_record_history` | `set_id`, `user_id`, `exercise_id`, `session_id`, `session_date`, `volume_load`, `previous_best` | Historial cronológico de cada serie que superó estrictamente la mejor marca previa del usuario en ese ejercicio (**RN-13**). |
| `v_current_personal_record` | `set_id`, `user_id`, `exercise_id`, `session_id`, `session_date`, `volume_load` | Récord personal vigente por usuario y ejercicio (**RN-13**). |

### Triggers de integridad y negocio

| Trigger | Tabla / Evento | Función y regla garantizada |
| --- | --- | --- |
| `trg_workout_set_check_type` | `workout_set` (`BEFORE INSERT/UPDATE`) | `ISOMETRICO` exige `duration_second` y prohíbe `one_rm_kg` / `one_rm_percentage`; `DINAMICO` exige `reps` (**RN-04**, **RN-10**, **RN-12**). |
| `trg_workout_set_session_open` | `workout_set` (`BEFORE INSERT/UPDATE/DELETE`) | Bloquea modificaciones sobre series de sesiones en estado `CERRADO`, sin interferir en borrados en cascada (**RN-07**). |
| `trg_workout_set_order_exercise` | `workout_set` (`AFTER INSERT/UPDATE`) | Garantiza que cada `exercise_order` dentro de una sesión corresponda a un único `exercise_id` (**RN-11**). |
| `trg_session_rate_check_public` | `session_rate` (`BEFORE INSERT/UPDATE`) | Solo permite valorar sesiones con `public = TRUE` (**RN-18**). |
| `trg_workout_rate_check_public` | `workout_rate` (`BEFORE INSERT/UPDATE`) | Solo permite valorar ejercicios con `public = TRUE` y `state = TRUE` (**RN-18**). |
| `trg_muscle_group_admin_only` | `muscle_group` (`BEFORE INSERT/UPDATE OF created_by`) | Exige `created_by` con rol `ADMIN` en `INSERT`; admite `NULL` en `UPDATE` para `ON DELETE SET NULL` (**RN-17**, **RN-19**). |
| `trg_workout_client_limit` | `workout` (`BEFORE INSERT/UPDATE OF created_by, public`) | Limita a 20 ejercicios públicos por `CLIENTE` con bloqueo `FOR UPDATE` (**RN-17**). |
| `trg_session_client_limit` | `workout_session` (`BEFORE INSERT/UPDATE OF user_id, public`) | Limita a 20 sesiones públicas por `CLIENTE` con bloqueo `FOR UPDATE` (**RN-17**). |

---

## Auditoría automática y cumplimiento RGPD

### 1. Sistema de auditoría automática (`audit` — RF-15, RF-16)
- **Registro append-only generado por el sistema:** Ningún usuario (incluido `ADMIN`) puede insertar, modificar o borrar registros de auditoría a través de la API: la API **solo expone** `GET /audits/` y `GET /audits/{id}`, por lo que cualquier otro método sobre `/audits/` responde `405 Method Not Allowed`.
- **Control de acceso a auditoría:** **Solo los usuarios con rol `ADMIN`** pueden consultar registros de auditoría. Un usuario `CLIENTE` recibe `403 Forbidden`.
- **Filtros del listado (`GET /audits/`):** `user_id`, `entity`, `record_id`, `action`, `date_from`, `date_to` (ISO 8601; `400` si `date_from > date_to`), más paginación `skip` / `limit` (por defecto 100, máximo 500).
- **Qué se audita:**
  - Cada operación exitosa de creación (`INSERT`), modificación (`UPDATE`) o eliminación (`DELETE`) sobre cualquier entidad del sistema, efectuada por cualquier usuario autenticado (`ADMIN` o `CLIENTE`).
  - El autorregistro de nuevos usuarios (`POST /auth/register`) se audita automáticamente como `INSERT` en `app_user` asociado al ID del usuario recién creado.
  - Endpoints de tipo upsert registran `INSERT` o `UPDATE` según la acción real ejecutada.
  - Subida y borrado de imágenes de ejercicios se registran como `UPDATE` sobre `workout`.
  - Exportaciones de sesiones a CSV/Excel registran `EXPORT` sobre `workout_session` (**RF-15**).
- **Qué NO se audita:**
  - Peticiones de lectura (`GET`).
  - Peticiones fallidas (errores `401`, `403`, `404`, `409`, `422`, `500`).
  - Intentos de login o logout (el enum `audit_action` no almacena eventos de sesión).
  - Operaciones sobre la propia tabla `audit` (evitando recursión infinita).
  - La ejecución de seeders de inicialización del sistema (salvo el seeder `audit`, que genera datos de demostración).
- **Campos registrados y privacidad:**
  - `user_id`: ID del usuario que realizó la acción.
  - `entity`: Nombre de la tabla en snake_case (`workout`, `workout_session`, `workout_set`, etc.).
  - `record_id`: Identificador en formato string (clave compuesta separada por `:` en `muscle_workout`, ej. `"3:1"`).
  - `action`: `INSERT`, `UPDATE`, `DELETE` o `EXPORT`.
  - `endpoint`: Método y ruta sin query params (ej. `"POST /workout-sessions/"`), truncado a 255 caracteres.
  - **Privacidad estricta:** La auditoría **nunca** almacena contraseñas, hashes, tokens de acceso ni cuerpos de petición.
- **Consistencia transaccional:** La inserción de la traza de auditoría ocurre **dentro de la misma transacción de base de datos** que la acción auditada (ambas se confirman o ambas se revierten automáticamente).

### 2. Cumplimiento del derecho de supresión (RGPD, art. 17 — RN-19)
Al ejecutar la eliminación de un usuario (`DELETE /app-users/{id}`):
- **Eliminación en cascada (`ON DELETE CASCADE`):** Elimina irreversiblemente `weight_history`, `mesocycle` → `training_week`, `workout_session` → `workout_set`, `session_rate`, `workout_rate` y todas sus trazas en `audit`.
- **Anonimización del catálogo compartido (`ON DELETE SET NULL`):** Los ejercicios (`workout`) y grupos musculares (`muscle_group`) creados por el usuario se conservan con `created_by = NULL` para no romper el historial de entrenamientos de otros usuarios que tengan series vinculadas (`ON DELETE RESTRICT`).

---

## Imágenes de ejercicios (Cloudinary)

Cada ejercicio puede tener dos imágenes ilustrativas (posición inicial y final), guardadas en las columnas `image_start_url` e `image_end_url`. La subida se delega en **Cloudinary** a través de `app/services/media_service.py`.

| Operación | Endpoint | Detalle |
| --- | --- | --- |
| Subir una o ambas imágenes | `POST /workouts/{workout_id}/images` | `multipart/form-data` con `image_start` y/o `image_end` (al menos una) |
| Eliminar una imagen | `DELETE /workouts/{workout_id}/images/{slot}` | `slot` = `start` \| `end` |

- **Formatos admitidos:** JPEG, PNG y WebP; se valida además la firma binaria del archivo (no solo el `Content-Type`).
- **Tamaño máximo:** 5 MB por imagen.
- **Procesado:** Cloudinary la convierte a WebP y limita a 512×512 px (`crop: limit`, `quality: auto`). Ruta de almacenamiento: `{CLOUDINARY_UPLOAD_FOLDER}/{workout_id}/{start|end}`.
- **Permisos:** `ADMIN` en cualquier ejercicio; `CLIENTE` solo en los propios. Las operaciones se registran en `audit`.
- **Errores habituales:** `422` (formato/archivo vacío/firma inválida o ninguna imagen enviada), `413` (supera 5 MB), `502` (fallo de Cloudinary), `503` (variables `CLOUDINARY_*` sin configurar).
- **Configuración opcional:** sin las variables `CLOUDINARY_*` la API arranca con normalidad; solo fallan las operaciones de imagen (`503`).

---

## Exportación de sesiones (CSV / Excel)

```http
GET /workout-sessions/{workout_session_id}/export?format=csv|xlsx
Authorization: Bearer <token>
```

- **Formato por defecto:** `csv`. Nombre del archivo: `session_{id}_{fecha}.csv|xlsx` (cabecera `Content-Disposition: attachment`).
- **CSV:** UTF-8 con BOM (se abre correctamente en Excel), una fila por serie, con columna `volume_unit`.
- **Excel (`.xlsx`):** hoja **Resumen** (metadatos de la sesión, total de series, series completadas y volúmenes) y hoja **Series** (con cabecera fija, filtros automáticos y anchos de columna ajustados).
- **Volúmenes separados (RN-05):** el volumen dinámico se mide en `kg·rep` y el isométrico en `kg·s`; nunca se suman entre sí.
- **Seguridad de los datos exportados:**
  - Protección frente a **inyección de fórmulas**: los textos que empiezan por `=`, `+`, `-`, `@`, tabulador o retorno de carro se prefijan con `'`.
  - Eliminación de caracteres de control inválidos en XML antes de escribir el `.xlsx`.
  - **Privacidad:** si quien exporta no es `ADMIN` ni el propietario, el nombre del propietario se sustituye por su ID y se ocultan los nombres de mesociclo y ejercicios privados relacionados; las métricas de las series se conservan.
- **Auditoría:** cada exportación genera un evento `EXPORT` en `audit`.

---

## Estructura del repositorio

```text
volumelab-backend/
├── .github/
│   ├── workflows/tests.yml       # CI: PostgreSQL 16, migraciones, pytest, informe JUnit y actualización del README
│   └── scripts/update_readme_tests.py  # Genera la sección «Estado de los tests» a partir del JUnit XML
├── app/
│   ├── api/                      # Routers FastAPI (13 módulos: 12 entidades + auth)
│   ├── controllers/              # Lógica de negocio y operaciones de BD (+ base común de valoraciones)
│   ├── core/                     # Configuración (.env), conexión BD, seguridad JWT/Argon2, dependencias,
│   │                             #   permisos, excepciones de dominio y handlers globales de error
│   ├── models/                   # Modelos ORM SQLAlchemy 2.x (12 entidades)
│   ├── schemas/                  # Esquemas Pydantic v2 (DTOs request/response con validaciones)
│   ├── services/                 # Exportación CSV/XLSX (session_export_service) y Cloudinary (media_service)
│   └── main.py                   # Instancia de FastAPI, CORS, registro de routers y handlers de error
├── features/                     # Especificaciones BDD en Gherkin (.feature)
├── migrations/                   # Migraciones de Alembic (versions/, env.py, script.py.mako)
├── seeders/                      # Poblado de datos: admin, usuarios demo, catálogo RepDB, planificación, etc.
│   ├── data/repdb_catalog.json   # Catálogo de 31 grupos musculares y 601 ejercicios
│   ├── factories/                # Generadores de valoraciones aleatorias
│   └── run.py                    # CLI: python -m seeders.run --entity <nombre>
├── static/                       # favicon.png (no se sirve: main.py no monta archivos estáticos)
├── tests/                        # Suite automatizada (unitaria, integración, seguridad y BDD)
│   ├── conftest.py               # BD desechable por sesión de pytest y fixtures de clientes/usuarios
│   ├── postgres_fixtures.py      # Opción --run-postgres y fábrica de bases de datos aisladas
│   ├── catalog_support.py        # Utilidades de catálogo para las pruebas
│   └── features/                 # Escenarios BDD de mesociclo, semana de entrenamiento y series
├── alembic.ini                   # Configuración de migraciones Alembic
├── pytest.ini                    # Configuración de pytest (marcador `postgres`)
├── requirements.txt              # Dependencias fijadas del proyecto
├── .env.example                  # Variables de entorno de referencia
└── README.md
```

> **Nota:** el script SQL canónico del esquema v4 (`volumelab_20-11-2026_v4.sql`) y el diagrama interactivo `VolumeLab — Diagrama Entidad-Relación.html` **no se incluyen** en este repositorio; el esquema se reproduce íntegramente con las migraciones de Alembic.

---

## Manejo global de errores HTTP

El backend implementa una traducción centralizada de excepciones de base de datos a códigos de estado y respuestas HTTP estructuradas (`{"detail": "..."}`) mediante interceptores globales en [`app/core/exception_handlers.py`](app/core/exception_handlers.py). Las excepciones de dominio reutilizables están en [`app/core/exceptions.py`](app/core/exceptions.py).

- **`IntegrityError` (Violaciones de Integridad Referencial y Restricciones):**
  - **`23505` (Violación de unicidad / `UniqueViolation`):** Retorna `409 Conflict` (ej. nombres duplicados en `workout` y `muscle_group`, duplicados en `muscle_workout` o email en `app_user`).
  - **`23503` / `23001` (Violación de clave foránea / `ForeignKeyViolation`):** Retorna `409 Conflict` ante eliminaciones bloqueadas por `ON DELETE RESTRICT` (ej. borrar un ejercicio con series o un grupo muscular asociado).
  - **`23514` (Violación de restricción `CHECK`):** Retorna `422 Unprocessable Entity` ante valores fuera de rango de dominio o combinaciones incompatibles.
  - **`23502` (Violación de `NOT NULL`):** Retorna `422 Unprocessable Entity` cuando se omiten campos obligatorios.

- **`DBAPIError` (Triggers PL/pgSQL y Tipos de Datos):**
  - **`22P02` (Tipo de dato o enumerado inválido):** Retorna `422 Unprocessable Entity`.
  - **`P0001` (Excepciones emitidas por triggers PL/pgSQL):**
    - `trg_muscle_group_admin_only`: Retorna `403 Forbidden` si un usuario no administrador intenta crear o reasignar un grupo muscular (**RN-17**).
    - `trg_workout_client_limit`: Retorna `409 Conflict` si un cliente intenta superar la cuota máxima de 20 ejercicios públicos (**RN-17**). La cuota de sesiones públicas se controla también en el controlador con `PublicQuotaExceededException` (`409`).
    - `trg_workout_set_session_open` (mensaje `RN-07`): Retorna `409 Conflict` si se intenta insertar, modificar o borrar series en una sesión cerrada (**RN-07**).
    - Cualquier otra excepción `P0001` (p. ej. `trg_workout_set_check_type`, triggers de valoración): Retorna `422 Unprocessable Entity` con el mensaje del trigger (**RN-04**, **RN-10**, **RN-12**, **RN-18**).
  - Resto de errores de base de datos: `500 Internal Server Error` con mensaje genérico (sin exponer detalles internos).

- **Excepciones HTTP en controladores:**
  - Validaciones lógicas previas de negocio y recursos no encontrados (`404 Not Found`), p. ej. `ClosedSessionException` (`409`), `EntityNotFoundException` (`404`), `DomainValidationException` (`422`) y validaciones de fechas de mesociclo/semana (`400`).

**Resumen de códigos usados por la API:** `200`, `201`, `204` (éxito) · `400` (rango de fechas inválido) · `401` (autenticación) · `403` (permisos) · `404` (no existe u oculto) · `405` (método no permitido en `/audits/`) · `409` (conflicto/cuota/sesión cerrada) · `413` (imagen demasiado grande) · `422` (validación) · `502` / `503` (almacenamiento de imágenes).

---

## Catálogo de entidades y endpoints API (CRUD)

Todas las entidades del sistema cuentan con su ciclo de vida CRUD estandarizado a través de FastAPI, SQLAlchemy 2.x y Pydantic v2. La documentación interactiva completa de cada endpoint está en `/docs`.

| Entidad | Prefijo de Ruta | Métodos REST Soportados | Descripción y Reglas Clave |
| --- | --- | --- | --- |
| **Auth** | `/auth` | `POST /register`, `POST /login`, `GET /me` | Registro de autoservicio, login JWT y perfil del usuario autenticado. |
| **`app_user`** | `/app-users/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | Cuentas, roles (`ADMIN`, `CLIENTE`) y estados (`ACTIVO`, `BLOQUEADO`). El borrado físico ejecuta el derecho de supresión RGPD (Art. 17). |
| **`weight_history`** | `/weight-history/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | Histórico cronológico de peso corporal del usuario. |
| **`mesocycle`** | `/mesocycles/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | Planificación de bloques macro con control de estados (`PLANIFICADO`, `ACTIVO`, `FINALIZADO`). |
| **`training_week`** | `/training-weeks/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | Semanas numeradas (`week_order`) contenidas en un mesociclo. Al eliminarse desvincula sesiones sin borrarlas (`SET NULL`). |
| **`workout_session`** | `/workout-sessions/` | `POST`, `GET`, `GET /{id}`, `GET /{id}/export`, `PUT /{id}`, `DELETE /{id}` | Sesiones de entrenamiento. Control de apertura/cierre (`ABIERTO`, `CERRADO`), snapshot de peso, máx. 20 públicas para clientes y [exportación CSV/XLSX](#exportaci%C3%B3n-de-sesiones-csv--excel). |
| **`workout`** | `/workouts/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `POST /{id}/images`, `DELETE /{id}/images/{slot}`, `DELETE /{id}` | Catálogo de ejercicios (dinámicos e isométricos). Desactivación lógica (`state = false`) para proteger series históricas. [Imágenes en Cloudinary](#im%C3%A1genes-de-ejercicios-cloudinary). |
| **`muscle_group`** | `/muscle-groups/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | Catálogo maestro de grupos musculares. Creación exclusiva por `ADMIN`. Borrado físico protegido frente a asociaciones existentes. |
| **`muscle_workout`** | `/muscle-workouts/` | `POST`, `GET`, `GET /{workout_id}/{muscle_group_id}`, `PUT /{workout_id}/{muscle_group_id}`, `DELETE /{workout_id}/{muscle_group_id}` | Asociación N:M con clave compuesta. Ponderación automática (`PRIMARIO`: 100, `SECUNDARIO`: 50, `TERCIARIO`: 10). Bloquea cambios si el ejercicio ya tiene series. |
| **`workout_set`** | `/workout-sets/` | `POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | **1 fila = 1 serie.** Cálculo de peso efectivo, 1RM, %1RM y volumen. Bloqueado si la sesión está en estado `CERRADO`. |
| **`workout_rate`** | `/workout-rates/` | `POST`, `POST /upsert`, `GET`, `GET /{id}`, `GET /workout/{id_workout}/score`, `GET /workout/{id_workout}/user/{user_id}`, `PUT /{id}`, `DELETE /{id}` | Puntuaciones de 1 a 5 en ejercicios públicos y activos. Nota media y recuento vía `.../score`; la valoración de un usuario concreto vía `.../user/{user_id}`. |
| **`session_rate`** | `/session-rates/` | `POST`, `POST /upsert`, `GET`, `GET /{id}`, `GET /session/{id_workout_session}/score`, `GET /session/{id_workout_session}/user/{user_id}`, `PUT /{id}`, `DELETE /{id}` | Puntuaciones de 1 a 5 en sesiones públicas. Nota media y recuento vía `.../score`; la valoración de un usuario concreto vía `.../user/{user_id}`. |
| **`audit`** | `/audits/` | `GET`, `GET /{id}` | Registro de trazabilidad append-only. Solo lectura para `ADMIN`; el resto de métodos no existen (`405`). |

### Paginación y filtros de listado

Todos los listados aceptan `skip` (por defecto `0`) y `limit` (por defecto `100`, máximo `500`). Filtros adicionales por recurso:

| Endpoint | Filtros disponibles |
| --- | --- |
| `GET /app-users/` | — (solo paginación) |
| `GET /weight-history/` | `user_id` |
| `GET /mesocycles/` | `user_id`, `status` |
| `GET /training-weeks/` | `mesocycle_id` |
| `GET /workout-sessions/` | `user_id`, `week_id`, `status`, `public` |
| `GET /workout-sets/` | `session_id`, `exercise_id` |
| `GET /workouts/` | `created_by`, `type` (`DINAMICO` / `ISOMETRICO`), `public`, `state` |
| `GET /muscle-groups/` | `created_by` |
| `GET /muscle-workouts/` | `workout_id`, `muscle_group_id`, `muscle_role` |
| `GET /workout-rates/` | `id_workout`, `user_id` |
| `GET /session-rates/` | `id_workout_session`, `user_id` |
| `GET /audits/` | `user_id`, `entity`, `record_id`, `action`, `date_from`, `date_to` |

Los listados no admiten búsqueda por texto (ver [Limitaciones técnicas conocidas](#limitaciones-técnicas-conocidas)).

### Ejemplo de uso rápido (cURL)

```bash
# 1. Login (tras ejecutar el seeder admin)
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@volumelab.com","password":"Admin1234!"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Consultar el perfil autenticado
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/auth/me

# 3. Exportar una sesión a Excel
curl -H "Authorization: Bearer $TOKEN" -o sesion.xlsx \
  "http://localhost:8000/workout-sessions/1/export?format=xlsx"
```

---

## Instalación, migraciones, seeders y ejecución local

### 1. Requisitos previos

- **Python 3.11+**
- **PostgreSQL 14+** con codificación `UTF8` y configuración regional española (`LC_CTYPE = 'es-ES'`). El usuario de BD necesita permiso `CREATEDB` para ejecutar la suite de pruebas (se crean bases de datos desechables).
- *(Opcional)* Cuenta de **Cloudinary** si se van a usar las imágenes de ejercicios.

### 2. Clonar el repositorio y configurar el entorno virtual

```bash
git clone https://github.com/wfhgdev/volumelab-backend.git
cd volumelab-backend

# Crear el entorno virtual
python -m venv env

# Activar en Windows (PowerShell)
.\env\Scripts\Activate.ps1

# Activar en Linux / macOS
source env/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 3. Configuración de variables de entorno

Crear un archivo `.env` en la raíz del proyecto a partir de `.env.example` (`cp .env.example .env`). **La conexión a la base de datos se define con variables separadas (`DB_*`), no con una única `DATABASE_URL`**; la URL final se compone como `{DRIVER_NAME}://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}`.

```env
# Aplicación (obligatorias)
APP_NAME=API_TEMPLATE
APP_VERSION=1.0.0
APP_DESCRIPTION=VOLUMEN_FASTAPI_BACKEND

# Base de datos PostgreSQL (obligatorias)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=volumelab
DB_USER=postgres
DB_PASSWORD=qwerty
DRIVER_NAME=postgresql+psycopg
DB_ECHO=False

# Seguridad / JWT
SECRET_KEY=cambiar_por_clave_segura_de_32_bytes_hexadecimal
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=["http://localhost:5173","https://volumelab-frontend-xi.vercel.app"]

# Administrador inicial (usado por el seeder)
ADMIN_EMAIL=admin@volumelab.com
ADMIN_PASSWORD=Admin1234!

# Cloudinary (opcionales: solo para imágenes de ejercicios)
CLOUDINARY_CLOUD_NAME=tu_cloud_name_de_cloudinary
CLOUDINARY_API_KEY=tu_api_key
CLOUDINARY_API_SECRET=tu_api_secret
CLOUDINARY_UPLOAD_FOLDER=volumelab/workouts
```

| Variable | ¿Obligatoria? | Valor por defecto | Descripción |
| --- | --- | --- | --- |
| `APP_NAME`, `APP_VERSION`, `APP_DESCRIPTION` | Sí | — | Metadatos mostrados en OpenAPI (`/docs`). `.env.example` trae valores de plantilla (`API_TEMPLATE`, `VOLUMEN_FASTAPI_BACKEND`): cámbialos, por ejemplo por `VolumeLab Backend`. |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Sí | — | Conexión a PostgreSQL. |
| `DRIVER_NAME` | Sí | — | Dialecto SQLAlchemy; usar `postgresql+psycopg`. |
| `SECRET_KEY` | Sí | — | Clave de firma JWT. |
| `ALGORITHM` | No | `HS256` | Algoritmo JWT. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | Vida del token de acceso. |
| `CORS_ORIGINS` | No | `["http://localhost:5173"]` | Lista JSON o cadena separada por comas. |
| `DB_ECHO` | No | `False` | Log de SQL de SQLAlchemy (no activar en producción). |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | No | `admin@volumelab.com` / `Admin1234!` | Credenciales del seeder del administrador. |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | No | `None` | Sin ellas, las operaciones de imagen responden `503`. |
| `CLOUDINARY_UPLOAD_FOLDER` | No | `volumelab/workouts` | Carpeta raíz en Cloudinary. |

> **Seguridad:** genera una `SECRET_KEY` robusta con `python -c "import secrets; print(secrets.token_hex(32))"` y **cambia siempre `ADMIN_PASSWORD`** (y las contraseñas de los usuarios demo) fuera de entornos de desarrollo. El archivo `.env` está en `.gitignore`: no lo subas al repositorio.

### 4. Migraciones de la base de datos (Alembic)

Crea primero la base de datos vacía (`createdb volumelab` o equivalente) y aplica todas las migraciones hasta las últimas revisiones (*heads*):

```bash
alembic upgrade heads
```

> **Nota:** Se utiliza `heads` (en plural) debido a que existen ramas paralelas de migración y puntos de unión (*mergepoints*) para tablas independientes como `workout_set` y `audit`.

Comandos habituales de soporte:
```bash
# Comprobar la revisión actual aplicada
alembic current

# Generar una nueva migración por cambios en modelos
alembic revision --autogenerate -m "descripcion_del_cambio"

# Historial de migraciones
alembic history

# Revertir la última migración (con ramas múltiples, indica la revisión concreta)
alembic downgrade -1
```

> Recuerda que `--autogenerate` **no** detecta vistas, funciones ni triggers (ver [Notas de implementación](#notas-de-implementación-en-fastapi--sqlalchemy--alembic)).

### 5. Creación del Administrador inicial y datos de prueba (Seeders)

Para inicializar la base de datos con el usuario administrador inicial (hasheando su contraseña de forma segura con Argon2id):

```bash
python -m seeders.run --entity admin
```

*(En Windows PowerShell: `.\env\Scripts\python -m seeders.run --entity admin`)*

- **Credenciales por defecto:** las definidas en `ADMIN_EMAIL` / `ADMIN_PASSWORD` (`admin@volumelab.com` / `Admin1234!`), con **Rol:** `ADMIN` y **Estado:** `ACTIVO`.
- **Idempotencia:** El script puede ejecutarse múltiples veces de forma segura. Si el email ya existe (búsqueda insensible a mayúsculas/minúsculas), no duplica ni modifica el usuario.

Entidades disponibles para `python -m seeders.run --entity <nombre>` (por defecto `all`):

| Entidad | Qué puebla |
| --- | --- |
| `admin` | Usuario administrador inicial. |
| `users` | Usuarios demo `CLIENTE` (incluido uno `BLOQUEADO`, `bloqueado@volumelab.com`) con contraseña `Client1234!`. |
| `catalog` | Catálogo oficial: **31 grupos musculares** y **601 ejercicios** con ponderación muscular e imágenes (RepDB). |
| `weight_history` | Registros de peso corporal de los usuarios demo. |
| `planning` | Mesociclos y semanas de entrenamiento. |
| `training` | Sesiones y series de entrenamiento de ejemplo. |
| `session_rate` / `workout_rate` | Valoraciones de prueba. Admiten `--count N` (valoraciones por usuario). |
| `audit` | Registros de auditoría de demostración. |
| `all` | Todo lo anterior, en orden de dependencias. |

```bash
# Catálogo oficial de ejercicios
python -m seeders.run --entity catalog

# Valoraciones de prueba (50 por usuario)
python -m seeders.run --entity session_rate --count 50
python -m seeders.run --entity workout_rate --count 50

# Entorno de demostración completo
python -m seeders.run --entity all
```

> Los seeders son idempotentes en catálogo, usuarios y administrador. **No los ejecutes en producción** salvo `admin` y `catalog`, ya que crean usuarios con contraseñas conocidas.

### 6. Iniciar el servidor de desarrollo

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

La documentación interactiva y el catálogo OpenAPI estarán accesibles en:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

Para autenticarte en Swagger, usa `POST /auth/login`, copia el `access_token` y pulsa **Authorize** (esquema Bearer).

---

## Pruebas e integración continua

### Ejecución local

La suite (56 módulos de test y 849 casos: 737 sin el marcador `postgres` y 112 con él, entre unitarios, integración, control de acceso por roles y escenarios BDD en Gherkin) **requiere un PostgreSQL accesible** con las credenciales de tu `.env`: las pruebas crean una base de datos desechable (`volumelab_test_<hash>`), aplican `alembic upgrade heads` y la eliminan al terminar. El usuario necesita permiso `CREATEDB`.

```bash
# Suite principal (unitarias, integración y BDD), sin las pruebas marcadas como `postgres`
pytest -v -m "not postgres"

# Suite completa, incluyendo pruebas de triggers/migraciones sobre bases PostgreSQL aisladas
pytest -v --run-postgres

# Un módulo concreto
pytest tests/test_workout_set_crud.py -v

# Generar el informe JUnit y regenerar en local la sección «Estado de los tests»
pytest -v --junitxml=test-results.xml
python .github/scripts/update_readme_tests.py test-results.xml README.md
```

- Las pruebas marcadas con `@pytest.mark.postgres` se **omiten** salvo que se pase `--run-postgres`.
- Los escenarios BDD residen en `features/` y `tests/features/` y se enlazan con los `test_*_feature.py` / `test_*_bdd.py` mediante `pytest-bdd`.

### Integración continua (GitHub Actions)

El workflow [`.github/workflows/tests.yml`](.github/workflows/tests.yml) se ejecuta en cada *push* a `main`, `master`, `feature/**` y `fix/**`, y en cada *pull request* hacia `main` / `master`:

1. Levanta un servicio `postgres:16`.
2. Instala Python 3.11 (con caché de pip) y las dependencias (`pip install -r requirements.txt`).
3. Ejecuta `alembic upgrade heads` (valida las migraciones; las pruebas crean además su propia base de datos desechable).
4. Ejecuta `pytest -v --junitxml=test-results.xml`. No usa `--run-postgres`, así que las 112 pruebas `postgres` se omiten en CI.

Tras la ejecución (aunque haya fallos), el workflow sube el informe `test-results.xml` como *artifact* y, **solo en *push* a `main`, `feature/**` o `fix/**`**, regenera la sección [Estado de los tests](#estado-de-los-tests) con [`.github/scripts/update_readme_tests.py`](.github/scripts/update_readme_tests.py) y hace un commit automático en esa misma rama `docs: update test results summary [skip ci]` (el `[skip ci]` evita ejecuciones en bucle). En los *pull requests* no se modifica el README. La sección muestra la fecha de actualización en hora de Madrid (`Europe/Madrid`) y el script solo reescribe la **primera** pareja de marcadores (si faltan, termina con código 1 y el paso falla); si el sistema no dispone de la base de zonas horarias, usa UTC. En `requirements.txt` ya está `tzdata`, por lo que también funciona en Windows. Al fusionar una rama de trabajo puede aparecer un conflicto en el bloque entre marcadores: resuélvelo quedándote con cualquiera de las dos versiones, porque el siguiente *push* a `main` lo regenera. Si `main` tiene protección de rama que impide el *push* del bot, hay que permitir a `github-actions[bot]` saltarse esa regla o cambiar a un flujo con Pull Request.

La configuración se inyecta mediante **GitHub Secrets** (*Settings → Secrets and variables → Actions*). El workflow lee estos secretos: `DB_NAME` (nombre de la base del servicio PostgreSQL), `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` y `CLOUDINARY_UPLOAD_FOLDER`. Para el servicio de PostgreSQL de CI, `DB_HOST` suele ser `localhost`. El resto de variables ya van fijadas en el propio workflow y **no** hace falta definirlas como secretos: `APP_NAME`, `APP_VERSION`, `APP_DESCRIPTION`, `DB_PORT` (`5432`), `DB_NAME` de la aplicación (`postgres`), `DRIVER_NAME` (`postgresql+psycopg`) y `DB_ECHO`. Los *pull requests* abiertos desde *forks* no reciben secretos y, por tanto, no podrán ejecutar la suite.

---

## Despliegue

- **Backend:** se despliega en **Render** (servicio web de Python). Comando de arranque sugerido: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Ejecuta `alembic upgrade heads` en cada despliegue (por ejemplo como *pre-deploy command*).
- **Frontend:** `https://volumelab-frontend-xi.vercel.app` (Vercel).
- **Variables de entorno:** define en **Environment** de Render las mismas variables de la tabla anterior. En `CORS_ORIGINS` indica el dominio exacto del frontend, con `https://` y **sin barra final** (por ejemplo, `https://volumelab-frontend-xi.vercel.app` o `["https://volumelab-frontend-xi.vercel.app"]`).
- **Checklist de producción:** `SECRET_KEY` única y robusta · `ADMIN_PASSWORD` cambiada · `DB_ECHO=False` · sin seeders de demostración · `CORS_ORIGINS` restringido al frontend real · copias de seguridad de PostgreSQL programadas (RF-16).

---

## Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `pydantic_core.ValidationError: Field required` al arrancar | Falta alguna variable obligatoria (`APP_NAME`, `DB_*`, `DRIVER_NAME`, `SECRET_KEY`…) | Revisa tu `.env` frente a la [tabla de variables](#3-configuración-de-variables-de-entorno). |
| `Multiple head revisions are present` al usar `alembic upgrade head` | El historial tiene ramas paralelas | Usa `alembic upgrade heads` (plural). |
| `connection refused` / `password authentication failed` | PostgreSQL parado o credenciales incorrectas | Comprueba `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` y que la base `DB_NAME` exista. |
| Los tests fallan con `permission denied to create database` | El usuario no tiene `CREATEDB` | `ALTER ROLE <usuario> CREATEDB;` |
| Error CORS en el navegador | `CORS_ORIGINS` no incluye el origen exacto (esquema + dominio, sin `/` final) | Corrige la variable y reinicia el servidor. |
| `503` al subir imágenes | Variables `CLOUDINARY_*` sin configurar | Define las tres credenciales de Cloudinary. |
| `401` con un token recién emitido | Token expirado, usuario bloqueado/eliminado o `SECRET_KEY` distinta entre procesos | Inicia sesión de nuevo y verifica que todos los procesos usan la misma `SECRET_KEY`. |
| El informe de tests muestra 112 *skipped* | Las pruebas marcadas `postgres` solo se ejecutan con `--run-postgres` (el CI no lo usa) | En local: `pytest -v --run-postgres`. |
| `/docs` muestra «API_TEMPLATE» como título | Se copió `.env.example` sin editar `APP_NAME` / `APP_DESCRIPTION` | Cambia ambos valores en tu `.env` y reinicia. |
| `409` al borrar un ejercicio | Tiene series registradas (`ON DELETE RESTRICT`, **RN-06**) | Desactívalo con `state = false` en lugar de borrarlo. |

---

## Atribuciones

- **Catálogo de ejercicios:** Exercise data by [RepDB](https://repdb.co) (`RepDB/exercise-dataset`, <https://github.com/RepDB/exercise-dataset>), adaptado al esquema v4 de VolumeLab (categorías `olympic`, `plyometrics` y `strength`), incluyendo las ilustraciones de posición inicial y final del repositorio.

---

## Equipo

| Miembro | Rol |
| --- | --- |
| **Jesús González** | Scrum Master |
| **William Hernández** | Product Owner |
| **Oscar Mauricio Mejía** | Developer |
| **Moisés García** | Developer |
| **Beatriz Iñiguez Cascales** | Developer |