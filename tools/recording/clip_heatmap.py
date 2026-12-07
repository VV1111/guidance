"""Clip: load heatmap -> find it on the slices -> draw points on the MPR views -> Generate -> Commit to 3D ->
zoom in 3D, select the segment -> straightened view / cross-section."""
import sys, os, time
import numpy as np
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pyqtgraph.Qt import QtCore, QtWidgets, QtGui
from qt_material import apply_stylesheet
import contour_labeling.main as cm
import tracing.main as tm
from contour_labeling.utils import resource_path
from recorder import Recorder, file_dialog_patch, Qt

case, seg, label_txt, out, stop_after = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], (sys.argv[5] if len(sys.argv) > 5 else '')
HERE = os.path.dirname(os.path.abspath(__file__))
QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_ShareOpenGLContexts)
app = QtWidgets.QApplication([])
apply_stylesheet(app, theme='dark_blue.xml', invert_secondary=True, extra={'density_scale': '-1'})
app.setStyleSheet(app.styleSheet() + open(resource_path('css/style_wdgt.css')).read())


class FakeDlg:
    def __init__(self, names, parent=None): self.names = [n for n in names if not n.endswith('_seg')]
    def exec_(self): return QtWidgets.QDialog.Accepted
    def get_selection(self): return self.names, [n for n in self.names if '_pre_' in n][0]


tm.DialogSelectImages = FakeDlg
win = cm.MainWin(None)
for _ in range(10): app.processEvents()
win.showNormal(); win.setGeometry(2100, 60, 1920, 1000)
for _ in range(30): app.processEvents()
w = win.vessel_voyager
_orig = QtWidgets.QFileDialog.getOpenFileName
QtWidgets.QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ('', ''))
w.open_folder(case)
for _ in range(30): app.processEvents()
mpr = w.mpr; cv = w.canvas_img_3d.native
print('display', w.seq_current, 'shape', mpr.arr.shape, flush=True)

rec = Recorder(app, win, out)
file_dialog_patch(rec, [seg, label_txt])
path = np.load(os.path.join(HERE, 'path_zyx.npy'))   # (z, y, x) along the vessel through the plaque


def cpos(view, i, j, k):
    """canvas (x, y) of voxel (i, j, k) in an MPR view"""
    x, y = mpr._to_view_xy_phys(view, i, j, k)
    q = mpr._img_vis[view].get_transform(map_from='scene', map_to='canvas').map(np.array([x, y], np.float32))
    return float(q[0]), float(q[1])


def view_center(view):
    v = w.canvas_manager.views[view]
    tr = v.get_transform(map_from='visual', map_to='canvas')
    q = tr.map(np.array([v.size[0] / 2, v.size[1] / 2], np.float32))
    return float(q[0]), float(q[1])


def slice_of(view, i, j, k):
    return (k, i, j)[mpr._specs[view][0]]


def goto_slice(view, i, j, k, at=None, gap=0.05):
    """scroll the view to the slice that holds voxel (i, j, k)"""
    tgt = int(slice_of(view, i, j, k)); sign = 1
    at = at or view_center(view)
    yield from rec.move(cv, at, 0.45)
    for _ in range(600):
        cur = int(mpr.get_slice(view))
        if cur == tgt:
            break
        yield from rec.wheel(cv, at, sign, gap=gap)
        new = int(mpr.get_slice(view))
        if abs(new - tgt) > abs(cur - tgt):
            sign = -sign
        if new == cur:      # wheel had no effect: fall back
            print('[fallback] wheel had no effect', view, flush=True)
            mpr.set_slice(view, cur + (1 if tgt > cur else -1)); mpr.update_all(); yield gap
    yield 0.25


def checkpoint(name):
    rec.snap(os.path.join(os.path.dirname(out), 'chk_%s.png' % name))
    print('[chk]', name, flush=True)
    if stop_after == name:
        rec.finish()


