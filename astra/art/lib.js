// Drawing vocabulary mirrored from the game so previews match in-game rendering.
const{Canvas}=require('skia-canvas');
const TAU=Math.PI*2;
let c, CC=new Map();
const _hex=h=>{h=h.replace('#','');if(h.length===3)h=h.split('').map(x=>x+x).join('');return[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)]};
const _rgb=(r,g,b)=>'#'+[r,g,b].map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('');
const _shade=(h,f)=>_rgb(..._hex(h).map(v=>v*f));
const _tint=(h,f)=>{const[r,g,b]=_hex(h);return _rgb(r+(255-r)*f,g+(255-g)*f,b+(255-b)*f)};
const _e=(x,y,rx,ry,f)=>{c.fillStyle=f;c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);c.fill()};
const _l=(a,b,d,e,col,w=2)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.moveTo(a,b);c.lineTo(d,e);c.stroke()};
const _p=(pts,f)=>{c.fillStyle=f;c.beginPath();pts.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.closePath();c.fill()};
const _g=(x,y,r,a,b)=>{const g=c.createRadialGradient(x-r*.3,y-r*.3,r*.1,x,y,r);g.addColorStop(0,a);g.addColorStop(1,b);return g};
const _v=(y1,y2,a,b)=>{const g=c.createLinearGradient(0,y1,0,y2);g.addColorStop(0,a);g.addColorStop(1,b);return g};
const _lm=(a,b,d,e,w,hi,lo)=>{_l(a,b,d,e,lo,w+1.6);_l(a,b,d,e,hi,w)};
const _arc=(x,y,r,a0,a1,col,w)=>{c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.arc(x,y,r,a0,a1);c.stroke()};
// make every primitive take the target context as first arg, so several
// canvases can be drawn in one pass without rebinding global state
function wrap(ctx){
  const TAU=Math.PI*2;
  const _hex=h=>{h=h.replace('#','');if(h.length===3)h=h.split('').map(x=>x+x).join('');return[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)]};
  const _rgb=(r,g,b)=>'#'+[r,g,b].map(v=>Math.max(0,Math.min(255,Math.round(v))).toString(16).padStart(2,'0')).join('');
  const A={ctx,p:ctx,TAU,_hex,_rgb};
  A._shade=(h,f)=>_rgb(..._hex(h).map(v=>v*f));
  A._tint=(h,f)=>{const[r,g,b]=_hex(h);return _rgb(r+(255-r)*f,g+(255-g)*f,b+(255-b)*f)};
  A._e=(x,y,rx,ry,f)=>{ctx.fillStyle=f;ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,TAU);ctx.fill()};
  A._l=(a,b,d,e,col,w=2)=>{ctx.strokeStyle=col;ctx.lineWidth=w;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(d,e);ctx.stroke()};
  A._p=(pts,f)=>{ctx.fillStyle=f;ctx.beginPath();pts.forEach((q,i)=>i?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1]));ctx.closePath();ctx.fill()};
  A._g=(x,y,r,a,b)=>{const g=ctx.createRadialGradient(x-r*.3,y-r*.3,r*.1,x,y,r);g.addColorStop(0,a);g.addColorStop(1,b);return g};
  A._v=(y1,y2,a,b)=>{const g=ctx.createLinearGradient(0,y1,0,y2);g.addColorStop(0,a);g.addColorStop(1,b);return g};
  A._lm=(a,b,d,e,w,hi,lo)=>{A._l(a,b,d,e,lo,w+1.6);A._l(a,b,d,e,hi,w)};
  A._arc=(x,y,r,a0,a1,col,w)=>{ctx.strokeStyle=col;ctx.lineWidth=w;ctx.beginPath();ctx.arc(x,y,r,a0,a1);ctx.stroke()};
  return A;
}
function mk(w,h){const cv=new Canvas(w,h);return{cv,A:wrap(cv.getContext('2d'))}}
function canvas(w,h){const cv=new Canvas(w,h);c=cv.getContext('2d');return cv}
module.exports={Canvas,TAU,_hex,_shade,_tint,_e,_l,_p,_g,_v,_lm,_arc,canvas,ctx:()=>c,wrap,mk};
