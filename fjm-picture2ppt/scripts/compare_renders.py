#!/usr/bin/env python3
"""生成参考图、PPT 渲染图和增强差异图，并输出像素指标。"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageOps, ImageStat


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("rendered", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metrics-out", type=Path)
    parser.add_argument(
        "--normalize-size",
        action="store_true",
        help="将渲染图缩放到参考图尺寸；默认尺寸不一致时直接报错",
    )
    parser.add_argument("--difference-gain", type=float, default=2.5)
    return parser.parse_args()


def build_metrics(reference: Image.Image, rendered: Image.Image) -> dict:
    """计算可用于迭代比较的 MAE、RMSE 和非零像素比例。"""

    difference = ImageChops.difference(reference, rendered)
    stat = ImageStat.Stat(difference)
    mae = sum(stat.mean) / len(stat.mean)
    rmse = math.sqrt(sum(value * value for value in stat.rms) / len(stat.rms))

    grayscale = difference.convert("L")
    histogram = grayscale.histogram()
    total = reference.width * reference.height
    changed_ratio = 1 - histogram[0] / total

    return {
        "width": reference.width,
        "height": reference.height,
        "mae_0_255": round(mae, 4),
        "rmse_0_255": round(rmse, 4),
        "changed_pixel_ratio": round(changed_ratio, 6),
    }


def main() -> None:
    args = parse_args()
    reference = Image.open(args.reference).convert("RGB")
    rendered = Image.open(args.rendered).convert("RGB")

    if reference.size != rendered.size:
        if not args.normalize_size:
            raise ValueError(
                f"图片尺寸不一致：参考图 {reference.size}，渲染图 {rendered.size}"
            )
        rendered = rendered.resize(reference.size, Image.Resampling.LANCZOS)

    raw_difference = ImageChops.difference(reference, rendered)
    visible_difference = ImageEnhance.Contrast(raw_difference).enhance(
        args.difference_gain
    )

    border = 12
    panels = [
        ImageOps.expand(image, border=border, fill="white")
        for image in (reference, rendered, visible_difference)
    ]
    comparison = Image.new(
        "RGB",
        (sum(panel.width for panel in panels), max(panel.height for panel in panels)),
        "white",
    )
    x = 0
    for panel in panels:
        comparison.paste(panel, (x, 0))
        x += panel.width

    args.output.parent.mkdir(parents=True, exist_ok=True)
    comparison.save(args.output)

    metrics = build_metrics(reference, rendered)
    metrics["reference"] = str(args.reference)
    metrics["rendered"] = str(args.rendered)
    metrics["comparison"] = str(args.output)

    if args.metrics_out:
        args.metrics_out.write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
