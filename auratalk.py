"""Run a local dictation preview or one foreground timer."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import wave

from commands import MAX_SECONDS, MIN_SECONDS, timer_seconds

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "models" / "ggml-base.bin"
MAX_AUDIO_SECONDS = 60


def executable(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise ValueError(f"{name} is missing. See the installation steps in README.md.")
    return path


def validate_audio(audio: Path) -> None:
    try:
        with wave.open(str(audio), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 16000):
                raise ValueError("Use a 16 kHz, mono, signed 16-bit PCM WAV file.")
            if not 0 < wav.getnframes() <= 16_000 * MAX_AUDIO_SECONDS:
                raise ValueError("Use a nonempty recording up to 60 seconds long.")
    except (OSError, EOFError, wave.Error) as error:
        raise ValueError("Could not read the WAV file.") from error


def dictate(audio: Path, model: Path, language: str) -> str:
    validate_audio(audio)
    if not model.is_file():
        raise ValueError("The Whisper model is missing. See the download steps in README.md.")
    with tempfile.TemporaryDirectory(prefix="auratalk-text-") as directory:
        output = Path(directory) / "draft"
        subprocess.run(
            [executable("whisper-cli"), "-m", str(model.resolve()), "-f", str(audio.resolve()),
             "-l", language, "-nt", "-otxt", "-of", str(output)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180,
        )
        text = output.with_suffix(".txt").read_text(encoding="utf-8").strip()
        if not text or text.casefold() in {"[blank_audio]", "[silence]", "(silence)", "[music]"}:
            raise ValueError("No speech was transcribed.")
        return text


def listen(seconds: int, device: int, model: Path, language: str) -> str:
    if sys.platform != "darwin":
        raise ValueError("The microphone command requires macOS and FFmpeg with AVFoundation.")
    if not model.is_file():
        raise ValueError("The Whisper model is missing. See the download steps in README.md.")
    executable("whisper-cli")
    with tempfile.TemporaryDirectory(prefix="auratalk-recording-") as directory:
        audio = Path(directory) / "mic.wav"
        print(f"Recording for {seconds} s.", file=sys.stderr, flush=True)
        subprocess.run(
            [executable("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error",
             "-f", "avfoundation", "-i", f":{device}", "-t", str(seconds), "-ar", "16000",
             "-ac", "1", "-c:a", "pcm_s16le", str(audio)],
            check=True, timeout=seconds + 15, stderr=subprocess.PIPE,
        )
        return dictate(audio, model, language)


def run_timer(seconds: int) -> None:
    print(f"Timer set for {seconds} s.", flush=True)
    time.sleep(seconds)
    print("Timer finished.")


def demo() -> None:
    fixtures = json.loads((ROOT / "demo" / "timer-cases.json").read_text(encoding="utf-8"))
    results = []
    for case in fixtures:
        actual = timer_seconds(case["text"])
        expected = case["expected_seconds"]
        if actual != expected:
            raise ValueError(f"Timer demo mismatch for {case['text']!r}: {actual} instead of {expected}.")
        results.append({"recognized_text": case["text"], "timer_seconds": actual})
    print(json.dumps(results, ensure_ascii=False, indent=2))


def bounded_number(low: int, high: int):
    def parse(value: str) -> int:
        try:
            number = int(value)
        except ValueError as error:
            raise argparse.ArgumentTypeError("Enter an integer.") from error
        if not low <= number <= high:
            raise argparse.ArgumentTypeError(f"Enter a value between {low} and {high}.")
        return number
    return parse


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Local voice drafts and timers.",
        epilog="Examples: auratalk.py demo | auratalk.py timer 3 | auratalk.py dictate demo/garden-plan.wav. "
               "Exit codes: 0 success, 1 runtime error, 2 invalid input, 130 interrupted.",
    )
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("demo", help="Run the fictional recognition fixture without audio or a model.")
    plan = subs.add_parser("plan", help="Print a timer duration from recognized text as JSON.")
    plan.add_argument("text", help="Use one positive English or Polish timer instruction.")
    timer = subs.add_parser("timer", help="Run one foreground timer. Press Ctrl-C to cancel.")
    timer.add_argument("seconds", type=bounded_number(MIN_SECONDS, MAX_SECONDS))
    audio = subs.add_parser("dictate", help="Transcribe a local PCM WAV file.")
    audio.add_argument("audio", type=Path)
    mic = subs.add_parser("listen", help="Record a bounded microphone draft on macOS.")
    mic.add_argument("--seconds", type=bounded_number(1, MAX_AUDIO_SECONDS), default=8)
    mic.add_argument("--device", type=bounded_number(0, 255), default=0, help="AVFoundation audio input index.")
    for command in (audio, mic):
        command.add_argument("--model", type=Path, default=MODEL, help="Path to a local Whisper model.")
        command.add_argument("--language", choices=["en", "pl"], default="en")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            demo()
        elif args.command == "plan":
            print(json.dumps({"timer_seconds": timer_seconds(args.text)}))
        elif args.command == "timer":
            run_timer(args.seconds)
        elif args.command == "dictate":
            print(dictate(args.audio, args.model, args.language))
        else:
            print(listen(args.seconds, args.device, args.model, args.language))
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    except subprocess.CalledProcessError:
        print("The audio tool failed. Check the input, model, and microphone permission.", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print("The audio tool did not finish in time.", file=sys.stderr)
        return 1
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
