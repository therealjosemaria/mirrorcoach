# Michael voice applied to squat coaching

The user chose Michael, the first voice in the Kokoro audition. This cycle replaces the voice in the existing Healthfx squat-teaching video with Kokoro-82M v1.0 ONNX `am_michael`. It preserves all eight original messages, cue starts, captions and coaching decisions. The H264 video stream was copied and verified byte-for-byte identical. The original video and old voice remain in the archive.

**[▶ Watch the Michael-voiced video](http://100.64.230.61:8768/squat-michael-v1/healthfx-squat-coaching-michael.mp4)**. Existing Tailscale connection required; the existing private review service has a 24-hour runtime. One phone-compatible MP4 has all audio embedded. No separate audio files or weights were uploaded. The full video is51.746seconds; teaching begins immediately and the squat demonstration follows.

## Pi 5 voice benchmark

The same quantized Kokoro model and voice files were copied into a temporary isolated environment on the user's Raspberry Pi5. Hashes matched the Mac test. For “Move your feet a little farther apart,” model loading took1.325seconds; synthesis took2.315seconds on the first call and2.278seconds on a warm second call, producing2.517seconds of audio each. Peak process RSS was about290MiB. These are two single-phrase runs under the device's existing conditions, not a statistical performance study.

The Kokoro API used here returns completed audio; warm synthesis must finish before playback in this test. These figures exclude network transport, phone/glasses playback, and concurrent pose inference. They do not establish real-time end-to-end coaching latency. The Pi runtime is in `/tmp`, may disappear on reboot, and no API server or persistent service was installed. Pre-generated fixed phrases are a future latency option; no production deployment is claimed.

## Verification

All eight cue texts and start times equal the prior video; Michael's clips fit with at least1.2seconds between consecutive messages and within the existing introduction caption windows. The encoded video stream hash is exactly unchanged. The output has H264 video and embedded AAC audio; all eight speech windows have normal measured levels, full strict decode succeeds, duration is unchanged, and private HTTP playback, full-file hash and byte-range seeking pass.

638 tests and four subtests passed; two optional tests skipped, with the existing pytest configuration warning. No new pose calls, reference fits, neural training or changes to exercise/coaching logic occurred. The user selected Michael by listening to the prior comparison; the updated whole coaching video is ready for their review.

Source: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx). The experimental model uses Apache-2.0 weights and an MIT wrapper; the downloaded runtime dependencies and their notices remain in temporary local environments.
