"""Run the whole pipeline: load -> silver -> quality checks -> gold -> report."""
import logging

import duckdb

from pipeline.load import load_bronze
from pipeline.quality import check_rules, enforce
from pipeline.report import build_report, save_csv
from pipeline.settings import BRONZE, DATABASE, RESULTS, load_rules
from pipeline.transform import build_gold, build_silver

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")


def main():
    BRONZE.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DATABASE)) as con:
        logging.info("1/5 Load: %s original files", load_bronze(con))

        build_silver(con)
        logging.info("2/5 Silver: clean tables ready")

        report = check_rules(con, load_rules())
        header = ["rule", "level", "problems", "problems_pct", "accepted_pct", "result"]
        save_csv(RESULTS / "quality_report.csv", header, report)
        enforce(report)
        accepted = sum(row[-1] == "accepted" for row in report)
        logging.info("3/5 Quality: %s rules, %s with known and accepted problems", len(report), accepted)

        build_gold(con)
        rows = con.execute("SELECT count(*) FROM fact_deliveries").fetchone()[0]
        logging.info("4/5 Gold: %s deliveries", f"{rows:,}")

        build_report(con)
        logging.info("5/5 Report: files saved in results/, images/ and data/power_bi/")


if __name__ == "__main__":
    main()
