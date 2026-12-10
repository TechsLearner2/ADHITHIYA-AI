// ASTRA projectile art — bespoke geometry for each astra, drawn into the same
// 8-frame sprite-sheet layout the game already caches.
// Local space: origin at the projectile centre, facing +x, ~48 units long.
// Every mark is a path or gradient. No raster.

const TAU = Math.PI * 2;

// ---------- shared vocabulary ----------
const glowAt = (g, x, y, r, col, a) => {
  const gr = g.createRadialGradient(x, y, 0, x, y, r);
  gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.globalAlpha = a; g.fillStyle = gr;
  g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.globalAlpha = 1;
};
const poly = (g, pts, fill) => {
  g.fillStyle = fill; g.beginPath();
  pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
  g.closePath(); g.fill();
};
const line = (g, a, b, c2, d, col, w) => {
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round';
  g.beginPath(); g.moveTo(a, b); g.lineTo(c2, d); g.stroke();
};

// =====================================================================
// FIRE — Agni's astra: a tapered flame body with layered tongues,
// a hard white core and trailing embers.
// =====================================================================
function fire(g, t, f) {
  const flap = Math.sin(t * TAU), flap2 = Math.sin(t * TAU + 2.1);
  glowAt(g, -2, 0, 34, 'rgba(255,110,20,.55)', .9); glowAt(g, -2, 0, 17, 'rgba(255,210,90,.6)', .9);
  // outer tongues (three, offset so it never looks symmetric)
  const tongue = (len, h, col, off) => {
    g.fillStyle = col; g.beginPath();
    g.moveTo(14, 0);
    g.bezierCurveTo(2, -h + flap * 2.4, -len * .55, -h * .8, -len + off, flap2 * 3);
    g.bezierCurveTo(-len * .5, h * .85 - flap2 * 2, 4, h - flap * 2.2, 14, 0);
    g.fill();
  };
  tongue(30, 13, '#d8330f', 2); tongue(25, 9.5, '#ff7a18', 0); tongue(17, 6, '#ffca4a', -1);
  // hard core
  poly(g, [[15, 0], [5, -3.6], [-4 + flap * 1.6, 0], [5, 3.6]], '#fff6dc');
  // shoulder wings, thin and bright — makes it read as an arrow, not a blob
  poly(g, [[12, -3], [-2, -11 + flap], [-6, -3], [10, -1]], 'rgba(255,170,60,.5)');
  poly(g, [[12, 3], [-2, 11 - flap], [-6, 3], [10, 1]], 'rgba(255,170,60,.5)');
  // embers
  for (let i = 0; i < 3; i++) {
    const ex = -24 - i * 6, ey = Math.sin(t * TAU + i * 2) * 4;
    g.globalAlpha = .8 - i * .2; g.fillStyle = i ? '#ff8a2a' : '#ffd98a';
    g.beginPath(); g.arc(ex, ey, 1.5 - i * .3, 0, TAU); g.fill(); g.globalAlpha = 1;
  }
}

