# Third-party notices

- [whisper.cpp](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE) runs local transcription. Its code uses MIT. Install the runtime separately.
- [OpenAI Whisper](https://github.com/openai/whisper/blob/main/LICENSE) uses MIT. The [Whisper Base model](https://huggingface.co/ggerganov/whisper.cpp/tree/5359861c739e955e79d9a303bcbc70fb988958b1) downloads separately. Check it with [the pinned SHA-256](demo/model.sha256).
- [FFmpeg](https://ffmpeg.org/legal.html) records microphone input. Each distribution documents its own build options and license. Install it separately.
- The fictional recording was generated from [the demo script](demo/garden-plan.txt) with FFmpeg's Flite filter. The preview contains the generated audio.
