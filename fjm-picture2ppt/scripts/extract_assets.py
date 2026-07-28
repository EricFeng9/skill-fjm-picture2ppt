#!/usr/bin/env python3
"""根据 JSON 裁剪表提取独立图片素材，并输出可追踪清单。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def feather_edges(image: Image.Image, feather: int) -> Image.Image:
    """只羽化裁剪边缘，保留主体内部透明度和像素细节。"""

    rgba = image.convert("RGBA")
    if feather <= 0:
        return rgba

    if feather * 2 >= min(rgba.size):
        raise ValueError(f"羽化宽度 {feather} 对素材尺寸 {rgba.size} 过大")

    mask = Image.new("L", rgba.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rectangle(
        (feather, feather, rgba.width - feather - 1, rgba.height - feather - 1),
        fill=255,
    )
    mask = mask.filter(ImageFilter.GaussianBlur(radius=max(2, feather / 2)))
    rgba.putalpha(ImageChops.multiply(rgba.getchannel("A"), mask))
    return rgba


def validate_box(box: list[int], width: int, height: int, name: str) -> None:
    """验证裁剪框完整位于源图内部，直接暴露错误坐标。"""

    if len(box) != 4:
        raise ValueError(f"素材 {name} 的 box 必须包含 4 个整数")
    left, top, right, bottom = box
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise ValueError(
            f"素材 {name} 的裁剪框 {box} 超出源图范围 {width}x{height}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--map", required=True, dest="map_path", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_path = args.source.expanduser().resolve()
    map_path = args.map_path.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()

    asset_map = json.loads(map_path.read_text(encoding="utf-8"))
    assets = asset_map.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("裁剪表必须包含非空 assets 数组")

    output_dir.mkdir(parents=True, exist_ok=True)
    source = Image.open(source_path).convert("RGBA")
    manifest = {"source": str(source_path), "assets": []}
    used_names: set[str] = set()

    for item in assets:
        name = item["name"]
        if name in used_names:
            raise ValueError(f"素材名称重复：{name}")
        used_names.add(name)

        box = item["box"]
        validate_box(box, source.width, source.height, name)
        feather = int(item.get("feather", 0))

        cropped = source.crop(tuple(box))
        processed = feather_edges(cropped, feather)
        output_path = output_dir / f"{name}.png"
        processed.save(output_path)

        manifest["assets"].append(
            {
                "name": name,
                "file": output_path.name,
                "box": box,
                "feather": feather,
                "size": list(processed.size),
                "alt": item.get("alt", name.replace("_", " ")),
            }
        )

    manifest_path = output_dir / "asset_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
