import math


def average_lead_time(probabilities):
    return sum(int(days) * weight for days, weight in probabilities.items())


def normal_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def normal_tail(z):
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def service_probability(product, probabilities, reorder_point):
    answer = 0.0
    for days_text, weight in probabilities.items():
        days = int(days_text)
        z = (reorder_point - days * product["mu"]) / (product["sigma"] * math.sqrt(days))
        answer += weight * normal_cdf(z)
    return answer


def expected_shortage(product, probabilities, reorder_point):
    answer = 0.0
    for days_text, weight in probabilities.items():
        days = int(days_text)
        mean = days * product["mu"]
        std = product["sigma"] * math.sqrt(days)
        z = (reorder_point - mean) / std
        density = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
        shortage = std * density + (mean - reorder_point) * normal_tail(z)
        answer += weight * max(0.0, shortage)
    return answer


def reorder_point(product, probabilities, safety_stock):
    return product["mu"] * average_lead_time(probabilities) + safety_stock


def safety_cost(product, probabilities, safety_stock):
    r = reorder_point(product, probabilities, safety_stock)
    return product["h"] * safety_stock + product["p"] * expected_shortage(product, probabilities, r)


def safety_cost_derivative(product, probabilities, safety_stock):
    r = reorder_point(product, probabilities, safety_stock)
    return product["h"] - product["p"] * (1.0 - service_probability(product, probabilities, r))


def batch_cost(products, quantities, days_per_year):
    return sum(
        product["K"] * days_per_year * product["mu"] / quantity
        + product["h"] * quantity / 2.0
        for product, quantity in zip(products, quantities)
    )


def check_constraints(products, quantities, stocks, probabilities, settings):
    warehouse_used = sum(p["v"] * (q + s) for p, q, s in zip(products, quantities, stocks))
    budget_used = sum(p["c"] * q for p, q in zip(products, quantities))
    service = [
        service_probability(p, probabilities, reorder_point(p, probabilities, s))
        for p, s in zip(products, stocks)
    ]
    tol = 1e-8
    checks = {
        "positive_quantities": all(q > 0 for q in quantities),
        "nonnegative_stocks": all(s >= 0 for s in stocks),
        "warehouse": warehouse_used <= settings["warehouse_capacity"] + tol,
        "budget": budget_used <= settings["budget"] + tol,
        "service_level": all(p + 1e-12 >= settings["service_level"] for p in service),
    }
    return {
        "ok": all(checks.values()),
        "checks": checks,
        "warehouse_used": warehouse_used,
        "warehouse_limit": settings["warehouse_capacity"],
        "budget_used": budget_used,
        "budget_limit": settings["budget"],
        "service_probabilities": service,
    }
