// The sellers: what they are called and what their carts look like, drawn in the five inks of an old matchbox label.

const RED = '#d9281e', GOLD = '#ffb81c', GREEN = '#0b4f45', PAPER = '#fff1cf', INK = '#231012', STEEL = '#9cc0b0'

export const SELLERS = {
  kabadi: { name: 'Kabadiwala', short: 'kabadiwala' },
  sabzi: { name: 'Sabziwala', short: 'sabziwala' },
  phal: { name: 'Fruit seller', short: 'fruit seller' },
  kachra: { name: 'Garbage truck', short: 'garbage truck' },
  doodh: { name: 'Milkman', short: 'milkman' },
  machhi: { name: 'Fish seller', short: 'fish seller' },
  phool: { name: 'Flower seller', short: 'flower seller' },
  kulfi: { name: 'Kulfi and ice cream', short: 'kulfiwala' },
  chaat: { name: 'Snack cart', short: 'snack cart' },
  dhaar: { name: 'Knife sharpener', short: 'knife sharpener' },
  repair: { name: 'Cooker and stove repair', short: 'repairman' },
  razai: { name: 'Quilts and mattresses', short: 'quilt seller' },
  bartan: { name: 'Bartanwala', short: 'bartanwala' },
  kapda: { name: 'Clothes seller', short: 'clothes seller' },
}

// What fills the screen when the phone shouts, and the words it uses when you have not said what you need.
export const SHOUTS = {
  hi: { name: 'Hindi', big: 'भैया, रुको!', line: 'भैया! ओ भैया! रुको, रुको! आ रहे हैं!' },
  mr: { name: 'Marathi', big: 'दादा, थांबा!', line: 'दादा! ओ दादा! थांबा, थांबा! आलोच!' },
  gu: { name: 'Gujarati', big: 'ભાઈ, ઊભા રહો!', line: 'ભાઈ! ઓ ભાઈ! ઊભા રહો, ઊભા રહો! આવીએ છીએ!' },
  pa: { name: 'Punjabi', big: 'ਭਾਈ ਸਾਹਿਬ, ਰੁਕੋ!', line: 'ਭਾਈ ਸਾਹਿਬ! ਰੁਕੋ, ਰੁਕੋ! ਆ ਰਹੇ ਹਾਂ!' },
  bn: { name: 'Bengali', big: 'দাদা, দাঁড়ান!', line: 'দাদা! ও দাদা! দাঁড়ান, দাঁড়ান! আসছি!' },
  kn: { name: 'Kannada', big: 'ಅಣ್ಣಾ, ನಿಲ್ಲಿ!', line: 'ಅಣ್ಣಾ! ಸ್ವಲ್ಪ ನಿಲ್ಲಿ, ನಿಲ್ಲಿ! ಬರ್ತಾ ಇದ್ದೀವಿ!' },
  ta: { name: 'Tamil', big: 'அண்ணா, நில்லுங்க!', line: 'அண்ணா! கொஞ்சம் நில்லுங்க! இதோ வர்றோம்!' },
  te: { name: 'Telugu', big: 'అన్నా, ఆగండి!', line: 'అన్నా! ఆగండి, ఆగండి! వస్తున్నాం!' },
  en: { name: 'English', big: 'Brother, wait!', line: 'Brother! Please wait! We are coming down!' },
}

const tag = (n, a, inner = '') => `<${n} ${Object.entries(a).map(([k, v]) => `${k}="${v}"`).join(' ')}>${inner}</${n}>`
const box = (x, y, w, h, fill, r = 0) => tag('rect', { x, y, width: w, height: h, fill, rx: r })
const dot = (cx, cy, r, fill) => tag('circle', { cx, cy, r, fill })
const path = (d, fill = 'none', stroke = 'none', w = 0) => tag('path', { d, fill, stroke, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })
const spread = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')

