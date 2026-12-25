// node tests/gate.test.mjs      Does the gate open for a seller and stay shut for an engine?
import assert from 'node:assert/strict'
import { Gate, wav } from '../public/gate.js'

const RATE = 48000
const noise = (() => { let s = 7; return () => { s = (s * 16807) % 2147483647; return s / 1073741824 - 1 } })()
const street = seconds => { let low = 0; return Float32Array.from({ length: seconds * RATE }, () => { low += 0.02 * (noise() - low); return low * 0.4 + noise() * 0.004 }) }
// Syllables: a buzzy voice at 220 Hz that swells and fades five times a second.
const cry = (x, from, to, loud = 0.25) => { for (let i = from * RATE; i < to * RATE; i++) { const t = i / RATE; let v = 0; for (let k = 1; k < 9; k++) v += Math.sin(2 * Math.PI * 220 * k * t) / k; x[i] += v * loud * (0.08 + 0.92 * Math.sin(Math.PI * 5 * t) ** 2) } return x }
const engine = (x, from, to) => { for (let i = from * RATE; i < to * RATE; i++) { const t = i / RATE; x[i] += 0.5 * (2 * ((90 * t) % 1) - 1) * Math.exp(-(((t - (from + to) / 2) / 1.5) ** 2)) } return x }
const run = x => { const got = []; let at = 0; const g = new Gate(RATE, s => got.push([at - s.length / RATE, at])); for (let i = 0; i < x.length; i += 2048) { at = (i + 2048) / RATE; g.push(x.subarray(i, i + 2048)) } return got }

let got = run(cry(street(20), 9, 12))
assert.equal(got.length, 1, 'one call, one clip')
assert.ok(got[0][0] < 9 && got[0][1] > 12, `the clip holds the whole call: ${got}`)
assert.equal(run(street(30)).length, 0, 'an empty street sends nothing')
assert.equal(run(engine(street(20), 6, 12)).length, 0, 'a scooter sends nothing')

const g = new Gate(RATE, () => assert.fail('it heard itself'))
const x = cry(street(20), 9, 12)
g.push(x.subarray(0, 8 * RATE)); g.hush(6); g.push(x.subarray(8 * RATE))

const file = Buffer.from(wav(cry(new Float32Array(RATE), 0, 1), RATE))
assert.equal(file.toString('ascii', 0, 4), 'RIFF')
assert.equal(file.readUInt32LE(24), 16000)
assert.equal(file.length, 44 + 16000 * 2)
console.log('gate: all good')
