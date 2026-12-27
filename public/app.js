import { Gate, wav } from './gate.js'
import { SELLERS, SHOUTS, cart, lane, dog } from './sellers.js'

const $ = id => document.getElementById(id)
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids.filter(k => k != null)); return e }
const clock = at => new Date(at).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })
const MINUTE = 60_000

// ---- what this phone remembers -------------------------------------------------------------------------------
const mine = { lang: 'hi', woman: false, home: '', auto: true, topic: '', tasks: [], log: [] }
try { Object.assign(mine, JSON.parse(localStorage.getItem('ruko') || '{}')) } catch { /* private window */ }
let examples = []                                   // tasks shown while the sample street plays, never saved
const save = () => { try { localStorage.setItem('ruko', JSON.stringify(mine)) } catch { /* full or private */ } }
const waiting = () => [...examples, ...mine.tasks].filter(t => !t.done)

// ---- the lane ------------------------------------------------------------------------------------------------
const scene = $('scene')
const NS = 'http://www.w3.org/2000/svg'
scene.innerHTML = lane() + `<g transform="translate(760 540)">${dog()}</g><g id="carts"></g>`
let parked = null
function roll(who) {
  if (parked?.who === who) { clearTimeout(parked.leave) } else {
    parked && away(parked)
    const g = document.createElementNS(NS, 'g')
    g.setAttribute('class', 'cart rolling')
    g.innerHTML = cart(who)
    g.style.transform = 'translate(1260px, 612px) scale(1.18)'
    scene.querySelector('#carts').append(g)
    g.getBoundingClientRect()
    g.style.transform = 'translate(500px, 612px) scale(1.18)'
    parked = { who, g }
    setTimeout(() => g.classList.remove('rolling'), 2600)
  }
  const p = parked
  p.leave = setTimeout(() => away(p), 14_000)
}
function away(p) {
  clearTimeout(p.leave)
  p.g.classList.add('rolling')
  p.g.style.transform = 'translate(-260px, 612px) scale(1.18)'
  setTimeout(() => p.g.remove(), 2700)
  if (parked === p) parked = null
}

// ---- sound ---------------------------------------------------------------------------------------------------
let audio, ear, gate, street, stopSource, wake
const clips = new Map()

async function ready() {
  if (!audio) {
    audio = new AudioContext()
    await audio.audioWorklet.addModule('/ear.js')
    gate = new Gate(audio.sampleRate, called)
    ear = new AudioWorkletNode(audio, 'ear', { numberOfOutputs: 0 })
    ear.port.onmessage = e => { gate.push(e.data); meter() }
    street = audio.createGain()
    street.connect(audio.destination)
  }
  await audio.resume()
}

function meter() {
  $('state').style.setProperty('--level', gate.level.toFixed(2))
  const d = scene.querySelector('.dog')
  d.classList.toggle('up', !!gate.now)
  d.querySelector('.dog-ear').style.transform = `rotate(${-70 * gate.level}deg)`
}

async function sound(url) {
  if (!clips.has(url)) clips.set(url, fetch(url).then(r => { if (!r.ok) throw r; return r.arrayBuffer() }).then(b => audio.decodeAudioData(b)))
  try { return await clips.get(url) } catch (e) { clips.delete(url); throw e }
}

// As loud as a phone can be: only the part of a voice that carries, squeezed and turned up.
async function play(url, loud = true) {
  await ready()
  const buffer = await sound(url)
  const from = audio.createBufferSource()
  from.buffer = buffer
  if (loud) {
    const thin = Object.assign(audio.createBiquadFilter(), { type: 'highpass' })
    thin.frequency.value = 220
    const squeeze = audio.createDynamicsCompressor()
    squeeze.threshold.value = -30
    squeeze.ratio.value = 8
    const up = audio.createGain()
    up.gain.value = 2.6
    from.connect(thin).connect(squeeze).connect(up).connect(audio.destination)
  } else from.connect(audio.destination)
  gate.hush(buffer.duration + 1)                    // it must not hear itself
  street.gain.setTargetAtTime(0.15, audio.currentTime, 0.05)
  from.start()
  await new Promise(done => { from.onended = done })
  street.gain.setTargetAtTime(1, audio.currentTime, 0.3)
}

// ---- listening -----------------------------------------------------------------------------------------------
let on = null                                       // null, 'mic' or 'demo'
const queue = []
let busy = false

