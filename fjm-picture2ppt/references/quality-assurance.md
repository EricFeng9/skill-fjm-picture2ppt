# Quality Assurance

Release only after programmatic rendering and target-host inspection both pass.

## Render Loop

1. Render the page at the locked canvas size.
2. Generate a comparison sheet and metrics with `compare_renders.py`.
3. Inspect the full-size reference and render individually.
4. List every observed mismatch before editing.
5. Fix the highest-cause mismatch in source/specification.
6. Re-render the affected page.
7. Repeat until a full pass finds no new material issue.

Metrics help compare iterations; they do not define success. Anti-aliasing, font rendering, and extracted raster assets can keep pixel differences high even when geometry is correct.

## Inspection Order

### Geometry

- Canvas ratio and crop.
- Major panel edges and shared baselines.
- Object centers, widths, heights, and gaps.
- Connector endpoints and line slopes.
- Z-order and unwanted occlusion.

### Typography

- Exact text and punctuation.
- One-line versus wrapped text.
- Font substitution and host-specific metrics.
- Alignment, line spacing, and internal margins.
- Clipping or text overflow.

### Raster Assets

- Crop includes the complete subject.
- Native captions are excluded from the raster crop.
- Feathered edges do not erase pale subject details.
- Picture frames do not expose seams or reference-panel borders.
- Resolution is sufficient at final size.

## WPS Office Verification

Open the final PPTX in WPS Office with Computer Use and inspect the actual slide canvas.

Common differences:

- WPS may wrap Arial/Arial Narrow text earlier than the programmatic renderer.
- Vertical text works reliably when the textbox uses OOXML `vert="vert270"`.
- Some dash patterns and gradients are visually close but not pixel-identical.
- Font substitution changes title width and baseline.

At minimum, select or inspect one native text box, one shape, one line, and one picture. Confirm that the slide is not a single full-page image.

## Release Gate

- All reference text is present and readable.
- No unintended overlap or clipping remains.
- One-line titles stay on one line in the target host.
- Panels and axes align to the measured grid.
- Raster subjects remain independent picture objects.
- At least one fix-and-verify cycle is recorded.
- Every slide has been inspected at full size.
- The target host opens the PPTX without repair warnings.
