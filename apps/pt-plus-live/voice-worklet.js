class VoiceCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.port.onmessage = ({data}) => {
      if (data.type === "cancel" && data.turn === this.turn) {
        this.buffer = null;
        return;
      }
      if (data.type !== "record") return;
      this.turn = data.turn;
      this.buffer = new Int16Array(48800);
      this.index = this.offset = this.weight = this.total = 0;
    };
  }

  process(inputs) {
    const input = inputs[0]?.[0];
    if (!this.buffer || !input) return true;
    for (const sample of input) {
      this.total += sample;
      this.weight += 1;
      this.offset += 16000;
      if (this.offset >= sampleRate) {
        this.offset -= sampleRate;
        const value = Math.max(-1, Math.min(1, this.total / this.weight));
        this.buffer[this.index++] = Math.round(value * 32767);
        this.total = this.weight = 0;
        if (this.index === this.buffer.length) {
          const pcm = this.buffer.buffer;
          this.port.postMessage({turn: this.turn, pcm}, [pcm]);
          this.index = 0;
          this.buffer = null;
          break;
        }
      }
    }
    return true;
  }
}
registerProcessor("pt-voice-capture", VoiceCaptureProcessor);