function called(samples, rate) {
  if (queue.length > 1) queue.shift()               // a newer call matters more than an old one
  queue.push({ body: wav(samples, rate), at: playhead(), long: samples.length / rate })
  $('state').textContent = 'Heard a voice. Working out who it is…'
  work()
}

async function work() {
  if (busy) return
  busy = true
  while (queue.length && on) {
    const q = queue.shift()
    let got
    try {
      const form = new FormData()
      form.append('audio', new Blob([q.body], { type: 'audio/wav' }), 'street.wav')
      form.append('lang', on === 'demo' ? 'hi' : mine.lang)
      got = await ask('/api/hear', form)
    } catch (e) {
      got = on === 'demo' ? recorded(q) : null
      if (!got) { $('state').textContent = trouble(e); continue }
    }
    if (on) understood(got)
  }
  busy = false
}

async function ask(url, body) {
  const r = await fetch(url, { method: 'POST', body })
  const data = await r.json().catch(() => ({}))
  if (!r.ok) throw Object.assign(new Error(), { kind: data.error })
  return data
}

const trouble = e => ({
  off: 'This copy has no Sarvam key yet. Add one to .env and restart it. "Play me a street" works without it.',
  key: 'Sarvam did not accept the key. Check SARVAM_API_KEY in .env.',
  busy: 'Today\'s listening is used up here. "Play me a street" still works.',
  audio: 'That sound could not be used. Trying the next one.' }[e?.kind] || 'Could not reach the server. It keeps trying.')

const doubts = []                                   // calls we were not sure about
function understood({ heard, who, chance, sure, seconds, from }) {
  if (!who) {
    $('state').textContent = heard ? 'That was people talking, so it stays quiet' : 'Listening to the street'
    $('heard').textContent = heard ? `“${heard}”` : ''
    return
  }
  const name = SELLERS[who]?.name || 'Some other seller'
  $('heard').textContent = `“${heard}”`
  // Sellers call more than once. Two half-sure calls for the same seller count as one sure one.
  const now = Date.now()
  if (!sure) {
    const again = doubts.some(d => d.who === who && now - d.at < 1.5 * MINUTE)
    doubts.push({ who, at: now })
    if (!again) { $('state').textContent = `Maybe a ${(SELLERS[who]?.short || 'seller')}. Waiting for him to call again`; return }
  }
  $('state').textContent = `${name}, ${Math.round(chance * 100)}% sure` + (from !== undefined ? '. This is Sarvam\'s recorded answer' : seconds ? `, understood in ${seconds} s` : '')
  if (SELLERS[who]) seen(who)
}

function seen(who) {
  const now = Date.now()
  roll(who)
  const last = mine.log.findLast(l => l.who === who)
  const same = last && now - last.at < 4 * MINUTE    // still the same visit
  if (on === 'mic' && !same) { mine.log.push({ who, at: now }); mine.log = mine.log.slice(-600); save(); timetable() }
  const task = waiting().find(t => t.who === who && !(t.shouts >= 3 && now - t.last < 4 * MINUTE))
  if (task) {
    if (now - (task.last || 0) < 6000) return
    if (mine.auto || on === 'demo') return stop(task)
    return notice(`${SELLERS[who].name} is outside`, 'Shout to him', () => stop(task))
  }
  if (!waiting().some(t => t.who === who)) notice(`${SELLERS[who].name} is passing`, 'Stop him', () => shout(plain(), SHOUTS[mine.lang], '', who))
}

let noticeTimer
function notice(text, action, run) {
  clearTimeout(noticeTimer)
  $('notice').replaceChildren(el('span', { textContent: text }), el('button', { textContent: action, onclick: () => { $('notice').hidden = true; run() } }))
  $('notice').hidden = false
  noticeTimer = setTimeout(() => { $('notice').hidden = true }, 12_000)
}

// ---- shouting ------------------------------------------------------------------------------------------------
const plain = () => mine.lang === 'hi' && !mine.woman ? '/clips/ruko-hi.mp3' : `/api/ruko/${mine.lang}?woman=${mine.woman ? 1 : 0}`

async function stop(task) {
  task.last = Date.now()
  task.shouts = (task.shouts || 0) + 1
  task.stopped = Date.now()
  save()
  tell(task)
  await shout(task.audio || plain(), { ...SHOUTS[task.lang || mine.lang], line: task.line }, task.means, task.who)
  showTasks()
}

