#!/usr/bin/env python3
"""依据 spec_lock.json 验证 PPTX 是否真正使用单个原生 PowerPoint/WPS 对象。"""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile


PML_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
DML_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"p": PML_NS, "a": DML_NS}

# 对常见、语义明确的 Office 内置图形建立强制映射。只要规格使用这些
# semantic_type，就不能通过填写 compound_reason 绕过原生预设要求。
KNOWN_SEMANTIC_GEOMETRIES = {
    "left-arrow": {"leftArrow"},
    "right-arrow": {"rightArrow"},
    "up-arrow": {"upArrow"},
    "down-arrow": {"downArrow"},
    "filled-double-headed-arrow": {"leftRightArrow", "upDownArrow", "quadArrow"},
    "horizontal-double-headed-arrow": {"leftRightArrow"},
    "vertical-double-headed-arrow": {"upDownArrow"},
    "bent-arrow": {"bentArrow"},
    "uturn-arrow": {"uturnArrow"},
    "chevron": {"chevron"},
    "rounded-rectangle": {"roundRect"},
    "hexagon": {"hexagon"},
    "octagon": {"octagon"},
    "cloud": {"cloud"},
    "left-brace": {"leftBrace"},
    "right-brace": {"rightBrace"},
    "brace-pair": {"bracePair"},
    "flowchart-decision": {"flowChartDecision"},
    "flowchart-process": {"flowChartProcess"},
    "flowchart-terminator": {"flowChartTerminator"},
    "flowchart-document": {"flowChartDocument"},
    "flowchart-data": {"flowChartInputOutput"},
    "flowchart-delay": {"flowChartDelay"},
}


