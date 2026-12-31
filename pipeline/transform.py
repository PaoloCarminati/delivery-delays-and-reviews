"""Steps 2 and 4 - Transform: run the SQL files that build the silver and gold layers."""
from pipeline.settings import SQL


def run_sql(con, name):
    con.execute((SQL / name).read_text(encoding="utf-8"))


def build_silver(con):
    run_sql(con, "silver.sql")


def build_gold(con):
    run_sql(con, "gold.sql")
    run_sql(con, "answers.sql")
