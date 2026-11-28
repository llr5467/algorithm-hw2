"""Measure separate-chaining lookup costs and compare them with theory."""

import csv
import random
from dataclasses import dataclass
from pathlib import Path

from src.hash_table import HashTable

CAPACITY = 4093
LOAD_FACTORS = tuple(step / 4 for step in range(1, 17))
FAILED_QUERY_COUNT = 10_000
RANDOM_SEED = 20261128
EXPERIMENTS_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Measurement:
    target_load_factor: float
    load_factor: float
    entries: int
    successful_measured: float
    successful_theoretical: float
    failed_measured: float
    failed_theoretical: float


def _random_url(generator: random.Random) -> str:
    return f"https://example.com/{generator.getrandbits(128):032x}"


def measure(
    target_load_factor: float,
    generator: random.Random,
    failed_query_count: int = FAILED_QUERY_COUNT,
) -> Measurement:
    table = HashTable(initial_capacity=CAPACITY, max_load=None)
    target_entries = round(target_load_factor * CAPACITY)
    urls: list[str] = []

    while len(urls) < target_entries:
        url = _random_url(generator)
        if table.get(url) is None:
            table.set(url, "destination")
            urls.append(url)

    successful_probes = 0
    for url in urls:
        value, probes = table.get_with_probes(url)
        if value != "destination":
            raise RuntimeError(f"inserted URL was not found: {url}")
        successful_probes += probes

    failed_probes = 0
    for _ in range(failed_query_count):
        while True:
            url = _random_url(generator)
            value, probes = table.get_with_probes(url)
            if value is None:
                failed_probes += probes
                break

    load_factor = len(urls) / CAPACITY
    return Measurement(
        target_load_factor=target_load_factor,
        load_factor=load_factor,
        entries=len(urls),
        successful_measured=successful_probes / len(urls),
        successful_theoretical=1 + load_factor / 2,
        failed_measured=failed_probes / failed_query_count,
        failed_theoretical=load_factor,
    )


def _write_csv(measurements: list[Measurement]) -> Path:
    output_path = EXPERIMENTS_DIR / "results.csv"
    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file, lineterminator="\n")
        writer.writerow(
            (
                "target_load_factor",
                "load_factor",
                "entries",
                "capacity",
                "successful_measured",
                "successful_theoretical",
                "failed_measured",
                "failed_theoretical",
            )
        )
        for result in measurements:
            writer.writerow(
                (
                    f"{result.target_load_factor:.2f}",
                    f"{result.load_factor:.6f}",
                    result.entries,
                    CAPACITY,
                    f"{result.successful_measured:.6f}",
                    f"{result.successful_theoretical:.6f}",
                    f"{result.failed_measured:.6f}",
                    f"{result.failed_theoretical:.6f}",
                )
            )
    return output_path


def _write_svg(measurements: list[Measurement]) -> Path:
    output_path = EXPERIMENTS_DIR / "results.svg"
    width, height = 960, 600
    left, top, plot_width, plot_height = 90, 55, 610, 440
    right = left + plot_width
    bottom = top + plot_height
    x_min, x_max = 0.0, 4.0
    y_min, y_max = 0.0, 5.0

    def x_position(value: float) -> float:
        return left + (value - x_min) / (x_max - x_min) * plot_width

    def y_position(value: float) -> float:
        return bottom - (value - y_min) / (y_max - y_min) * plot_height

    series = (
        ("Successful measured", "successful_measured", "#1769aa", "solid"),
        ("Successful theory: 1 + alpha/2", "successful_theoretical", "#1769aa", "dashed"),
        ("Failed measured", "failed_measured", "#d1495b", "solid"),
        ("Failed theory: alpha", "failed_theoretical", "#d1495b", "dashed"),
    )

    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>text{font-family:Arial,sans-serif;fill:#222}.grid{stroke:#ddd;stroke-width:1}.axis{stroke:#333;stroke-width:1.5}.measured{stroke-width:2.5;fill:none}.theory{stroke-width:2;fill:none;stroke-dasharray:7 5}</style>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="480" y="28" text-anchor="middle" font-size="20">Separate-chaining lookup probes</text>',
    ]

    for tick in range(6):
        y = y_position(float(tick))
        svg_lines.append(
            f'<line class="grid" x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}"/>'
        )
        svg_lines.append(
            f'<text x="{left - 14}" y="{y + 5:.2f}" text-anchor="end" font-size="13">{tick}</text>'
        )

    for tick in range(9):
        value = tick * 0.5
        x = x_position(value)
        svg_lines.append(
            f'<line class="grid" x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{bottom}"/>'
        )
        svg_lines.append(
            f'<text x="{x:.2f}" y="{bottom + 23}" text-anchor="middle" font-size="13">{value:.1f}</text>'
        )

    svg_lines.extend(
        (
            f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{bottom}"/>',
            f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/>',
            f'<text x="{left + plot_width / 2}" y="{height - 28}" text-anchor="middle" font-size="15">Load factor alpha</text>',
            f'<text x="24" y="{top + plot_height / 2}" text-anchor="middle" font-size="15" transform="rotate(-90 24 {top + plot_height / 2})">Average nodes compared</text>',
        )
    )

    for label, attribute, color, line_type in series:
        point_values = [
            (x_position(result.load_factor), y_position(getattr(result, attribute)))
            for result in measurements
        ]
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in point_values)
        css_class = "measured" if line_type == "solid" else "theory"
        svg_lines.append(
            f'<polyline class="{css_class}" stroke="{color}" points="{points}"/>'
        )
        if line_type == "solid":
            for x, y in point_values:
                svg_lines.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="{color}"/>'
                )

    legend_x, legend_y = 725, 185
    for index, (label, _, color, line_type) in enumerate(series):
        y = legend_y + index * 36
        dash = ' stroke-dasharray="7 5"' if line_type == "dashed" else ""
        svg_lines.append(
            f'<line x1="{legend_x}" y1="{y}" x2="{legend_x + 34}" y2="{y}" stroke="{color}" stroke-width="2.5"{dash}/>'
        )
        svg_lines.append(
            f'<text x="{legend_x + 44}" y="{y + 5}" font-size="12">{label}</text>'
        )

    svg_lines.extend(
        (
            f'<text x="{legend_x}" y="{legend_y + 165}" font-size="12">Capacity: {CAPACITY}</text>',
            f'<text x="{legend_x}" y="{legend_y + 185}" font-size="12">Failed queries per load: {FAILED_QUERY_COUNT}</text>',
            "</svg>",
        )
    )
    output_path.write_text("\n".join(svg_lines) + "\n", encoding="utf-8")
    return output_path


def _print_table(measurements: list[Measurement]) -> None:
    headers = ("alpha", "n", "success measured", "success theory", "fail measured", "fail theory")
    rows = [
        (
            f"{result.load_factor:.3f}",
            str(result.entries),
            f"{result.successful_measured:.3f}",
            f"{result.successful_theoretical:.3f}",
            f"{result.failed_measured:.3f}",
            f"{result.failed_theoretical:.3f}",
        )
        for result in measurements
    ]
    widths = [
        max(len(header), *(len(row[index]) for row in rows))
        for index, header in enumerate(headers)
    ]
    print(" | ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(" | ".join(value.rjust(widths[index]) for index, value in enumerate(row)))


def main() -> None:
    generator = random.Random(RANDOM_SEED)
    measurements = [
        measure(load_factor, generator) for load_factor in LOAD_FACTORS
    ]
    _print_table(measurements)
    print(f"\nCSV: {_write_csv(measurements)}")
    print(f"SVG: {_write_svg(measurements)}")


if __name__ == "__main__":
    main()
