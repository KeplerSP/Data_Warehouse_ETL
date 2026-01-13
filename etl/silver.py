"""
Transform:
Limpiar y transformar los DataFrames de bronze.py
"""
import pandas as pd
import numpy as np

# ============================================================
# * CRM: Customers
# ============================================================


def build_crm_cust_info(df):
    """
    Implementa:
    - Depura los datos de clientes quedándose con el registro más reciente.
    - Normaliza campos básicos para facilitar su uso posterior.
    """

    df = df[df["cst_id"].notna()]

    # Quedarse con el registro más reciente por cliente
    df = df.sort_values("cst_create_date", ascending=False)
    df = df.drop_duplicates(subset="cst_id", keep="first")

    # Normalización de nombres y apellidos
    df["cst_firstname"] = df["cst_firstname"].str.strip()
    df["cst_lastname"] = df["cst_lastname"].str.strip()

    # Estado civil
    df["cst_marital_status"] = (
        df["cst_marital_status"]
        .str.strip()
        .str.upper()
        .map({"S": "Single", "M": "Married"})
        .fillna("n/a")
    )

    # Género
    df["cst_gndr"] = (
        df["cst_gndr"]
        .str.strip()
        .str.upper()
        .map({"F": "Female", "M": "Male"})
        .fillna("n/a")
    )

    return df[
        [
            "cst_id",
            "cst_key",
            "cst_firstname",
            "cst_lastname",
            "cst_marital_status",
            "cst_gndr",
            "cst_create_date",
        ]
    ]


# ============================================================
# * CRM: Products
# ============================================================

def build_crm_prd_info(df):
    """
    Prepara la información de productos para CRM.
    Limpia y estandariza datos, y define los periodos de vigencia de cada producto.
    """

    df = df.copy()

    # Crear categoría a partir del código de producto
    df["cat_id"] = df["prd_key"].str.slice(0, 5).str.replace("-", "_")

    # Ajustar el código real del producto
    df["prd_key"] = df["prd_key"].str.slice(6)

    # Normalización de línea del producto
    df["prd_line"] = (
        df["prd_line"]
        .str.strip()
        .str.upper()
        .map({"M": "Mountain", "R": "Road", "S": "Other Sales", "T": "Touring"})
        .fillna("n/a")
    )

    # Completar costos faltantes
    df["prd_cost"] = df["prd_cost"].fillna(0)

    # Convertir fechas a DATE (sin hora)
    df["prd_start_dt"] = pd.to_datetime(
        df["prd_start_dt"],
        errors="coerce"
    ).dt.date

    df["prd_end_dt"] = pd.to_datetime(
        df["prd_end_dt"],
        errors="coerce"
    ).dt.date

    # ---------------------------------------------------------------------------------

    # # Descartar inconsistencias.
    # # Reglas:
    # # 1. start no puede ser NULL
    # # 2. end no puede ser NULL
    # # 3. start <= end
    # valid_mask = (
    #     df["prd_start_dt"].notna() &
    #     df["prd_end_dt"].notna() &
    #     (df["prd_start_dt"] <= df["prd_end_dt"])
    # )

    # # Descartar registros inválidos
    # before = len(df)
    # df = df[valid_mask]
    # after = len(df)

    # print(
    #     f"Num. registros descartados por inconsitencia temporal: {before - after}")

    # ---------------------------------------------------------------------------------

    df = df.sort_values(["prd_key", "prd_start_dt"])
    df["next_start"] = df.groupby("prd_key")["prd_start_dt"].shift(-1)
    df["prd_end_dt"] = pd.to_datetime(df["next_start"]) - pd.Timedelta(days=1)
    df["prd_end_dt"] = df["prd_end_dt"].dt.date

    return df[
        ["prd_id", "cat_id", "prd_key", "prd_nm", "prd_cost",
            "prd_line", "prd_start_dt", "prd_end_dt"]
    ]


# ============================================================
# * CRM: Sales
# ============================================================

