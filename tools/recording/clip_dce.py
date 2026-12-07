"""Clip: Open DICOMs with a DCE series -> 4D NIfTI -> registration (choose the DCE frame) -> timepoint slider ->
Analysis > DCE -> Open DCE NIfTI -> AIF -> Create / Save V-V image -> vp / Ktrans load as sequences."""
import sys, os, time
import numpy as np
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pyqtgraph.Qt import QtCore, QtWidgets, QtGui
from PySide6 import QtTest
from qt_material import apply_stylesheet
import contour_labeling.main as cm
import tracing.main as tm
from contour_labeling.utils import resource_path
from recorder import Recorder, file_dialog_patch, Qt

work, dicom, out, stop_after = sys.argv[1], sys.argv[2], sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else '')
AIF_XY, AIF_SLICE, AIF_FRAME = (160, 256), 3, 5
QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_ShareOpenGLContexts)
app = QtWidgets.QApplication([])
apply_stylesheet(app, theme='dark_blue.xml', invert_secondary=True, extra={'density_scale': '-1'})
app.setStyleSheet(app.styleSheet() + open(resource_path('css/style_wdgt.css')).read())
win = cm.MainWin(None)
for _ in range(10): app.processEvents()
GEOM = (2100, 60, 1920, 1000)
win.showNormal(); win.setGeometry(*GEOM)
for _ in range(30): app.processEvents()
w = win.vessel_voyager
rec = Recorder(app, win, out)
file_dialog_patch(rec, [work, dicom, os.path.join(work, 'DCE.nii.gz'), work])
QDBB = QtWidgets.QDialogButtonBox


def checkpoint(name):
    rec.snap(os.path.join(os.path.dirname(out), 'chk_%s.png' % name))
    print('[chk]', name, flush=True)
    if stop_after == name:
        rec.finish()


def find_window(title=None, cls=None):
    for x in app.topLevelWidgets():
        if not x.isVisible() or x is rec.base:
            continue
        if title is not None and title not in x.windowTitle():
            continue
        if cls is not None and not isinstance(x, cls):
            continue
        return x
    return None


