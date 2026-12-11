import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from auratalk import demo, dictate, listen, run_timer, validate_audio
from commands import timer_seconds

ROOT = Path(__file__).resolve().parents[1]


class TimerTests(unittest.TestCase):
    def test_examples(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            demo()
        self.assertIn('"timer_seconds": 300', output.getvalue())

    def test_bounds(self):
        for text, expected in (
            ("set a timer for 0 seconds", None),
            ("set a timer for 86400 seconds", 86400),
            ("set a timer for 86401 seconds", None),
            ("set a timer for 9999999999 seconds", None),
            ("set a timer for five five seconds", None),
            ("set a timer for -5 seconds", None),
        ):
            with self.subTest(text=text):
                self.assertEqual(timer_seconds(text), expected)

    def test_whitespace_and_polish(self):
        self.assertEqual(timer_seconds("  Ustaw minutnik na dwie   sekundy. "), 2)

    def test_timer_uses_validated_duration(self):
        with patch("auratalk.time.sleep") as sleep, contextlib.redirect_stdout(io.StringIO()) as output:
            run_timer(3)
        sleep.assert_called_once_with(3)
        self.assertIn("Timer finished.", output.getvalue())

    def test_cli_rejects_out_of_range_timer(self):
        result = subprocess.run(
            [sys.executable, "-B", "auratalk.py", "timer", "0"], cwd=ROOT, capture_output=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"Timer set", result.stdout)

    def test_cli_plan_returns_data_only(self):
        result = subprocess.run(
            [sys.executable, "-B", "auratalk.py", "plan", "set a timer for 4 seconds"],
            cwd=ROOT, capture_output=True, check=True,
        )
        self.assertEqual(result.stdout.strip(), b'{"timer_seconds": 4}')

    def test_fixture_wav_format(self):
        validate_audio(ROOT / "demo" / "garden-plan.wav")

    def test_non_audio_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Could not read the WAV"):
            validate_audio(ROOT / "demo" / "garden-plan.txt")


class VoiceTests(unittest.TestCase):
    def test_dictation_prints_only_transcript_and_cleans_temp_output(self):
        audio = ROOT / "demo" / "garden-plan.wav"
        model = ROOT / "demo" / "model.sha256"
        output = []

        def fake_whisper(args, **kwargs):
            path = Path(args[args.index("-of") + 1]).with_suffix(".txt")
            path.write_text("The fictional greenhouse opens on Saturday.\n", encoding="utf-8")
            output.append(path)

        with patch("auratalk.executable", return_value="whisper-cli"), patch("auratalk.subprocess.run", side_effect=fake_whisper):
            self.assertEqual(dictate(audio, model, "en"), "The fictional greenhouse opens on Saturday.")
        self.assertFalse(output[0].exists())

    def test_microphone_uses_fixed_time_and_cleans_recording(self):
        audio = ROOT / "demo" / "garden-plan.wav"
        model = ROOT / "demo" / "model.sha256"
        observed = []

        def fake_ffmpeg(args, **kwargs):
            self.assertEqual(args[args.index("-t") + 1], "3")
            self.assertEqual(args[args.index("-i") + 1], ":1")
            observed.append(Path(args[-1]))
            shutil.copyfile(audio, observed[-1])

        with contextlib.redirect_stderr(io.StringIO()):
            with patch("auratalk.sys.platform", "darwin"), patch("auratalk.executable", side_effect=lambda name: name):
                with patch("auratalk.subprocess.run", side_effect=fake_ffmpeg), patch("auratalk.dictate", return_value="Draft."):
                    self.assertEqual(listen(3, 1, model, "pl"), "Draft.")
        self.assertFalse(observed[0].exists())


if __name__ == "__main__":
    unittest.main()
