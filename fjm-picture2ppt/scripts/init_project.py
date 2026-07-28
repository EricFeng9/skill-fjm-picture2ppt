#!/usr/bin/env python3
"""初始化图片转可编辑 PPT 项目，并生成规格锁定文件。"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from PIL import Image


def choose_canvas(width: int, height: int) -> tuple[int, int, str]:
    """根据源图比例选择稳定的像素画布，并保留非标准比例。"""

    ratio = width / height
    if abs(ratio - 16 / 9) <= 0.015:
        return 1600, 900, "16:9"
    if abs(ratio - 4 / 3) <= 0.015:
        return 1200, 900, "4:3"

    # 非标准比例直接归一到 1600 像素宽，避免擅自裁切参考图。
    canvas_width = 1600
    canvas_height = round(canvas_width / ratio)
    return canvas_width, canvas_height, f"{width}:{height}"


def build_spec(
    project_name: str,
    source_name: str,
    source_width: int,
    source_height: int,
    canvas_width: int,
    canvas_height: int,
    ratio_label: str,
    host: str,
) -> dict:
    """构造可被后续分析与生成步骤持续重读的规格锁。"""

    return {
        "version": 2,
        "project": project_name,
        "source": {
            "file": f"sources/{source_name}",
            "width": source_width,
            "height": source_height,
        },
        "canvas": {
            "width": canvas_width,
            "height": canvas_height,
            "ratio": ratio_label,
        },
        "target_host": host,
        "fidelity_goal": "measured-visual-reconstruction",
        "editability_policy": {
            "native": [
                "text",
                "panels",
                "lines",
                "arrows",
                "connectors",
                "tables",
                "charts",
                "simple-diagrams",
            ],
            "independent_raster": ["photos", "renders", "maps", "screenshots"],
            "flattened_full_slide": False,
            "prefer_single_native_object": True,
            "compound_requires_reason": True,
        },
        "pages": [
            {
                "slide": 1,
                "reference": f"sources/{source_name}",
                "palette": [],
                "typography": [],
                "regions": [],
                "objects": [],
                "assets": [],
                "qa": {
                    "rendered": False,
                    "fix_verify_cycles": 0,
                    "host_verified": False,
                },
            }
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_image", type=Path)
    parser.add_argument("project_dir", type=Path)
    parser.add_argument(
        "--host",
        choices=("wps", "powerpoint", "libreoffice", "unknown"),
        default="wps",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.reference_image.expanduser().resolve()
    project = args.project_dir.expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(f"参考图片不存在：{source}")
    if project.exists():
        if not project.is_dir():
            raise NotADirectoryError(f"项目路径已存在且不是目录：{project}")
        if any(project.iterdir()):
            raise FileExistsError(f"项目目录已存在且非空：{project}")

    with Image.open(source) as image:
        source_width, source_height = image.size

    canvas_width, canvas_height, ratio_label = choose_canvas(
        source_width, source_height
    )

    for relative in ("sources", "assets", "src", "renders", "output"):
        (project / relative).mkdir(parents=True, exist_ok=True)

    # 保留输入文件名和字节内容，绝不移动或覆盖用户原始文件。
    copied_source = project / "sources" / source.name
    shutil.copy2(source, copied_source)

    spec = build_spec(
        project.name,
        source.name,
        source_width,
        source_height,
        canvas_width,
        canvas_height,
        ratio_label,
        args.host,
    )
    spec_path = project / "spec_lock.json"
    spec_path.write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "project": str(project),
                "source": str(copied_source),
                "spec_lock": str(spec_path),
                "canvas": [canvas_width, canvas_height],
                "target_host": args.host,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
