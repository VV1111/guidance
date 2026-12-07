# Heatmap to centerline

A **heatmap** is a label image (`.nii.gz`) — for example a plaque or vessel segmentation — drawn in colour over the image, on the slices and in 3D. Use it to find the place of interest, trace the vessel through it on the slices, then check the result in 3D and in the straightened view.

<StepVideo src="/videos/mocha/heatmap-centerline.mp4" title="Heatmap → find it on the slices → points on three views → VWI → Generate → Commit to 3D → select in 3D → straightened view" loop />

## Load the heatmap {#load}

::: steps
1. Open the case ([Loading data](./loading)) and set **Display:** to the sequence the heatmap was made on.
2. Click **Heatmap** and choose the `.nii.gz` label file.
3. If no colour file is found next to it, a second window asks for one (*Optional: label info file*). Choose the `.txt`, or **Cancel** to use the default colours.
4. **ON** appears next to the button. The overlay is drawn in the 3D view and on every slice that crosses it.
:::

| Control | Role |
| --- | --- |
| **Opacity** | How strongly the overlay covers the image, on the slices and in 3D. Lower it to see the vessel wall under the colour. |
| **×** | Removes the overlay. The file is not changed. |

::: tip Colours
The colour file is an ITK-SNAP label description (`.txt`). It is picked up without asking when it sits next to the heatmap and is named like it (`plaque.nii.gz` → `plaque.txt`), or `labels.txt` / `label.txt`.
:::

::: warning Same space as the image
The heatmap is placed by its own position in scanner space; registration transforms (`reg_*_to_*.txt`) are **not** applied to it. Load it while **Display:** shows the sequence it was drawn on.
:::

## Find it on the slices {#find}

Loading a heatmap does not move the slices. To get there:

::: steps
1. Look at the 3D view — the heatmap is the coloured spot, and the three yellow lines are the current slice position.
2. Scroll one of the slice views until the colour appears, then **click on it**. The other two views jump to that point, and the yellow lines in 3D move with them.
3. `Shift` / `Ctrl` + scroll zooms a slice view around the pointer.
:::

## Trace the vessel through it {#trace}

This is [2D MPR editing](./2d-editing#create) with the heatmap as a guide:

::: steps
1. **Centerline: New**. Turn **Draw points: 2D** on.
2. Click a few points along the vessel, before and after the heatmap — on any of the three views, in any order. Scroll between clicks; the views do not jump while *Draw points* is on.
3. Choose **VWI** for a dark-blood image (**BASE** for bright blood) and click **Generate**. The points are replaced by a draft that follows the vessel.
4. **Commit to 3D** (the orange cube button). Turn **Draw points: 2D** off.
:::

## Check it in 3D and in the straightened view {#inspect}

::: steps
1. Move the pointer over the 3D view and press `M` to maximise it.
2. `Shift` + drag moves the volume, scroll zooms, drag rotates. Bring the heatmap to the middle and zoom in until the segment fills the view.
3. **Click the segment** — it turns white. The *Straightened* strip shows the vessel flattened, with a marker at every key point; *Cross-section* shows the vessel at the selected point.
4. Click a **marker** on the strip to step along the vessel. The cross-section follows, and the point is highlighted in 3D.
5. Press `G` to return to the four views — the slices are at the selected point, with the heatmap over them.
:::

To correct the segment, edit it on the slices ([Edit an existing segment](./2d-editing#edit)); to draw contours on its cross-sections, click **Cross** ([Contour labeling](./contour-labeling)).
