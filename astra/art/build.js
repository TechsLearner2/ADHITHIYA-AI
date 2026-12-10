const fs=require('fs');
const sig=fs.readFileSync('/tmp/art/sigils.js','utf8');
const bos=fs.readFileSync('/tmp/art/boss.js','utf8');

// ---- pull out the pieces verbatim, then compact ----
let sigBody=sig.slice(sig.indexOf('const D={'),sig.indexOf('const names=Object.keys(SIG)'));
// the palette lives in sigils.js as D; rename it so it can't collide with the
// game's own identifiers, and keep the reference name the bodies use.
sigBody=sigBody.replace('const D={','const DEVPAL={').replace(/([^A-Za-z_.])D\./g,'$1DEVPAL.');
const helperStart=bos.indexOf('function trunk(');
const bossBody=bos.slice(helperStart,bos.indexOf('function sheet()'));

function compact(s){
  // Correct order:
  //   1. strip line comments while newlines still terminate them
  //   2. strip block comments
  //   3. collapse newlines and runs of spaces
  return s.replace(/\/\/[^\n]*/g,'')            // line comments (newline still present)
          .replace(/\/\*[\s\S]*?\*\//g,'')     // block comments
          .replace(/\n[ \t]*/g,' ')             // newlines -> space
          .replace(/[ \t]{2,}/g,' ')
          .trim();
}

const MODULE=`
/* ===== ASTRADHYAYA ART: deity sigils and warlord bodies =========================
   Hand-built geometric art, no raster assets. Every mark is a path or gradient.
   Wrapped in a factory so the drawing context is a real closure variable --
   capturing it any other way breaks when the game swaps canvases.
   Sigils: 300x300 local space. Bosses: origin at the feet, ~124 units tall.
=================================================================================*/
function ARTX(c){
 const _e=(x,y,rx,ry,f)=>{c.fillStyle=f;c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fill()};
 const _l=(a,b,d,e,col,w=2)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.moveTo(a,b);c.lineTo(d,e);c.stroke()};
 const _p=(pts,f)=>{c.fillStyle=f;c.beginPath();pts.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.closePath();c.fill()};
 const _g=(x,y,r,a,b)=>{const g=c.createRadialGradient(x-r*.3,y-r*.3,r*.1,x,y,r);g.addColorStop(0,a);g.addColorStop(1,b);return g};
 const _v=(y1,y2,a,b)=>{const g=c.createLinearGradient(0,y1,0,y2);g.addColorStop(0,a);g.addColorStop(1,b);return g};
 const _lm=(a,b,d,e,w,hi,lo)=>{_l(a,b,d,e,lo,w+1.6);_l(a,b,d,e,hi,w)};
 const _arc=(x,y,r,a0,a1,col,w)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.arc(x,y,r,a0,a1);c.stroke()};
 const _hex=h=>{h=h.replace('#','');if(h.length===3)h=h.split('').map(x=>x+x).join('');return[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)]};
 const _rgb=(r,g,b)=>'#'+[r,g,b].map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('');
 const _shade=(h,f)=>_rgb(..._hex(h).map(v=>v*f));
 const _tint=(h,f)=>{const[r,g,b]=_hex(h);return _rgb(r+(255-r)*f,g+(255-g)*f,b+(255-b)*f)};
 const TAU=Math.PI*2;
${compact(sigBody)}
${compact(bossBody)}
 return {SIG,BOSS,DEVPAL};
}`;
fs.writeFileSync('/tmp/art/module.js',MODULE);
console.log('module bytes:',MODULE.length,'=',Math.round(MODULE.length/1024),'KB');
