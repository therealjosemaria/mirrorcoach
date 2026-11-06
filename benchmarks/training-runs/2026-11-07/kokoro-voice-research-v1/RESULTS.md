# Free male voice research and practical audition

Kokoro-82M v1.0 is an open-weight text-to-speech model. Its Apache-2.0 model weights and the MIT-licensed Kokoro ONNX wrapper are separate components. We tested an 8-bit ONNX model in an isolated temporary Mac environment; project dependencies and coaching models remain unchanged. The downloaded model file is about88MiB plus a27MiB voices file; runtime dependencies are additional.

**[▶ Listen to Michael and Adam in one video](http://100.64.230.61:8768/kokoro-voice-audition/kokoro-male-voice-audition.mp4)**. Existing Tailscale required. Both American male voices read the same squat instruction; no standalone audio is uploaded. Final H264/AAC MP4 is13.2seconds and163,428bytes. The retained24-hour private review service was used unchanged. A GitHub archive copy is under docs/review-videos.

On the Apple M1 Pro Mac, initial model loading was0.718seconds. Michael's5.29second sample generated in1.390seconds and Adam's4.54second sample in0.608seconds. These are single local test measurements, not production latency or a Pi benchmark. First use was Michael, so cache/warm-up effects are not controlled. No text, workout images or audio were sent to a remote TTS API. The free model and packages were downloaded from their public sources.

The final MP4 passes strict decoding, has H264 video/AAC embedded audio, and both speech windows have measured non-silent levels. The direct private HTTP route returns the exact file as video/mp4 and supports byte-range seeking. Human judgement of voice quality remains with the user. No coaching text, reference model, exercise logic, checkpoints or production voice were changed.

## Alternatives and deployment considerations

- [Kokoro-82M model and licence](https://huggingface.co/hexgrad/Kokoro-82M), [voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md), [Kokoro ONNX wrapper](https://github.com/thewh1teagle/kokoro-onnx): local, English American male voices, compact quantized options. Subjective preference and Pi5 end-to-end latency are not yet measured.
- [Piper](https://github.com/OHF-Voice/piper1-gpl): local neural voices and samples. The current Piper engine is GPL-3.0, and each [voice's model card](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md) needs its own licence check. It is a possible lighter comparison, not automatically preferable in sound.
- [Sherpa-ONNX Kokoro deployment](https://github.com/k2-fsa/sherpa/blob/master/docs/source/onnx/tts/pretrained_models/kokoro.rst) documents CPU deployment and a Raspberry Pi4 benchmark; those Pi4 numbers do not establish performance on the user's Pi5. The Pi5 is not benchmarked in this cycle.

## Next decision

The user chooses whether Michael, Adam or neither sounds suitable. Only then should we test the selected voice on the Pi5 and measure first-sound and full-cue latency under the existing coaching load. Common fixed phrases may be pre-generated; live variable cues still need measured synthesis and delivery latency. No external accounts, paid calls, model training or separate audio publication occurred.
