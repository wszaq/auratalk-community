# AURATALK Community

## Overview

AURATALK Community is a command-line voice and timer tool for macOS. It transcribes short audio clips on your machine and prints an editable draft. The timer planner recognizes a small set of English and Polish phrases. You start the countdown in a separate step.

## Quick start

With Python 3.10 or later, run the text demo and a short timer from the root of the source tree. These commands do not need a microphone or a model.

```sh
python3 auratalk.py demo
python3 auratalk.py timer 3
```

## Dictation setup

Install `whisper-cli` and FFmpeg on macOS. With [Homebrew](https://brew.sh/), run `brew install whisper-cpp ffmpeg`. Download the pinned multilingual Whisper Base model. It is about 148 MB.

```sh
mkdir -p models
curl --fail --location --output models/ggml-base.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin
shasum -c demo/model.sha256
```

## Usage

Run dictation on the [synthetic garden recording](demo/garden-plan.wav). See the [script](demo/garden-plan.txt) and [example transcript](demo/garden-plan-transcript.txt).

```sh
python3 auratalk.py dictate demo/garden-plan.wav
python3 auratalk.py plan "Set a timer for five seconds."
```

Use a 16 kHz, mono, signed 16-bit PCM WAV file up to 60 seconds long. Select Polish speech with `--language pl`.

To record a microphone draft, run the command below and allow microphone access for your terminal when macOS asks. The default input is AVFoundation audio device 0. Use `--device` if you need a different input.

```sh
python3 auratalk.py listen --seconds 8
```

This command records once, processes the audio locally, then removes the temporary recording. Dictation writes the draft to standard output. Review it before you copy it into another app. To stop a recording or timer, press Ctrl-C.

## Layout

- [auratalk.py](auratalk.py) contains the command-line interface, audio checks, and countdown.
- [commands.py](commands.py) contains the English and Polish timer parser.
- [demo](demo) contains a fictional text fixture and a synthetic WAV file.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The Python tests run without audio hardware or downloaded weights. See [CONTRIBUTING.md](CONTRIBUTING.md) for change instructions and [SECURITY.md](SECURITY.md) for reporting.

## Status

This is a source preview. The synthetic WAV and timer ran on Apple Silicon. The microphone command requires an interactive check on macOS.

## License

The source uses the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for the separately installed tools and the model.