def part1():
    yield 0.8
    # ---------- 1. load the heatmap
    rec.note = 'Heatmap: load a segmentation (.nii.gz) as an overlay'
    yield from rec.click(w.wdgt_load_heatmap, deferred=True, after=0.3)
    while w.heatmap_sitk_image is None:
        yield 0.1
    yield 1.0
    checkpoint('heatmap_loaded')
    # ---------- 2. find it: scroll the axial view to the plaque, click it
    arr = mpr._heatmap_arr; c = np.argwhere(arr > 0).mean(0).round().astype(int)   # k, i, j
    k0, i0, j0 = int(c[0]), int(c[1]), int(c[2])
    rec.note = 'Scroll to the slice with the heatmap, click it: all views jump there'
    yield from goto_slice('axial', i0, j0, k0, gap=0.03)
    yield from rec.click(cv, cpos('axial', i0, j0, k0), after=0.8)
    checkpoint('at_plaque')
    # opacity
    rec.note = 'Opacity: see the image under the overlay'
    sl = w.wdgt_heatmap_opacity if hasattr(w, 'wdgt_heatmap_opacity') else None
    print('opacity slider', sl, flush=True)
    if sl is not None:
        yield from rec.move(sl, None, 0.6)
        v0 = sl.value()
        for v in list(range(v0, 25, -5)) + list(range(25, v0 + 1, 5)):
            sl.setValue(v); yield 0.06
        yield 0.3
    # ---------- 3. zoom the three views on the plaque
    rec.note = 'Ctrl + scroll: zoom the slices'
    for view, n in (('axial', 5), ('sagittal', 5), ('coronal', 5)):
        r0 = w.canvas_manager.views[view].camera.rect
        yield from rec.wheel(cv, cpos(view, i0, j0, k0), n, mod=Qt.ControlModifier, gap=0.05)
        print('[zoom]', view, r0, '->', w.canvas_manager.views[view].camera.rect, flush=True)
        yield 0.2
    checkpoint('zoomed')
    # ---------- 4. draw points on the slices
    rec.note = 'Draw points: 2D on - click a few points along the vessel, on any view, in any order'
    yield from rec.click(w.wdgt_toggle_add_mpr_points, after=0.5)
    idx = [3, 44, 24, 13, 35]
    views = ['axial', 'axial', 'sagittal', 'coronal', 'coronal']
    for n, v in zip(idx, views):
        z, y, x = [int(t) for t in path[n]]
        yield from goto_slice(v, y, x, z, gap=0.05)
        yield from rec.click(cv, cpos(v, y, x, z), after=0.45)
    print('draft', w.mpr_draft_points, flush=True)
    checkpoint('points')
    # ---------- 5. VWI + Generate
    rec.note = 'VWI (dark blood) - Generate: the points are prompts, the path follows the vessel'
    combo = w.wdgt_mpr_fit_mode
    yield from rec.click(combo, after=0.5)
    view = combo.view(); row = combo.findText('VWI')
    r = view.visualRect(combo.model().index(row, 0))
    yield from rec.click(view.viewport(), r.center(), after=0.5)
    if combo.currentText() != 'VWI':
        combo.hidePopup(); combo.setCurrentText('VWI')
    print('mode', combo.currentText(), w.mpr_fit_mode, flush=True)
    yield from rec.click(w.btn_auto_fit_apply, after=0.2)
    yield 1.2
    print('draft after generate', len(w.mpr_draft_points), flush=True)
    checkpoint('generated')
    # look at the result on the slices: step through a few points
    rec.note = 'The draft now follows the vessel'
    for n in (10, 30):
        z, y, x = [int(t) for t in path[n]]
        yield from goto_slice('axial', y, x, z, gap=0.06)
    # ---------- 6. commit
    rec.note = 'Commit to 3D: the segment is written into the centerline'
    yield from rec.click(w.btn_commit_3d, after=1.2)
    checkpoint('committed')
    yield from rec.click(w.wdgt_toggle_add_mpr_points, after=0.4)      # Draw points off


