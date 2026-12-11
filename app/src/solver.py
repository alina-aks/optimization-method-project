from time import perf_counter

from .broken_lines import find_safety_stock
from .lagrange import find_order_quantities
from .model import (
    batch_cost,
    check_constraints,
    expected_shortage,
    reorder_point,
    safety_cost,
)


def solve(data):
    started = perf_counter()
    products = data["products"]
    probabilities = data["lead_time_probabilities"]

    safety_results = [find_safety_stock(p, probabilities, data) for p in products]
    stocks = [row["s"] for row in safety_results]

    lagrange_result = find_order_quantities(products, stocks, data)
    quantities = lagrange_result["Q"]

    validation = check_constraints(products, quantities, stocks, probabilities, data)
    if not validation["ok"]:
        failed = [name for name, ok in validation["checks"].items() if not ok]
        raise RuntimeError("Получено недопустимое решение: " + ", ".join(failed))

    rows = []
    for product, quantity, stock, probability in zip(
        products, quantities, stocks, validation["service_probabilities"]
    ):
        r = reorder_point(product, probabilities, stock)
        ordering_cost = product["K"] * data["days_per_year"] * product["mu"] / quantity
        ordinary_storage_cost = product["h"] * quantity / 2.0
        safety_storage_cost = product["h"] * stock
        shortage = expected_shortage(product, probabilities, r)
        deficit_cost = product["p"] * shortage
        rows.append({
            "name": product["name"],
            "Q": quantity,
            "s": stock,
            "r": r,
            "service_probability": probability,
            "expected_shortage": shortage,
            "costs": {
                "orders": ordering_cost,
                "ordinary_storage": ordinary_storage_cost,
                "safety_storage": safety_storage_cost,
                "shortage_loss": deficit_cost,
                "total": ordering_cost + ordinary_storage_cost + safety_storage_cost + deficit_cost,
            },
        })

    total_cost = sum(row["costs"]["total"] for row in rows)
    return {
        "result": {
            "products": rows,
            "total_cost": total_cost,
            "batch_cost": batch_cost(products, quantities, data["days_per_year"]),
            "safety_cost": sum(safety_cost(p, probabilities, s) for p, s in zip(products, stocks)),
            "warehouse_used": validation["warehouse_used"],
            "warehouse_capacity": validation["warehouse_limit"],
            "budget_used": validation["budget_used"],
            "budget_limit": validation["budget_limit"],
        },
        "constraints": validation,
        "journal": {
            "broken_lines": [
                {
                    "name": product["name"],
                    **row,
                }
                for product, row in zip(products, safety_results)
            ],
            "lagrange": lagrange_result,
            "iterations_total": sum(row["iterations"] for row in safety_results)
                                 + lagrange_result["iterations"],
            "elapsed_seconds": perf_counter() - started,
        },
    }