const wheel = (x, y, r = 34) => `<g class="wheel">${tag('circle', { cx: x, cy: y, r, fill: 'none', stroke: INK, 'stroke-width': 7 })}` +
  spread(4, i => path(`M${x - r * Math.cos(i * Math.PI / 4)} ${y - r * Math.sin(i * Math.PI / 4)}L${x + r * Math.cos(i * Math.PI / 4)} ${y + r * Math.sin(i * Math.PI / 4)}`, 'none', INK, 3)) + dot(x, y, 6, INK) + '</g>'

// A man walking left, pushing or leading. x is where his hands are, 0 is the road.
const SKIN = ['#b06a3b', '#8f5230', '#c98550']
const man = (x, shirt = PAPER, cap = RED, legs = GREEN, skin = SKIN[(shirt + cap).length + shirt.charCodeAt(1) + cap.charCodeAt(2) & 1 ? 0 : cap === PAPER ? 1 : 2]) =>
  path(`M${x + 46} -96L${x + 24} 0M${x + 54} -96L${x + 84} -4`, 'none', legs, 22) +
  path(`M${x + 24} 0h-18M${x + 84} -4h-18`, 'none', INK, 9) +
  path(`M${x + 28} -196Q${x + 52} -212 ${x + 76} -194L${x + 80} -84Q${x + 52} -74 ${x + 26} -84Z`, shirt) +
  path(`M${x + 46} -182L${x + 14} -146L${x} -118`, 'none', shirt, 17) + dot(x, -116, 9, skin) + box(x + 42, -212, 16, 20, skin) +
  dot(x + 48, -226, 22, skin) + path(`M${x + 27} -224q-8 5 -2 9`, skin) + path(`M${x + 24} -232Q${x + 30} -262 ${x + 58} -256Q${x + 76} -250 ${x + 72} -230Z`, cap) +
  dot(x + 35, -226, 2.6, INK) + path(`M${x + 28} -214q7 -4 13 0`, 'none', INK, 4)

// A flat handcart 200 wide. goods sit on the board at y = -86.
const thela = (goods, man_) => wheel(-150, -34) + wheel(-24, -34) + box(-194, -86, 214, 16, INK) + box(-188, -70, 202, 12, RED) +
  path('M18 -80L44 -116', 'none', INK, 8) + goods + man(44, ...man_)
const heap = (x, y, colour, r = 13) => [[0, 0], [22, 0], [44, 0], [11, -18], [33, -18], [22, -35]].map(([a, b]) => dot(x + a, y + b, r, colour)).join('')
const cycle = (extra, man_) => wheel(-150, -40, 40) + wheel(-20, -40, 40) + path('M-150 -40L-100 -40L-60 -106L-128 -106L-100 -40M-60 -106L-20 -40M-128 -106L-138 -132h-22', 'none', RED, 8) +
  box(-78, -122, 38, 10, INK, 5) + extra + man(26, ...man_)

