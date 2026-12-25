// Hands the microphone's samples to the page in small pieces.
registerProcessor('ear', class extends AudioWorkletProcessor {
  constructor() { super(); this.box = new Float32Array(2048); this.at = 0 }
  process([input]) {
    const x = input[0]
    if (x) for (let i = 0; i < x.length; i++) {
      this.box[this.at++] = x[i]
      if (this.at === this.box.length) { this.port.postMessage(this.box); this.box = new Float32Array(2048); this.at = 0 }
    }
    return true
  }
})
