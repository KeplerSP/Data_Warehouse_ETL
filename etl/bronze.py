""" 
Extract:
Lectura de tablas del schema bronze y transformación a DataFrames
"""
import pandas as pd


def load_bronze_tables(engine):
    """
    Carga todas las tablas del schema bronze a un Dataframe.
    """

    tables = [
        "crm_cust_info",
        "crm_prd_info",
        "crm_sales_details",
        "erp_loc_a101",
        "erp_cust_az12",
        "erp_px_cat_g1v2",
    ]

    bronze = {}

    for t in tables:
        bronze[t] = pd.read_sql(f"SELECT * FROM bronze.{t}", engine)

    return bronze