const CARTS = {
  kabadi: () => thela(box(-186, -146, 64, 60, PAPER) + spread(5, i => box(-186, -138 + i * 11, 64, 3, INK)) + box(-160, -146, 6, 60, RED) +
    box(-114, -170, 44, 84, STEEL, 4) + box(-108, -160, 32, 10, INK) + path('M-58 -86v-44l6 -12v-20h14v20l6 12v44Z', GREEN) + path('M-22 -86v-36l5 -10v-16h12v16l5 10v36Z', GOLD) +
    path('M-180 -152l40 -18l24 12', 'none', INK, 6), [GREEN, PAPER, INK]),
  sabzi: () => thela(heap(-184, -99, RED) + heap(-116, -99, GOLD, 12) + spread(6, i => path(`M${-50 + i * 11} -86q-8 -34 ${i % 2 ? 8 : -4} -46q10 12 4 46Z`, GREEN)) + path('M-160 -146l-6 -14M-140 -146l4 -14', 'none', GREEN, 5), [PAPER, RED, INK]),
  phal: () => thela(spread(4, i => path(`M${-186 + i * 14} -128q-4 34 26 42q-14 -16 -14 -42Z`, GOLD)) + heap(-118, -99, '#f47b20') + heap(-52, -99, RED), [RED, GREEN, INK]),
  kachra: () => path('M-226 -44v-86q0 -10 10 -12l34 -52h48v150Z', GREEN) + path('M-206 -140l24 -40h28v40Z', PAPER) + box(-130, -176, 168, 132, GOLD) + box(-130, -122, 168, 12, RED) +
    path('M-176 -196l-34 -14v34Z', RED) + box(-178, -204, 16, 18, INK) + spread(3, i => dot(-88 + i * 42, -184, 24, i % 2 ? INK : GREEN)) + path('M-60 -92l14 -10v7h26v7h-26v7Z', INK) + dot(-222, -62, 7, PAPER) + wheel(-168, -34) + wheel(-10, -34) + dot(-168, -34, 14, PAPER) + dot(-10, -34, 14, PAPER),
  doodh: () => cycle(path('M-24 -128h52v66q0 8 -8 8h-36q-8 0 -8 -8Z', STEEL) + box(-14, -146, 32, 20, STEEL, 6) + box(-24, -104, 52, 6, INK) + path('M-14 -146q16 -18 32 0', 'none', INK, 5), [PAPER, PAPER, INK]),
  machhi: () => thela(box(-188, -100, 200, 14, PAPER) + spread(4, i => path(`M${-184 + i * 48} -112q18 -20 36 0l12 -10v20l-12 -10q-18 20 -36 0Z`, i % 2 ? RED : STEEL) + dot(-176 + i * 48, -113, 3, INK)) + spread(3, i => path(`M${-160 + i * 48} -138q18 -20 36 0l12 -10v20l-12 -10q-18 20 -36 0Z`, i % 2 ? STEEL : GREEN)), [GOLD, GREEN, INK]),
  phool: () => thela(path('M-170 -86v-118M0 -86v-118M-174 -204H4', 'none', INK, 6) + spread(5, i => spread(6, j => dot(-154 + i * 34, -194 + j * 15, 9, (i + j) % 2 ? '#f47b20' : GOLD))) + heap(-116, -98, RED, 11), [PAPER, GREEN, INK]),
  kulfi: () => thela(box(-176, -160, 150, 74, PAPER, 6) + box(-176, -136, 150, 24, RED) + path('M-100 -160v-116', 'none', INK, 6) + path('M-184 -238q84 -88 168 0Z', RED) + path('M-128 -238q28 -76 56 0Z', PAPER) + path('M-150 -160l10 -30h8l10 30Z', GOLD) + path('M-70 -160l10 -30h8l10 30Z', STEEL), [GREEN, PAPER, INK]),
  chaat: () => thela(box(-180, -158, 82, 72, PAPER) + tag('rect', { x: -180, y: -158, width: 82, height: 72, fill: 'none', stroke: RED, 'stroke-width': 6 }) + heap(-162, -100, GOLD, 11) + path('M-84 -86q34 -76 78 0Z', '#c98a3a') + path('M-58 -120v-20h22v20Z', INK) + path('M-48 -150q-14 -18 0 -34q14 -16 0 -34', 'none', PAPER, 6), [RED, GOLD, INK]),
  dhaar: () => cycle(tag('g', { class: 'wheel fast' }, dot(-140, -150, 28, STEEL) + dot(-140, -150, 7, INK) + path('M-140 -178v14', 'none', INK, 4)) + path('M-112 -152l46 -16', 'none', PAPER, 9) + path('M-168 -166l-26 -14M-172 -152l-30 0M-166 -138l-24 14', 'none', GOLD, 5), [PAPER, GREEN, INK]),
  repair: () => cycle(path('M-186 -132h56v-34q0 -10 -10 -10h-36q-10 0 -10 10Z', STEEL) + box(-164, -188, 12, 12, INK) + path('M-130 -158h26', 'none', INK, 8) + box(-22, -136, 58, 50, INK, 5) + box(-14, -148, 42, 8, RED), [GOLD, RED, INK]),
  razai: () => thela([[-176, RED], [-124, GREEN], [-72, GOLD], [-20, RED]].map(([x, c]) => dot(x + 8, -110, 25, c) + path(`M${x - 6} -110a14 14 0 1 1 14 14a8 8 0 1 1 0 -15`, 'none', PAPER, 4)).join('') + [[-150, GOLD], [-98, RED], [-46, GREEN]].map(([x, c]) => dot(x + 8, -154, 25, c) + path(`M${x - 6} -154a14 14 0 1 1 14 14a8 8 0 1 1 0 -15`, 'none', PAPER, 4)).join(''), [GREEN, PAPER, INK]),
  bartan: () => thela(path('M-184 -86v-30h54v30q-27 14 -54 0Z', STEEL) + box(-190, -120, 66, 8, INK) + path('M-116 -86q-18 -44 14 -52v-16h22v16q32 8 14 52Z', PAPER) + path('M-48 -86v-52h46v52Z', STEEL) + path('M-48 -132q23 -34 46 0', 'none', INK, 5) + box(-170, -148, 40, 26, PAPER, 5), [RED, PAPER, INK]),
  kapda: () => thela(spread(5, i => box(-184, -104 - i * 17, 96, 16, [RED, GOLD, GREEN, PAPER, RED][i]) + box(-184, -98 - i * 17, 96, 3, [GOLD, RED, GOLD, GREEN, PAPER][i])) + path('M-72 -86q-10 -80 34 -86q48 6 40 86Z', PAPER) + path('M-52 -166q14 -26 30 0', 'none', RED, 8), [GOLD, GREEN, INK]),
}

