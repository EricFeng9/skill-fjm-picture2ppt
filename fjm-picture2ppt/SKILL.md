---
name: fjm-picture2ppt
description: Recreate slide screenshots, presentation images, diagrams, posters, PNG/JPG references, or photographed slides as native editable PPTX files. Use when Codex is asked to convert a picture into PowerPoint, 1:1 reproduce a slide image, make a screenshot editable, rebuild a figure with editable text/shapes/lines/images, or verify the result in WPS Office or Microsoft PowerPoint. Preserve visual fidelity through coordinate measurement, specification locking, sequential native-object construction, render comparison, and host-application QA.
---

# FJM Picture to Editable PPT

Convert each reference image into a PPTX composed of native text boxes, shapes, lines, connectors, tables, charts, and independent picture objects. Treat visual reconstruction as a measured engineering task.

## Global Discipline

1. Execute the pipeline in order. Do not generate slide objects before the page specification is locked.
2. Build pages sequentially. Finish construction and QA for the current page before starting the next page.
3. Re-read the current page entry in `spec_lock.json` before every construction or revision pass.
4. Keep text, panels, lines, arrows, tables, charts, and simple diagrams native and editable.
5. Use one native PowerPoint/WPS preset shape whenever OOXML provides the same semantic geometry. Do not simulate an available preset with multiple rectangles, circles, triangles, lines, freeforms, or groups.
6. Allow a compound shape only after checking the native preset catalog and recording why no equivalent preset can reproduce the reference. Never use compound construction as a convenience fallback.
7. Keep photographic or rendered subjects as independent picture objects. State this editability boundary explicitly.
8. Do not place the complete reference image as the delivered slide background unless the user explicitly requests a flattened slide.
9. Do not silently replace unsupported native objects with a raster or SVG. Expose the limitation and choose the direct supported representation.
10. Complete at least one render, diagnose, fix, and re-render cycle before delivery.
11. Verify the final PPTX in the user's target host. Prefer WPS Office when PowerPoint is unavailable or unactivated.
12. Match the user's language. Write generated code with detailed Chinese comments when the user communicates in Chinese.

## Tool Routing

- Prefer the installed `presentations` skill and `@oai/artifact-tool` for native PPTX construction and rendering.
- Use PptxGenJS when `@oai/artifact-tool` is unavailable and the environment supports it. State the selected route before implementation.
- Use Computer Use for final WPS Office or PowerPoint inspection and small host-specific adjustments.
- Use Office.js or a trusted live PowerPoint/WPS bridge when one is already installed and requested.
- Use the bundled Python scripts with the environment required by local `AGENTS.md` instructions. Otherwise use the active project environment.

## Pipeline

### Step 1: Confirm The Reconstruction Contract

Proceed without blocking when the reference, output format, and target host are clear. Ask only when an answer materially changes the result:

- Canvas ratio is ambiguous or the screenshot is visibly cropped.
- The user expects photographic subjects to become editable vectors.
- Exact visual fidelity conflicts with an explicit brand/template requirement.
- The target host is unknown and host-specific behavior affects layout.

Lock four decisions: canvas, fidelity target, editability boundary, and target host.

### Step 2: Initialize A Project

Run:

```bash
python scripts/init_project.py <reference-image> <project-dir> --host wps
```

The script creates `sources/`, `assets/`, `src/`, `renders/`, `output/`, and a starter `spec_lock.json`. Preserve the original input file.

### Step 3: Analyze The Reference

Read the reference at original resolution. Record:

- Canvas dimensions and aspect ratio.
- Major region bounds and z-order.
- Text content, alignment, line breaks, color, weight, and approximate font metrics.
- Native-object candidates: rectangles, gradients, lines, arrows, connectors, tables, charts, and icons.
- Raster-only candidates: photos, device renders, maps, screenshots, and textured artwork.
- Repeated alignment lines, equal gaps, baselines, and shared edges.

For every editable visual element, resolve the implementation in this order:

1. One OOXML preset geometry or one native connector/line with built-in arrowheads.
2. One native freeform only when no preset geometry matches.
3. One independent picture only for genuine raster content.
4. A compound construction only when the first three representations cannot preserve the required appearance.

