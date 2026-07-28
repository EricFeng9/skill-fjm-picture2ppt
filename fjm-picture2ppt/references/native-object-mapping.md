# Native Object Mapping

Map each visual element to the simplest editable PowerPoint object that preserves its appearance.

## Mapping Table

| Reference element | PPT representation | Notes |
|---|---|---|
| Plain or gradient panel | Rectangle with solid/gradient fill | Keep border, fill, and position editable |
| Title with multiple colors | Multiple aligned text boxes or rich-text runs | Separate boxes simplify precise color and spacing |
| Axis | Thin rectangle plus triangle arrowhead | More predictable across WPS and PowerPoint than exotic arrow presets |
| Straight relationship | Native line | Set dash, width, color, and flip explicitly |
| Attached relationship | Native connector | Use when endpoints must follow moved shapes |
| Double-headed arrow | Line plus two arrowheads | Verify arrowhead rendering in the target host |
| Table | Native table | Never redraw table text as many unrelated text boxes |
| Data chart | Native chart | Verify data-to-pixel coordinates and labels |
| Icon or simple symbol | Native shape or installed icon library | Preserve recoloring and scaling |
| Photo, map, device render | Independent picture | Crop labels out and add native captions |
| Complex textured illustration | Independent picture | State that internal pixels remain raster |
| Vertical label | Native textbox with OOXML `vert` property | Prefer `vert270` for WPS-compatible rotated text |

## Construction Rules

1. Use the locked canvas dimensions when creating the presentation.
2. Create connectors before endpoint objects when z-order should place lines behind nodes.
3. Create panels before content and bring captions to the foreground.
4. Use semantic object names such as `stage2_panel`, `gnss_to_uav`, and `vehicle_caption`.
5. Remove text-box insets when text must align to measured edges.
6. Keep one-line titles in one line. Widen the box or reduce the host-specific size.
7. Avoid negative-position rotated text boxes when the writer or host changes transforms.
8. Preserve raster aspect ratio and use explicit contain/crop settings.

## Artifact-Tool Pattern

```javascript
const panel = slide.shapes.add({
  geometry: "rect",
  name: "stage1_panel",
  position: { left: 125, top: 448, width: 431, height: 378 },
  fill: "linear(0deg, #F7FBF4 0%, #EAF4DB 100%)",
  line: { style: "solid", fill: "#00184D", width: 2.2 },
});

const title = slide.shapes.add({
  geometry: "textbox",
  name: "stage1_heading",
  position: { left: 250, top: 457, width: 180, height: 30 },
  fill: "none",
  line: { style: "solid", fill: "none", width: 0 },
});
title.text = "STAGE 1";
title.text.style = {
  typeface: "Arial Narrow",
  fontSize: 24,
  bold: true,
  color: "#00184D",
  alignment: "center",
  verticalAlignment: "middle",
  autoFit: "shrinkText",
  insets: { top: 0, right: 0, bottom: 0, left: 0 },
};
```

## Free Line Pattern

Normalize the line bounds and use flip properties when the slope is negative:

```javascript
function addLine(slide, name, x1, y1, x2, y2, line) {
  return slide.shapes.add({
    geometry: "line",
    name,
    position: {
      left: Math.min(x1, x2),
      top: Math.min(y1, y2),
      width: Math.max(1, Math.abs(x2 - x1)),
      height: Math.max(1, Math.abs(y2 - y1)),
      verticalFlip: (x2 - x1) * (y2 - y1) < 0,
    },
    fill: "none",
    line,
  });
}
```

## Editability Boundary

The final slide can be fully editable at the layout level while some picture contents remain raster. A device render extracted from a screenshot can be moved, cropped, resized, and replaced, but its internal components cannot become separate vectors without an explicit redraw or a new source asset.