def script():
    if os.environ.get('FAST'):
        QtWidgets.QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (label_txt, ''))
        w.open_heatmap_file(seg); yield 0.3
        arr = mpr._heatmap_arr; c = np.argwhere(arr > 0).mean(0).round().astype(int); k0, i0, j0 = int(c[0]), int(c[1]), int(c[2])
        mpr.set_ijk(i0, j0, k0); w.wdgt_mpr_fit_mode.setCurrentText('VWI'); w.handle_toggle_add_mpr_points()
        w.mpr_draft_points = [(int(path[n][1]), int(path[n][2]), int(path[n][0])) for n in (3, 13, 24, 35, 44)]
        w._sync_mpr_draft_to_label_buffer(); w.auto_fit_and_apply_to_draft(); yield 0.3
        w.convert_fit_to_3d(); yield 0.5
        w.wdgt_toggle_add_mpr_points.click(); yield 0.2
    else:
        yield from part1()
        arr = mpr._heatmap_arr; c = np.argwhere(arr > 0).mean(0).round().astype(int); k0, i0, j0 = int(c[0]), int(c[1]), int(c[2])
    # ---------- 7. 3D: maximise, pan / zoom to the segment, select it
    rec.note = '3D view: M maximises it; Shift + drag pans, scroll zooms'
    for name, v in w.canvas_manager.views.items():
        print('[view]', name, 'pos', tuple(v.pos), 'size', tuple(v.size), 'center', view_center(name), 'hit', w.canvas_manager.hit_test_view(view_center(name)), flush=True)
    yield from rec.move(cv, view_center('3d'), 0.6)
    print('last hit', getattr(w, '_last_hit_view', None), 'active', w.canvas_manager.active_view_name, flush=True)
    yield from rec.key(cv, Qt.Key_M, after=0.8)
    vol = w.item_volume_img_3d

    def scr(x, y, z):
        q = vol.get_transform(map_from='visual', map_to='canvas').map(np.array([x, y, z], np.float32)); q = np.asarray(q).ravel()
        return float(q[0] / q[3]) if len(q) > 3 and q[3] else float(q[0]), float(q[1] / q[3]) if len(q) > 3 and q[3] else float(q[1])

    cam = w.view_img_3d.camera
    for _ in range(2):
        p = scr(j0, i0, k0); cc = (cv.width() / 2, cv.height() / 2)
        if abs(p[0] - cc[0]) + abs(p[1] - cc[1]) > 12:
            yield from rec.drag(cv, p, cc, mod=Qt.ShiftModifier, dur=0.9)
    print('3d after pan', scr(j0, i0, k0), 'scale', cam.scale_factor, flush=True)
    n = 0
    while cam.scale_factor > 68 and n < 40:
        yield from rec.wheel(cv, (cv.width() / 2, cv.height() / 2), 1, gap=0.06); n += 1
    print('3d zoom notches', n, 'scale', cam.scale_factor, flush=True)
    yield from rec.drag(cv, (cv.width() / 2 + 150, cv.height() / 2 + 60), (cv.width() / 2 + 60, cv.height() / 2 + 20), dur=1.0)
    yield 0.4
    checkpoint('3d_zoomed')
    rec.note = 'Click the segment: it turns white, the straightened view and the cross-section show it'
    w.canvas_img_3d.update(); yield 0.3
    w.update_projections_centerline_dense_points_onto_screen(); w.update_projections_centerline_key_points_onto_screen()
    dense = np.asarray(w.poss_centerline_dense_points_onto_screen); keys = np.asarray(w.poss_centerline_key_points_onto_screen)
    print('dense on screen', dense.shape, 'keys', keys.shape, flush=True)
    d = np.linalg.norm(dense[:, None, :2] - keys[None, :, :2], axis=-1).min(1); best = int(np.argmax(d))
    yield from rec.click(cv, (float(dense[best, 0]), float(dense[best, 1])), dur=0.8, after=1.2)
    print('selected snakes', w.centerline_tree.ids_snake_selected, 'hovered dense', w.centerline_tree.idx_point_dense_hovered, 'key', w.centerline_tree.idx_point_key_hovered, 'click at', dense[best], flush=True)
    checkpoint('selected')
    # ---------- 8. straightened view: click key points
    rec.note = 'Click a key point on the straightened view: the cross-section and the slices follow'
    st = w.wdgt_straightened_img
    xs, ys = st.points_key.getData()
    print('straightened key points', len(xs), flush=True)
    for t in (len(xs) // 4, len(xs) // 2, (3 * len(xs)) // 4):
        q = st.plot.vb.mapViewToScene(QtCore.QPointF(float(xs[t]), float(ys[t]))); q = st.mapFromScene(q)
        yield from rec.click(st.viewport(), QtCore.QPoint(int(q.x()), int(q.y())), dur=0.7, after=1.0)
    checkpoint('straightened')
    rec.note = 'G: back to the four views, at the selected point'
    yield from rec.move(cv, (cv.width() / 2, cv.height() / 2), 0.6)
    yield from rec.key(cv, Qt.Key_G, after=1.8)
    checkpoint('end')
    rec.note = None
    yield 0.8


rec.run(script())
app.exec()
