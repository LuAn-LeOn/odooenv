<div align="center">

# 🐳 OdooEnv

### Entornos Odoo Community listos desde la terminal

**Crea, inicia y administra entornos locales de Odoo con Docker Compose y PostgreSQL, sin configurar cada proyecto desde cero.**

![Version](https://img.shields.io/badge/version-0.3.2-blue)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Odoo](https://img.shields.io/badge/Odoo-Community-714B67)
![Status](https://img.shields.io/badge/status-local%20development-yellow)

**[Características](#-características) · [Instalación](#-instalación) · [Uso rápido](#-uso-rápido) · [Comandos](#-comandos-disponibles) · [Seguridad](#-seguridad) · [Roadmap](#-hoja-de-ruta)**

</div>

---

## ¿Qué es OdooEnv?

**OdooEnv** es una herramienta de línea de comandos (CLI) escrita en Python que automatiza la creación de entornos locales de **Odoo Community**. Está pensada tanto para personas que comienzan a trabajar con Odoo y Docker como para desarrolladores que necesitan preparar varios ambientes de forma consistente.

A través de un asistente interactivo, OdooEnv selecciona las imágenes de Odoo y PostgreSQL, detecta puertos disponibles, genera los archivos de configuración, crea los recursos de Docker y comprueba que los servicios arranquen.

> [!IMPORTANT]
> **v0.3.2 está orientada a desarrollo local.** No es una herramienta de despliegue productivo endurecida. Los perfiles de QA/producción, la gestión avanzada de secretos, HTTPS, respaldos y restauración están pendientes.

## ✨ Características

- **Asistente interactivo:** crea un entorno con `odooenv create`.
- **Múltiples versiones:** catálogo de Odoo Community 18.0, 19.0 y 20.0.
- **PostgreSQL compatible por versión:** selección predeterminada según la versión de Odoo.
- **Puertos inteligentes:** evita puertos activos y también **reservas configuradas en contenedores Docker detenidos**.
- **Acceso opcional a PostgreSQL desde el host:** útil para DBeaver, pgAdmin o DataGrip.
- **Configuración automática:** genera `compose.yml`, `.env`, `config/odoo.conf` y `addons/`.
- **Datos persistentes:** utiliza volúmenes Docker independientes para PostgreSQL y Odoo.
- **Diagnóstico y operaciones básicas:** verifica Docker y permite iniciar, detener, reiniciar, consultar estado y logs.
- **Modo de simulación:** `--plan-only` permite revisar la configuración sin crear archivos ni contenedores.

## 🧩 Arquitectura

```text
            ┌────────────────────────────┐
            │       OdooEnv CLI          │
            │  Wizard · Doctor · Ports   │
            └──────────────┬─────────────┘
                           │ genera
                           ▼
            ┌────────────────────────────┐
            │      Docker Compose        │
            └────────┬─────────┬─────────┘
                     │         │
              ┌──────▼───┐ ┌───▼──────────┐
              │   Odoo   │ │ PostgreSQL   │
              │Community │ │  Database    │
              └──────────┘ └──────────────┘
               addons +       volumen de
               filestore      datos
```

Cada entorno se crea como un proyecto Compose independiente, con contenedores, red y volúmenes propios.

## 📋 Requisitos

- Python **3.11 o superior** y soporte para `venv`/`pip`.
- Docker Engine o Docker Desktop **instalado y en ejecución**.
- Docker Compose disponible mediante `docker compose`.
- Permisos para ejecutar comandos Docker con el usuario actual.
- Conexión a Internet para descargar imágenes Docker cuando aún no estén disponibles localmente.

**Probado en:** Ubuntu con Docker Desktop y Odoo 20 / PostgreSQL 16. La detección de plataforma contempla Linux, Windows y macOS, pero esta versión no cuenta con la misma validación de integración en todos los sistemas.

## 🚀 Instalación

### Ubuntu / Linux

Clona el repositorio una vez publicado en GitHub:

```bash
# Sustituye la URL por la del repositorio una vez creado.
git clone <URL-DEL-REPOSITORIO>
cd odooenv
```

Si recibiste el proyecto en un ZIP, descomprímelo y entra a su directorio en lugar de clonarlo.

Crea un entorno virtual e instala OdooEnv:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Comprueba la instalación:

```bash
odooenv --version
odooenv doctor
```

> **Nota:** la instalación editable (`pip install -e`) vincula el comando al código de esta carpeta. Si cambias la ubicación del repositorio, reinstala el paquete desde su nueva ruta.

## ⚡ Uso rápido

### 1. Crear un entorno

```bash
odooenv create
```

El asistente solicita:

1. Nombre único, por ejemplo `odoo20-dev`.
2. Versión de Odoo Community.
3. Si PostgreSQL será accesible desde el host para DBeaver o herramientas similares.
4. Confirmación del plan de imágenes, rutas y puertos antes de crear los recursos.

Al aprobar el plan, OdooEnv prepara y arranca el proyecto y espera a que PostgreSQL esté saludable y Odoo responda mediante HTTP.

### 2. Abrir Odoo

Visita la URL indicada al terminar la creación, por ejemplo:

```text
http://localhost:8069
```

El **puerto real puede ser distinto** si `8069` está ocupado o reservado.

### 3. Crear la base de datos

La **Master Password** de Odoo se genera por entorno. Para consultarla localmente:

```bash
cd ~/OdooEnv/odoo20-dev
grep '^ODOO_ADMIN_PASSWORD=' .env
```

En el formulario web introduce **solo el valor posterior al signo `=`**. La contraseña del usuario administrador de Odoo es distinta y se define durante la creación de la base.

### 4. Conectar DBeaver (opcional)

Si habilitaste la exposición de PostgreSQL:

| Campo | Valor |
|---|---|
| Host | `localhost` |
| Puerto | El puerto PostgreSQL asignado por OdooEnv |
| Base inicial | `postgres` |
| Usuario | `odoo` |
| Contraseña | `POSTGRES_PASSWORD` del `.env` del entorno |

El puerto interno del contenedor permanece en `5432`; el puerto publicado en el host puede variar.

## 🧰 Comandos disponibles

| Comando | Descripción |
|---|---|
| `odooenv doctor` | Diagnostica el equipo y los requisitos necesarios. |
| `odooenv create` | Crea y arranca un nuevo entorno. |
| `odooenv create --plan-only` | Muestra el plan sin crear archivos ni contenedores. |
| `odooenv create --no-start` | Crea los archivos y registra el entorno sin arrancar Docker. |
| `odooenv create --workspace /ruta` | Usa una ubicación personalizada para nuevos entornos. |
| `odooenv status odoo20-dev` | Muestra el estado de Odoo y PostgreSQL. |
| `odooenv logs odoo20-dev --service odoo --tail 100` | Consulta logs de Odoo. |
| `odooenv logs odoo20-dev --service db --tail 100` | Consulta logs de PostgreSQL. |
| `odooenv start odoo20-dev` | Inicia el entorno existente. |
| `odooenv stop odoo20-dev` | Detiene el entorno sin eliminar sus datos. |
| `odooenv restart odoo20-dev` | Reinicia el entorno. |
| `odooenv --version` | Muestra la versión instalada. |

Para todas las opciones de un comando:

```bash
odooenv --help
odooenv create --help
```

## 📦 Versiones predeterminadas

| Odoo Community | PostgreSQL | Imagen Odoo | Imagen PostgreSQL |
|---|---|---|---|
| 20.0 | 16 | `odoo:20.0` | `postgres:16` |
| 19.0 | 15 | `odoo:19.0` | `postgres:15` |
| 18.0 | 15 | `odoo:18.0` | `postgres:15` |

Esta matriz refleja la configuración implementada en **v0.3.2**. No implica que cualquier combinación de imágenes, addons o extensiones adicionales haya sido validada.

> [!WARNING]
> Las etiquetas utilizadas (`odoo:20.0`, `postgres:16`, etc.) **no fijan un digest inmutable**. Su contenido puede cambiar con nuevas publicaciones. No cambies la versión principal de PostgreSQL sobre un volumen existente: una actualización mayor requiere migración o restauración compatible.

## 🔌 Gestión de puertos Docker

OdooEnv comprueba dos fuentes antes de asignar los puertos del **host**:

- Puertos ocupados por procesos que están escuchando actualmente.
- Puertos publicados en las configuraciones de **contenedores Docker activos o detenidos**.

Por ejemplo, `8111:8069` significa que Docker publica el puerto `8111` del host hacia el `8069` del contenedor. En este caso, `8069` del host no está necesariamente ocupado.

Si detecta que el puerto preferido está reservado, selecciona otro disponible y muestra el motivo. **No inicia, detiene ni modifica contenedores ajenos.** La disponibilidad se evalúa durante la planificación: otra aplicación podría ocupar un puerto antes del arranque.

## 📂 Estructura de archivos

### Código fuente

```text
odooenv/
├── src/odooenv/
│   ├── cli.py
│   ├── commands/
│   ├── core/
│   ├── generators/
│   ├── models/
│   └── templates/
├── tests/
├── .gitignore
├── pyproject.toml
└── README.md
```

### Entorno generado

```text
~/OdooEnv/odoo20-dev/
├── addons/
├── config/
│   └── odoo.conf
├── .env
├── .gitignore
└── compose.yml
```

En Linux, el registro local se guarda en `~/.odooenv/environments.json`. Los datos de PostgreSQL y el filestore de Odoo se mantienen en volúmenes Docker y no dependen únicamente de estas carpetas.

## 🔐 Seguridad

**OdooEnv v0.3.2 es una herramienta para entornos de desarrollo local.** En esta versión, las contraseñas generadas se almacenan en `.env` y `config/odoo.conf` dentro de cada entorno.

- **Nunca subas a GitHub** `.env`, `odoo.conf`, backups, bases de datos, volúmenes ni datos reales de clientes.
- No publiques públicamente los puertos de Odoo/PostgreSQL. El archivo Compose actual publica puertos en interfaces del host; configura restricciones de red apropiadas antes de utilizarlo fuera de un equipo controlado.
- No compartas capturas de terminal donde aparezcan credenciales.
- Evita el uso de esta versión en QA expuesto o producción sin una revisión de seguridad y un endurecimiento de configuración.
- Si el navegador autocompleta una contraseña guardada de otra instalación de Odoo, verifica la **Master Password** antes de crear la base.

> [!CAUTION]
> **No ejecutes `docker compose down -v` en un entorno que debas conservar.** `-v` elimina los volúmenes administrados por Compose y puede destruir la base de datos y el filestore de Odoo.

## 🧪 Pruebas

Instala las dependencias de desarrollo y ejecuta:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

La entrega v0.3.2 incluye pruebas unitarias de creación de entornos, registry, generación de archivos, ejecución Docker, compatibilidad y asignación de puertos. El funcionamiento end-to-end con Odoo 20 / PostgreSQL 16 se validó en Ubuntu.

## 🛠️ Resolución de problemas

**Docker no está listo**

```bash
docker version
docker compose version
docker ps
odooenv doctor
```

**Un servicio no arranca**

```bash
odooenv status odoo20-dev
odooenv logs odoo20-dev --service odoo --tail 100
odooenv logs odoo20-dev --service db --tail 100
```

**Revisar la configuración generada**

```bash
cd ~/OdooEnv/odoo20-dev
docker compose config
```

**La base PostgreSQL no arranca después de cambiar la imagen**

Verifica los logs: puede existir un volumen inicializado con otra versión principal de PostgreSQL. **No elimines ni reemplaces ese volumen sin respaldo y un plan de migración.**

**El entorno quedó registrado aunque el arranque haya fallado**

Los archivos se conservan para diagnóstico. Corrige el problema y ejecuta `odooenv start <nombre>`; no vuelvas a crear el mismo entorno sin revisar los recursos existentes.

## 🗺️ Hoja de ruta

Las siguientes funciones están **planificadas, no implementadas** en v0.3.2:

- [ ] `odooenv list`: inventario de entornos.
- [ ] `odooenv credentials`: consulta segura de credenciales.
- [ ] `odooenv delete`: limpieza segura de recursos, con protección de volúmenes.
- [ ] `odooenv backup` / `restore`: respaldo y restauración de PostgreSQL y filestore.
- [ ] Versionado reproducible de imágenes mediante etiquetas exactas/digests.
- [ ] Gestión de dependencias de addons personalizados.
- [ ] Perfiles para QA y producción con controles de seguridad adicionales.

## 🤝 Contribuciones

Las sugerencias, reportes de errores y propuestas de mejora son bienvenidos. Antes de enviar cambios, ejecuta las pruebas y evita incluir archivos `.env`, datos persistentes o credenciales en commits e incidencias.

## 📄 Licencia

**Pendiente de definir.** Hasta que se agregue un archivo `LICENSE` al repositorio, este proyecto no concede una licencia de software libre explícita. Si se desea recibir contribuciones y fomentar la reutilización, será necesario elegir y publicar una licencia adecuada.

---

<div align="center">

**OdooEnv** · Menos configuración, más desarrollo.

Desarrollado por **Luis Ángel De Los Santos León**.

*Proyecto independiente; no afiliado oficialmente con Odoo S.A.*

</div>