// =====================================================================
// WATER — Varuna's astra: a wave crest with a curled lip and foam.
// =====================================================================
function water(g, t, f) {
  const sw = Math.sin(t * TAU) * 1.8;
  glowAt(g, 0, 0, 33, 'rgba(30,130,240,.5)', .9);
  // A wave in profile: trough at the tail, rising to a crest, breaking forward.
  const crest = 18 + sw;                    // crest height
  g.beginPath();
  g.moveTo(-26, 8);
  g.bezierCurveTo(-18, 8, -12, 4, -6, -2);            // trough rising
  g.bezierCurveTo(0, -8, 4, -crest, 13, -crest);      // up the face to the crest
  g.bezierCurveTo(20, -crest, 24, -crest + 5, 24, -crest + 10); // over the top
  g.bezierCurveTo(20, -crest + 13, 14, -crest + 12, 11, -crest + 9); // the hollow under the lip
  g.bezierCurveTo(14, 2, 6, 9, -6, 10);               // back down the front face
  g.bezierCurveTo(-16, 11, -22, 10, -26, 8);          // underside
  g.closePath();
  g.fillStyle = 'rgba(14,72,158,.95)'; g.fill();
  // lit inner face
  g.beginPath();
  g.moveTo(-20, 7);
  g.bezierCurveTo(-12, 5, -6, 1, -1, -4);
  g.bezierCurveTo(3, -8, 6, -crest + 3, 12, -crest + 3);
  g.bezierCurveTo(16, -crest + 3, 18, -crest + 6, 18, -crest + 9);
  g.bezierCurveTo(12, 2, 4, 7, -8, 8);
  g.bezierCurveTo(-14, 8.5, -18, 8, -20, 7);
  g.fillStyle = 'rgba(90,185,255,.92)'; g.fill();
  // the breaking lip: a bright curl that overhangs
  g.strokeStyle = '#e2f4ff'; g.lineWidth = 4; g.lineCap = 'round';
  g.beginPath();
  g.moveTo(23, -crest + 9);
  g.bezierCurveTo(20, -crest + 2, 14, -crest, 10, -crest + 4);
  g.bezierCurveTo(7, -crest + 7, 9, -crest + 11, 13, -crest + 10);
  g.stroke();
  // white water along the crest and spray thrown forward
  for (let i = 0; i < 5; i++) {
    const a = -0.2 - i * 0.34;
    const fx = 14 + Math.cos(a) * (9 + i * 1.6), fy = -crest + 4 + Math.sin(a) * (8 + i * 1.4);
    g.fillStyle = 'rgba(255,255,255,' + (.95 - i * .14) + ')';
    g.beginPath(); g.arc(fx, fy, 2.4 - i * .34, 0, TAU); g.fill();
  }
  g.globalAlpha = .55;
  for (let i = 0; i < 3; i++) line(g, -27 - i * 2, 7 + i * 2, -34 - i * 4, 3 + i * 5, '#a8d8ff', 1.3);
  g.globalAlpha = 1;
}

// =====================================================================
// WIND — Vayu's astra: concentric crescent blades with a sharp leading edge.
// =====================================================================
function wind(g, t, f) {
  const sp = Math.sin(t * TAU);
  glowAt(g, 0, 0, 32, 'rgba(150,240,220,.42)', .85);
  // Three swept talons fanning back from a hard leading point. High contrast:
  // near-white bodies with a dark teal separation so the shapes stay distinct.
  for (let k = 0; k < 3; k++) {
    const spread = (k - 1) * 13 + sp * 2.2;
    const len = 30 - Math.abs(k - 1) * 6;
    g.save();
    g.beginPath();
    g.moveTo(len, 0);                                     // sharp tip, forward
    g.bezierCurveTo(len * .45, spread * .35 - 6, -2, spread - 9, -19, spread - 4);
    g.bezierCurveTo(-6, spread + 1, len * .42, spread * .55 + 4, len, 0);
    g.closePath();
    g.fillStyle = k === 1 ? '#ffffff' : 'rgba(232,255,250,.92)';
    g.fill();
    g.strokeStyle = 'rgba(26,110,104,.85)'; g.lineWidth = 1.8; g.stroke();
    g.restore();
  }
  // dark sockets between the talons give the fan its bite
  for (let k = 0; k < 2; k++) {
    const spread = (k - .5) * 13 + sp * 2.2;
    g.strokeStyle = 'rgba(10,60,58,.75)'; g.lineWidth = 2.6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(20, spread * .3); g.quadraticCurveTo(2, spread, -16, spread * .92); g.stroke();
  }
  // bright forward spike
  poly(g, [[34, 0], [22, -5.5], [24, 0], [22, 5.5]], '#ffffff');
  line(g, 8, 0, 34, 0, 'rgba(255,255,255,.9)', 2.4);
  // airflow trailing behind, short and fast
  for (let i = 0; i < 3; i++) {
    const yy = (i - 1) * 7.5, len2 = 13 + Math.sin(t * TAU + i * 1.6) * 4;
    g.globalAlpha = .75 - i * .16;
    line(g, -14, yy, -14 - len2, yy * 1.55, '#f2fffb', 2.2 - i * .35);
    g.globalAlpha = 1;
  }
}

