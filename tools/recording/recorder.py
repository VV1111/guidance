"""Off-screen recorder for a Qt app: the window is kept outside the visible desktop, every frame is composed from
QWidget.grab() of the main window plus its dialogs / menus / popups, a drawn title bar and a drawn mouse pointer.
The script that drives the app is a generator (yield = seconds to wait), so modal dialogs do not block it."""
import os, sys, time, glob, subprocess
from pyqtgraph.Qt import QtCore, QtWidgets, QtGui
from PySide6 import QtTest

HERE = os.path.dirname(os.path.abspath(__file__))
FFMPEG = os.environ.get('FFMPEG') or __import__('imageio_ffmpeg').get_ffmpeg_exe()   # pip install imageio-ffmpeg
TB = 30   # height of the drawn title bar
Qt = QtCore.Qt


class Recorder:
    def __init__(self, app, base, out_mp4, fps=15, crf=27):
        self.app, self.base, self.out, self.fps, self.crf = app, base, out_mp4, fps, crf
        self.cur = QtCore.QPointF(base.mapToGlobal(QtCore.QPoint(base.width() // 2, base.height() // 2)))
        self.proc = None
        self.size = None
        self.n = 0
        self.pressed = False
        self.note = None
        self.timer = QtCore.QTimer(); self.timer.timeout.connect(self.frame)
        self._busy = False
        self._in_frame = False
        self.done = False

    # ---- frames
    def origin(self):
        return self.base.mapToGlobal(QtCore.QPoint(0, 0))

    def compose(self):
        b = self.base
        W, H = b.width(), b.height() + TB
        W -= W % 2; H -= H % 2
        img = QtGui.QImage(W, H, QtGui.QImage.Format_RGB32)
        p = QtGui.QPainter(img)
        p.fillRect(0, 0, W, TB, QtGui.QColor('#ffffff'))
        f = QtGui.QFont('Segoe UI', 9); p.setFont(f); p.setPen(QtGui.QColor('#000000'))
        p.drawText(QtCore.QRect(34, 0, W - 200, TB), Qt.AlignVCenter | Qt.AlignLeft, b.windowTitle())
        p.fillRect(9, 8, 15, 13, QtGui.QColor('#3b4a57')); p.fillRect(11, 10, 11, 9, QtGui.QColor('#cfd8dc'))
        pen = QtGui.QPen(QtGui.QColor('#000000')); pen.setWidthF(1.0); p.setPen(pen)
        x = W - 3 * 46
        p.drawLine(x + 18, 15, x + 28, 15)
        p.drawRect(x + 46 + 18, 10, 10, 10)
        p.drawLine(x + 92 + 18, 10, x + 92 + 28, 20); p.drawLine(x + 92 + 28, 10, x + 92 + 18, 20)
        p.drawPixmap(0, TB, b.grab())
        o = self.origin()
        for w in self.app.topLevelWidgets():
            if w is b or not w.isVisible():
                continue
            if not (isinstance(w, (QtWidgets.QDialog, QtWidgets.QMenu)) or w.windowType() in (Qt.Popup, Qt.ToolTip)):
                continue
            g = w.mapToGlobal(QtCore.QPoint(0, 0)) - o
            x0, y0 = g.x(), g.y() + TB
            if isinstance(w, QtWidgets.QDialog):       # drawn frame + title strip
                p.fillRect(x0 - 1, y0 - 27, w.width() + 2, w.height() + 28, QtGui.QColor('#8a8a8a'))
                p.fillRect(x0, y0 - 26, w.width(), 26, QtGui.QColor('#ffffff'))
                p.setPen(QtGui.QColor('#000000')); p.setFont(f)
                p.drawText(QtCore.QRect(x0 + 10, y0 - 26, w.width() - 60, 26), Qt.AlignVCenter | Qt.AlignLeft, w.windowTitle())
                p.drawLine(x0 + w.width() - 28, y0 - 18, x0 + w.width() - 18, y0 - 8)
                p.drawLine(x0 + w.width() - 18, y0 - 18, x0 + w.width() - 28, y0 - 8)
            p.drawPixmap(x0, y0, w.grab())
        if self.note and os.environ.get('REC_CAPTIONS'):
            p.setFont(QtGui.QFont('Segoe UI', 11)); fm = p.fontMetrics(); tw = fm.horizontalAdvance(self.note) + 24
            r = QtCore.QRect((W - tw) // 2, H - 44, tw, 30)
            p.setPen(Qt.NoPen); p.setBrush(QtGui.QColor(0, 0, 0, 190)); p.drawRoundedRect(r, 6, 6)
            p.setPen(QtGui.QColor('#ffffff')); p.drawText(r, Qt.AlignCenter, self.note)
        # pointer
        c = self.cur - QtCore.QPointF(o); cx, cy = c.x(), c.y() + TB
        if self.pressed:
            p.setPen(Qt.NoPen); p.setBrush(QtGui.QColor(255, 235, 59, 150)); p.drawEllipse(QtCore.QPointF(cx, cy), 11, 11)
        pts = [(0, 0), (0, 17), (4, 13), (7, 20), (9.5, 19), (6.5, 12.5), (12, 12.5)]
        poly = QtGui.QPolygonF([QtCore.QPointF(cx + a, cy + bb) for a, bb in pts])
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setPen(QtGui.QPen(QtGui.QColor('#000000'), 1.2)); p.setBrush(QtGui.QColor('#ffffff')); p.drawPolygon(poly)
        p.end()
        return img

    def frame(self):
        if self._in_frame or self.done:
            return
        self._in_frame = True
        try:
            img = self.compose()
            if self.proc is None:
                self.size = (img.width(), img.height())
                self.proc = subprocess.Popen(
                    [FFMPEG, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', '%dx%d' % self.size,
                     '-r', str(self.fps), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(self.crf),
                     '-pix_fmt', 'yuv420p', '-movflags', '+faststart', self.out], stdin=subprocess.PIPE)
            if (img.width(), img.height()) != self.size:
                img = img.scaled(self.size[0], self.size[1])
            self.proc.stdin.write(bytes(img.constBits())[:self.size[0] * self.size[1] * 4])
            self.n += 1
        finally:
            self._in_frame = False

    def snap(self, path):
        self.compose().save(path)

    # ---- driver
    def run(self, gen):
        self._gen, self._wake = gen, 0.0
        self.drv = QtCore.QTimer(); self.drv.timeout.connect(self._step); self.drv.start(8)
        self.timer.start(int(1000 / self.fps))

    def _step(self):
        if self._busy or self.done or time.time() < self._wake:
            return
        self._busy = True
        try:
            d = next(self._gen)
            self._wake = time.time() + (d or 0.0)
        except StopIteration:
            self.finish()
        except Exception:
            import traceback; traceback.print_exc(); self.finish(code=1)
        finally:
            self._busy = False

    def finish(self, code=0):
        self.done = True
        self.timer.stop()
        if self.proc is not None:
            self.proc.stdin.close(); self.proc.wait()
        print('frames', self.n, '-> %.1f s' % (self.n / self.fps), self.out, flush=True)
        os._exit(code)

    # ---- pointer / input helpers (generators)
    def gpos(self, widget, pos):
        if not isinstance(pos, QtCore.QPoint):
            pos = QtCore.QPoint(int(round(pos[0])), int(round(pos[1])))
        return pos, QtCore.QPointF(widget.mapToGlobal(pos))

    def move(self, widget, pos=None, dur=0.55):
        if pos is None:
            pos = widget.rect().center()
        pos, g = self.gpos(widget, pos)
        a = QtCore.QPointF(self.cur); t0 = time.time()
        if abs(a.x() - g.x()) + abs(a.y() - g.y()) < 3:
            dur = 0.0
        while True:
            u = min((time.time() - t0) / max(dur, 1e-3), 1.0)
            s = u * u * (3 - 2 * u)
            self.cur = a + (g - a) * s
            if u >= 1.0:
                break
            yield 0.02
        ev = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(pos), QtCore.QPointF(widget.mapToGlobal(pos)),
                               Qt.NoButton, Qt.NoButton, Qt.NoModifier)
        QtWidgets.QApplication.sendEvent(widget, ev)
        if dur > 0:
            yield 0.05

    def click(self, widget, pos=None, mod=Qt.NoModifier, dur=0.55, after=0.35, deferred=False, button=Qt.LeftButton):
        if pos is None:
            pos = widget.rect().center()
        yield from self.move(widget, pos, dur)
        pos, _ = self.gpos(widget, pos)
        self.pressed = True
        yield 0.12
        if deferred:    # the click opens a modal dialog: do it from the event loop, not from inside the generator
            QtCore.QTimer.singleShot(0, lambda: QtTest.QTest.mouseClick(widget, button, mod, pos))
        else:
            QtTest.QTest.mouseClick(widget, button, mod, pos)
        yield 0.1
        self.pressed = False
        yield after

    def drag(self, widget, p0, p1, mod=Qt.NoModifier, dur=0.9, steps=18, button=Qt.LeftButton):
        yield from self.move(widget, p0, 0.5)
        p0, _ = self.gpos(widget, p0); p1, _ = self.gpos(widget, p1)
        self.pressed = True
        QtTest.QTest.mousePress(widget, button, mod, p0)
        for i in range(1, steps + 1):
            q = QtCore.QPoint(int(p0.x() + (p1.x() - p0.x()) * i / steps), int(p0.y() + (p1.y() - p0.y()) * i / steps))
            self.cur = QtCore.QPointF(widget.mapToGlobal(q))
            ev = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(q), QtCore.QPointF(widget.mapToGlobal(q)),
                                   Qt.NoButton, button, mod)
            QtWidgets.QApplication.sendEvent(widget, ev)
            yield dur / steps
        QtTest.QTest.mouseRelease(widget, button, mod, p1)
        self.pressed = False
        yield 0.2

    def wheel(self, widget, pos, steps, mod=Qt.NoModifier, gap=0.07):
        """steps > 0: wheel up (away from the user)."""
        yield from self.move(widget, pos, 0.4)
        pos, g = self.gpos(widget, pos)
        for _ in range(abs(int(steps))):
            d = 120 if steps > 0 else -120
            ev = QtGui.QWheelEvent(QtCore.QPointF(pos), g, QtCore.QPoint(0, 0), QtCore.QPoint(0, d), Qt.NoButton, mod,
                                   Qt.NoScrollPhase, False)
            QtWidgets.QApplication.sendEvent(widget, ev)
            yield gap

    def key(self, widget, key, mod=Qt.NoModifier, after=0.4):
        QtTest.QTest.keyClick(widget, key, mod)
        yield after


def file_dialog_patch(rec, answers, show=2.2):
    """Replace QFileDialog.getOpenFileName / getExistingDirectory: show a real (Qt, non-native) dialog with the answer
    selected for a moment so it is in the recording, then return the answer. answers: list consumed in order."""
    def _show(parent, caption, path, is_dir):
        dlg = QtWidgets.QFileDialog(parent, caption)
        dlg.setOption(QtWidgets.QFileDialog.DontUseNativeDialog, True)
        dlg.setFileMode(QtWidgets.QFileDialog.Directory if is_dir else QtWidgets.QFileDialog.ExistingFile)
        dlg.setDirectory(os.path.dirname(path)); dlg.selectFile(os.path.basename(path)); dlg.resize(900, 520)
        dlg.setModal(False); dlg.show()
        o = rec.origin(); dlg.move(o.x() + (rec.base.width() - 900) // 2, o.y() + 200)
        t0 = time.time(); moved = False
        btn = None
        while time.time() - t0 < show:
            QtWidgets.QApplication.processEvents(); time.sleep(0.01)
            if not moved and time.time() - t0 > 0.5:
                box = dlg.findChild(QtWidgets.QDialogButtonBox)
                btn = box.buttons()[0] if box else None
                moved = True
                tgt = QtCore.QPointF((btn or dlg).mapToGlobal((btn or dlg).rect().center())); a = QtCore.QPointF(rec.cur); t1 = time.time()
                while time.time() - t1 < 0.6:
                    u = (time.time() - t1) / 0.6; rec.cur = a + (tgt - a) * (u * u * (3 - 2 * u))
                    QtWidgets.QApplication.processEvents(); time.sleep(0.01)
                rec.cur = tgt
            if moved and time.time() - t0 > show - 0.35:
                rec.pressed = True
        rec.pressed = False
        dlg.close(); dlg.deleteLater()
        QtWidgets.QApplication.processEvents()

    def get_open(parent=None, caption='', directory='', filter='', *a, **k):
        path = answers.pop(0)
        print('[dialog]', caption, '->', path, flush=True)
        if path:
            _show(parent, caption, path, False)
        return (path, filter)

    def get_dir(parent=None, caption='', directory='', *a, **k):
        path = answers.pop(0)
        print('[dialog dir]', caption, '->', path, flush=True)
        if path:
            _show(parent, caption, path, True)
        return path

    QtWidgets.QFileDialog.getOpenFileName = staticmethod(get_open)
    QtWidgets.QFileDialog.getExistingDirectory = staticmethod(get_dir)
