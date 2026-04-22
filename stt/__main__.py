"""CLI entry point — minimal manual test pipeline.

Usage:
    python -m stt record            # record until Enter, then transcribe
    python -m stt record --seconds 5   # record a fixed duration
    python -m stt devices           # list input devices
"""

from __future__ import annotations

import argparse
import sys
import threading
import time

import numpy as np
import sounddevice as sd

from .app import run_daemon
from .config import Config, MODEL_DIR
from .paster import deliver, PasteError
from .recorder import Recorder
from .transcriber import Transcriber


def _cmd_devices(_args: argparse.Namespace, _cfg: Config) -> int:
    print(sd.query_devices())
    return 0


def _record_fixed(recorder: Recorder, seconds: float) -> np.ndarray:
    recorder.start()
    print(f"● Recording for {seconds:.1f}s…", flush=True)
    time.sleep(seconds)
    return recorder.stop()


def _record_until_enter(recorder: Recorder) -> np.ndarray:
    recorder.start()
    print("● Recording… press Enter to stop.", flush=True)
    try:
        input()
    except (EOFError, KeyboardInterrupt):
        pass
    return recorder.stop()


def _cmd_record(args: argparse.Namespace, cfg: Config) -> int:
    cfg.ensure_dirs()

    last_rms: list[float] = [0.0]

    def on_amp(rms: float) -> None:
        last_rms[0] = rms

    recorder = Recorder(sample_rate=cfg.sample_rate, on_amplitude=on_amp)

    if args.seconds is not None:
        audio = _record_fixed(recorder, args.seconds)
    else:
        audio = _record_until_enter(recorder)

    duration = audio.size / cfg.sample_rate
    print(f"■ Captured {duration:.2f}s (peak RMS ~ {last_rms[0]:.4f})", flush=True)

    if duration < 0.2:
        print("Too short to transcribe.", file=sys.stderr)
        return 1

    print(f"… Transcribing with model '{cfg.model}' ({cfg.compute_type} on {cfg.device})…", flush=True)
    t0 = time.monotonic()
    transcriber = Transcriber(
        model_size=cfg.model,
        device=cfg.device,
        compute_type=cfg.compute_type,
        download_root=MODEL_DIR,
    )
    text = transcriber.transcribe(audio, language=cfg.language)
    elapsed = time.monotonic() - t0
    print(f"✓ Transcribed in {elapsed:.2f}s", flush=True)

    if not text:
        print("(no speech detected)", file=sys.stderr)
        return 1

    print("\n--- TEXT ---")
    print(text)
    print("------------\n")

    if args.no_paste:
        return 0

    try:
        deliver(text, auto_paste=cfg.auto_paste)
        action = "copied + pasted" if cfg.auto_paste else "copied to clipboard"
        print(f"→ {action}")
    except PasteError as e:
        print(f"paste failed: {e}", file=sys.stderr)
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="speech-to-clip")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("record", help="record and transcribe")
    p_rec.add_argument("--seconds", type=float, default=None,
                       help="fixed duration; otherwise record until Enter")
    p_rec.add_argument("--no-paste", action="store_true",
                       help="skip clipboard/paste (just print)")
    p_rec.set_defaults(func=_cmd_record)

    p_dev = sub.add_parser("devices", help="list audio input devices")
    p_dev.set_defaults(func=_cmd_devices)

    p_run = sub.add_parser("run", help="launch the hotkey daemon + tray icon")
    p_run.set_defaults(func=lambda _args, cfg: run_daemon(cfg))

    args = parser.parse_args(argv)
    cfg = Config.load()
    return args.func(args, cfg)


if __name__ == "__main__":
    raise SystemExit(main())
