import math

from .model import batch_cost


def quantities(products, days_per_year, lam, beta):
    return [
        math.sqrt(product["K"] * days_per_year * product["mu"] /
                  (product["h"] / 2.0 + lam * product["v"] + beta * product["c"]))
        for product in products
    ]


def used_resources(products, q):
    warehouse = sum(p["v"] * value for p, value in zip(products, q))
    budget = sum(p["c"] * value for p, value in zip(products, q))
    return warehouse, budget


def find_order_quantities(products, stocks, settings):
    days = settings["days_per_year"]
    capacity = settings["warehouse_capacity"] - sum(
        p["v"] * s for p, s in zip(products, stocks)
    )
    budget_limit = settings["budget"]
    eps = settings["epsilon_L"]
    max_iterations = settings["max_iterations_bisection"]

    if capacity <= 0.0:
        raise ValueError("Для положительных партий не осталось места на складе")

    history = []
    total_iterations = 0

    def record(stage, lam, beta):
        q = quantities(products, days, lam, beta)
        warehouse, budget = used_resources(products, q)
        history.append({
            "stage": stage,
            "lambda": lam,
            "beta": beta,
            "Q": q,
            "warehouse_for_batches": warehouse,
            "budget_used": budget,
            "batch_cost": batch_cost(products, q, days),
        })
        return q, warehouse, budget

    def bisect_multiplier(kind, fixed, stage):
        nonlocal total_iterations
        target = capacity if kind == "warehouse" else budget_limit

        def evaluate(value):
            lam = value if kind == "warehouse" else fixed
            beta = fixed if kind == "warehouse" else value
            q, w, b = record(stage, lam, beta)
            return (w if kind == "warehouse" else b), q

        used, q = evaluate(0.0)
        if used <= target:
            return 0.0, q

        lo, hi = 0.0, 1.0
        for _ in range(max_iterations):
            used, _ = evaluate(hi)
            total_iterations += 1
            if used <= target:
                break
            hi *= 2.0
        else:
            raise RuntimeError("Не удалось подобрать интервал для множителя Лагранжа")

        for _ in range(max_iterations):
            mid = (lo + hi) / 2.0
            used, _ = evaluate(mid)
            total_iterations += 1
            if used > target:
                lo = mid
            else:
                hi = mid
            used_hi, q_hi = evaluate(hi)
            if 0.0 <= target - used_hi <= eps * target:
                return hi, q_hi
            if mid == lo == hi:
                break
        raise RuntimeError("Метод Лагранжа: не достигнута точность двоичного поиска")

    q, warehouse, budget = record("без ограничений", 0.0, 0.0)
    if warehouse <= capacity and budget <= budget_limit:
        return {
            "Q": q, "lambda": 0.0, "beta": 0.0,
            "case": "ограничения неактивны", "iterations": total_iterations,
            "history": history,
        }

    if warehouse > capacity:
        lam, q = bisect_multiplier("warehouse", 0.0, "только склад")
        _, budget = used_resources(products, q)
        if budget <= budget_limit:
            return {
                "Q": q, "lambda": lam, "beta": 0.0,
                "case": "активен склад", "iterations": total_iterations,
                "history": history,
            }

    if used_resources(products, quantities(products, days, 0.0, 0.0))[1] > budget_limit:
        beta_bound, q = bisect_multiplier("budget", 0.0, "только бюджет")
        warehouse, _ = used_resources(products, q)
        if warehouse <= capacity:
            return {
                "Q": q, "lambda": 0.0, "beta": beta_bound,
                "case": "активен бюджет", "iterations": total_iterations,
                "history": history,
            }
    else:
        raise RuntimeError("Не найдена допустимая комбинация активных ограничений")

    lo, hi = 0.0, beta_bound
    for _ in range(max_iterations):
        mid = (lo + hi) / 2.0
        lam, q = bisect_multiplier("warehouse", mid, "оба ограничения: склад")
        warehouse, budget = used_resources(products, q)
        total_iterations += 1
        if budget > budget_limit:
            lo = mid
        else:
            hi = mid
        lam_hi, q_hi = bisect_multiplier("warehouse", hi, "оба ограничения: уточнение")
        warehouse_hi, budget_hi = used_resources(products, q_hi)
        if (
            0 <= capacity - warehouse_hi <= eps * capacity
            and 0 <= budget_limit - budget_hi <= eps * budget_limit
        ):
            return {
                "Q": q_hi, "lambda": lam_hi, "beta": hi,
                "case": "активны склад и бюджет", "iterations": total_iterations,
                "history": history,
            }
        if lo == hi:
            break
    raise RuntimeError("Метод Лагранжа: не удалось учесть склад и бюджет одновременно")
