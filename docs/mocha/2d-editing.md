# 2D MPR editing

Place a few points on the slices, let **Generate** find the path along the vessel, then **Commit to 3D**. Nothing reaches 3D before the commit. Best for vessel wall images, where the vessel is clearer on the slices than in the 3D render.

## Create a centerline {#create}

::: steps
1. **Centerline: New**. Turn **Draw points: 2D** on.
2. Click a few points along the vessel — on the axial, sagittal or coronal view, in any order. Scroll to change slice between clicks; `Shift` / `Ctrl` + scroll zooms.
3. Choose **BASE** (bright-blood) or **VWI** (dark-blood / vessel wall), then **Generate**. The line under the button reads *Done — N draft points.* when it has finished.
4. Check the draft on the slices and correct it if needed (table [below](#edit)).
5. **Commit to 3D** (the orange cube button) — the new segment appears in 3D, and the mode switches to **Existing** with it loaded.
:::

<StepVideo src="/videos/mocha/draft-2d.mp4" title="Draw points 2D → points on the three views → VWI → Generate → Commit to 3D" loop />

### What Generate does with your points {#generate}

From v3.0.6 the points are **prompts**: they tell MOCHA+ which vessel you mean, and the path is searched in the image.

| | |
| --- | --- |
| How many points | At least 2. A point every 1–2 cm is usually enough; add one where the vessel bends sharply or runs next to another vessel. |
| Order | Does not matter — the order along the vessel is worked out from the image. |
| Accuracy | A click may miss the lumen by up to about 1.5 mm; it is moved onto the vessel nearby. |
| Result | The draft is **replaced** by points on the path that was found, one about every 3 mm. Your own points are not kept. |
| Time | A few seconds for a short stretch; half a minute or more for a long vessel on a high-resolution image. |

::: warning Check the skull base
Where bone or air is as dark as flowing blood (petrous and cavernous carotid on dark-blood images), the path can be a few millimetres off. Look at the draft there before committing.
:::

::: tip
**Generate** cannot be undone with `Ctrl` + `Z`. If part of the result is wrong, delete the points that went astray, click a point on the vessel there and **Generate** again.
:::

## Navigate with the straightened view {#straightened-view}

Select a segment in 3D (it turns **white**). The *Straightened* strip shows that vessel flattened, with its key points marked. Click a **key-point marker** on the strip: the point is selected and all MPR views jump to it. *Cross-section* shows the vessel at that point.

<StepVideo src="/videos/mocha/straightened-view.mp4" title="Select in 3D → straightened view and cross-section" loop />

## Edit an existing segment {#edit}

::: steps
1. Click the segment in 3D. The mode switches to **Existing** and its points load into the 2D draft.
2. Turn **Draw points: 2D** on. Use the straightened view to reach the right slice.
3. Add, move or delete points (table below).
4. **Commit to 3D** replaces the segment.
:::

<StepVideo src="/videos/mocha/edit-2d.mp4" title="Existing → edit points on the slices" loop />

| Goal | *New* | *Existing* |
| --- | --- | --- |
| Add a point | Click an empty area | Click |
| Select a point | Click near it | `Shift` + click near it, or click it in the straightened view |
| Move it | After selecting, click again on the **same** view and slice | same |
| Delete it | `Delete` / `Backspace` | same |
| Undo | `Ctrl` + `Z` | same |

While **Draw points: 2D** is on, clicking a slice edits points instead of moving the crosshair — browse with the scroll wheel or the slider.

## Anchor Insert {#anchor-insert}

Restricts a new point to a chosen stretch of the vessel, so a click cannot land on the wrong part of the line. Available in **Existing**, with **Draw points: 2D** on.

::: steps
1. Turn **Insert Points** on. Slot 1 is always on; enable slot 2 to insert **between** two points.
2. In the *Straightened* view, click the anchor point(s), then **✓ Insert**.
3. Click once in an MPR view — the point is inserted between the anchors.
4. **Clear** drops the anchors and the inserted points.
:::

Slot colours: **grey** off · **green** on, not assigned · **red** anchor assigned.

<StepVideo src="/videos/mocha/anchor-insert.mp4" title="Insert Points → anchors in the straightened view → ✓ Insert" loop />

![Anchor Insert controls and anchor states](/images/mocha/anchor-insert.png)