async function shout(url, words, means, who) {
  $('shout-big').textContent = words.big
  $('shout-line').textContent = words.line
  $('shout-means').textContent = means || ''
  $('shout').hidden = false
  $('notice').hidden = true
  const least = new Promise(r => setTimeout(r, 2200))
  try { navigator.vibrate?.([200, 80, 200]) } catch { /* not allowed */ }
  try { await play(url) } catch { try { await play('/clips/ruko-hi.mp3') } catch { /* no sound at all */ } }
  await least
  $('shout').hidden = true
  if (on) $('state').textContent = `Asked the ${SELLERS[who]?.short || 'seller'} to wait. Go down!`
}
$('shout').onclick = () => { $('shout').hidden = true }

function tell(task) {
  if (!mine.topic || on !== 'mic') return
  const name = SELLERS[task.who].name
  fetch('https://ntfy.sh/', { method: 'POST', body: JSON.stringify({
    topic: mine.topic, title: `${name} is outside`, message: `I asked him to wait. ${task.what}.`, priority: 5, tags: ['loudspeaker'] }) }).catch(() => {})
}

// ---- the two buttons -----------------------------------------------------------------------------------------
$('listen').onclick = async () => {
  if (on === 'mic') return quit()
  if (on) quit()
  try {
    await ready()
    // The phone's own clean-up is made for calls and removes far away voices, so it is off.
    const mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: true } })
    const from = audio.createMediaStreamSource(mic)
    from.connect(ear)
    stopSource = () => { from.disconnect(); mic.getTracks().forEach(t => t.stop()) }
  } catch (e) {
    $('state').textContent = e?.name === 'NotAllowedError' ? 'The microphone is blocked. Allow it for this page and press Start listening again.' : 'No microphone found on this device. Try "Play me a street".'
    return
  }
  examples = []
  begin('mic')
  try { wake = await navigator.wakeLock?.request('screen') } catch { /* the screen may switch off */ }
}

let demoStart = 0, script = []
$('demo').onclick = async () => {
  if (on === 'demo') return quit()
  if (on) quit()
  $('demo').disabled = true
  try {
    await ready()
    const [buffer, known, set] = await Promise.all([sound('/clips/street.mp3'), fetch('/clips/street.json').then(r => r.json()), fetch('/clips/examples.json').then(r => r.json())])
    script = known
    examples = set.filter(t => !mine.tasks.some(m => m.who === t.who && !m.done)).map((t, i) => ({ ...t, id: `example${i}`, example: true, lang: 'hi' }))
    showTasks()
    const from = audio.createBufferSource()
    from.buffer = buffer
    from.connect(ear)
    from.connect(street)
    from.onended = () => { if (on === 'demo') setTimeout(() => on === 'demo' && quit('That was the whole street. Now try your own window.'), 6000) }
    stopSource = () => { from.onended = null; try { from.stop() } catch { /* already over */ } from.disconnect() }
    from.start()
    demoStart = audio.currentTime
    begin('demo')
  } catch { $('state').textContent = 'The sample street did not load. Check your connection and try again.' }
  $('demo').disabled = false
}
const playhead = () => on === 'demo' ? audio.currentTime - demoStart : 0
// If Sarvam cannot be reached, the sample street uses the answers it got from Sarvam when it was recorded.
const recorded = q => script.find(s => s.from < q.at && s.to > q.at - q.long)

function begin(how) {
  on = how
  $('heard').textContent = ''
  $('hint').hidden = how === 'demo'
  $('state').textContent = how === 'demo' ? 'Playing a sample street, and listening to it' : 'Listening to the street'
  $('state').classList.add('on')
  $('listen').textContent = how === 'mic' ? 'Stop listening' : 'Start listening'
  $('demo').textContent = how === 'demo' ? 'Stop the street' : 'Play me a street'
  if (how === 'mic') document.querySelector('.window').scrollIntoView({ behavior: 'smooth', block: 'start' })   // the street and its status are at the top
}
function quit(why = 'Not listening') {
  stopSource?.()
  stopSource = null
  queue.length = 0
  gate.hush(0.1)
  wake?.release?.()
  wake = null
  on = null
  $('state').textContent = why
  $('state').classList.remove('on')
  $('listen').textContent = 'Start listening'
  $('demo').textContent = 'Play me a street'
  $('hint').hidden = false
}
document.addEventListener('visibilitychange', async () => {
  if (document.visibilityState === 'visible' && on === 'mic') { audio.resume(); try { wake = await navigator.wakeLock?.request('screen') } catch { /* fine */ } }
})

