import os, sys, time, faulthandler, traceback
faulthandler.enable()
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
print("python", sys.version, flush=True)
ok = True


def step(name, f):
    global ok
    print(f"\n== {name}", flush=True)
    t = time.time()
    try:
        r = f()
        print(f"OK {name} ({time.time() - t:.1f}s)", r if r is not None else "", flush=True)
    except BaseException:
        ok = False
        traceback.print_exc()
        print(f"FAIL {name}", flush=True)


def np_sd():
    import numpy, sounddevice
    return numpy.__version__, sounddevice.__version__


def wake():
    import numpy as np
    from openwakeword.utils import download_models
    from openwakeword.model import Model
    download_models(["hey_jarvis"])
    m = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    for _ in range(5):
        p = m.predict(np.zeros(1280, dtype=np.int16))
    return p


def whisper():
    import numpy as np
    from faster_whisper import WhisperModel
    m = WhisperModel("tiny", device="cpu", compute_type="int8")
    s, _ = m.transcribe(np.zeros(16000, dtype=np.float32), language="en", beam_size=1, vad_filter=True)
    return list(s)


def tts():
    import asyncio, edge_tts, miniaudio

    async def go():
        b = b""
        async for c in edge_tts.Communicate("All systems online.", "en-GB-RyanNeural").stream():
            if c["type"] == "audio":
                b += c["data"]
        return b
    d = miniaudio.decode(asyncio.run(go()), nchannels=1, sample_rate=24000, output_format=miniaudio.SampleFormat.SIGNED16)
    return len(d.samples)


def offline_tts():
    import pyttsx3, tempfile
    p = os.path.join(tempfile.gettempdir(), "t.wav")
    e = pyttsx3.init()
    e.save_to_file("hello sir", p)
    e.runAndWait()
    return os.path.getsize(p)


def hud():
    from PyQt5.QtWidgets import QApplication
    import hud as H
    app = QApplication.instance() or QApplication(sys.argv)
    h = H.Hud()
    h.show()
    for s in ["idle", "listening", "thinking", "speaking"]:
        h.set_state(s)
        h.tick()
        app.processEvents()
    return h.grab().width()


def logic():
    import json, jarvis, tools, planner
    tools.init(jarvis.CFG, print)
    return tools.run("add_task", {"title": "Physics", "minutes": 60}), planner.plan_day("tomorrow")[:60], tools.fast("volume up")


def threads_qt():
    # same shape as the real app: Qt in main thread, heavy native libs loaded in a worker thread
    import threading
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QTimer
    app = QApplication.instance() or QApplication(sys.argv)
    res = {}

    def work():
        try:
            import numpy as np
            from openwakeword.model import Model
            from faster_whisper import WhisperModel
            Model(wakeword_models=["hey_jarvis"], inference_framework="onnx").predict(np.zeros(1280, dtype=np.int16))
            WhisperModel("tiny", device="cpu", compute_type="int8")
            res["ok"] = True
        except BaseException as e:
            res["err"] = repr(e)
    t = threading.Thread(target=work, daemon=True)
    t.start()
    QTimer.singleShot(100, lambda: None)
    end = time.time() + 240
    while t.is_alive() and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    return res


for n, f in [("numpy+sounddevice", np_sd), ("wake word", wake), ("whisper", whisper), ("online voice", tts),
             ("offline voice", offline_tts), ("hud", hud), ("logic", logic), ("threads+qt", threads_qt)]:
    step(n, f)
print("\nALL OK" if ok else "\nSOME FAILED")
sys.exit(0 if ok else 1)
