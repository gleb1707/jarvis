import math, os, time
from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF, QRect, pyqtSignal, QObject
from PyQt5.QtGui import QPainter, QColor, QPen, QRadialGradient, QFont, QFontMetrics, QPainterPath, QPolygonF
from PyQt5.QtWidgets import QWidget, QApplication, QMenu

COL = {"loading": (120, 40, 60), "idle": (215, 25, 35), "listening": (255, 95, 95), "thinking": (255, 140, 0),
       "speaking": (255, 35, 45), "error": (130, 130, 140), "muted": (90, 70, 75)}
SPEED = {"loading": 3, "idle": 0.5, "listening": 1.6, "thinking": 4.5, "speaking": 1.2, "error": 0.3, "muted": 0.15}
RINGS = [(56, 1.5, 210, 1.0, [(0, 100), (130, 60), (220, 110)]),
         (48, 4, 150, -1.6, [(20, 40), (140, 40), (260, 40)]),
         (41, 1, 70, 0.0, [(0, 360)]),
         (35, 2, 220, 2.6, [(0, 28), (90, 28), (180, 28), (270, 28)])]
W, H = 400, 250          # canvas at size 1.0
CX, CY = W - 75, H - 75  # orb centre (bottom-right)


class Bridge(QObject):
    state = pyqtSignal(str)
    heard = pyqtSignal(str)
    reply = pyqtSignal(str)
    level = pyqtSignal(float)
    info = pyqtSignal(str)