// ---- what you need -------------------------------------------------------------------------------------------
async function need(fill) {
  const form = new FormData()
  fill(form)
  form.append('lang', mine.lang)
  form.append('home', mine.home)
  form.append('woman', mine.woman)
  $('need-note').textContent = 'Working out what to shout…'
  for (const b of $('need').querySelectorAll('button')) b.disabled = true
  try {
    const got = await ask('/api/tasks', form)
    if (!got.tasks.length) {
      $('need-note').textContent = got.heard ? `“${got.heard}” is not something a street seller can do. Try "old newspapers for the kabadiwala".` : 'Nothing was heard. Try again, a little closer.'
    } else {
      mine.tasks.unshift(...got.tasks.map(t => ({ ...t, id: crypto.randomUUID?.() || String(Math.random()), lang: mine.lang })))
      $('text').value = ''
      $('need-note').textContent = ''
      save()
      showTasks()
    }
  } catch (e) {
    $('need-note').textContent = e.kind ? trouble(e).replace(' "Play me a street" works without it.', '') + ' You can still pick a seller below.' : 'Could not reach the server. Pick a seller below instead.'
    $('quick').open = true
  }
  for (const b of $('need').querySelectorAll('button')) b.disabled = false
}
$('need').onsubmit = e => { e.preventDefault(); const text = $('text').value.trim(); text ? need(f => f.append('text', text)) : $('text').focus() }

let taking
$('say').onclick = async () => {
  if (taking) return taking()
  let mic
  try { await ready(); mic = await navigator.mediaDevices.getUserMedia({ audio: true }) } catch { $('need-note').textContent = 'The microphone is blocked. Type it instead.'; return }
  const bits = [], from = audio.createMediaStreamSource(mic)
  const tape = new AudioWorkletNode(audio, 'ear', { numberOfOutputs: 0 })
  tape.port.onmessage = e => bits.push(e.data)
  from.connect(tape)
  $('say').textContent = 'Done'
  $('say').classList.add('on')
  $('need-note').textContent = 'Say it in any language, then press Done.'
  const timer = setTimeout(() => taking?.(), 14_000)
  taking = () => {
    clearTimeout(timer)
    taking = null
    from.disconnect()
    mic.getTracks().forEach(t => t.stop())
    $('say').textContent = 'Say it'
    $('say').classList.remove('on')
    const all = new Float32Array(bits.length * 2048)
    bits.forEach((b, i) => all.set(b, i * 2048))
    if (all.length < audio.sampleRate * 0.5) { $('need-note').textContent = 'That was too short. Press Say it, speak, then press Done.'; return }
    need(f => f.append('audio', new Blob([wav(all, audio.sampleRate)], { type: 'audio/wav' }), 'need.wav'))
  }
}

function showTasks() {
  const icon = who => { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '-236 -290 400 310'); s.setAttribute('aria-hidden', 'true'); s.innerHTML = cart(who); return s }
  $('tasks').replaceChildren(...waiting().map(t => el('li', {}, icon(t.who),
    el('div', {},
      el('b', { textContent: t.what }), `, ${SELLERS[t.who].name}${t.example ? ' (example)' : ''}`,
      el('p', { className: 'line', textContent: t.line, lang: t.lang || 'hi' }),
      t.means ? el('p', { className: 'means', textContent: t.means }) : null,
      t.stopped ? el('p', { className: 'stopped', textContent: `Stopped him at ${clock(t.stopped)}. Is it done?` }) : null),
    el('div', { className: 'acts' },
      ...(t.stopped ? [el('button', { textContent: 'Done', className: 'main', onclick: () => finish(t) }), el('button', { textContent: 'Keep waiting', onclick: () => { t.stopped = null; t.shouts = 0; save(); showTasks() } })]
        : [el('button', { textContent: 'Hear the shout', onclick: () => shout(t.audio || plain(), { ...SHOUTS[t.lang || mine.lang], line: t.line }, t.means, t.who) }), el('button', { textContent: 'Remove', onclick: () => finish(t) })])))))
}
function finish(t) {
  examples = examples.filter(x => x !== t)
  mine.tasks = mine.tasks.filter(x => x !== t)
  save()
  showTasks()
}
for (const [who, s] of Object.entries(SELLERS)) {
  $('chips').append(el('button', { type: 'button', textContent: s.name, onclick: () => {
    if (mine.tasks.some(t => t.who === who && !t.done)) return
    mine.tasks.unshift({ id: String(Math.random()), who, what: 'Just stop him', line: SHOUTS[mine.lang].line, means: '', audio: plain(), lang: mine.lang })
    save()
    showTasks()
  } }))
}

