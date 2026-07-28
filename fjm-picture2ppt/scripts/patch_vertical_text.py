#!/usr/bin/env python3
"""把指定 PPTX 文本框设置为 WPS/PowerPoint 可编辑的原生竖排文字。"""

from __future__ import annotations

import argparse
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


PML_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
DML_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"p": PML_NS, "a": DML_NS}
ET.register_namespace("p", PML_NS)
ET.register_namespace("a", DML_NS)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--slide", type=int, required=True)
    parser.add_argument("--shape", required=True)
    parser.add_argument(
        "--direction",
        choices=("vert", "vert270", "eaVert", "mongolianVert", "wordArtVert"),
        default="vert270",
    )
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def patch_slide(xml_bytes: bytes, shape_name: str, direction: str) -> bytes:
    """在单页 XML 中精确查找具名文本框，并设置标准 OOXML 文字方向。"""

    root = ET.fromstring(xml_bytes)
    matches = []
    for shape in root.findall(".//p:sp", NS):
        properties = shape.find("p:nvSpPr/p:cNvPr", NS)
        if properties is not None and properties.get("name") == shape_name:
            matches.append(shape)

    if len(matches) != 1:
        raise RuntimeError(
            f"预期找到 1 个形状 {shape_name!r}，实际找到 {len(matches)} 个"
        )

    body_properties = matches[0].find("p:txBody/a:bodyPr", NS)
    if body_properties is None:
        raise RuntimeError(f"形状 {shape_name!r} 不包含可编辑文本体")

    body_properties.set("vert", direction)
    body_properties.set("lIns", "0")
    body_properties.set("rIns", "0")
    body_properties.set("tIns", "0")
    body_properties.set("bIns", "0")
    body_properties.set("wrap", "square")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main() -> None:
    args = parse_args()
    input_path = args.input.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    slide_entry = f"ppt/slides/slide{args.slide}.xml"

    if input_path == output_path:
        raise ValueError("输入和输出必须使用不同路径，避免损坏源文件")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(input_path, "r") as source_archive:
        if slide_entry not in source_archive.namelist():
            raise FileNotFoundError(f"PPTX 中不存在第 {args.slide} 页")
        patched_xml = patch_slide(
            source_archive.read(slide_entry), args.shape, args.direction
        )

        # 先在输出目录创建临时 PPTX，完整写入后再原子替换目标文件。
        with tempfile.NamedTemporaryFile(
            prefix="picture2ppt_", suffix=".pptx", dir=output_path.parent, delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

        with ZipFile(temporary_path, "w", compression=ZIP_DEFLATED) as target_archive:
            for item in source_archive.infolist():
                payload = (
                    patched_xml
                    if item.filename == slide_entry
                    else source_archive.read(item.filename)
                )
                target_archive.writestr(item, payload)

    shutil.move(temporary_path, output_path)
    print(output_path)


if __name__ == "__main__":
    main()
