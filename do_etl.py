from connection import get_engine
from etl.bronze import load_bronze_tables
from etl.silver import build_silver
from etl.gold import build_gold

engine = get_engine()

# 1. Leer Bronze
bronze = load_bronze_tables(engine)

# 2. Transformar a Silver
silver = build_silver(bronze)

# 3. Persistir Silver
for name, df in silver.items():
    df.to_sql(name, engine, schema="silver", if_exists="replace", index=False)

# 4. Transformar a Gold
gold = build_gold(silver)

# 5. Persistir Gold
for name, df in gold.items():
    df.to_sql(name, engine, schema="gold", if_exists="replace", index=False)
