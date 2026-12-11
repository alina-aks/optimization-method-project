from bisect import insort

from .model import (
    reorder_point,
    safety_cost,
    safety_cost_derivative,
    service_probability,
)


def minimum_service_stock(product, probabilities, alpha, max_iterations):
    def probability(s):
        r = reorder_point(product, probabilities, s)
        return service_probability(product, probabilities, r)

    if probability(0.0) >= alpha:
        return 0.0

    low, high = 0.0, max(1.0, product["sigma"])
    for _ in range(max_iterations):
        if probability(high) >= alpha:
            break
        high *= 2.0
    else:
        raise RuntimeError("Не удалось определить верхнюю границу страхового запаса")

    for _ in range(max_iterations):
        mid = (low + high) / 2.0
        if probability(mid) < alpha:
            low = mid
        else:
            high = mid
        if high - low <= 1e-6:
            return high
    raise RuntimeError("Не достигнута точность поиска минимального запаса")


def find_safety_stock(product, probabilities, settings):
    alpha = settings["service_level"]
    a = minimum_service_stock(
        product, probabilities, alpha, settings["max_iterations_bisection"]
    )
    lipschitz = max(product["h"], abs(product["h"] - product["p"] * (1.0 - alpha)))

    if safety_cost_derivative(product, probabilities, a) >= 0.0:
        return {
            "s": a,
            "r": reorder_point(product, probabilities, a),
            "cost": safety_cost(product, probabilities, a),
            "s_min": a,
            "lipschitz": lipschitz,
            "iterations": 0,
            "evaluations": 1,
            "history": [{"iteration": 0, "best_s": a, "best_cost": safety_cost(product, probabilities, a), "lower_bound": safety_cost(product, probabilities, a), "gap": 0.0}],
        }

    b = a + max(1.0, 2.0 * product["sigma"])
    for _ in range(settings["max_iterations_bisection"]):
        if safety_cost_derivative(product, probabilities, b) >= 0.0:
            break
        b = a + 2.0 * (b - a)
    else:
        raise RuntimeError("Не найдена правая граница для метода ломаных")

    points = [(a, safety_cost(product, probabilities, a)),
              (b, safety_cost(product, probabilities, b))]
    history = []

    for iteration in range(settings["max_iterations_broken_lines"] + 1):
        best_s, best_cost = min(points, key=lambda x: x[1])
        lower_bound = float("inf")
        next_s = None

        for (x1, f1), (x2, f2) in zip(points[:-1], points[1:]):
            bound = (f1 + f2 - lipschitz * (x2 - x1)) / 2.0
            if bound < lower_bound:
                lower_bound = bound
                next_s = (x1 + x2) / 2.0 + (f1 - f2) / (2.0 * lipschitz)

        gap = max(0.0, best_cost - lower_bound)
        history.append({
            "iteration": iteration,
            "best_s": best_s,
            "best_cost": best_cost,
            "lower_bound": lower_bound,
            "gap": gap,
        })

        if gap <= settings["epsilon_s"]:
            return {
                "s": best_s,
                "r": reorder_point(product, probabilities, best_s),
                "cost": best_cost,
                "s_min": a,
                "lipschitz": lipschitz,
                "iterations": iteration,
                "evaluations": len(points),
                "history": history,
            }
        if iteration == settings["max_iterations_broken_lines"]:
            break
        if not (a < next_s < b):
            raise RuntimeError("Метод ломаных не может выбрать внутреннюю точку")
        if any(abs(x - next_s) < 1e-12 for x, _ in points):
            raise RuntimeError("Метод ломаных остановился из-за точности чисел")
        insort(points, (next_s, safety_cost(product, probabilities, next_s)))

    raise RuntimeError("Метод ломаных: достигнут лимит итераций без нужной точности")