def parse_yyyymmdd(col):
    """
    Conviertir INT a DATE.
    """
    col = col.astype(str)
    mask = (col != "0") & (col.str.len() == 8)
    return pd.to_datetime(col.where(mask), format="%Y%m%d", errors="coerce").dt.date


def build_crm_sales_details(df):
    """
    Preparar el detalle de ventas para CRM.
    Ajusta fechas y corrige valores inconsistentes de ventas y precios.
    """

    df = df.copy()

    # Convertir fechas a formato estándar
    df["sls_order_dt"] = parse_yyyymmdd(df["sls_order_dt"])
    df["sls_ship_dt"] = parse_yyyymmdd(df["sls_ship_dt"])
    df["sls_due_dt"] = parse_yyyymmdd(df["sls_due_dt"])

    # Identificar ventas válidas
    valid_sales = (
        (df["sls_sales"].notna())
        & (df["sls_sales"] > 0)
        & (df["sls_sales"] == df["sls_quantity"] * df["sls_price"].abs())
    )

    # Recalcular ventas incorrectas
    df["sls_sales"] = np.where(
        valid_sales,
        df["sls_sales"],
        df["sls_quantity"] * df["sls_price"].abs(),
    )

    # Identificar precios válidos
    valid_price = (df["sls_price"].notna()) & (df["sls_price"] > 0)

    # Recalcular precios incorrectos
    df["sls_price"] = np.where(
        valid_price,
        df["sls_price"],
        df["sls_sales"] / df["sls_quantity"].replace(0, np.nan),
    )

    return df[
        [
            "sls_ord_num",
            "sls_prd_key",
            "sls_cust_id",
            "sls_order_dt",
            "sls_ship_dt",
            "sls_due_dt",
            "sls_sales",
            "sls_quantity",
            "sls_price",
        ]
    ]


# ============================================================
# ERP tables
# ============================================================

def build_erp_cust(df):
    """
    Limpia identificadores y normaliza datos básicos de clientes.
    """
    df = df.copy()

    # Quitar prefijo del ID si existe
    df["cid"] = np.where(
        df["cid"].str.startswith("NAS"),
        df["cid"].str[3:], df["cid"]
    )

    # Eliminar fechas de nacimiento futuras
    # convierte fechas, NaT si invalida
    df["bdate"] = pd.to_datetime(df["bdate"], errors="coerce")
    df["bdate"] = df["bdate"].where(df["bdate"] <= pd.Timestamp.today())

    # Normalizar género
    df["gen"] = (
        df["gen"]
        .str.strip()
        .str.upper()
        .map({"F": "Female", "FEMALE": "Female", "M": "Male", "MALE": "Male"})
        .fillna("n/a")
    )

    return df[["cid", "bdate", "gen"]]


def build_erp_loc(df):
    """
    Limpia identificadores y estandariza el país.
    """
    df = df.copy()
    df["cid"] = df["cid"].str.replace("-", "")  # Limpiar ID de cliente

    # Normalizar pais
    df["cntry"] = (
        df["cntry"]
        .str.strip()
        .replace({
            "DE": "Germany",
            "US": "United States",
            "USA": "United States",
            "": "n/a"
        })
        .fillna("n/a")
    )

    return df[["cid", "cntry"]]


def build_silver(bronze):
    """
    Recibe diccionario de bronze y devuelve diccionario de DF silver.
    """
    return {
        "crm_cust_info": build_crm_cust_info(bronze["crm_cust_info"]),
        "crm_prd_info": build_crm_prd_info(bronze["crm_prd_info"]),
        "crm_sales_details": build_crm_sales_details(bronze["crm_sales_details"]),
        "erp_cust_az12": build_erp_cust(bronze["erp_cust_az12"]),
        "erp_loc_a101": build_erp_loc(bronze["erp_loc_a101"]),
        "erp_px_cat_g1v2": bronze["erp_px_cat_g1v2"],  # copia directa
    }
