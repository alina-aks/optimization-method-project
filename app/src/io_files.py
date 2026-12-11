import json
import math
from pathlib import Path


PRODUCT_FIELDS = ("mu", "sigma", "K", "h", "p", "c", "v")
REQUIRED_SETTINGS = (
    "warehouse_capacity", "budget", "service_level", "days_per_year",
    "epsilon_s", "epsilon_L", "max_iterations_broken_lines", "max_iterations_bisection",
)


def positive_number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} должен быть положительным числом")


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Корень входного JSON должен быть объектом")
    products = data.get("products")
    if not isinstance(products, list) or len(products) != 3:
        raise ValueError("Поле products должно содержать три товара")
    names = set()
    for index, product in enumerate(products, start=1):
        if not isinstance(product, dict):
            raise ValueError(f"Товар {index} должен быть объектом")
        name = product.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"Товар {index}: укажите уникальное непустое name")
        names.add(name)
        for key in PRODUCT_FIELDS:
            positive_number(product.get(key), f"Товар {name}: {key}")

    probabilities = data.get("lead_time_probabilities")
    if not isinstance(probabilities, dict) or set(probabilities) != {"2", "3", "4"}:
        raise ValueError("lead_time_probabilities: нужны ключи '2', '3', '4'")
    if any(type(w) not in (int, float) or not math.isfinite(w) or w < 0 for w in probabilities.values()):
        raise ValueError("Вероятности сроков поставки должны быть числами от 0 до 1")
    if abs(sum(probabilities.values()) - 1.0) > 1e-9:
        raise ValueError("Сумма вероятностей сроков поставки должна быть равна 1")

    for key in REQUIRED_SETTINGS:
        if key not in data:
            raise ValueError(f"Отсутствует параметр {key}")
    for key in ("warehouse_capacity", "budget", "days_per_year", "epsilon_s", "epsilon_L"):
        positive_number(data[key], key)
    alpha = data["service_level"]
    if type(alpha) not in (int, float) or not math.isfinite(alpha) or not (0 < alpha < 1):
        raise ValueError("service_level должен быть числом между 0 и 1")
    for key in ("max_iterations_broken_lines", "max_iterations_bisection"):
        if type(data[key]) is not int or data[key] <= 0:
            raise ValueError(f"{key} должен быть положительным целым числом")
    return data


def read_input(path):
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as e:
        raise ValueError(f"Не найден входной файл: {path}") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"Ошибка формата JSON (строка {e.lineno}): {e.msg}") from e
    return validate(data)


def write_output(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
