# Versions & location

The version number is shown in the MOCHA+ title bar, e.g. *[MOCHA+ v3.0.6] 3D Vessel Tracing & Multi-contrast Contour Labeling*.

## Location

| Version | Server | Location |
| --- | --- | --- |
| MOCHA+ v3.0.6 | 39 | `G:\zhiwei\projects\tool\MOCHA_GUI\output` |
| MOCHA+ v3.0.6 | 46 | `D:\Zhiwei\tool` |
| MOCHA+ v3.0.5 | 39 | `G:\zhiwei\projects\tool\MOCHA_GUI\output` |
| MOCHA+ v3.0.5 | 46 | `D:\Zhiwei\tool` |

When a new version is deployed, update the rows above and add an entry below.

## Updates

<!--
Add new versions at the top, in this form:

### v3.0.6 — YYYY-MM-DD

- **New:** …
- **Changed:** …
- **Fixed:** …
-->

### v3.0.6 — 2026-12-07

- **New: DCE inside a case.** *Open DICOMs* recognises a DCE series (*# slices* reads e.g. `13 × 15t`) and converts it to one 4D NIfTI named `DCE`. It is registered like any other sequence, on one time frame or on the temporal mean, and a time slider appears next to **Display:**. *Analysis → DCE* opens it with **Open DCE NIfTI**; the vp / Ktrans maps are saved as `DCE-vp` / `DCE-ktrans`, which load and cross-section like ordinary sequences ([DCE analysis](./dce#case)).
- **New: crosshair in the 3D view.** Three yellow lines cross at the point the slices go through, and follow it ([3D tracing](./3d-tracing)).
- **Changed: Generate searches the vessel from your points.** The clicked points are prompts, not waypoints: each one is moved onto the vessel nearby and the path between them follows the lumen. Neither the click order nor the view you click on matters. The fitted draft has a point about every 3 mm ([2D MPR editing](./2d-editing#create)).
- **Changed: slices follow the image orientation.** The axial, sagittal and coronal views are built from the orientation stored in the image, so a sagittal acquisition (e.g. a 3D T1 vessel wall scan) is no longer shown lying on its side next to an axial TOF. Display only — files, centerlines and registration are unchanged.
- **Changed: heatmap in 3D.** The overlay is drawn translucent, one colour per label, the same colours as on the slices. The *Translucent / Isosurface* and *Soft* controls are gone ([Heatmap to centerline](./heatmap)).
- **Changed: Commit to 3D** is now the orange cube button next to *Draw points*.
- **Fixed:** a heatmap could be missing in 3D, or show only some of its labels.
- **Fixed:** `Shift` / `Ctrl` + scroll did not zoom the slices.
- **Fixed:** *Initial Display* in *Select Images to Load* did not take the clicked sequence.
- **Fixed:** the *Export DCE* reports average only the pixels that have a value, so a vp / Ktrans map computed on a patch no longer pulls the mean towards zero.

### v3.0.5 — base

The version v3.0.6 builds on. Features:

- **Loading data** — open NIfTI images and centerlines; convert DICOM to NIfTI ([Loading data](./loading), [Preprocess](./preprocess))
- **Registration** of multiple sequences ([Preprocess](./preprocess))
- **3D tracing** and **2D MPR editing** of centerlines, straightened view, Anchor Insert ([3D tracing](./3d-tracing), [2D MPR editing](./2d-editing))
- **Contour labeling** of lumen, outer wall and calcification on cross-sections ([Contour labeling](./contour-labeling))
- **Compare centerlines** ([Compare centerlines](./compare))
- **DCE analysis** — vp / Ktrans maps with the Patlak model (*Analysis → DCE*) ([DCE analysis](./dce))

#### Debug log

| Date | Action | Record | Cause | Fix |
| --- | --- | --- | --- | --- |
| 2026-10-30 | Debug | DCE loading | Exported DICOMs (e.g. from VTS) have no *TemporalPositionIdentifier*, so frames could not be sorted and *Open DCE Image* failed with *DCE Load Error*. | When the tag is missing, each slice's images are ordered by *AcquisitionTime* (then *InstanceNumber*). Also: *SliceLocation* is rounded before grouping, and the Z spacing is the real distance between slices. |