class Hud(QWidget):
    def __init__(self, on_click=None, on_mute=None, taskbar=True, scale=1.0, hide_after=8):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | (Qt.Window if taskbar else Qt.Tool))
        self.setWindowTitle("Jarvis")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.sc = max(0.4, min(2.0, float(scale)))
        self.resize(int(W * self.sc), int(H * self.sc))
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - self.width() - 10, g.bottom() - self.height() - 10)
        self.st, self.heard_t, self.reply_t, self.info_t = "loading", "", "", ""
        self.lv = self.tlv = 0.0
        self.a, self.t0, self.last, self.fade = 0.0, time.time(), time.time(), 1.0
        self.hide_after, self.pres = hide_after, 1.0
        self.col = list(COL["loading"])
        self.on_click, self.on_mute, self.drag, self.moved, self.muted = on_click, on_mute, None, False, False
        self.on_volume = None
        self.b = Bridge()
        self.b.state.connect(self.set_state)
        self.b.heard.connect(lambda t: self.set_text("heard_t", t))
        self.b.reply.connect(lambda t: self.set_text("reply_t", t))
        self.b.level.connect(lambda v: setattr(self, "tlv", min(1.0, v * 7)))
        self.b.info.connect(lambda t: setattr(self, "info_t", t))
        t = QTimer(self)
        t.timeout.connect(self.tick)
        t.start(16)

    def set_state(self, st):
        if st == "listening":
            self.heard_t = self.reply_t = ""
        self.st, self.last = st, time.time()

    def set_text(self, k, t):
        setattr(self, k, t)
        self.last = time.time()

    def tick(self):
        st = "muted" if self.muted and self.st == "idle" else self.st
        self.col = [c + (t - c) * 0.08 for c, t in zip(self.col, COL[st])]
        self.lv += (self.tlv - self.lv) * 0.35
        self.tlv *= 0.85
        self.a = (self.a + SPEED[st]) % 360
        quiet = self.st == "idle" and time.time() - self.last > 8
        self.fade += ((0.0 if quiet else 1.0) - self.fade) * 0.08
        gone = self.hide_after and self.st in ("idle", "muted") and time.time() - self.last > self.hide_after
        tp = 0.0 if gone else 1.0
        self.pres += (tp - self.pres) * (0.18 if tp > self.pres else 0.05)
        if self.pres < 0.003:
            self.pres = 0.0
        self.update()

    def bubble_text(self):
        dots = "." * (1 + int(time.time() * 3) % 3)
        if self.st == "loading":
            return self.reply_t or "Booting up" + dots
        if self.st == "listening":
            return "I'm listening" + dots
        if self.st == "thinking":
            return (f"“{self.heard_t}”\n" if self.heard_t else "") + "Hmm" + dots
        if self.st == "error":
            return self.reply_t or "Something broke."
        return self.reply_t

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.sc, self.sc)
        r, g, b = (int(x) for x in self.col)
        t = time.time() - self.t0
        cx, cy = CX, CY + 2 * math.sin(t * 1.3)
        if self.pres <= 0:
            p.end()
            return
        k = self.pres
        sz = k + 0.25 * math.sin(math.pi * k) * (1 - k) * 2   # little pop when it comes back
        p.save()
        p.setOpacity(min(1.0, k * 1.4))
        p.translate(cx, cy)
        p.scale(max(0.05, sz), max(0.05, sz))
        p.translate(-cx, -cy)

        glow = QRadialGradient(QPointF(cx, cy), 75)
        glow.setColorAt(0, QColor(r, g, b, 90 + int(70 * self.lv)))
        glow.setColorAt(1, QColor(r, g, b, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), 75, 75)

        for i in range(48):
            ang = math.radians(i * 7.5 + self.a * 0.25)
            major = i % 4 == 0
            r1, r2 = 62, 62 + (6 if major else 3)
            p.setPen(QPen(QColor(r, g, b, 170 if major else 60), 1.4 if major else 1))
            p.drawLine(QPointF(cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)),
                       QPointF(cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)))

        for rad, wd, al, sp, arcs in RINGS:
            rad += self.lv * 4
            p.setPen(QPen(QColor(r, g, b, al), wd, Qt.SolidLine, Qt.FlatCap))
            p.setBrush(Qt.NoBrush)
            rect = QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad)
            for s, span in arcs:
                p.drawArc(rect, int((s + self.a * sp) * 16), int(span * 16))

        core = 16 + 12 * self.lv + 1.5 * math.sin(t * 2.2)
        gr = QRadialGradient(QPointF(cx, cy), core * 1.7)
        gr.setColorAt(0, QColor(255, 250, 245, 250))
        gr.setColorAt(0.35, QColor(r, g, b, 235))
        gr.setColorAt(1, QColor(r, g, b, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(gr)
        p.drawEllipse(QPointF(cx, cy), core * 1.7, core * 1.7)

        p.restore()
        txt = self.bubble_text()
        if txt and self.fade > 0.02 and self.pres > 0.5:
            self.draw_bubble(p, txt, cx, cy)
        p.end()

    def draw_bubble(self, p, txt, cx, cy):
        a = int(255 * self.fade)
        maxw, maxh = 250, CY - 48
        for size in (11, 10, 9, 8, 7):
            f = QFont("Comic Sans MS", size)
            f.setBold(True)
            fm = QFontMetrics(f)
            br = fm.boundingRect(QRect(0, 0, maxw, 1000), Qt.TextWordWrap, txt)
            if br.height() <= maxh - 18:
                break
        p.setFont(f)
        tw, th = min(maxw, br.width()) + 24, min(br.height() + 18, CY - 30)
        right, bottom = cx - 42, cy - 40
        x, y = max(4, right - tw), max(4, bottom - th)
        tw = right - x
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, tw, th), 16, 16)
        tail = QPainterPath()
        tail.addPolygon(QPolygonF([QPointF(right - 34, y + th - 2), QPointF(right - 12, y + th - 2),
                                   QPointF(cx - 30, cy - 26)]))
        path = path.united(tail)
        p.setPen(QPen(QColor(0, 0, 0, a), 2.5))
        p.setBrush(QColor(255, 255, 255, a))
        p.drawPath(path)
        p.setPen(QColor(20, 20, 20, a))
        p.drawText(QRectF(x + 12, y + 9, tw - 24, th - 14), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignVCenter, txt)

    def closeEvent(self, e):
        os._exit(0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag, self.moved = e.globalPos() - self.frameGeometry().topLeft(), False
        elif e.button() == Qt.RightButton:
            m = QMenu(self)
            mute = m.addAction("Unmute mic" if self.muted else "Mute mic")
            if self.on_volume:
                vm = m.addMenu("Voice volume")
                for lv in (25, 50, 75, 100):
                    vm.addAction(f"{lv}%", lambda lv=lv: self.on_volume(lv))
            m.addAction("Quit Jarvis", lambda: (QApplication.quit(), os._exit(0)))
            if m.exec_(e.globalPos()) == mute:
                self.muted = not self.muted
                if self.on_mute:
                    self.on_mute(self.muted)

    def mouseMoveEvent(self, e):
        if self.drag is not None and (e.globalPos() - self.frameGeometry().topLeft() - self.drag).manhattanLength() > 3:
            self.move(e.globalPos() - self.drag)
            self.moved = True

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and not self.moved and self.on_click:
            self.on_click()
        self.drag = None