// ---- the street's timetable ----------------------------------------------------------------------------------
const FROM = 6, TO = 21
let sampleWeek = false
function timetable() {
  let log = mine.log
  if (sampleWeek) {
    const day = new Date(); day.setHours(0, 0, 0, 0)
    const usual = { kachra: [7.2, .15, 7], doodh: [7.8, .3, 7], sabzi: [9.4, .4, 6], kabadi: [11.3, .5, 3], chaat: [17.5, .5, 5] }
    log = Object.entries(usual).flatMap(([who, [h, spread, n]], k) => Array.from({ length: n }, (_, i) => ({ who, at: +day - i * 864e5 + (h + spread * Math.sin(i * 2.7 + k)) * 36e5 })))
  }
  const by = Object.groupBy ? Object.groupBy(log, l => l.who) : log.reduce((o, l) => ((o[l.who] ??= []).push(l), o), {})
  const hour = at => { const d = new Date(at); return d.getHours() + d.getMinutes() / 60 }
  const rows = Object.entries(by).map(([who, visits]) => {
    const hours = visits.map(v => hour(v.at)).sort((a, b) => a - b)
    const middle = hours[hours.length >> 1], days = new Set(visits.map(v => new Date(v.at).toDateString())).size
    return { who, hours, middle, days }
  }).sort((a, b) => a.middle - b.middle)
  if (!rows.length) {
    $('when').replaceChildren(el('p', { textContent: 'It fills in by itself. After a few days you know when the kabadiwala usually comes.' }),
      el('button', { type: 'button', textContent: 'Show me an example week', onclick: () => { sampleWeek = true; timetable() } }))
    return
  }
  const say = h => clock(new Date(2026, 0, 1, Math.floor(h), Math.round(h % 1 * 12) * 5))
  $('when').replaceChildren(el('div', { className: 'day' },
    ...rows.flatMap(r => [
      el('div', { className: 'name' }, SELLERS[r.who].name, el('small', { textContent: r.days > 1 ? `usually ${say(r.middle)}, ${r.days} days` : `came at ${say(r.middle)}` })),
      el('div', { className: 'track' }, ...r.hours.map(h => { const i = el('i'); i.style.left = `${Math.max(0, Math.min(100, (h - FROM) / (TO - FROM) * 100))}%`; return i }))]),
    el('div'), el('div', { className: 'hours' }, ...['6 am', '9', '12', '3', '6', '9 pm'].map(t => el('span', { textContent: t })))),
    ...(sampleWeek ? [el('p', { className: 'note', textContent: 'This is an example, not your street.' }), el('button', { type: 'button', textContent: 'Hide the example', onclick: () => { sampleWeek = false; timetable() } })] : []))
}

// ---- settings ------------------------------------------------------------------------------------------------
$('lang').append(...Object.entries(SHOUTS).map(([k, s]) => el('option', { value: k, textContent: s.name })))
$('lang').value = mine.lang; $('voice').value = mine.woman ? '1' : ''; $('home').value = mine.home; $('auto').value = mine.auto ? '1' : ''
$('lang').onchange = () => { mine.lang = $('lang').value; save() }
$('voice').onchange = () => { mine.woman = !!$('voice').value; save() }
$('home').onchange = () => { mine.home = $('home').value.trim(); save() }
$('auto').onchange = () => { mine.auto = !!$('auto').value; save() }
function pinging() {
  $('ping').textContent = mine.topic ? 'Send a test' : 'Set up'
  if (!mine.topic) return
  const link = `https://ntfy.sh/${mine.topic}`
  $('ping-note').replaceChildren('Open this on your own phone and allow notifications: ', el('a', { href: link, textContent: link.replace('https://', ''), target: '_blank', rel: 'noopener' }), '. Keep it to yourself: anyone with it sees the pings.')
}
$('ping').onclick = async () => {
  if (!mine.topic) {
    mine.topic = 'ruko-' + Array.from(crypto.getRandomValues(new Uint8Array(9)), b => 'abcdefghjkmnpqrstuvwxyz23456789'[b % 31]).join('')
    save()
    return pinging()
  }
  try {
    await fetch('https://ntfy.sh/', { method: 'POST', body: JSON.stringify({ topic: mine.topic, title: 'Kabadiwala is outside', message: 'This is a test from your window.', priority: 5 }) })
    $('ping').textContent = 'Sent'
    setTimeout(pinging, 2500)
  } catch { $('ping').textContent = 'Not sent. Try again' }
}

showTasks()
timetable()
pinging()