// =====================================================================
// LIGHTNING — Indra's vajra: a forked bolt, hard white core, branch forks.
// =====================================================================
function lightning(g, t, f) {
  const j = Math.sin(t * TAU * 2) * 1.2;
  glowAt(g, 0, 0, 32, 'rgba(150,120,255,.5)', .9);
  const bolt = (col, w) => {
    g.strokeStyle = col; g.lineWidth = w; g.lineJoin = 'miter'; g.lineCap = 'round';
    g.beginPath();
    g.moveTo(-22, -3); g.lineTo(-8, -1 + j); g.lineTo(-2, -9 + j);
    g.lineTo(4, 1); g.lineTo(10, -7 - j); g.lineTo(16, 0); g.lineTo(24, -2);
    g.stroke();
  };
  bolt('rgba(150,120,255,.75)', 7.5);       // outer haze
  bolt('rgba(200,190,255,.95)', 4);         // mid
  bolt('#fffdf5', 1.8);                     // core
  // forks
  g.strokeStyle = 'rgba(215,205,255,.9)'; g.lineWidth = 1.6;
  g.beginPath(); g.moveTo(-8, -1 + j); g.lineTo(-16, -11); g.stroke();
  g.beginPath(); g.moveTo(4, 1); g.lineTo(6, 12); g.stroke();
  g.beginPath(); g.moveTo(10, -7 - j); g.lineTo(14, -15); g.stroke();
  // vajra prongs at the head
  line(g, 24, -2, 31, -6, '#ffffff', 2);
  line(g, 24, -2, 31, 2, '#ffffff', 2);
  line(g, 24, -2, 32, -2, 'rgba(255,255,255,.8)', 1.4);
}

// =====================================================================
// SERPENT — Naga's astra: a coiled serpent with a head, eye and banding.
// =====================================================================
function serpent(g, t, f) {
  const und = Math.sin(t * TAU);
  glowAt(g, 2, 0, 30, 'rgba(50,220,120,.5)', .9);
  // three stacked coils, back to front, so it reads as coiled not wavy
  const coil = (cx, r, col, w) => {
    g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round';
    g.beginPath(); g.arc(cx, 0, r, Math.PI * .62 + und * .12, Math.PI * 2.42 + und * .12); g.stroke();
  };
  coil(-14, 9.5, 'rgba(16,104,52,.95)', 10);
  coil(-8, 8.5, '#2fc06e', 7.4);
  coil(-8, 8.5, 'rgba(198,255,214,.9)', 2.4);
  coil(2, 7.5, 'rgba(16,104,52,.95)', 9);
  coil(6, 6.8, '#35cc76', 6.4);
  coil(6, 6.8, 'rgba(198,255,214,.85)', 2);
  // scale ticks on the leading coil
  for (let i = 0; i < 7; i++) {
    const a = Math.PI * .7 + i * .38 + und * .12;
    const px = 6 + Math.cos(a) * 6.8, py = Math.sin(a) * 6.8;
    g.strokeStyle = 'rgba(8,74,38,.6)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(px - 1.4, py - 2.4); g.lineTo(px + 1.4, py + 2.4); g.stroke();
  }
  // rising neck to a raised head
  g.strokeStyle = '#37d179'; g.lineWidth = 6.6; g.lineCap = 'round';
  g.beginPath(); g.moveTo(11, 2); g.bezierCurveTo(17, -2, 18, -10, 22, -12); g.stroke();
  g.strokeStyle = 'rgba(205,255,220,.85)'; g.lineWidth = 2;
  g.beginPath(); g.moveTo(11, 2); g.bezierCurveTo(17, -2, 18, -10, 22, -12); g.stroke();
  // head, raised and turned forward
  g.save(); g.translate(22, -12); g.rotate(-.25);
  g.fillStyle = '#3ad97e';
  g.beginPath(); g.ellipse(4, 0, 9, 5.4, 0, 0, TAU); g.fill();
  g.fillStyle = 'rgba(215,255,228,.95)';
  g.beginPath(); g.ellipse(6, -1, 6, 3.2, 0, 0, TAU); g.fill();
  // hood flare
  g.globalAlpha = .4; g.fillStyle = '#8dffc0';
  g.beginPath(); g.ellipse(-2, 0, 10, 8, 0, 0, TAU); g.fill(); g.globalAlpha = 1;
  // eye + tongue
  g.fillStyle = '#0b1f14'; g.beginPath(); g.arc(8, -1.6, 1.7, 0, TAU); g.fill();
  g.fillStyle = '#ffe066'; g.beginPath(); g.arc(8.3, -1.9, .85, 0, TAU); g.fill();
  line(g, 13, 1, 19, -1, '#ff5a6e', 1.3);
  line(g, 19, -1, 23, -3.4, '#ff5a6e', .9);
  line(g, 19, -1, 23, .6, '#ff5a6e', .9);
  g.restore();
}

