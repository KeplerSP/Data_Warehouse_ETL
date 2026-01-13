"""
Load:
Cargar los Dataframes finales como vistas en mi schema Gold
"""
import pandas as pd
import numpy as np


def build_dim_customers(silver):
    """
    Replica la vista gold.dim_customers
    """

    ci = silver["crm_cust_info"]
    ca = silver["erp_cust_az12"]
    la = silver["erp_loc_a101"]

    # LEFT JOIN crm -> erp_cust
    df = ci.merge(ca, left_on="cst_key", right_on="cid", how="left")

    # LEFT JOIN -> erp_loc
    df = df.merge(la, left_on="cst_key", right_on="cid", how="left")

    # CASE WHEN ci.cst_gndr != 'n/a' THEN ci.cst_gndr ELSE ca.gen
    df["gender"] = np.where(
        df["cst_gndr"] != "n/a",
        df["cst_gndr"],
        df["gen"].fillna("n/a"),
    )

    df = df[
        [
            "cst_id",
            "cst_key",
            "cst_firstname",
            "cst_lastname",
            "cntry",
            "cst_marital_status",
            "gender",
            "bdate",
            "cst_create_date",
        ]
    ]

    # ROW_NUMBER() OVER (ORDER BY cst_id)
    df = df.sort_values("cst_id").reset_index(drop=True)
    df["customer_key"] = df.index + 1

    return df.rename(
        columns={
            "cst_id": "customer_id",
            "cst_key": "customer_number",
            "cst_firstname": "first_name",
            "cst_lastname": "last_name",
            "cntry": "country",
            "cst_marital_status": "marital_status",
            "bdate": "birthdate",
            "cst_create_date": "create_date",
        }
    )[
        [
            "customer_key",
            "customer_id",
            "customer_number",
            "first_name",
            "last_name",
            "country",
            "marital_status",
            "gender",
            "birthdate",
            "create_date",
        ]
    ]


def build_dim_products(silver):
    """
    Replica la vista gold.dim_products
    """

    pn = silver["crm_prd_info"]
    pc = silver["erp_px_cat_g1v2"]

    df = pn.merge(pc, left_on="cat_id", right_on="id", how="left")

    # WHERE pn.prd_end_dt IS NULL
    df = df[df["prd_end_dt"].isna()]

    df = df[
        [
            "prd_id",
            "prd_key",
            "prd_nm",
            "cat_id",
            "cat",
            "subcat",
            "maintenance",
            "prd_cost",
            "prd_line",
            "prd_start_dt",
        ]
    ]

    # ROW_NUMBER() OVER (ORDER BY prd_start_dt, prd_key)
    df = df.sort_values(["prd_start_dt", "prd_key"]).reset_index(drop=True)
    df["product_key"] = df.index + 1

    return df.rename(
        columns={
            "prd_id": "product_id",
            "prd_key": "product_number",
            "prd_nm": "product_name",
            "cat_id": "category_id",
            "cat": "category",
            "subcat": "subcategory",
            "prd_cost": "cost",
            "prd_line": "product_line",
            "prd_start_dt": "start_date",
        }
    )[
        [
            "product_key",
            "product_id",
            "product_number",
            "product_name",
            "category_id",
            "category",
            "subcategory",
            "maintenance",
            "cost",
            "product_line",
            "start_date",
        ]
    ]


def build_fact_sales(silver, dim_products, dim_customers):
    """
    Replica la vista gold.fact_sales
    """

    sd = silver["crm_sales_details"]

    # Join contra dimensiones (LEFT JOIN como en SQL)
    df = sd.merge(
        dim_products[["product_key", "product_number"]],
        left_on="sls_prd_key",
        right_on="product_number",
        how="left",
    )

    df = df.merge(
        dim_customers[["customer_key", "customer_id"]],
        left_on="sls_cust_id",
        right_on="customer_id",
        how="left",
    )

    return df[
        [
            "sls_ord_num",
            "product_key",
            "customer_key",
            "sls_order_dt",
            "sls_ship_dt",
            "sls_due_dt",
            "sls_sales",
            "sls_quantity",
            "sls_price",
        ]
    ].rename(
        columns={
            "sls_ord_num": "order_number",
            "sls_order_dt": "order_date",
            "sls_ship_dt": "shipping_date",
            "sls_due_dt": "due_date",
            "sls_sales": "sales_amount",
            "sls_quantity": "quantity",
            "sls_price": "price",
        }
    )


def build_gold(silver):
    dim_customers = build_dim_customers(silver)
    dim_products = build_dim_products(silver)
    fact_sales = build_fact_sales(silver, dim_products, dim_customers)

    return {
        "dim_customers": dim_customers,
        "dim_products": dim_products,
        "fact_sales": fact_sales,
    }
