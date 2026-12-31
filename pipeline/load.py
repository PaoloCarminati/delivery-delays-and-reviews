"""Step 1 - Load: copy the original files into the database, without changes."""
from pipeline.settings import BRONZE

SOURCES = ["orders", "order_reviews", "customers"]


def load_bronze(con):
    for name in SOURCES:
        path = BRONZE / f"olist_{name}_dataset.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path.name} not found in data/bronze: see 'How to run it' in the README")
        # quote and escape: some reviews contain commas, quotes and line breaks
        con.execute(
            f"CREATE OR REPLACE TABLE bronze_{name} AS "
            """SELECT * FROM read_csv(?, header = true, quote = '"', escape = '"')""",
            [path.as_posix()],
        )
    return len(SOURCES)
