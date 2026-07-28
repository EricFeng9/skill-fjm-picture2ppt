# fjm-picture2ppt

把 PPT 截图、PNG/JPG 页面、论文示意图或拍摄的幻灯片，重建为由原生文本框、形状、线条、连接线、表格、图表和独立图片对象组成的可编辑 PPTX。

这个 skill 面向需要高保真复刻的场景，核心方法是：**测量坐标、锁定规格、原生预设图形优先、逐页构建、OOXML 验证、渲染对比、在 WPS/PowerPoint 中实机复核**。

## 能解决什么问题

- 将一张 PPT 截图 1:1 复刻成可编辑 PPTX。
- 将论文流程图、系统架构图、路线图重建为原生 PowerPoint 对象。
- 将复杂页面中的设备、地图、照片拆成独立图片，同时保留文字和连线可编辑。
- 在 WPS Office 或 Microsoft PowerPoint 中验证真实字体度量和兼容性。
- 通过参考图、渲染图和差异图反复修正，而非依赖一次生成。

## 设计原则

```mermaid
flowchart LR
    A["参考图片"] --> B["原始尺寸与对象分析"]
    B --> C["spec_lock.json"]
    C --> D["独立素材裁剪"]
    D --> E["原生 PPT 对象构建"]
    E --> F["渲染与差异比较"]
    F --> G["修正并重新渲染"]
    G --> H["WPS / PowerPoint 实机验证"]
    H --> I["可编辑 PPTX"]
```

- 文字、矩形、渐变、坐标轴、箭头、虚线、表格和图表保持原生可编辑。
- PowerPoint/WPS 已有的箭头、流程图、Chevron、括号、标注、星形等图形必须使用单个原生预设，禁止用基础形状拼接模拟。
- 照片、地图和设备渲染图作为独立图片对象，可移动、裁剪、缩放和替换。
- 默认禁止把整张参考图直接铺成最终背景。
- 每页至少执行一次“渲染、发现问题、修正、重新验证”。
- 针对 WPS 的字体换行和竖排文字进行专门检查。

## 安装

### 使用 Codex skill-installer

```bash
python ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo EricFeng9/skill-fjm-picture2ppt \
  --path fjm-picture2ppt
```

安装后，在新的 Codex 任务中调用：

```text
使用 $fjm-picture2ppt，把这张 PPT 图片 1:1 复刻为可编辑 PPTX，并在 WPS 中验证。
```

### 手动安装

```bash
git clone https://github.com/EricFeng9/skill-fjm-picture2ppt.git
cp -R skill-fjm-picture2ppt/fjm-picture2ppt ~/.codex/skills/
```

## 典型用法

```text
使用 $fjm-picture2ppt，把这张流程图重建为可编辑 PPT，所有文字和箭头必须可编辑。
```

```text
使用 $fjm-picture2ppt，将这 6 张幻灯片截图逐页转换为 PPTX，最终用 WPS 检查排版。
```

```text
使用 $fjm-picture2ppt 复刻这张论文方法图。照片可以保留为图片，模块、标签和连线要使用原生对象。
```

## 工作流

1. 读取参考图真实分辨率并确定 PPT 画布。
2. 分析区域边界、文本、配色、层级、连线和图片素材。
3. 写入 `spec_lock.json`，锁定每个对象的类型和坐标。
4. 使用 JSON 裁剪表提取独立图片素材。
5. 使用 `@oai/artifact-tool`、PptxGenJS 或可信的原生对象接口逐页构建。
6. 解析 PPTX 的 OOXML，验证 `prstGeom`、单对象实现和线条箭头端点。
7. 渲染页面，生成并排差异图与像素指标。
8. 修正坐标、字体盒、裁剪和层级后重新渲染。
9. 使用 Computer Use 在 WPS Office 或 PowerPoint 中做最终复核。

## 内置脚本

### 初始化项目

```bash
python fjm-picture2ppt/scripts/init_project.py reference.png ./work/demo --host wps
```

### 提取独立素材

`asset_map.json`：

```json
{
  "assets": [
    {
      "name": "uav",
      "box": [126, 672, 306, 790],
      "feather": 8,
      "alt": "UAV camera image"
    }
  ]
}
```

```bash
python fjm-picture2ppt/scripts/extract_assets.py \
  --source reference.png \
  --map asset_map.json \
  --output-dir ./work/demo/assets
```

### 比较参考图与渲染图

```bash
python fjm-picture2ppt/scripts/compare_renders.py \
  reference.png rendered.png comparison.png \
  --metrics-out comparison.json
```

### 修复 WPS 原生竖排文字

```bash
python fjm-picture2ppt/scripts/patch_vertical_text.py input.pptx \
  --slide 1 \
  --shape y_axis_label \
  --direction vert270 \
  --output output.pptx
```

### 验证原生预设图形

```bash
python fjm-picture2ppt/scripts/validate_native_objects.py \
  output.pptx spec_lock.json \
  --report-out native-object-report.json
```

验证器会直接读取 PPTX 内部 OOXML。当规格要求 `leftRightArrow` 等原生预设时，实际文件必须包含对应的 `<a:prstGeom>`；用矩形、三角形或分组拼出的替代品会导致验证失败。

## 依赖

- Python 3.10+
- Pillow
- Codex 的 `presentations` 和 `computer-use` skill，推荐使用
- WPS Office 或 Microsoft PowerPoint，用于最终实机验证
- `@oai/artifact-tool` 或 PptxGenJS，用于生成原生 PPTX 对象

安装脚本依赖：

```bash
pip install -r requirements.txt
```

## 可编辑边界

页面可以在布局层保持完整可编辑，但参考图片中的照片和设备渲染图仍然属于位图。它们可以独立移动、裁剪、缩放和替换；若需要把设备内部结构也拆成矢量对象，需要额外的人工重绘或更高质量源文件。

## 项目结构

```text
.
├── README.md
├── requirements.txt
└── fjm-picture2ppt/
    ├── SKILL.md
    ├── agents/openai.yaml
    ├── scripts/
    │   ├── init_project.py
    │   ├── extract_assets.py
    │   ├── compare_renders.py
    │   ├── patch_vertical_text.py
    │   └── validate_native_objects.py
    └── references/
        ├── spec-lock.md
        ├── native-object-mapping.md
        └── quality-assurance.md
```

## 与通用 PPT 生成流程的区别

`fjm-picture2ppt` 专注于已有图片的精确逆向重建。它吸收了 `ppt-master` 的串行执行、规格锁定、逐页生成、质量门禁和导出后迭代机制，并将执行对象改为原生 PPT 元素，降低 SVG 转换造成的排版漂移。

## 隐私

所有脚本默认只处理本地文件，不会上传参考图片、裁剪素材或生成的 PPTX。是否使用联网图片搜索或生成服务，由用户明确决定。
