import math, os, time
from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSignal, QObject
from PyQt5.QtGui import QPainter, QColor, QPen, QRadialGradient, QFont, QFontMetrics
from PyQt5.QtWidgets import QWidget, QApplication, QMenu

COL = {"loading": (90, 140, 255), "idle": (0, 190, 255), "listening": (150, 240, 255), "thinking": (255, 165, 30),
       "speaking": (0, 225, 255), "error": (255, 60, 60), "muted": (100, 110, 125)}
LABEL = {"loading": "BOOTING", "idle": "STANDING BY", "listening": "LISTENING", "thinking": "THINKING",
         "speaking": "SPEAKING", "error": "ERROR", "muted": "MIC OFF"}
SPEED = {"loading": 3, "idle": 0.5, "listening": 1.6, "thinking": 4.5, "speaking": 1.2, "error": 0.3, "muted": 0.15}
# radius, width, alpha, speed, arcs (start, span)
RINGS = [(112, 2, 210, 1.0, [(0, 100), (130, 60), (220, 110)]),
         (97, 6, 150, -1.6, [(20, 40), (140, 40), (260, 40)]),
         (84, 1.2, 70, 0.0, [(0, 360)]),
         (72, 3, 220, 2.6, [(0, 28), (90, 28), (180, 28), (270, 28)]),
         (56, 1.5, 120, -0.8, [(0, 150), (180, 150)])]


class Bridge(QObject):
    state = pyqtSignal(str)
    heard = pyqtSignal(str)
    reply = pyqtSignal(str)
    level = pyqtSignal(float)
    info = pyqtSignal(str)


class Hud(QWidget):
    def __init__(self, on_click=None, on_mute=None, taskbar=True, scale=0.55):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | (Qt.Window if taskbar else Qt.Tool))
        self.setWindowTitle("Jarvis")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.sc = max(0.3, min(1.5, float(scale)))
        self.resize(int(360 * self.sc), int(480 * self.sc))
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - self.width() - 16, g.bottom() - self.height() - 16)
        self.st, self.heard_t, self.reply_t, self.info_t = "loading", "", "", ""
        self.lv = self.tlv = 0.0
        self.a, self.t0, self.last, self.fade = 0.0, time.time(), time.time(), 1.0
        self.col = list(COL["loading"])
        self.on_click, self.on_mute, self.drag, self.moved, self.muted = on_click, on_mute, None, False, False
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
        tc = COL[st]
        self.col = [c + (t - c) * 0.08 for c, t in zip(self.col, tc)]
        self.lv += (self.tlv - self.lv) * 0.35
        self.tlv *= 0.85
        self.a = (self.a + SPEED[st]) % 360
        quiet = self.st == "idle" and time.time() - self.last > 15
        self.fade += ((0.0 if quiet else 1.0) - self.fade) * 0.06
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.sc, self.sc)
        w, h = 360, 480
        r, g, b = (int(x) for x in self.col)
        f = self.fade
        t = time.time() - self.t0

        if f > 0.02:
            p.setPen(QPen(QColor(r, g, b, int(80 * f)), 1))
            p.setBrush(QColor(5, 9, 16, int(215 * f)))
            p.drawRoundedRect(QRectF(1, 1, w - 2, h - 2), 20, 20)
            font = QFont("Consolas", 11, QFont.Bold)
            font.setLetterSpacing(QFont.AbsoluteSpacing, 5)
            p.setFont(font)
            p.setPen(QColor(r, g, b, int(200 * f)))
            p.drawText(QRectF(0, 14, w, 24), Qt.AlignCenter, "J.A.R.V.I.S.")

        cx, cy = w / 2, 185
        glow = QRadialGradient(QPointF(cx, cy), 150)
        glow.setColorAt(0, QColor(r, g, b, 60 + int(60 * self.lv)))
        glow.setColorAt(1, QColor(r, g, b, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), 150, 150)

        for i in range(72):
            ang = math.radians(i * 5 + self.a * 0.25)
            major = i % 6 == 0
            r1, r2 = 126, 126 + (9 if major else 4)
            p.setPen(QPen(QColor(r, g, b, 170 if major else 60), 1.6 if major else 1))
            p.drawLine(QPointF(cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)),
                       QPointF(cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)))

        for rad, wd, al, sp, arcs in RINGS:
            rad += self.lv * 6
            p.setPen(QPen(QColor(r, g, b, al), wd, Qt.SolidLine, Qt.FlatCap))
            p.setBrush(Qt.NoBrush)
            rect = QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad)
            for s, span in arcs:
                p.drawArc(rect, int((s + self.a * sp) * 16), int(span * 16))

        core = 30 + 20 * self.lv + 2.5 * math.sin(t * 2.2)
        gr = QRadialGradient(QPointF(cx, cy), core * 1.6)
        gr.setColorAt(0, QColor(255, 255, 255, 245))
        gr.setColorAt(0.35, QColor(r, g, b, 230))
        gr.setColorAt(1, QColor(r, g, b, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(gr)
        p.drawEllipse(QPointF(cx, cy), core * 1.6, core * 1.6)

        if f > 0.02:
            st = "muted" if self.muted and self.st == "idle" else self.st
            font = QFont("Consolas", 9, QFont.Bold)
            font.setLetterSpacing(QFont.AbsoluteSpacing, 3)
            p.setFont(font)
            p.setPen(QColor(r, g, b, int(220 * f)))
            p.drawText(QRectF(0, 330, w, 18), Qt.AlignCenter, LABEL[st])
            p.setFont(QFont("Segoe UI", 9, -1, True))
            p.setPen(QColor(160, 175, 190, int(220 * f)))
            if self.heard_t:
                txt = QFontMetrics(p.font()).elidedText("› " + self.heard_t, Qt.ElideRight, w - 40)
                p.drawText(QRectF(20, 356, w - 40, 20), Qt.AlignHCenter, txt)
            p.setFont(QFont("Segoe UI", 10))
            p.setPen(QColor(235, 245, 255, int(240 * f)))
            p.drawText(QRectF(22, 380, w - 44, 70), Qt.AlignHCenter | Qt.TextWordWrap, self.reply_t)
            if self.info_t:
                p.setFont(QFont("Consolas", 8))
                p.setPen(QColor(r, g, b, int(160 * f)))
                p.drawText(QRectF(0, h - 26, w, 16), Qt.AlignCenter, self.info_t)
        p.end()

    def closeEvent(self, e):
        os._exit(0)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag, self.moved = e.globalPos() - self.frameGeometry().topLeft(), False
        elif e.button() == Qt.RightButton:
            m = QMenu(self)
            mute = m.addAction("Unmute mic" if self.muted else "Mute mic")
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
