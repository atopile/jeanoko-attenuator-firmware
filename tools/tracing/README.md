# Photo tracing tools (worked example)

These scripts turned microscope stills of the boards into the net map in [`docs/reverse-engineering.md`](../../docs/reverse-engineering.md). They are shared as a **worked example**, not a polished tool. Image paths (`out/…`, `photos/…`) and pixel coordinates (the seed points in `pins.py`, `annotate.py` and `trace.py`) are hard-coded for our stitched images. To reuse them, point the paths at your own photos and re-measure the coordinates.

Dependencies: `pip install opencv-python-headless numpy scipy`.

| Script | What it does |
|---|---|
| `stitch.py` | Stitches two overlapping microscope frames: SIFT matching, similarity transform with RANSAC, feathered blend. Masks the microscope's on-screen overlay and undoes its 180° rotation. |
| `mosaic.py` | Stitches N frames: matches every pair, then chains frames along their strongest overlaps. Reject false links by checking the overlap pixel difference. |
| `seg.py` | Segments copper on green-mask boards. A black-hat filter finds the thin dark clearance lines, then connected copper regions are labelled and coloured. |
| `trace_generic.py` | Variant for boards whose clearance gaps are wide. Uses a large-window adaptive threshold and draws each trace in its own colour, numbered. |
| `follow.py` | Flood-fills a single trace from a seed point and reports which modelled pin toes it reaches. |
| `pins.py` | LQFP-48 (STM32) and QFN-32 (PE43703) pin toe positions and outward directions, in the stitched image's coordinates. |
| `trace.py`, `annotate.py` | Map every pin to a copper region, then render the annotated board image with nets labelled. |

**Tips that mattered:**
- Silkscreen text cuts traces in the image, so re-seed on the far side of each label.
- Fine-pitch pads can merge regions, so confirm every net by eye or with a brightness profile across the traces.
- To read the back of a board, mirror it and register it onto the front using the mounting holes.
