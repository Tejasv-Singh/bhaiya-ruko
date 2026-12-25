// Decides which seconds of street sound are worth sending to Saaras.
//
// A seller calls out for a second or more, louder than the street around him. Engines and rumble are steady, so
// the gate follows the street's usual loudness and opens when a voice-like sound rises above it. Nothing else
// leaves the phone. It is plain JavaScript with no browser in it, so tests/gate.test.mjs can run it on real audio.

const BLOCK = 0.02                 // seconds of sound looked at in one go
const OPEN = 5, CLOSE = 2.5        // decibels above the street
const START = 0.3, GAP = 0.8       // how long it must last to open, how long a pause may be
const BEFORE = 0.5                 // seconds kept from before it opened
const SHORTEST = 0.9, LONGEST = 6.5
const LIVELY = 1.3                 // decibels a voice changes by from moment to moment. An engine or a horn is smoother

export class Gate {
  constructor(rate, onCall) {
    this.rate = rate
    this.onCall = onCall
    this.size = Math.round(rate * BLOCK)
    this.rest = new Float32Array(0)
    this.past = []                 // blocks before the gate opened
    this.now = null                // blocks since it opened
    this.levels = []               // loudness of the last 12 seconds
    this.street = null
    this.above = 0
    this.quiet = 0
    this.deaf = 0                  // seconds left of not listening, while the phone itself is shouting
    this.level = 0                 // 0 to 1, for the picture
    const w = 2 * Math.PI / rate   // one-pole filters that keep the voice, 250 to 3400 Hz
    this.lowK = 1 - Math.exp(-3400 * w)
    this.highK = 1 - Math.exp(-250 * w)
    this.a = this.b = 0
  }

  hush(seconds) {
    this.deaf = Math.max(this.deaf, seconds)
    this.now = null
    this.past = []
  }

  push(samples) {
    const all = new Float32Array(this.rest.length + samples.length)
    all.set(this.rest)
    all.set(samples, this.rest.length)
    let i = 0
    for (; i + this.size <= all.length; i += this.size) this.block(all.slice(i, i + this.size))
    this.rest = all.slice(i)
  }

  block(x) {
    if (this.deaf > 0) { this.deaf -= BLOCK; this.level = 0; return }
    let sum = 0
    const voice = new Float32Array(x.length)
    for (let i = 0; i < x.length; i++) {
      this.a += this.lowK * (x[i] - this.a)
      this.b += this.highK * (this.a - this.b)
      voice[i] = this.a - this.b
      sum += voice[i] * voice[i]
    }
    const db = 10 * Math.log10(sum / x.length + 1e-10)
    if (this.levels.push(db) > 12 / BLOCK) this.levels.shift()
    // The street's own loudness: what the quieter third of the last 12 seconds sounded like.
    if (this.street === null || this.levels.length % 10 === 0 || this.levels.length >= 12 / BLOCK) {
      if ((this.tick = (this.tick || 0) + 1) % 10 === 1) {
        const sorted = [...this.levels].sort((p, q) => p - q)
        this.street = Math.max(-75, sorted[Math.floor(sorted.length * 0.3)])
      }
    }
    const over = db - this.street
    this.level = Math.max(0, Math.min(1, over / 25))

    if (!this.now) {
      this.past.push(x)
      if (this.past.length > (BEFORE + START) / BLOCK) this.past.shift()
      this.above = over > OPEN && voiced(voice, this.rate) ? this.above + 1 : Math.max(0, this.above - 0.5)
      if (this.above * BLOCK >= START) {
        this.now = this.past
        this.heard = []
        this.past = []
        this.above = 0
        this.quiet = 0
      }
      return
    }
    this.now.push(x)
    this.heard.push(db)
    this.quiet = over < CLOSE ? this.quiet + BLOCK : 0
    if (this.quiet >= GAP || this.now.length * BLOCK >= LONGEST) this.close()
  }

  close() {
    const blocks = this.now
    this.now = null
    this.quiet = 0
    if (!blocks || blocks.length * BLOCK - BEFORE < SHORTEST || lively(this.heard) < LIVELY) return
    const out = new Float32Array(blocks.length * this.size)
    blocks.forEach((b, i) => out.set(b, i * this.size))
    this.onCall(out, this.rate)
  }
}

function lively(levels) {
  let sum = 0
  for (let i = 3; i < levels.length; i++) sum += Math.abs(levels[i] - levels[i - 3])
  return sum / Math.max(1, levels.length - 3)
}

// Does it repeat 80 to 500 times a second, the way a voice does?
function voiced(x, rate) {
  const step = Math.max(1, Math.floor(rate / 8000))
  const n = Math.floor(x.length / step)
  const y = new Float32Array(n)
  for (let i = 0; i < n; i++) y[i] = x[i * step]
  const r = rate / step
  let zero = 1e-9
  for (let i = 0; i < n; i++) zero += y[i] * y[i]
  let best = 0
  for (let lag = Math.floor(r / 500); lag <= Math.min(r / 90, n - 20); lag++) {
    let s = 0
    for (let i = 0; i + lag < n; i++) s += y[i] * y[i + lag]
    best = Math.max(best, s / zero * n / (n - lag))
  }
  return best > 0.45
}

// What Saaras wants: 16 kHz, 16 bit, one channel.
export function wav(x, rate, to = 16000) {
  if (rate !== to) x = resample(x, rate, to)
  let peak = 1e-4
  for (const v of x) peak = Math.max(peak, Math.abs(v))
  const up = Math.min(30, 0.9 / peak)
  const out = new DataView(new ArrayBuffer(44 + x.length * 2))
  const text = (at, s) => [...s].forEach((c, i) => out.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF'); out.setUint32(4, 36 + x.length * 2, true); text(8, 'WAVEfmt ')
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true)
  out.setUint32(24, to, true); out.setUint32(28, to * 2, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true)
  text(36, 'data'); out.setUint32(40, x.length * 2, true)
  x.forEach((v, i) => out.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v * up)) * 32767, true))
  return out.buffer
}

function resample(x, from, to) {
  const ratio = from / to, half = Math.max(1, ratio) * 8
  const out = new Float32Array(Math.floor(x.length / ratio))
  for (let i = 0; i < out.length; i++) {
    const at = i * ratio
    let sum = 0, weight = 0
    for (let j = Math.max(0, Math.ceil(at - half)); j <= Math.min(x.length - 1, at + half); j++) {
      const d = (at - j) / Math.max(1, ratio)
      const w = (d === 0 ? 1 : Math.sin(Math.PI * d) / (Math.PI * d)) * (0.5 + 0.5 * Math.cos(Math.PI * d / 8))
      sum += x[j] * w
      weight += w
    }
    out[i] = sum / weight
  }
  return out
}
