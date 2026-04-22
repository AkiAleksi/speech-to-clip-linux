"""Daemon: hotkey → record → transcribe → paste, with a tray icon."""

from __future__ import annotations

import logging
import subprocess
import threading
import time

from .config import Config, MODEL_DIR
from .hotkey import HotkeyListener
from .paster import PasteError, deliver, get_active_window
from .recorder import Recorder
from .tray import State, TrayIcon
from .transcriber import Transcriber

log = logging.getLogger("stt.app")


_LAST_NOTIFICATION_ID_FILE = None  # reserved for future notification-replace support


def _notify(summary: str, body: str = "", urgency: str = "normal",
            expire_ms: int | None = None) -> None:
    """Best-effort desktop notification. Never raises."""
    cmd = [
        "notify-send", "-a", "Speech to Clip",
        "-i", "audio-input-microphone",
        "-u", urgency,
    ]
    if expire_ms is not None:
        cmd += ["-t", str(expire_ms)]
    cmd += [summary, body]
    try:
        subprocess.run(cmd, check=False, timeout=2)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass


class App:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.cfg.ensure_dirs()

        self._recorder = Recorder(sample_rate=cfg.sample_rate)
        self._transcriber = Transcriber(
            model_size=cfg.model,
            device=cfg.device,
            compute_type=cfg.compute_type,
            download_root=MODEL_DIR,
        )
        self._tray = TrayIcon(on_quit=self._on_quit)
        self._hotkey = HotkeyListener(cfg.hotkey, self._on_hotkey)

        self._state = State.LOADING
        self._state_lock = threading.Lock()
        self._quitting = threading.Event()
        self._target_window: str | None = None

    # ---- lifecycle -----------------------------------------------------

    def run(self) -> None:
        log.info("Starting speech-to-clip daemon (hotkey=%s)", self.cfg.hotkey)
        self._hotkey.start()
        threading.Thread(target=self._preload_model, name="model-preload",
                         daemon=True).start()
        try:
            # Blocks main thread until Quit in menu.
            self._tray.run()
        except KeyboardInterrupt:
            pass
        log.info("Shutting down")
        self._hotkey.stop()

    def _preload_model(self) -> None:
        t0 = time.monotonic()
        try:
            self._transcriber._ensure_loaded()
        except Exception as e:
            log.exception("Model load failed")
            self._set_state(State.ERROR, f"model load: {e}")
            _notify("Speech to Clip", f"Model load failed: {e}")
            return
        log.info("Model '%s' loaded in %.2fs", self.cfg.model, time.monotonic() - t0)
        self._set_state(State.IDLE)

    def _on_quit(self) -> None:
        self._quitting.set()

    # ---- state helpers -------------------------------------------------

    def _set_state(self, state: State, detail: str = "") -> None:
        with self._state_lock:
            self._state = state
        self._tray.set_state(state, detail)

    def _current(self) -> State:
        with self._state_lock:
            return self._state

    # ---- hotkey handling ----------------------------------------------

    def _on_hotkey(self) -> None:
        state = self._current()
        if state == State.IDLE:
            self._start_recording()
        elif state == State.RECORDING:
            self._stop_and_transcribe()
        elif state == State.LOADING:
            log.info("Hotkey pressed while model loading — ignored")
            _notify("Speech to Clip", "Model still loading…")
        elif state == State.TRANSCRIBING:
            log.info("Hotkey pressed while transcribing — ignored")
        elif state == State.ERROR:
            # Recover: try again.
            log.info("Hotkey from ERROR state — retrying")
            self._set_state(State.IDLE)
            self._start_recording()

    def _start_recording(self) -> None:
        # Snapshot the focused window now — we'll paste back into it.
        self._target_window = get_active_window()
        log.info("● Recording (target window=%s)", self._target_window or "<none>")
        try:
            self._recorder.start()
        except Exception as e:
            log.exception("Recording start failed")
            self._set_state(State.ERROR, str(e))
            _notify("Speech to Clip", f"Recording failed: {e}", urgency="critical")
            return
        self._set_state(State.RECORDING)
        _notify("🎤 Recording…", "Press hotkey again to stop.", expire_ms=60000)

    def _stop_and_transcribe(self) -> None:
        self._set_state(State.TRANSCRIBING)
        threading.Thread(target=self._do_transcribe, name="transcribe",
                         daemon=True).start()

    def _do_transcribe(self) -> None:
        t0 = time.monotonic()
        try:
            audio = self._recorder.stop()
        except Exception as e:
            log.exception("Recorder stop failed")
            self._set_state(State.ERROR, str(e))
            return

        duration = audio.size / self.cfg.sample_rate
        log.info("■ Captured %.2fs", duration)
        if duration < 0.2:
            log.info("Too short — skipping")
            _notify("Speech to Clip", "Too short — nothing captured.", expire_ms=3000)
            self._set_state(State.IDLE)
            return

        try:
            text = self._transcriber.transcribe(audio, language=self.cfg.language)
        except Exception as e:
            log.exception("Transcription failed")
            self._set_state(State.ERROR, str(e))
            _notify("Speech to Clip", f"Transcription failed: {e}", urgency="critical")
            return

        elapsed = time.monotonic() - t0
        log.info("✓ %.2fs → %r", elapsed, text)

        if not text:
            _notify("Speech to Clip", "No speech detected.", expire_ms=3000)
            self._set_state(State.IDLE)
            return

        try:
            method = deliver(text, auto_paste=self.cfg.auto_paste,
                             target_window=self._target_window)
            log.info("→ %s (target=%s)", method, self._target_window or "<none>")
        except PasteError as e:
            log.warning("Paste failed: %s (text is on clipboard)", e)
            _notify("Speech to Clip", "Paste failed — text is on clipboard.",
                    urgency="critical")

        _notify("✓ Transcribed", text, expire_ms=5000)
        self._set_state(State.IDLE)


def run_daemon(cfg: Config) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    App(cfg).run()
    return 0
