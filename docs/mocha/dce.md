# DCE analysis

Compute **vp** (plasma volume) and **Ktrans** (transfer constant) maps from a DCE series with the Patlak model, using an arterial input function (AIF) picked by hand, and save them as NIfTI.

The analysis runs in its own window, *Analysis → DCE*. There are two ways to give it the data:

| Start from | Use it when | The maps are saved as |
| --- | --- | --- |
| [A DCE series inside a case](#case) — from **v3.0.6** | You want vp / Ktrans on the vessel wall, next to the other sequences of the case | `DCE-vp` / `DCE-ktrans`, registered sequences of the case |
| [A DICOM folder on its own](#folder) — from v3.0.5 | You only want the maps | Three NIfTI files in an `xsec_DCE` folder |

Picking the AIF and creating the maps is the same in both: [Pick the AIF](#aif), [Create the V-V images](#create).

## A DCE series inside a case {#case}

The DCE series is imported with the other sequences, registered to the reference, and its maps come back into the case as two more sequences.

<StepVideo src="/videos/mocha-dce/case-workflow.mp4" title="Open DICOMs with a DCE series → register on the mean frame → time slider → Analysis → DCE → Open DCE NIfTI → AIF → Create and Save V-V Image → DCE-vp as a sequence (the map computation is cut)" loop />

### Import and register {#import}

::: steps
1. **File → Open DICOMs**, choose the working directory and the DICOM directory ([Loading data](./loading#dicom)).
2. **Select Sequences**: the DCE series is recognised by its repeated slice positions. *# slices* reads `slices × frames`, e.g. `13 × 15t`, and *New Name* is `DCE`. Keep it ticked → **OK**. It is written as one 4D file, `DCE.nii.gz`; the 4th spacing is the frame interval in seconds.
3. **Select Sequences for Registration**: choose the **Reference** and tick **DCE** as a **Moving** sequence, with the others.
4. **Set Initial Parameters**: the DCE panel has a **time slider** and a **Mean** button. They choose the image the registration works on:
   - the slider — one time frame (`t 1` is the first). Pick one after contrast arrival, where the anatomy is clear;
   - **Mean** — the average over all frames, less noisy.

   **OK**. The transform that is found is used for every frame.
5. **Select Images to Load** → **OK**. Set **Display:** to `DCE`: a time slider appears next to it (`t 7/15`). The slices and the centerline stay where they are while you move through time.
:::

![Set Initial Parameters with the time slider and Mean button of the DCE sequence](/images/mocha-dce/register-frame.png)
*The DCE sequence (middle) is registered on its temporal mean.*

::: info
**Cross** and the cross-section files use the time frame that is shown when you make them.
:::

### Compute the maps {#case-maps}

::: steps
1. **Analysis → DCE**. Answer the *Select DCE Image Folder* message with **OK**, then **Cancel** the folder window — that one is for a [DICOM folder](#folder).
2. Click **Open DCE NIfTI** and choose `DCE.nii.gz` in the case folder. The counts appear next to **Frame:** and **Slice:** (e.g. `/15`, `/13`). Slice 1 is the first slice of the file.
3. [Pick the AIF](#aif) and [create the V-V images](#create), as described below.
4. Click **Save V-V Image**. Two files are written next to `DCE.nii.gz`:

   | File | Content |
   | --- | --- |
   | `DCE-vp.nii.gz` | vp, on the grid of the DCE |
   | `DCE-ktrans.nii.gz` | Ktrans (per minute), on the grid of the DCE |

   The registration of the DCE is copied for both (`reg_DCE-vp_to_<reference>.txt`, `reg_DCE-ktrans_to_<reference>.txt`).
:::

![DCE Analysis window after Open DCE NIfTI, with the AIF point on the carotid artery and its curve below](/images/mocha-dce/aif-nifti.png)
*Opened from the 4D NIfTI: the AIF point (yellow) on the carotid artery and its curve.*

::: info If you computed a patch
With a **Path Size** smaller than the image, only that square holds values. The rest of the map is marked *no data*; it is shown as 0 and left out of the reports.
:::

### Use the maps with the vessel {#case-use}

`DCE-vp` and `DCE-ktrans` are ordinary sequences of the case now.

::: steps
1. **File → Open Folder** → the case folder. Tick `DCE-vp` and `DCE-ktrans` with the other sequences → **OK**.
2. Switch to them with **Display:** — they are aligned with the reference like every registered sequence.
3. Select a segment and click **Cross**; tick the maps in *Sequences to show* to see them on the cross-sections beside the anatomy ([Contour labeling](./contour-labeling)).
4. With lumen and outer wall drawn, **Report → Export Default DCE** writes `report_wall_vp_ktrans.csv`: mean, maximum and minimum vp and Ktrans in the wall for every slice, and the mean over the vessel. The lumen is shrunk by 1 pixel first; **Report → Export DCE** asks for the shrink of lumen and wall instead. The path of the file is shown in the status bar.
:::

## A DICOM folder on its own {#folder}

This way does not need a case to be open.

<StepVideo src="/videos/mocha-dce/quick-look.mp4" title="Open DCE → pick the AIF → Create V-V Image → Save, at 3× speed (the 5-minute computation is cut)" loop />

### Prepare the data

Put the whole DCE series — every slice of every time frame — **in one folder** as `.dcm` files, with no subfolders. Example: 25 slices × 100 frames = 2,500 files.

The files are sorted by their DICOM tags, not by file name, so the following tags must be present: *SliceLocation*, *SliceThickness*, *TemporalPositionIdentifier*, *NumberOfTemporalPositions*, *AcquisitionTime* and *PixelSpacing*. All files must have the same slice thickness and the same number of frames.

### Open the DCE images {#open}

::: steps
1. In MOCHA+, open **Analysis → DCE**. The *DCE Analysis* window opens with the message *Select DCE Image Folder* → **OK**.
2. In *Open DCE Image*, go **into** the folder that holds the `.dcm` files (or select it) and click **Choose**.
3. Wait while the files are read (about 20 s for 2,500 files). The first frame of slice 1 appears on the left, and the counts appear next to **Frame:** and **Slice:** (e.g. `/100`, `/25`).
4. Maximise the window — the image and the curve are easier to read.
:::

To load another series later, click **Open DCE Image** at the top right.

<StepVideo src="/videos/mocha-dce/open-dce.mp4" title="Analysis → DCE → choose the folder" loop />

::: warning If nothing loads
- *No DICOM Files* — the folder you chose has no `.dcm` files directly inside it (they may be one level deeper).
- *DCE Load Error* — usually the folder mixes series (different slice thickness or number of frames). Keep one DCE series per folder.
:::

After [picking the AIF](#aif) and [creating the V-V images](#create), save them:

### Save {#save}

::: steps
1. Click **Save V-V Image**. (If a slice has not been computed yet, it is computed first.)
2. The maps are written to a new `xsec_DCE` folder **inside the DCE folder** — there is no confirmation message, check the folder:

   | File | Content |
   | --- | --- |
   | `xsec_<folder>_vp.nii.gz` | vp, 3D |
   | `xsec_<folder>_ktrans.nii.gz` | Ktrans (per minute), 3D |
   | `xsec_<folder>-vp-k.nii.gz` | vp, Ktrans and 0 as three channels — the RGB composite |

   `<folder>` is the name of the DCE folder, e.g. `xsec_brain_dce_vp.nii.gz`.
:::

Saving again overwrites these files.

<StepVideo src="/videos/mocha-dce/save-vv.mp4" title="Save V-V Image → xsec_DCE folder with three NIfTI files" loop />

::: info
These NIfTI files keep the voxel spacing but not the scanner position and orientation, so they will not overlay on other images automatically. Maps saved from a [DCE inside a case](#case) do keep them.
:::

## Find an artery and pick the AIF {#aif}

::: steps
1. Browse the volume:
   - **Slice:** — the Z position. From a DICOM folder, slice 1 has the highest *SliceLocation* (usually the top of the volume); from a NIfTI it is the first slice of the file.
   - **Frame:** — the time point.

   Type a number in the box, or click in it and press `↑` / `↓`. Go to a slice through a large artery (e.g. the internal carotid arteries at the skull base, or the common carotid in the neck) and a frame after contrast arrival, where the arterial lumen is bright.
2. `Shift` + click in the **centre of the arterial lumen**. A red dot marks the AIF point.
3. Click the dot once to **select** it — it turns yellow. The intensity–time curve of that voxel over all frames is drawn below as the **AIF**.
4. Check the curve: a good AIF rises sharply when the bolus arrives, then decays. A flat or noisy curve means the point is off the lumen — `Shift` + click again to move the selected point. An artery rises a frame or two **before** the vein next to it.
:::

![DCE Analysis window with the AIF point on the left internal carotid artery and its curve below](/images/mocha-dce/aif.png)
*The AIF point (yellow) and its intensity–time curve (bottom). Frame and slice boxes, V-V settings and Save are on the right.*

::: tip
There is one AIF point. Hovering over it also shows its curve; clicking elsewhere on the image deselects it, and **Create V-V Image** / **Save V-V Image** then do nothing — click the dot again so it is yellow.
:::

## Create the V-V images {#create}

::: steps
1. Under *V-V Image*, set the region to compute:
   - **Path Size** — a square patch (in pixels) centred on the AIF point, applied to every slice. Default 32.
   - **Entire Image** — the whole slice (e.g. 400 × 400). This is what you normally want for a map.
2. **Method/Model** is *Patlak_LSQ* (the only option).
3. Click **Create V-V Image**.
4. Wait. The whole volume is computed in one go; the title bar shows *Not Responding* during this time — **do not close the window**. *Entire Image* on 25 slices takes about 5 minutes; a 32-pixel patch takes seconds.
5. The three panels in the middle show, for the current slice:
   - top — the **RGB composite** (red = vp, green = Ktrans),
   - middle — **vp**,
   - bottom — **Ktrans**.

   Change **Slice:** to look at other slices.
:::

<StepVideo src="/videos/mocha-dce/select-aif.mp4" title="Shift+click the artery → click to select → Entire Image → Create V-V Image" loop />

<StepVideo src="/videos/mocha-dce/vv-result.mp4" title="After the computation: RGB composite, vp and Ktrans" loop />

![V-V images: RGB composite, vp and Ktrans](/images/mocha-dce/vv-result.png)
*Results for the current slice: RGB composite (top), vp (middle), Ktrans (bottom).*

Then save: [inside a case](#case-maps) the maps go next to `DCE.nii.gz`; from a [DICOM folder](#save) they go to `xsec_DCE`.
