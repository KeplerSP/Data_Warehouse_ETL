# Data Warehouse ETL — Medallion Architecture

Este proyecto implementa un **pipeline ETL completo** siguiendo la arquitectura **Medallion (Bronze → Silver → Gold)**.

El objetivo es separar claramente:
* **ingestión cruda** (Bronze),
* **limpieza y normalización** (Silver),
* **modelo analítico listo para BI** (Gold, Star Schema).

Para la creación de este Data Warehouse se opto por el **modelo estrella**.

---

## Arquitectura

```
SQL Server
┌──────────┐
│  Bronze  │  ← datos crudos
└────┬─────┘
     │
     ▼
┌──────────┐
│  Silver  │  ← limpieza, estandarización, validación
└────┬─────┘
     │
     ▼
┌──────────┐
│   Gold   │  ← dimensiones y hechos (modelo estrella)
└──────────┘
```

Cada capa tiene una responsabilidad distinta y **no se mezclan reglas de negocio** entre ellas.

---

## Stack técnico

* Pandas
* SQLAlchemy
* python-dotenv

---

## Estructura del proyecto

```
.
├── etl/
│   ├── bronze.py      # extracción desde SQL Server
│   ├── silver.py      # limpieza y estandarización
│   ├── gold.py        # construcción del modelo estrella
│   └── __init__.py
│
├── connection.py     # configuración SQLAlchemy
├── do_etl.py         # orquestador del ETL completo
├── .env.example
└── README.md
```

---


## Requisitos de Base de Datos

Antes de ejecutar el pipeline ETL, la base de datos debe estar preparada con los **tres esquemas del modelo Medallion**:

* `bronze` — datos crudos (ingestión)
* `silver` — datos limpios y estandarizados
* `gold` — modelo analítico (Star Schema)

El pipeline **no crea estos esquemas**; asume que ya existen.
Por lo tanto dentro del repositorio encontrarás una carpeta:

```
db_resources/
```

Esta carpeta contiene:

* Scripts SQL para crear los schemas (`bronze`, `silver`, `gold`)
* Scripts DDL para crear las tablas de Bronze y Silver
* Archivos CSV con los datos de origen que deben cargarse en Bronze

El flujo esperado es:

1. Crear la base de datos vacía en SQL Server
2. Ejecutar los scripts de `db_resources` para crear:
   * los schemas
   * las tablas Bronze y Silver
3. Cargar los CSV dentro de las tablas del esquema `bronze`
4. Ejecutar `run_pipeline.py`

A partir de ese punto, el pipeline Python se encarga de cargar la información en los schemas silver y gold.

---

## Conexión a la Base de Datos

El proyecto utiliza variables de entorno.
Crea un archivo `.env` a partir de `.env.example`. Por ejemplo:

```
DB_HOST=localhost
DB_PORT=1433
DB_NAME=DataWarehouse
DB_USER=sa
DB_PASSWORD=your_password
DB_DRIVER=ODBC Driver 17 for SQL Server
```

La conexión se crea en `connection.py`:

```python
engine = get_engine()
```

SQLAlchemy gestiona internamente el pool de conexiones.
No es necesario usar `with` para Pandas.

---

## Capa Bronze

`bronze.py` lee directamente las tablas del esquema `bronze` y las carga como DataFrames.

No hay transformación.
Bronze representa el estado crudo del sistema fuente.

---

## Capa Silver 

`silver.py` implementa toda la lógica que antes vivía en los Stored Procedures.
Incluye:

### CRM Customers

* Deduplicación por `cst_id` usando el registro más reciente
* Normalización de género y estado civil
* Limpieza de nombres

### CRM Products

* Extracción de `cat_id` desde `prd_key`
* Normalización de líneas de producto
* Cálculo de vigencia temporal con ventana (equivalente a `LEAD`)
* Eliminación de productos con rangos temporales inválidos

### CRM Sales

* Conversión de fechas `YYYY-MM-DD`
* Re-cálculo de ventas cuando los valores son inconsistentes
* Derivación de precios faltantes

### ERP

* Limpieza de identificadores
* Normalización de género
* Corrección de países
* Eliminación de fechas futuras de nacimiento

---

## Capa Gold 

`gold.py` genera tres DataFrames:

### `dim_customers`

Une CRM y ERP para crear una dimensión enriquecida de clientes, con:

* datos personales
* género consolidado
* país
* fecha de creación

### `dim_products`

Genera la dimensión de productos activa:

* solo productos vigentes
* enriquecidos con categoría y subcategoría
* con claves surrogate

### `fact_sales`

Tabla de hechos:

* ventas
* fechas
* cantidades
* enlazada por claves a clientes y productos

---

