import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description="Построение графиков примера")
    parser.add_argument("--input", default="data/result.json")
    parser.add_argument("--output-dir", default="../docs/diagrams")
    args = parser.parse_args()

    report = json.loads(Path(args.input).read_text(encoding="utf-8"))
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"

    fig, ax = plt.subplots(figsize=(8, 4.7))
    for row in report["journal"]["broken_lines"]:
        history = row["history"]
        x = [step["iteration"] for step in history]
        gaps = [max(step["gap"], 1e-8) for step in history]
        ax.semilogy(x, gaps, label=row["name"], linewidth=1.6)
    ax.axhline(0.01, linestyle="--", linewidth=1.1, color="gray", label="Точность 0,01")
    ax.set(title="Сходимость метода ломаных", xlabel="Итерация", ylabel="Разница оценок затрат, руб./год")
    ax.grid(True, alpha=0.2)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(output / "example_convergence.png", dpi=180)
    plt.close(fig)

    rows = report["result"]["products"]
    names = [row["name"] for row in rows]
    input_path = Path(args.input).with_name("example.json")
    inputs = json.loads(input_path.read_text(encoding="utf-8"))
    volumes = [p["v"] for p in inputs["products"]]
    batch_places = [row["Q"] * v for row, v in zip(rows, volumes)]
    safety_places = [row["s"] * v for row, v in zip(rows, volumes)]
    fig, ax = plt.subplots(figsize=(8, 4.7))
    ax.bar(names, batch_places, label="Партии")
    ax.bar(names, safety_places, bottom=batch_places, label="Страховой запас")
    for i, (q, s) in enumerate(zip(batch_places, safety_places)):
        ax.text(i, q + s + 6, f"{q + s:.1f}", ha="center", fontsize=10)
    ax.set_ylim(0, max(q + s for q, s in zip(batch_places, safety_places)) * 1.14)
    ax.set(title="Распределение складских мест между товарами", ylabel="Занято мест")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0))
    ax.grid(axis="y", alpha=0.2)
    fig.text(0.5, 0.01, f"Всего занято {report['result']['warehouse_used']:.2f} из {report['result']['warehouse_capacity']:.0f} мест", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(output / "example_warehouse.png", dpi=180)
    plt.close(fig)
    print("Графики сохранены в", output)


if __name__ == "__main__":
    main()
