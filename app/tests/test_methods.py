import copy
import json
import math
import unittest
from pathlib import Path

from src.broken_lines import find_safety_stock
from src.io_files import validate
from src.lagrange import find_order_quantities
from src.model import service_probability
from src.solver import solve


DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "example.json").read_text(encoding="utf-8"))


class TestInventory(unittest.TestCase):
    def test_service_probability_manual_example(self):
        values = [81, 54, 37]
        expected = [0.9674, 0.9602, 0.9735]
        for product, r, value in zip(DATA["products"], values, expected):
            self.assertAlmostEqual(
                service_probability(product, DATA["lead_time_probabilities"], r),
                value, delta=0.002,
            )

    def test_broken_lines_service_and_optimum(self):
        p = DATA["products"][0]
        result = find_safety_stock(p, DATA["lead_time_probabilities"], DATA)
        self.assertGreaterEqual(service_probability(p, DATA["lead_time_probabilities"], result["r"]), 0.95)
        self.assertLessEqual(result["cost"], result["history"][0]["best_cost"] + 1e-6)
        self.assertLessEqual(result["history"][-1]["gap"], DATA["epsilon_s"])

    def test_lagrange_known_unconstrained_answer(self):
        data = copy.deepcopy(DATA)
        data["warehouse_capacity"] = 1_000_000
        data["budget"] = 100_000_000
        rows = find_order_quantities(data["products"], [0, 0, 0], data)
        self.assertEqual(rows["case"], "ограничения неактивны")
        for p, q in zip(data["products"], rows["Q"]):
            answer = math.sqrt(2 * p["K"] * data["days_per_year"] * p["mu"] / p["h"])
            self.assertAlmostEqual(q, answer, places=7)

    def test_complete_plan_is_feasible(self):
        report = solve(DATA)
        self.assertTrue(report["constraints"]["ok"])
        self.assertLessEqual(report["result"]["warehouse_used"], DATA["warehouse_capacity"])
        self.assertLessEqual(report["result"]["budget_used"], DATA["budget"])
        self.assertEqual(len(report["result"]["products"]), 3)

    def test_incorrect_probabilities_rejected(self):
        data = copy.deepcopy(DATA)
        data["lead_time_probabilities"]["4"] = 0.40
        with self.assertRaisesRegex(ValueError, "Сумма вероятностей"):
            validate(data)


if __name__ == "__main__":
    unittest.main()