export const cart = who => (CARTS[who] || CARTS.sabzi)()

// The lane as seen from an upstairs window.
export const lane = () => {
  const house = (x, w, h, wall, trim, floors) => box(x, 440 - h, w, h, wall) + box(x - 6, 434 - h, w + 12, 12, trim) +
    spread(floors, f => spread(Math.floor(w / 62), i => box(x + 16 + i * 62, 462 - h + f * 84, 34, 46, i % 3 === f % 2 ? GOLD : trim, 2) + box(x + 12 + i * 62, 508 - h + f * 84, 42, 6, trim)))
  return house(-40, 190, 250, GREEN, PAPER, 2) + house(150, 130, 180, RED, GOLD, 1) + house(284, 210, 300, PAPER, RED, 3) + house(498, 140, 210, GREEN, GOLD, 2) + house(642, 200, 270, RED, PAPER, 3) + house(846, 200, 200, PAPER, GREEN, 2) +
    // washing on a line, a water tank, wires
    path('M284 170Q210 214 150 200', 'none', INK, 2.5) + [[172, RED], [202, GREEN], [234, GOLD]].map(([x, c], i) => path(`M${x} ${[203, 204, 194][i]}h22v32h-22Z`, c)).join('') +
    box(560, 186, 52, 40, INK, 4) + box(556, 180, 60, 9, INK, 4) + path('M-40 150Q200 220 494 128T1040 170M494 138Q760 230 1040 150', 'none', INK, 2) +
    box(488, 120, 8, 320, INK) + path('M470 134h44', 'none', INK, 6) +
    box(-40, 440, 1080, 20, GOLD) + box(-40, 456, 1080, 5, INK) + box(-40, 461, 1080, 200, STEEL)
}

// He sleeps in every lane in India. He lifts his ear when the phone hears something, and his head when someone calls.
export const dog = () => `<g class="dog">${path('M0 0q-8 -34 40 -38q56 -6 82 14q22 10 14 24Z', '#e9b872')}${path('M126 -6q34 6 30 -18', 'none', '#e9b872', 10)}` +
  `<g class="dog-head">${path('M-34 0q-14 -26 14 -34q34 -4 40 16q2 18 -14 18Z', '#e9b872')}${path('M8 -30q-6 16 6 24', 'none', INK, 3)}<g class="dog-ear">${path('M-4 -32q14 -4 16 20q-16 0 -16 -20Z', INK)}</g>${dot(-34, -8, 5, INK)}${path('M-20 -18q5 4 10 0', 'none', INK, 3)}</g></g>`