def wait_window(title=None, cls=None, timeout=600, settle=0.6):
    t0 = time.time()
    while True:
        d = find_window(title, cls)
        if d is not None:
            break
        if time.time() - t0 > timeout:
            raise RuntimeError('window not found: %s' % title)
        yield 0.1
    # keep dialogs inside the recorded area
    o = rec.origin(); g = d.frameGeometry()
    x = o.x() + max((rec.base.width() - d.width()) // 2, 10); y = o.y() + max((rec.base.height() - d.height()) // 2, 30)
    d.move(x, y)
    yield settle
    return d


def menu_click(menu_title, action):
    mb = win.menu_bar
    act = [a for a in mb.actions() if a.text().replace('&', '') == menu_title][0]
    yield from rec.click(mb, mb.actionGeometry(act).center(), deferred=True, after=0.5)
    menu = act.menu()
    yield from rec.click(menu, menu.actionGeometry(action).center(), deferred=True, after=0.3)


def ok_button(dlg, which=QDBB.Ok):
    for box in dlg.findChildren(QDBB):
        b = box.button(which)
        if b is not None:
            return b
    return None


def button_by_text(parent, text):
    for b in parent.findChildren(QtWidgets.QAbstractButton):
        if b.text().replace('&', '') == text:
            return b
    raise RuntimeError('button not found: ' + text)


def slide(slider, values, gap=0.09):
    """move a horizontal slider through values, pointer on the handle"""
    def handle_pos(v):
        opt = QtWidgets.QStyleOptionSlider(); slider.initStyleOption(opt); opt.sliderPosition = v; opt.sliderValue = v
        r = slider.style().subControlRect(QtWidgets.QStyle.CC_Slider, opt, QtWidgets.QStyle.SC_SliderHandle, slider)
        return r.center()
    yield from rec.move(slider, handle_pos(slider.value()), 0.5)
    rec.pressed = True
    for v in values:
        slider.setValue(int(v)); rec.cur = QtCore.QPointF(slider.mapToGlobal(handle_pos(int(v)))); yield gap
    rec.pressed = False
    yield 0.3


def type_in(edit, text):
    yield from rec.click(edit, after=0.2)
    edit.selectAll(); yield 0.15
    QtTest.QTest.keyClicks(edit, text); yield 0.25
    QtTest.QTest.keyClick(edit, Qt.Key_Return); yield 0.5


def script():
    yield 0.8
    # ---------- 1. File > Open DICOMs
    yield from menu_click('File', win.action_workflow_open)
    dlg = yield from wait_window('Select Sequences', timeout=300, settle=1.0)
    print('rows', [(dlg.table.item(r, 5).text(), dlg.table.item(r, 6).text()) for r in range(dlg.table.rowCount())], flush=True)
    row = [r for r in range(dlg.table.rowCount()) if dlg.table.item(r, 6).text() == 'DCE'][0]
    it = dlg.table.item(row, 4)
    yield from rec.click(dlg.table.viewport(), dlg.table.visualItemRect(it).center(), after=1.8)
    checkpoint('select_sequences')
    yield from rec.click(ok_button(dlg), deferred=True, after=0.3)
    # ---------- 2. reference / moving
    dlg = yield from wait_window('Select Sequences for Registration', timeout=600, settle=0.8)
    table = dlg.findChild(QtWidgets.QTableWidget)
    names = [table.item(r, 0).text() for r in range(table.rowCount())]; print('reg rows', names, flush=True)
    r_ref = names.index('S104')
    yield from rec.click(table.cellWidget(r_ref, 1).findChild(QtWidgets.QRadioButton), after=0.4)
    for n in ('DCE', 'S101'):
        yield from rec.click(table.cellWidget(names.index(n), 2).findChild(QtWidgets.QCheckBox), after=0.4)
    checkpoint('reg_select')
    yield from rec.click(ok_button(dlg), deferred=True, after=0.3)
    # ---------- 3. initial parameters: frame of the DCE to register on
    dlg = yield from wait_window('Set Initial Parameters', timeout=600, settle=1.0)
    print('reg dialog size', dlg.size(), flush=True)
    mean_btn = button_by_text(dlg, 'Mean')
    sl = [s for s in mean_btn.parentWidget().findChildren(QtWidgets.QSlider) if s.orientation() == Qt.Horizontal and s.maximum() == 14]
    print('t sliders', len(sl), flush=True)
    area = dlg.findChild(QtWidgets.QScrollArea)
    if area is not None:
        area.ensureWidgetVisible(mean_btn); yield 0.5
    checkpoint('reg_init')
    if sl:
        yield from slide(sl[0], list(range(0, 8)) + [6, 5], gap=0.16)
    yield 0.5
    yield from rec.click(mean_btn, after=1.2)
    checkpoint('reg_mean')
    yield from rec.click(ok_button(dlg), deferred=True, after=0.3)
    # ---------- 4. registration runs, then the viewer asks which images to load
    dlg = yield from wait_window('Select Images to Load', timeout=900, settle=0.8)
    print('load rows', dlg.seq_names, flush=True)
    yield from rec.click(dlg.radios[dlg.seq_names.index('S104')], after=0.5)
    yield from rec.click(ok_button(dlg), deferred=True, after=0.3)
    while w.arr_img_3d is None or find_window('Select Images to Load') is not None:
        yield 0.2
    yield 1.5
    checkpoint('viewer')
    # ---------- 5. display the DCE: timepoint slider
    combo = w.combo_seq_selector
    yield from rec.click(combo, after=0.5)
    view = combo.view(); r = view.visualRect(combo.model().index(combo.findText('DCE'), 0))
    yield from rec.click(view.viewport(), r.center(), after=0.8)
    if combo.currentText() != 'DCE':
        combo.hidePopup(); combo.setCurrentText('DCE'); yield 0.5
    print('display', w.seq_current, 'timepoint slider visible', w.wdgt_timepoint.isVisible(), flush=True)
    cv = w.canvas_img_3d.native; v = w.canvas_manager.views['axial']
    c = v.get_transform(map_from='visual', map_to='canvas').map(np.array([v.size[0] / 2, v.size[1] / 2], np.float32))
    n0 = w.mpr.get_slice('axial')
    yield from rec.wheel(cv, (float(c[0]), float(c[1])), 3, gap=0.2)
    if abs(w.mpr.get_slice('axial') - n0) < 2:
        yield from rec.wheel(cv, (float(c[0]), float(c[1])), -3, gap=0.2)
    yield from slide(w.slider_timepoint, list(range(0, 15)) + [10, 6], gap=0.18)
    checkpoint('timepoint')
    # ---------- 6. Analysis > DCE
    yield from menu_click('Analysis', win.action_dce)
    box = yield from wait_window(cls=QtWidgets.QMessageBox, timeout=60, settle=0.8)
    yield from rec.click(box.buttons()[0], deferred=True, after=0.3)
    fd = yield from wait_window('Open DCE Image', cls=QtWidgets.QFileDialog, timeout=60, settle=0.8)
    cancel = [b for b in fd.findChildren(QtWidgets.QPushButton) if 'Cancel' in b.text()][0]
    yield from rec.click(cancel, deferred=True, after=0.3)
    while not hasattr(win.cpr, 'wdgt_dce') or not win.cpr.wdgt_dce.isVisible():
        yield 0.1
    dce = win.cpr.wdgt_dce
    dce.showNormal(); dce.setGeometry(*GEOM); yield 0.5
    rec.base = dce
    yield 0.8
    yield from rec.click(button_by_text(dce, 'Open DCE NIfTI'), deferred=True, after=0.3)
    while dce.nii is None:
        yield 0.2
    yield 1.0
    checkpoint('dce_loaded')
    # ---------- 7. slice / frame, AIF
    yield from type_in(dce.line_edit_slice, str(AIF_SLICE))
    yield from type_in(dce.line_edit_frame, str(AIF_FRAME))
    img = dce.wdgt_img
    q = img.plot.getViewBox().mapViewToScene(QtCore.QPointF(AIF_XY[0] + 0.5, AIF_XY[1] + 0.5)); q = img.mapFromScene(q)
    p = QtCore.QPoint(int(q.x()), int(q.y()))
    yield from rec.click(img.viewport(), p, mod=Qt.ShiftModifier, dur=0.9, after=0.8)
    print('aif points', img.aif_points, flush=True)
    yield from rec.move(img.viewport(), QtCore.QPoint(p.x() + 40, p.y() + 30), 0.4)
    yield from rec.click(img.viewport(), p, dur=0.5, after=1.5)
    print('aif selected', img.idx_aif_point_selected, flush=True)
    checkpoint('aif')
    # ---------- 8. V-V image
    yield from rec.click(button_by_text(dce, 'Entire Image'), after=0.6)
    t0 = time.time()
    yield from rec.click(button_by_text(dce, 'Create V-V Image'), after=0.5)
    print('V-V computed in %.0f s' % (time.time() - t0), len(dce.i_slice2vpp_Kp), flush=True)
    yield 2.0
    checkpoint('vv')
    for s in (5, 7):
        yield from type_in(dce.line_edit_slice, str(s)); yield 0.8
    yield from rec.click(button_by_text(dce, 'Save V-V Image'), after=1.5)
    print('saved', sorted(f for f in os.listdir(work) if 'DCE' in f), flush=True)
    checkpoint('saved')
    # ---------- 9. back in the main window: the maps are ordinary sequences now
    rec.base = win
    yield 0.8
    yield from menu_click('File', win.action_vv_open_folder)
    dlg = yield from wait_window('Select Images to Load', timeout=120, settle=0.8)
    print('load rows', dlg.seq_names, flush=True)
    yield from rec.click(dlg.radios[dlg.seq_names.index('DCE-vp')], after=0.6)
    checkpoint('load_maps')
    yield from rec.click(ok_button(dlg), deferred=True, after=0.3)
    while find_window('Select Images to Load') is not None:
        yield 0.2
    yield 2.0
    cv = w.canvas_img_3d.native; v = w.canvas_manager.views['axial']
    c = v.get_transform(map_from='visual', map_to='canvas').map(np.array([v.size[0] / 2, v.size[1] / 2], np.float32))
    yield from rec.wheel(cv, (float(c[0]), float(c[1])), 4, gap=0.25)
    yield 1.5
    checkpoint('end')


rec.run(script())
app.exec()