// =====================================================================
// COSMIC — Brahmastra: a spinning asterisk of light inside a halo ring.
// =====================================================================
function cosmic(g, t, f) {
  const spin = t * TAU;
  glowAt(g, 0, 0, 40, 'rgba(255,215,120,.6)', 1);
  // halo ring with a counter-rotating inner ring
  g.strokeStyle = 'rgba(255,235,170,.85)'; g.lineWidth = 2;
  g.beginPath(); g.arc(0, 0, 17, spin, spin + TAU * .82); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 1.2;
  g.beginPath(); g.arc(0, 0, 11, -spin * 1.4, -spin * 1.4 + TAU * .6); g.stroke();
  // 8 rays, alternating long and short, tapering to points
  g.save(); g.rotate(spin);
  for (let i = 0; i < 8; i++) {
    const a = i * TAU / 8, len = i % 2 ? 13 : 22, wid = i % 2 ? 2.6 : 3.6;
    g.save(); g.rotate(a);
    poly(g, [[4, 0], [len * .6, -wid], [len, 0], [len * .6, wid]], i % 2 ? '#ffd97a' : '#fff6d8');
    g.restore();
  }
  g.restore();
  // blazing core
  poly(g, [[7, 0], [0, -5], [-7, 0], [0, 5]], '#fffdf0');
  g.fillStyle = 'rgba(255,255,255,.9)'; g.beginPath(); g.arc(0, 0, 2.6, 0, TAU); g.fill();
}

// =====================================================================
// NARAYANA — Vishnu's astra: the chakra disc, ring of spokes, bright rim.
// =====================================================================
function narayana(g, t, f) {
  const spin = t * TAU;
  glowAt(g, 0, 0, 38, 'rgba(120,190,255,.6)', 1);
  // outer rim
  g.strokeStyle = '#bfe1ff'; g.lineWidth = 3.2;
  g.beginPath(); g.arc(0, 0, 19, 0, TAU); g.stroke();
  g.strokeStyle = '#ffffff'; g.lineWidth = 1.2;
  g.beginPath(); g.arc(0, 0, 21, 0, TAU); g.stroke();
  // spokes
  g.save(); g.rotate(spin);
  for (let i = 0; i < 12; i++) {
    g.save(); g.rotate(i * TAU / 12);
    line(g, 6, 0, 18, 0, i % 3 ? 'rgba(200,230,255,.8)' : '#ffffff', i % 3 ? 1.4 : 2.2);
    g.restore();
  }
  g.restore();
  // inner hub with a lotus-notched edge
  g.fillStyle = '#7fc4ff'; g.beginPath(); g.arc(0, 0, 7, 0, TAU); g.fill();
  g.fillStyle = '#eaf6ff'; g.beginPath(); g.arc(-1.5, -1.5, 4, 0, TAU); g.fill();
  // forward edge highlight so it reads as moving
  g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 2;
  g.beginPath(); g.arc(0, 0, 19, -0.5, 0.5); g.stroke();
}

// =====================================================================
// ORB — the fallback for anything without its own art. Still a real mote:
// a bright core, a rim, and a soft corona; colour comes from the caller.
// =====================================================================
function orb(g, t, f, col) {
  const pulse = 1 + Math.sin(t * TAU) * .08;
  const cc = col || '#ff8a2a';
  glowAt(g, 0, 0, 26 * pulse, cc, .85);
  glowAt(g, 0, 0, 13 * pulse, '#ffffff', .35);
  g.fillStyle = cc; g.beginPath(); g.arc(0, 0, 8 * pulse, 0, TAU); g.fill();
  g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 1.6;
  g.beginPath(); g.arc(0, 0, 8 * pulse, 0, TAU); g.stroke();
  g.fillStyle = '#ffffff'; g.beginPath(); g.arc(-1.5, -1.5, 3.4, 0, TAU); g.fill();
  // a faint sweeping ring so it animates even when static in colour
  g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 1;
  g.beginPath(); g.arc(0, 0, 12 * pulse, t * TAU, t * TAU + 2.2); g.stroke();
}

const SHOTS = { fire, water, wind, lightning, cosmic, serpent, narayana, orb };
module.exports = { SHOTS };
