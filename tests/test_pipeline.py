"""Small tests on invented data: no download is needed. Run with: python -m unittest"""
import unittest

import duckdb

from pipeline.quality import QualityError, check_rules, enforce
from pipeline.settings import load_rules
from pipeline.transform import build_gold, build_silver

RULES = load_rules()


class PipelineTest(unittest.TestCase):
    def setUp(self):
        """1,000 invented orders, promised on 10 January and delivered on time."""
        self.con = duckdb.connect()
        self.con.execute("""
            CREATE TABLE bronze_orders AS
            SELECT 'order' || n AS order_id, 'customer' || n AS customer_id, 'delivered' AS order_status,
                   TIMESTAMP '2018-01-01 10:00' AS order_purchase_timestamp,
                   TIMESTAMP '2018-01-03 10:00' AS order_delivered_carrier_date,
                   TIMESTAMP '2018-01-08 10:00' AS order_delivered_customer_date,
                   TIMESTAMP '2018-01-10 00:00' AS order_estimated_delivery_date
            FROM range(1000) AS t(n);
            CREATE TABLE bronze_customers AS
            SELECT customer_id, 'sp' AS customer_state FROM bronze_orders;
            CREATE TABLE bronze_order_reviews AS
            SELECT 'review_' || order_id AS review_id, order_id, 5 AS review_score,
                   TIMESTAMP '2018-01-09' AS review_creation_date,
                   TIMESTAMP '2018-01-10' AS review_answer_timestamp
            FROM bronze_orders;
        """)

    def tearDown(self):
        self.con.close()

    def check(self):
        build_silver(self.con)
        report = check_rules(self.con, RULES)
        enforce(report)
        return {row[0]: row[-1] for row in report}

    def test_good_data_passes(self):
        self.assertEqual(set(self.check().values()), {"passed"})

    def test_missing_customer_stops_the_pipeline(self):
        self.con.execute("DELETE FROM bronze_customers WHERE customer_id = 'customer1'")
        with self.assertRaisesRegex(QualityError, "Every order has a customer: 1"):
            self.check()

    def test_impossible_score_stops_the_pipeline(self):
        self.con.execute("UPDATE bronze_order_reviews SET review_score = 6 WHERE order_id = 'order1'")
        with self.assertRaisesRegex(QualityError, "between 1 and 5: 1"):
            self.check()

    def test_empty_file_stops_the_pipeline(self):
        self.con.execute("DELETE FROM bronze_order_reviews")
        with self.assertRaises(QualityError):
            self.check()

    def test_known_problem_is_accepted_within_the_limit(self):
        self.con.execute("UPDATE bronze_orders SET order_delivered_customer_date = NULL WHERE order_id = 'order1'")
        self.assertEqual(self.check()["Delivered orders have a delivery date"], "accepted")

    def test_known_problem_above_the_limit_stops_the_pipeline(self):
        self.con.execute("""UPDATE bronze_orders SET order_delivered_customer_date = NULL
                            WHERE order_id IN ('order1', 'order2')""")
        with self.assertRaisesRegex(QualityError, "Delivered orders have a delivery date: 2"):
            self.check()

    def test_only_the_latest_review_is_kept(self):
        self.con.execute("""INSERT INTO bronze_order_reviews VALUES
                            ('new', 'order1', 1, '2018-01-09', '2018-01-20')""")
        build_silver(self.con)
        scores = self.con.execute("SELECT review_score FROM reviews WHERE order_id = 'order1'").fetchall()
        self.assertEqual(scores, [(1,)])

    def test_delay_groups(self):
        """Delivered on the promised day is on time; one day after is late."""
        for order, day in [("order1", 10), ("order2", 11), ("order3", 13), ("order4", 14), ("order5", 17), ("order6", 18)]:
            self.con.execute(f"""UPDATE bronze_orders SET order_delivered_customer_date = '2018-01-{day} 20:00'
                                 WHERE order_id = '{order}'""")
        build_silver(self.con)
        build_gold(self.con)
        groups = self.con.execute("""SELECT delay_id FROM fact_deliveries
                                     WHERE order_id BETWEEN 'order1' AND 'order6' AND length(order_id) = 6
                                     ORDER BY order_id""").fetchall()
        self.assertEqual([group for group, in groups], [1, 2, 2, 3, 3, 4])


if __name__ == "__main__":
    unittest.main()
