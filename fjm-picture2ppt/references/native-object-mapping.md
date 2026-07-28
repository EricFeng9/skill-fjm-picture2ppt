# Native Object Mapping

Map each visual element to the single native PowerPoint/WPS object that preserves its semantics and appearance. Use OOXML preset geometry as the cross-host source of truth.

## Mandatory Decision Order

1. Search the selected backend's shape enum for the semantic object.
2. Map the backend enum to one OOXML `<a:prstGeom prst="...">` preset.
3. Use one native line or connector with built-in `headEnd` and `tailEnd` when the object is fundamentally a line.
4. Use one native freeform only when no preset geometry matches.
5. Use a compound construction only when no single native object can reproduce the required geometry. Set `compound_allowed: true` and record `compound_reason` in `spec_lock.json` before construction.

Fail the page specification when a known preset is represented by multiple primitives. Visual similarity does not override native-object identity.

## Mapping Table

| Reference element | PPT representation | Notes |
|---|---|---|
| Plain or gradient panel | Rectangle with solid/gradient fill | Keep border, fill, and position editable |
| Title with multiple colors | Multiple aligned text boxes or rich-text runs | Separate boxes simplify precise color and spacing |
| Filled axis arrow | `rightArrow`, `leftArrow`, `upArrow`, or `downArrow` | Use one preset shape and adjust its native handles |
| Line axis with arrowhead | One native line with `headEnd` or `tailEnd` | Do not add a separate triangle |
| Straight relationship | Native line | Set dash, width, color, and flip explicitly |
| Attached relationship | Native connector | Use when endpoints must follow moved shapes |
| Filled double-headed arrow | `leftRightArrow`, `upDownArrow`, or `quadArrow` | Use one preset shape |
| Double-headed line | One native line with both `headEnd` and `tailEnd` | Do not add separate arrowhead shapes |
| Chevron | `chevron` | Do not combine a rectangle and triangle |
| Rounded rectangle | `roundRect` | Do not overlay circles and rectangles |
| Hexagon or octagon | `hexagon` or `octagon` | Preserve native adjustment handles |
| Braces and brackets | `leftBrace`, `rightBrace`, `bracePair`, or bracket presets | Do not assemble from arcs and lines |
| Callout | Matching `wedge*Callout`, `borderCallout*`, or `accentCallout*` preset | Keep pointer adjustment native |
| Flowchart symbol | Matching `flowChart*` preset | Decision, data, document, terminator, delay, and storage symbols must stay native |
| Star, banner, ribbon, arc | Matching OOXML preset | Search the preset catalog before using freeform paths |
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
9. Give a semantic object exactly one shape name. If an approved compound is unavoidable, name parts `<semantic-name>__part_<n>` so validation can detect them.
10. Do not use groups to hide a compound implementation of a known preset.
11. Prefer native adjustment handles over reconstructing the same geometry from coordinates.

## Native Preset Examples

Use these semantic mappings as defaults, then verify the backend's exact enum spelling:

| Semantic request | OOXML `prst` value |
|---|---|
| left/right/up/down arrow | `leftArrow`, `rightArrow`, `upArrow`, `downArrow` |
| horizontal/vertical double arrow | `leftRightArrow`, `upDownArrow` |
| bent or U-turn arrow | `bentArrow`, `uturnArrow` |
| curved arrow | `curvedLeftArrow`, `curvedRightArrow`, `curvedUpArrow`, `curvedDownArrow` |
| circular arrow | `circularArrow`, `leftCircularArrow` |
| chevron | `chevron` |
| rounded rectangle | `roundRect` |
| diamond | `diamond` |
| cloud | `cloud` |
| decision flowchart | `flowChartDecision` |
| process flowchart | `flowChartProcess` |
| terminator flowchart | `flowChartTerminator` |

When the authoring library lacks a named constant but OOXML supports the preset, use the library's raw preset-geometry interface or patch the emitted `<a:prstGeom>` value. Do not downgrade to primitives because of an incomplete wrapper API.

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

## Native Line Pattern

Normalize the line bounds, use flip properties when the slope is negative, and put arrowheads on the same line object:

```javascript
function addLine(slide, name, x1, y1, x2, y2, line, arrowEnds = {}) {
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
    line: {
      ...line,
      headEnd: arrowEnds.head,
      tailEnd: arrowEnds.tail,
    },
  });
}
```

## Editability Boundary

The final slide can be fully editable at the layout level while some picture contents remain raster. A device render extracted from a screenshot can be moved, cropped, resized, and replaced, but its internal components cannot become separate vectors without an explicit redraw or a new source asset.
