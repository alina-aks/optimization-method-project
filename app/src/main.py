import argparse
import sys

from .io_files import read_input, write_output
from .solver import solve


def main():
    parser = argparse.ArgumentParser(description="Оптимизация партий заказа и страховых запасов")
    parser.add_argument("--input", "-i", required=True, help="Путь к исходному JSON")
    parser.add_argument("--output", "-o", required=True, help="Путь к результату JSON")
    args = parser.parse_args()

    try:
        data = read_input(args.input)
        report = solve(data)
        write_output(args.output, report)
    except (ValueError, RuntimeError, OSError, OverflowError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1

    print("Расчёт завершён.")
    for row in report["result"]["products"]:
        print(f"{row['name']}: партия Q={row['Q']:.2f}, запас s={row['s']:.2f}, "
              f"точка перезаказа r={row['r']:.2f}")
    print(f"Затраты: {report['result']['total_cost']:.2f} руб./год")
    print(f"Проверка ограничений: {'пройдена' if report['constraints']['ok'] else 'не пройдена'}")
    print(f"Результат и журнал: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