Write the complete page model to `spec_lock.json`, including `representation`, `native_geometry`, `compound_allowed`, and any required line ends. Use [references/spec-lock.md](references/spec-lock.md) for the contract. Do not start slide construction while an editable object's representation remains unresolved.

### Step 4: Extract Independent Raster Assets

Create `asset_map.json` with source-pixel crop boxes, then run:

```bash
python scripts/extract_assets.py \
  --source <reference-image> \
  --map <asset-map.json> \
  --output-dir <project-dir>/assets
```

Use feathering only to blend unavoidable screenshot backgrounds. Do not crop labels into device assets when the label can remain native text.

### Step 5: Construct Native Objects

Read [references/native-object-mapping.md](references/native-object-mapping.md). Use one coordinate system for analysis, authoring, and rendering.

Before creating each object, resolve the requested semantic type against the backend's native shape enumeration. Treat OOXML `preset geometry` as the common PowerPoint/WPS source of truth. Use the exact preset through the selected writer, or patch the resulting OOXML when the writer lacks a direct enum. Do not replace a known preset with visually similar primitives.

Construction order:

1. Background and full-width bands.
2. Panels and major containers.
3. Lines, connectors, and arrows.
4. Independent picture objects.
5. Text boxes and labels.
6. Foreground annotations and captions.

Name every object semantically. Keep source code beside the project so post-export revisions remain reproducible.

### Step 6: Handle Host Compatibility

Use standard OOXML properties for host-sensitive text orientation and geometry. For WPS-compatible vertical text, run:

```bash
python scripts/patch_vertical_text.py input.pptx \
  --slide 1 \
  --shape y_axis_label \
  --direction vert270 \
  --output output.pptx
```

Do not use negative-position rotated text boxes when the writer corrupts downstream object transforms.

### Step 7: Render And Compare

Before visual comparison, validate native object choices:

```bash
python scripts/validate_native_objects.py \
  output.pptx spec_lock.json \
  --report-out native-object-report.json
```

Stop and rebuild when validation reports a missing preset, a mismatched geometry, split shape parts, or missing line arrowheads.

Render every slide at the locked canvas size. Compare it with the reference:

```bash
python scripts/compare_renders.py \
  reference.png rendered.png comparison.png \
  --metrics-out comparison.json
```

Inspect the reference, render, and enhanced difference image. Fix geometry first, typography second, and image crops third. Read [references/quality-assurance.md](references/quality-assurance.md).

### Step 8: Verify In WPS Or PowerPoint

Open the final file in the target host with Computer Use. Inspect the real application screenshot at fit-to-window and, when needed, 100% zoom.

Check:

- Unexpected wrapping caused by host font metrics.
- Text clipping, missing glyphs, and substituted fonts.
- Broken gradients, dashed lines, transparency, image crops, and z-order.
- Native editability by selecting representative text, shape, line, and picture objects.
- Preset-shape identity: selecting a known arrow, callout, flowchart symbol, brace, star, or chevron must select one native object with native adjustment handles.

Apply small host-specific corrections. For structural changes, update the source and regenerate.

### Step 9: Deliver

Return the final PPTX and a concise editability statement. Mention any element that remains raster. Do not deliver scratch renders or internal specifications unless requested.

## Post-Export Revisions

When the user requests a specific change, update the named object in the source or live object model, regenerate, and re-verify the affected page. When feedback is visual but vague, reopen the host application, capture the current slide, identify the mismatch, and then edit.

## Resources

- [references/spec-lock.md](references/spec-lock.md): page specification contract and example.
- [references/native-object-mapping.md](references/native-object-mapping.md): visual-to-PPT object mapping and construction patterns.
- [references/quality-assurance.md](references/quality-assurance.md): render comparison, host verification, and release gates.
- `scripts/init_project.py`: deterministic project initialization.
- `scripts/extract_assets.py`: configuration-driven asset cropping and feathering.
- `scripts/compare_renders.py`: visual comparison sheet and pixel metrics.
- `scripts/patch_vertical_text.py`: WPS/PowerPoint native vertical-text OOXML patch.
- `scripts/validate_native_objects.py`: fail-fast OOXML validation for preset geometry, single-object construction, and line arrowheads.
