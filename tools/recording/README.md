# Recording the MOCHA+ clips

Scripts that drive MOCHA+ and record the walk-through clips of the guide. They are not part of the site.

| File | What it does |
| --- | --- |
| `recorder.py` | Off-screen recorder for a Qt app. The window sits outside the visible desktop; each frame is put together from `QWidget.grab()` of the main window and its dialogs, menus and popups, with a drawn title bar and a drawn pointer, and piped to ffmpeg (mp4, 15 fps, 1920 wide, no captions). |
| `clip_heatmap.py` | Records `docs/public/videos/mocha/heatmap-centerline.mp4`: load heatmap → find it on the slices → Draw points 2D → Generate → Commit to 3D → select in 3D → straightened view. `draft-2d.mp4` is a cut of this clip. |
| `clip_dce.py` | Records `docs/public/videos/mocha-dce/case-workflow.mp4`: Open DICOMs with a DCE series → registration → time slider → Analysis → DCE → AIF → Create / Save V-V Image → load `DCE-vp`. |
| `plan_path.py` | Finds a path along the vessel through the plaque of the heatmap case and writes `path_zyx.npy`, the points `clip_heatmap.py` clicks. |
| `aif_find.py` | Prints the slice, pixel and frame of the strongest enhancement of a 4D DCE NIfTI, to choose `AIF_XY`, `AIF_SLICE`, `AIF_FRAME` in `clip_dce.py`. |

## Requirements

- The Python environment that runs MOCHA+ (PySide6, vispy, pyqtgraph), plus `pip install imageio-ffmpeg`. To use another ffmpeg, set the environment variable `FFMPEG` to its path.
- Run from the root of the MOCHA_GUI repository, so that `contour_labeling` and `tracing` can be imported.
- Set `PYTHONIOENCODING=utf-8` when the output is redirected to a file.

## Run

```powershell
cd <MOCHA_GUI>
$env:PYTHONIOENCODING = "utf-8"

# heatmap clip: case folder, heatmap (_seg) file, label description, output
python -u <guidance>\tools\recording\clip_heatmap.py <case> <case>\<name>_seg.nii.gz <label description.txt> out\a.mp4

# DCE clip: empty working folder, DICOM folder, output
python -u <guidance>\tools\recording\clip_dce.py <work dir> <dicom dir> out\b.mp4
```

- A last argument names a checkpoint to stop at (see the `checkpoint(...)` calls in the script); a screenshot `chk_<name>.png` is written next to the output at every checkpoint. `FAST=1` shortens the heatmap clip for a dry run.
- The working folder of the DCE clip must be empty, or MOCHA+ asks about the existing workflow.
- Creating the V-V image of a whole 512 × 512 × 13 series takes several minutes; the wait is not recorded.
- `REC_CAPTIONS=1` draws the step notes on the frames. The published clips have none.

## Cutting a clip

```powershell
ffmpeg -ss 12.6 -t 20.6 -i a.mp4 -an -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p -r 15 -movflags +faststart draft-2d.mp4
```

## For another case

`path_zyx.npy`, the sequence names in `plan_path.py` and the AIF position in `clip_dce.py` belong to the cases the clips were recorded on. For another case, run `plan_path.py <case> [length in mm]` and `aif_find.py <DCE.nii.gz>` first and check `plan.png` / `aif.png`.
