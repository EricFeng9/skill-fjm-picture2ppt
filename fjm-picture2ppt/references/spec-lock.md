# Specification Lock

`spec_lock.json` is the execution contract for reconstruction. Complete the current page before writing slide code, and re-read it before every generation or revision pass.

## Required Fields

```json
{
  "version": 1,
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
    "flattened_full_slide": false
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
          "box": [250, 457, 180, 30],
          "text": "STAGE 1",
          "z": 30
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

## Locking Rules

- Do not invent colors, fonts, or images after the page is locked.
- Update the specification first when QA requires a geometry or typography change.
- Increment `fix_verify_cycles` after a corrected page is re-rendered and inspected.
- Set `host_verified` only after inspecting the slide in WPS Office or PowerPoint.
