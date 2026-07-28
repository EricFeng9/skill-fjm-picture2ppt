# Specification Lock

`spec_lock.json` is the execution contract for reconstruction. Complete the current page before writing slide code, and re-read it before every generation or revision pass.

## Required Fields

```json
{
  "version": 2,
  "project": "example",
  "source": {
    "file": "sources/reference.png",
    "width": 1672,
    "height": 941
  },
  "canvas": {
    "width": 1600,
    "height": 900,
    "ratio": "16:9"
  },
  "target_host": "wps",
  "fidelity_goal": "measured-visual-reconstruction",
  "editability_policy": {
    "native": ["text", "panels", "lines", "arrows", "connectors"],
    "independent_raster": ["device-renders", "maps"],
    "flattened_full_slide": false,
    "prefer_single_native_object": true,
    "compound_requires_reason": true
  },
  "pages": [
    {
      "slide": 1,
      "reference": "sources/reference.png",
      "palette": [
        { "name": "navy", "hex": "#00184D" },
        { "name": "accent-red", "hex": "#C00000" }
      ],
      "typography": [
        {
          "role": "title",
          "typeface": "Arial Narrow",
          "size_px": 52,
          "weight": 700
        }
      ],
      "regions": [
        {
          "name": "stage_1_panel",
          "box": [125, 448, 431, 378],
          "z": 10
        }
      ],
      "objects": [
        {
          "name": "stage_1_heading",
          "kind": "textbox",
          "semantic_type": "heading",
          "representation": "native-textbox",
          "compound_allowed": false,
          "box": [250, 457, 180, 30],
          "text": "STAGE 1",
          "z": 30
        },
        {
          "name": "positioning_arrow",
          "kind": "shape",
          "semantic_type": "filled-double-headed-arrow",
          "representation": "native-preset",
          "native_geometry": "leftRightArrow",
          "compound_allowed": false,
          "box": [420, 760, 410, 34],
          "z": 20
        },
        {
          "name": "data_link",
          "kind": "connector",
          "semantic_type": "double-headed-line",
          "representation": "native-line",
          "compound_allowed": false,
          "required_line_ends": ["head", "tail"],
          "box": [610, 320, 230, 1],
          "z": 15
        }
      ],
      "assets": [
        {
          "name": "uav",
          "source_box": [126, 672, 306, 790],
          "slide_box": [126, 662, 174, 134],
          "alt": "UAV camera image"
        }
      ],
      "qa": {
        "rendered": false,
        "fix_verify_cycles": 0,
        "host_verified": false
      }
    }
  ]
}
```

## Coordinate Rules

- Express source crop boxes as `[left, top, right, bottom]` in original-image pixels.
- Express slide boxes as `[left, top, width, height]` in locked canvas pixels.
- Use a single source-to-canvas scale for all objects.
- Record deliberate deviations from the reference, such as host-font compensation.
- Give every generated object a unique semantic name.
- Set `representation` for every editable object. Supported values are `native-preset`, `native-line`, `native-textbox`, `native-table`, `native-chart`, `native-freeform`, `independent-raster`, and `compound`.
- Set a specific normalized `semantic_type`. Use `left-arrow`, `right-arrow`, `up-arrow`, `down-arrow`, `filled-double-headed-arrow`, `horizontal-double-headed-arrow`, `vertical-double-headed-arrow`, `bent-arrow`, `uturn-arrow`, `chevron`, `rounded-rectangle`, `hexagon`, `octagon`, `cloud`, `left-brace`, `right-brace`, `brace-pair`, or the matching `flowchart-*` value when applicable. The validator reserves these names for their native OOXML presets.
- Set `native_geometry` whenever `representation` is `native-preset`.
- Set `compound_allowed` explicitly. Keep it `false` unless no single native preset, line, freeform, or picture can reproduce the element.
- Set `required_line_ends` to `head`, `tail`, or both for arrowed lines and connectors.
- Name approved compound parts `<name>__part_<n>` and record a non-empty `compound_reason`.

## Locking Rules

- Do not invent colors, fonts, or images after the page is locked.
- Do not leave an editable object's representation unresolved.
- Do not approve a compound when a semantic equivalent exists in the OOXML preset geometry catalog.
- Do not use a group to conceal multiple primitives that simulate one native preset.
- Update the specification first when QA requires a geometry or typography change.
- Increment `fix_verify_cycles` after a corrected page is re-rendered and inspected.
- Set `host_verified` only after inspecting the slide in WPS Office or PowerPoint.