@dataclass(frozen=True)
class NativeObject:
    """保存从单页 OOXML 中提取的对象类型、名称和原生几何信息。"""

    name: str
    object_type: str
    geometry: str | None
    has_text_body: bool
    line_ends: frozenset[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("spec_lock", type=Path)
    parser.add_argument("--report-out", type=Path)
    return parser.parse_args()


def get_name(element: ET.Element, object_type: str) -> str:
    """按照不同 PPT 对象类型读取不可视属性中的语义名称。"""

    name_paths = {
        "shape": "p:nvSpPr/p:cNvPr",
        "connector": "p:nvCxnSpPr/p:cNvPr",
        "picture": "p:nvPicPr/p:cNvPr",
        "graphic-frame": "p:nvGraphicFramePr/p:cNvPr",
        "group": "p:nvGrpSpPr/p:cNvPr",
    }
    properties = element.find(name_paths[object_type], NS)
    if properties is None:
        return ""
    return properties.get("name", "")


def get_geometry(element: ET.Element) -> str | None:
    """读取单个形状的 OOXML 预设几何；自由形状返回 custGeom。"""

    preset = element.find("p:spPr/a:prstGeom", NS)
    if preset is not None:
        return preset.get("prst")
    if element.find("p:spPr/a:custGeom", NS) is not None:
        return "custGeom"
    return None


def get_line_ends(element: ET.Element) -> frozenset[str]:
    """识别同一条线对象内部配置的首端和尾端箭头。"""

    ends: set[str] = set()
    line = element.find("p:spPr/a:ln", NS)
    if line is None:
        return frozenset()

    head = line.find("a:headEnd", NS)
    if head is not None and head.get("type", "none") != "none":
        ends.add("head")

    tail = line.find("a:tailEnd", NS)
    if tail is not None and tail.get("type", "none") != "none":
        ends.add("tail")
    return frozenset(ends)


def collect_slide_objects(xml_bytes: bytes) -> list[NativeObject]:
    """收集页面及组内对象，确保无法通过分组隐藏拼接实现。"""

    root = ET.fromstring(xml_bytes)
    objects: list[NativeObject] = []

    for tag, object_type in (
        ("p:sp", "shape"),
        ("p:cxnSp", "connector"),
        ("p:pic", "picture"),
        ("p:graphicFrame", "graphic-frame"),
        ("p:grpSp", "group"),
    ):
        for element in root.findall(f".//{tag}", NS):
            objects.append(
                NativeObject(
                    name=get_name(element, object_type),
                    object_type=object_type,
                    geometry=get_geometry(element),
                    has_text_body=element.find("p:txBody", NS) is not None,
                    line_ends=get_line_ends(element),
                )
            )
    return objects


def exact_matches(objects: list[NativeObject], name: str) -> list[NativeObject]:
    """按规格锁定的语义名称精确查找对象。"""

    return [item for item in objects if item.name == name]


def compound_parts(objects: list[NativeObject], name: str) -> list[NativeObject]:
    """查找遵循 `<name>__part_<n>` 命名约定的拼接部件。"""

    prefix = f"{name}__part_"
    return [item for item in objects if item.name.startswith(prefix)]


def require_single_object(
    specification: dict,
    objects: list[NativeObject],
    errors: list[str],
) -> NativeObject | None:
    """要求一个语义对象在 PPTX 中严格对应一个实际对象。"""

    name = specification["name"]
    matches = exact_matches(objects, name)
    parts = compound_parts(objects, name)

    if len(matches) != 1:
        errors.append(f"{name}: 预期 1 个同名对象，实际找到 {len(matches)} 个")
    if parts:
        part_names = ", ".join(item.name for item in parts)
        errors.append(f"{name}: 禁止拼接，但发现部件 {part_names}")
    return matches[0] if len(matches) == 1 else None


def validate_object(
    specification: dict,
    objects: list[NativeObject],
    errors: list[str],
) -> None:
    """根据锁定的表示类型验证几何、对象数量和箭头端点。"""

    name = specification.get("name")
    if not isinstance(name, str) or not name:
        errors.append("页面对象缺少非空 name")
        return

    representation = specification.get("representation")
    if not isinstance(representation, str) or not representation:
        errors.append(f"{name}: 缺少 representation，无法验证原生对象选择")
        return

    compound_allowed = specification.get("compound_allowed")
    if not isinstance(compound_allowed, bool):
        errors.append(f"{name}: compound_allowed 必须显式设置为布尔值")
        return

    semantic_type = specification.get("semantic_type")
    if not isinstance(semantic_type, str) or not semantic_type:
        errors.append(f"{name}: 缺少非空 semantic_type")
        return

    known_geometries = KNOWN_SEMANTIC_GEOMETRIES.get(semantic_type)

    if representation == "compound":
        reason = specification.get("compound_reason")
        parts = compound_parts(objects, name)
        if known_geometries:
            errors.append(
                f"{name}: semantic_type={semantic_type} 已有原生预设 "
                f"{sorted(known_geometries)}，禁止使用 compound"
            )
        if not compound_allowed:
            errors.append(f"{name}: representation 为 compound，但 compound_allowed 为 false")
        if not isinstance(reason, str) or not reason.strip():
            errors.append(f"{name}: compound 必须记录非空 compound_reason")
        if len(parts) < 2:
            errors.append(f"{name}: compound 至少需要两个按规范命名的部件")
        return

    if compound_allowed:
        errors.append(f"{name}: 非 compound 表示不得设置 compound_allowed=true")

    native_object = require_single_object(specification, objects, errors)
    if native_object is None:
        return

    if representation == "native-preset":
        expected_geometry = specification.get("native_geometry")
        if not isinstance(expected_geometry, str) or not expected_geometry:
            errors.append(f"{name}: native-preset 缺少 native_geometry")
        elif native_object.object_type != "shape":
            errors.append(
                f"{name}: native-preset 应为 shape，实际为 {native_object.object_type}"
            )
        elif native_object.geometry != expected_geometry:
            errors.append(
                f"{name}: 预期 prstGeom={expected_geometry}，实际为 {native_object.geometry}"
            )
        if known_geometries and expected_geometry not in known_geometries:
            errors.append(
                f"{name}: semantic_type={semantic_type} 只允许原生预设 "
                f"{sorted(known_geometries)}，规格却使用 {expected_geometry}"
            )

    elif representation == "native-line":
        if native_object.object_type not in {"shape", "connector"}:
            errors.append(
                f"{name}: native-line 应为 shape 或 connector，实际为 {native_object.object_type}"
            )
        required_ends = specification.get("required_line_ends", [])
        if not isinstance(required_ends, list) or any(
            end not in {"head", "tail"} for end in required_ends
        ):
            errors.append(f"{name}: required_line_ends 只能包含 head 和 tail")
        else:
            missing_ends = set(required_ends) - set(native_object.line_ends)
            if missing_ends:
                errors.append(
                    f"{name}: 同一线对象缺少箭头端点 {sorted(missing_ends)}"
                )

    elif representation == "native-textbox":
        if native_object.object_type != "shape" or not native_object.has_text_body:
            errors.append(f"{name}: native-textbox 必须是包含 txBody 的单个 shape")

    elif representation == "native-freeform":
        if native_object.object_type != "shape" or native_object.geometry != "custGeom":
            errors.append(f"{name}: native-freeform 必须使用单个 a:custGeom shape")

    elif representation == "independent-raster":
        if native_object.object_type != "picture":
            errors.append(f"{name}: independent-raster 必须是单个 picture 对象")

    elif representation in {"native-table", "native-chart"}:
        if native_object.object_type != "graphic-frame":
            errors.append(f"{name}: {representation} 必须是单个 graphic-frame 对象")

    else:
        errors.append(f"{name}: 不支持的 representation={representation}")


def validate_archive(pptx_path: Path, specification: dict) -> dict:
    """逐页读取 PPTX，并返回机器可读的完整验证报告。"""

    errors: list[str] = []
    checked_objects = 0
    policy = specification.get("editability_policy", {})
    if policy and policy.get("prefer_single_native_object") is not True:
        errors.append("editability_policy.prefer_single_native_object 必须为 true")
    if policy and policy.get("compound_requires_reason") is not True:
        errors.append("editability_policy.compound_requires_reason 必须为 true")
    pages = specification.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("spec_lock.json 必须包含非空 pages 数组")

    with ZipFile(pptx_path, "r") as archive:
        archive_entries = set(archive.namelist())
        for page in pages:
            slide_number = page.get("slide")
            slide_entry = f"ppt/slides/slide{slide_number}.xml"
            if slide_entry not in archive_entries:
                errors.append(f"第 {slide_number} 页在 PPTX 中不存在")
                continue

            objects = collect_slide_objects(archive.read(slide_entry))
            page_objects = page.get("objects")
            if not isinstance(page_objects, list):
                errors.append(f"第 {slide_number} 页 objects 必须是数组")
                continue

            for object_specification in page_objects:
                if not isinstance(object_specification, dict):
                    errors.append(f"第 {slide_number} 页包含非对象规格")
                    continue
                checked_objects += 1
                validate_object(object_specification, objects, errors)

    return {
        "valid": not errors,
        "pptx": str(pptx_path),
        "spec_lock": str(specification.get("project", "")),
        "checked_objects": checked_objects,
        "errors": errors,
    }


def main() -> None:
    args = parse_args()
    pptx_path = args.pptx.expanduser().resolve()
    spec_path = args.spec_lock.expanduser().resolve()

    if not pptx_path.is_file():
        raise FileNotFoundError(f"PPTX 不存在：{pptx_path}")
    if not spec_path.is_file():
        raise FileNotFoundError(f"规格锁不存在：{spec_path}")

    specification = json.loads(spec_path.read_text(encoding="utf-8"))
    report = validate_archive(pptx_path, specification)
    report_text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"

    if args.report_out:
        report_path = args.report_out.expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report_text, encoding="utf-8")

    print(report_text, end="")
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
