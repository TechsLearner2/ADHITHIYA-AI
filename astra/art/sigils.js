const L=require('/tmp/art/lib.js');
let c,TAU,_hex,_shade,_tint,_e,_l,_p,_g,_v,_lm,_arc;
function bind(A){c=A.ctx;TAU=A.TAU;_hex=A._hex;_shade=A._shade;_tint=A._tint;_e=A._e;_l=A._l;_p=A._p;_g=A._g;_v=A._v;_lm=A._lm;_arc=A._arc}

// palette keyed to the game's DEVA colours
const D={
 brahma:['#ffe49a','#8a5a1a'], vishnu:['#7fb8ff','#1a3a8a'], shiva:['#8dd8ff','#3a4a9a'],
 indra:['#9fb8ff','#3a4a8a'], agni:['#ff9a48','#8a2a10'], varuna:['#6bd9ff','#10708a'],
 vayu:['#d9f5ff','#1a7a6a'], surya:['#ffcf5a','#a04a00'], yama:['#b9a6ff','#3a2a6a'],
 naga:['#7dff9a','#1a6a3a'], durga:['#ff9aab','#8a2040'], other:['#c9c9d9','#4a4460']
};

function plate(acc){ // shared heraldic plate
  const w=300,h=300,cx=150,cy=150,R=124;
  const bg=c.createRadialGradient(cx,cy-R*.25,R*.1,cx,cy,R*1.55);
  bg.addColorStop(0,_shade(acc[1],1.15));bg.addColorStop(.55,_shade(acc[1],.42));bg.addColorStop(1,'#060409');
  c.fillStyle=bg;c.fillRect(0,0,w,h);
  c.strokeStyle=_shade(acc[0],.5);c.lineWidth=1.6;c.beginPath();c.arc(cx,cy,R,0,TAU);c.stroke();
  c.strokeStyle=_shade(acc[0],.22);c.lineWidth=8;c.beginPath();c.arc(cx,cy,R+7,0,TAU);c.stroke();
  for(let i=0;i<36;i++){const a=i*TAU/36,r0=R+12,r1=R+(i%9===0?26:18);
    c.strokeStyle=_shade(acc[0],i%9===0?.8:.26);c.lineWidth=i%9===0?2.6:1.2;
    c.beginPath();c.moveTo(cx+Math.cos(a)*r0,cy+Math.sin(a)*r0);c.lineTo(cx+Math.cos(a)*r1,cy+Math.sin(a)*r1);c.stroke()}
  return {cx,cy,R,s:R/124};
}
const halo=(x,y,r,col,al=.5)=>{const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,col);g.addColorStop(1,'rgba(0,0,0,0)');c.globalAlpha=al;c.fillStyle=g;
  c.beginPath();c.arc(x,y,r,0,TAU);c.fill();c.globalAlpha=1};

const SIG={};

/* BRAHMA — four masked faces (the four heads), lotus base. Masks are stylised,
   eyes are slits: no mouth, no smile. */
SIG.brahma=()=>{const acc=D.brahma,{cx,cy,R,s}=plate(acc);
  halo(cx,cy-6*s,74*s,acc[0],.24);
  // four-petal lotus ring
  for(let i=0;i<4;i++){const a=i*TAU/4+Math.PI/4;
    c.save();c.rotate(0);
    c.fillStyle=i%2?_shade(acc[0],.30):_shade(acc[0],.20);
    c.beginPath();
    const px=cx+Math.cos(a)*0,py=cy+74*s;
    c.moveTo(cx,cy+52*s);
    c.quadraticCurveTo(cx+Math.cos(a)*56*s,cy+Math.sin(a)*20*s+40*s,cx+Math.cos(a)*30*s,cy+Math.sin(a)*54*s+40*s);
    c.quadraticCurveTo(cx-Math.cos(a)*10*s,cy+Math.sin(a)*20*s+40*s,cx,cy+52*s);
    c.fill();c.restore()}
  // lotus cup
  _p([[cx-52*s,cy+52*s],[cx+52*s,cy+52*s],[cx+30*s,cy+70*s],[cx-30*s,cy+70*s]],_v(cy+52*s,cy+70*s,_shade(acc[0],.55),_shade(acc[0],.22)));
  // HAMSA: body, S-neck, beak — a clean swan profile
  c.fillStyle=_v(cy-30*s,cy+30*s,'#fffdf2',_shade(acc[0],.72));
  c.beginPath();
  c.ellipse(cx+2*s,cy+10*s,46*s,26*s,-.10,0,TAU);c.fill();
  // tail feathers
  _p([[cx+34*s,cy-4*s],[cx+62*s,cy-24*s],[cx+56*s,cy+2*s],[cx+66*s,cy+8*s],[cx+40*s,cy+16*s]],_shade(acc[0],.80));
  // neck: S-curve
  c.strokeStyle='#fffdf2';c.lineWidth=15*s;c.lineCap='round';c.beginPath();
  c.moveTo(cx-26*s,cy+2*s);c.bezierCurveTo(cx-44*s,cy-24*s,cx-18*s,cy-44*s,cx-30*s,cy-62*s);c.stroke();
  // head + beak
  _e(cx-32*s,cy-66*s,13*s,10*s,'#fffdf2');
  _p([[cx-44*s,cy-68*s],[cx-58*s,cy-63*s],[cx-44*s,cy-61*s]],'#e8b24a');
  _e(cx-35*s,cy-69*s,2.4*s,2.4*s,'#1a1008');
  // red beak-base mark
  _e(cx-42*s,cy-70*s,3.2*s,3.2*s,'#c8302a');
  _arc(cx-32*s,cy-66*s,13*s,0,TAU,'rgba(255,240,190,.7)',1.4*s)};

/* VISHNU — sudarshana: 54 blades, hub with three jewels */
SIG.vishnu=()=>{const acc=D.vishnu,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,0,108*s,acc[0],.26);
  for(let i=0;i<54;i++){const a=i*TAU/54,r0=68*s,r1=(i%2?96:88)*s;
    c.strokeStyle=i%3?'#cfe4ff':'#fff4c8';c.lineWidth=(i%3?2:2.8)*s;c.lineCap='round';
    c.beginPath();c.moveTo(Math.cos(a)*r0,Math.sin(a)*r0);
    c.lineTo(Math.cos(a+.055)*r1,Math.sin(a+.055)*r1);c.stroke()}
  c.strokeStyle='#fff0c0';c.lineWidth=5*s;c.beginPath();c.arc(0,0,64*s,0,TAU);c.stroke();
  for(let i=0;i<8;i++){const a=i*TAU/8;c.save();c.rotate(a);
    _p([[16*s,-11*s],[52*s,-5*s],[58*s,0],[52*s,5*s],[16*s,11*s]],'#2a4a9a');c.restore()}
  const hub=c.createRadialGradient(-6*s,-6*s,2,0,0,26*s);
  hub.addColorStop(0,'#ffffff');hub.addColorStop(.5,'#8fc0ff');hub.addColorStop(1,'#1a3a8a');
  c.fillStyle=hub;c.beginPath();c.arc(0,0,24*s,0,TAU);c.fill();
  for(let i=0;i<3;i++){const a=i*TAU/3-Math.PI/2;_e(Math.cos(a)*34*s,Math.sin(a)*34*s,3.2*s,3.2*s,'#fff4c8')}
  c.restore()};

/* SHIVA — trishul with true three prongs, damaru, crescent */
SIG.shiva=()=>{const acc=D.shiva,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,-14*s,96*s,acc[0],.22);
  _lm(0,92*s,0,-26*s,6.5*s,_shade(acc[0],1.05),_shade(acc[0],.45));
  // crossbar
  _p([[-30*s,-30*s],[30*s,-30*s],[26*s,-22*s],[-26*s,-22*s]],'#eef4ff');
  // three straight tines
  for(const [dx,h,w] of [[0,56,6],[-22,40,5],[22,40,5]]){
    _lm(dx*s,-26*s,dx*s,-26*s-h*s,w*s,'#f8faff','#5a7a9a');
    _p([[dx*s,-26*s-h*s],[dx*s-w*2.4*s,-26*s-h*s+w*3.6*s],[dx*s+w*2.4*s,-26*s-h*s+w*3.6*s]],'#ffffff');
  }
  // damaru at the base
  _p([[-19*s,56*s],[19*s,56*s],[7*s,70*s],[19*s,86*s],[-19*s,86*s],[-7*s,70*s]],_v(56*s,86*s,'#9a7a44','#2e1c08'));
  _arc(0,70*s,15*s,0,TAU,'#ffeeb8',2*s);
  for(const sg of [-1,1]){_e(sg*20*s,64*s,3*s,3*s,'#ffeeb8')}
  c.restore()};

/* INDRA — vajra: two opposed hammered heads, banded waist, rays */
SIG.indra=()=>{const acc=D.indra,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);c.rotate(-Math.PI/2);
  halo(0,0,104*s,acc[0],.24);
  // waist: narrow grip
  c.fillStyle=_v(-22*s,22*s,'#f6e6b0','#5a4408');
  c.beginPath();c.moveTo(-15*s,-22*s);c.lineTo(15*s,-22*s);c.lineTo(19*s,22*s);c.lineTo(-19*s,22*s);c.closePath();c.fill();
  for(let i=-2;i<=2;i++)_l(-18*s,i*8*s,18*s,i*8*s,'rgba(80,60,8,.6)',1.7*s);
  // two lotus-bulb heads, each flaring into 5 curling prongs
  for(const sg of [-1,1]){
    const bulb=c.createRadialGradient(sg*30*s,-8*s,3,sg*34*s,0,30*s);
    bulb.addColorStop(0,'#fffde8');bulb.addColorStop(.5,'#efd478');bulb.addColorStop(1,'#7a5c0c');
    c.fillStyle=bulb;
    c.beginPath();
    c.moveTo(sg*17*s,-19*s);
    c.quadraticCurveTo(sg*34*s,-34*s,sg*50*s,-20*s);
    c.quadraticCurveTo(sg*58*s,0,sg*50*s,20*s);
    c.quadraticCurveTo(sg*34*s,34*s,sg*17*s,19*s);
    c.closePath();c.fill();
    // 5 prongs fanning out, curling back
    for(let i=0;i<5;i++){
      const py=(i-2)*9*s;
      const tipx=sg*(64+Math.abs(i-2)*-5)*s, tipy=py*2.9*s;
      c.strokeStyle='#fffdf2';c.lineWidth=(i===2?6:4.4)*s;c.lineCap='round';
      c.beginPath();
      c.moveTo(sg*46*s,py*.7*s);
      c.quadraticCurveTo(sg*62*s,py*1.5*s,tipx,tipy);c.stroke();
      _e(tipx,tipy,3*s,3*s,'#fffef8');
    }
    // collar
    c.strokeStyle='#ffeeb0';c.lineWidth=3.2*s;
    c.beginPath();c.ellipse(sg*19*s,0,3.6*s,20*s,0,0,TAU);c.stroke();
  }
  _e(0,0,7.5*s,7.5*s,'#fffef8');_arc(0,0,12*s,0,TAU,'#ffeeb0',1.8*s);
  c.restore()};

/* AGNI — three flame tongues on an altar, radiating sun-lines */
SIG.agni=()=>{const acc=D.agni,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,10*s,110*s,'#ff8a3a',.30);
  for(let i=0;i<18;i++){const a=i*TAU/18;c.strokeStyle=_shade(acc[0],i%2?.85:.30);c.lineWidth=2*s;
    c.beginPath();c.moveTo(Math.cos(a)*78*s,Math.sin(a)*78*s);c.lineTo(Math.cos(a)*96*s,Math.sin(a)*96*s);c.stroke()}
  const flame=(h,wd,col,o)=>{c.save();c.translate(0,o);c.fillStyle=col;c.beginPath();
    c.moveTo(0,-h*s);c.bezierCurveTo(wd*s,-h*.62*s,wd*.62*s,-h*.22*s,0,0);
    c.bezierCurveTo(-wd*.62*s,-h*.22*s,-wd*s,-h*.62*s,0,-h*s);c.fill();c.restore()};
  // two side tongues of flame, curling outward from the altar
  for(const sg of [-1,1]){
    c.save();c.translate(sg*36*s,32*s);
    const g2=c.createLinearGradient(0,-34*s,0,2*s);
    g2.addColorStop(0,_shade(acc[0],.30));g2.addColorStop(1,_shade(acc[0],.75));
    c.fillStyle=g2;c.beginPath();
    c.moveTo(sg*2*s,2*s);
    c.bezierCurveTo(sg*22*s,-6*s,sg*26*s,-22*s,sg*14*s,-34*s);
    c.bezierCurveTo(sg*20*s,-16*s,sg*6*s,-8*s,sg*2*s,2*s);
    c.fill();c.restore()}
  flame(98,36,'#c0300a',32*s);flame(78,28,'#ff7a2a',30*s);flame(52,18,'#ffd24a',28*s);flame(26,9,'#fff8e0',26*s);
  // altar
  _p([[-52*s,32*s],[52*s,32*s],[40*s,46*s],[-40*s,46*s]],_v(32*s,46*s,_shade(acc[1],1.3),'#1a0a04'));
  c.restore()};

/* VARUNA — pasha noose coiled over a makara wave */
SIG.varuna=()=>{const acc=D.varuna,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,0,102*s,acc[0],.24);
  // wave beneath
  for(let k=0;k<2;k++){c.strokeStyle=k?'#4ac0e8':'#1a6a8a';c.lineWidth=(5-k*1.5)*s;c.lineCap='round';
    c.beginPath();for(let i=0;i<=40;i++){const x=-86*s+i*4.3*s,y=Math.sin(i*.24+k*1.6)*12*s+58*s+k*10*s;
      i?c.lineTo(x,y):c.moveTo(x,y)}c.stroke()}
  // the pasha: a thick rope circle with twist bars
  const cxr=0,cyr=-14*s,Rr=58*s;
  c.strokeStyle=_shade(acc[0],.62);c.lineWidth=13*s;
  c.beginPath();c.arc(cxr,cyr,Rr,0,TAU);c.stroke();
  c.strokeStyle='#a8ecff';c.lineWidth=8*s;
  c.beginPath();c.arc(cxr,cyr,Rr,0,TAU);c.stroke();
  // twist bars around the rope
  for(let i=0;i<26;i++){const a=i*TAU/26;
    const x1=cxr+Math.cos(a)*(Rr-6*s),y1=cyr+Math.sin(a)*(Rr-6*s);
    const x2=cxr+Math.cos(a+.10)*(Rr+6*s),y2=cyr+Math.sin(a+.10)*(Rr+6*s);
    c.strokeStyle=i%2?'rgba(20,90,120,.75)':'rgba(220,250,255,.75)';c.lineWidth=1.8*s;
    c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()}
  // knot at the bottom, with two rope ends
  _e(0,cyr+Rr,11*s,9*s,'#d8f8ff');_arc(0,cyr+Rr,11*s,0,TAU,'#1a6a8a',2.4*s);
  c.strokeStyle='#a8ecff';c.lineWidth=5*s;c.lineCap='round';
  c.beginPath();c.moveTo(-8*s,cyr+Rr+6*s);c.quadraticCurveTo(-26*s,cyr+Rr+22*s,-40*s,cyr+Rr+12*s);c.stroke();
  c.beginPath();c.moveTo(8*s,cyr+Rr+6*s);c.quadraticCurveTo(26*s,cyr+Rr+24*s,42*s,cyr+Rr+16*s);c.stroke();
  c.restore()};

/* VAYU — triple counter-rotating wind spiral */
SIG.vayu=()=>{const acc=D.vayu,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,0,108*s,acc[0],.20);
  for(let k=0;k<3;k++){c.save();c.rotate(k*TAU/3);
    c.strokeStyle=['#b8fff0','#7fe8d0','#eafffa'][k];c.lineWidth=(5.5-k*1.2)*s;c.lineCap='round';
    c.beginPath();for(let i=0;i<=46;i++){const t=i/46,a=t*TAU*1.55,r=(7+t*82)*s;
      const x=Math.cos(a)*r,y=Math.sin(a)*r;i?c.lineTo(x,y):c.moveTo(x,y)}c.stroke();c.restore()}
  for(let i=0;i<9;i++){const a=i*TAU/9;c.strokeStyle='rgba(190,255,240,.34)';c.lineWidth=1.3*s;
    c.beginPath();c.arc(0,0,(46+i*6.5)*s,a,a+1.0);c.stroke()}
  _e(0,0,7*s,7*s,'#ffffff');
  c.restore()};

/* SURYA — twelve aditya rays, no face: a true solar disc with inner corona */
SIG.surya=()=>{const acc=D.surya,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,0,116*s,'#ffb040',.34);
  for(let i=0;i<12;i++){const a=i*TAU/12;c.save();c.rotate(a);
    _p([[20*s,-9*s],[74*s,-15*s],[92*s,0],[74*s,15*s],[20*s,9*s]],_v(-15*s,15*s,'#ffe07a','#b05400'));
    _l(24*s,0,80*s,0,'rgba(255,255,220,.55)',1.4*s);
    c.restore()}
  for(let i=0;i<24;i++){const a=i*TAU/24+TAU/48;c.strokeStyle='rgba(255,200,90,.5)';c.lineWidth=1.3*s;
    c.beginPath();c.moveTo(Math.cos(a)*30*s,Math.sin(a)*30*s);c.lineTo(Math.cos(a)*42*s,Math.sin(a)*42*s);c.stroke()}
  const sun=c.createRadialGradient(-8*s,-10*s,2,0,0,36*s);
  sun.addColorStop(0,'#ffffff');sun.addColorStop(.35,'#ffe9a0');sun.addColorStop(.75,'#ffb02a');sun.addColorStop(1,'#a04000');
  c.fillStyle=sun;c.beginPath();c.arc(0,0,34*s,0,TAU);c.fill();
  c.strokeStyle='rgba(255,255,240,.75)';c.lineWidth=1.6*s;c.beginPath();c.arc(0,0,26*s,0,TAU);c.stroke();
  c.restore()};

/* YAMA — the danda (rod of judgement) before the buffalo's horns */
SIG.yama=()=>{const acc=D.yama,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,-6*s,104*s,acc[0],.24);
  // buffalo horns sweeping wide behind
  for(const sg of [-1,1]){
    c.strokeStyle=_shade(acc[0],.34);c.lineWidth=15*s;c.lineCap='round';
    c.beginPath();c.moveTo(sg*8*s,10*s);c.bezierCurveTo(sg*66*s,-6*s,sg*94*s,-52*s,sg*66*s,-88*s);c.stroke();
    c.strokeStyle=_shade(acc[0],.78);c.lineWidth=6*s;c.beginPath();
    c.moveTo(sg*8*s,10*s);c.bezierCurveTo(sg*66*s,-6*s,sg*94*s,-52*s,sg*66*s,-88*s);c.stroke();
    _e(sg*66*s,-88*s,4*s,4*s,'#f0e8ff');
  }
  // the danda: a heavy rod with a jewelled head
  _lm(0,100*s,0,-24*s,9*s,'#efe4ff','#4a3a7a');
  _p([[-16*s,-24*s],[16*s,-24*s],[11*s,-42*s],[-11*s,-42*s]],_shade(acc[0],.72));
  for(let i=0;i<4;i++)_l(-14*s,(28+i*14)*s,14*s,(28+i*14)*s,'rgba(90,74,140,.55)',1.6*s);
  const head=c.createRadialGradient(-5*s,-64*s,2,0,-62*s,22*s);
  head.addColorStop(0,'#ffffff');head.addColorStop(.45,'#d4c2ff');head.addColorStop(1,'#3a2a6a');
  c.fillStyle=head;c.beginPath();c.arc(0,-62*s,19*s,0,TAU);c.fill();
  _arc(0,-62*s,25*s,0,TAU,'rgba(225,210,255,.65)',1.8*s);
  _e(-6*s,-68*s,5*s,4*s,'rgba(255,255,255,.85)');
  // pasha noose at the base
  c.strokeStyle=_shade(acc[0],.85);c.lineWidth=3.4*s;
  c.beginPath();c.ellipse(0,30*s,46*s,15*s,-.08,0,TAU);c.stroke();
  c.strokeStyle='rgba(230,220,255,.5)';c.lineWidth=1.6*s;
  c.beginPath();c.ellipse(0,30*s,46*s,15*s,-.08,0,TAU);c.stroke();
  c.restore()};

/* NAGA — cobra hood with spread ribs, forked tongue */
SIG.naga=()=>{const acc=D.naga,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,-38*s,100*s,acc[0],.26);
  // coiled base: three stacked ellipses
  for(let i=0;i<3;i++){const rr=(58-i*13)*s, yy=(74-i*14)*s;
    c.strokeStyle=_shade(acc[0],.55+i*.10);c.lineWidth=(17-i*2)*s;c.lineCap='round';
    c.beginPath();c.ellipse(0,yy,rr,rr*.34,0,0,TAU);c.stroke()}
  // the rising body: a strong S
  c.strokeStyle=_shade(acc[0],.88);c.lineWidth=19*s;c.lineCap='round';c.beginPath();
  c.moveTo(-30*s,62*s);c.bezierCurveTo(40*s,44*s,36*s,-2*s,-6*s,-22*s);
  c.bezierCurveTo(-30*s,-36*s,-8*s,-52*s,0*s,-58*s);c.stroke();
  // body highlight
  c.strokeStyle='rgba(235,255,240,.30)';c.lineWidth=6*s;c.beginPath();
  c.moveTo(-30*s,60*s);c.bezierCurveTo(36*s,44*s,32*s,-2*s,-6*s,-22*s);c.stroke();
  // HOOD: a compact cobra hood flaring behind the head only
  c.fillStyle=_v(-78*s,-40*s,_shade(acc[0],1.02),_shade(acc[0],.40));
  c.beginPath();
  c.moveTo(-34*s,-40*s);
  c.bezierCurveTo(-40*s,-72*s,-14*s,-84*s,0,-84*s);
  c.bezierCurveTo(14*s,-84*s,40*s,-72*s,34*s,-40*s);
  c.bezierCurveTo(16*s,-32*s,-16*s,-32*s,-34*s,-40*s);
  c.closePath();c.fill();
  c.strokeStyle='rgba(200,255,220,.6)';c.lineWidth=1.8*s;c.stroke();
  for(let i=0;i<3;i++){const y=-68*s+i*10*s,half=14*s+i*7*s;
    c.strokeStyle='rgba(150,230,180,.28)';c.lineWidth=1.4*s;
    c.beginPath();c.moveTo(-half,y);c.quadraticCurveTo(0,y+6*s,half,y);c.stroke()}
  // head
  const hy=-46*s;
  _e(0,hy,15*s,17*s,_g(0,hy,24*s,_shade(acc[0],1.16),_shade(acc[0],.52)));
  c.strokeStyle='rgba(215,255,230,.9)';c.lineWidth=1.8*s;c.beginPath();c.ellipse(0,hy,15*s,17*s,0,0,TAU);c.stroke();
  for(const sg of [-1,1]){_e(sg*6*s,hy-3*s,3.2*s,3.6*s,'#ffe24a');_e(sg*6*s,hy-3*s,1.2*s,2.1*s,'#0e0c04')}
  _l(0,hy+8*s,0,hy+18*s,'#ff4a5a',2.2*s);
  _l(0,hy+18*s,-7*s,hy+26*s,'#ff4a5a',1.5*s);
  _l(0,hy+18*s,7*s,hy+26*s,'#ff4a5a',1.5*s);
  c.restore()};

/* DURGA — trishul crossed with the vel, lion mask below */
SIG.durga=()=>{const acc=D.durga,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,-10*s,106*s,acc[0],.28);
  // trishul behind, offset left
  c.save();c.translate(-26*s,6*s);c.rotate(-.16);
  _lm(0,86*s,0,-30*s,6*s,'#c8d4e4','#4a5a7a');
  _p([[-24*s,-34*s],[24*s,-34*s],[20*s,-26*s],[-20*s,-26*s]],'#d8e2f0');
  for(const [dx,h] of [[0,60],[-18,44],[18,44]]){
    _lm(dx*s,-30*s,dx*s,-30*s-h*s,4.6*s,'#dce6f4','#5a6a8a');
    _p([[dx*s,-30*s-h*s],[dx*s-6*s,-30*s-h*s+13*s],[dx*s+6*s,-30*s-h*s+13*s]],'#eef4ff');
  }
  c.restore();
  // VEL front and centre: broad leaf blade
  c.save();c.translate(22*s,10*s);c.rotate(.20);
  _lm(0,80*s,0,-30*s,6*s,'#ffd0da','#8a1a38');
  const blade=c.createLinearGradient(-18*s,0,18*s,0);
  blade.addColorStop(0,'#ffffff');blade.addColorStop(.35,'#ffdce6');blade.addColorStop(1,'#a02244');
  c.fillStyle=blade;
  c.beginPath();c.moveTo(0,-118*s);
  c.bezierCurveTo(20*s,-70*s,22*s,-28*s,0,6*s);
  c.bezierCurveTo(-22*s,-28*s,-20*s,-70*s,0,-118*s);c.fill();
  c.strokeStyle='rgba(255,255,255,.75)';c.lineWidth=2.2*s;c.beginPath();
  c.moveTo(0,-110*s);c.lineTo(0,-2*s);c.stroke();
  for(const sg of [-1,1]){c.strokeStyle='rgba(255,220,230,.45)';c.lineWidth=2*s;
    c.beginPath();c.moveTo(sg*3*s,-30*s);c.quadraticCurveTo(sg*20*s,-6*s,sg*14*s,26*s);c.stroke()}
  // crossbar + grip
  _p([[-16*s,4*s],[16*s,4*s],[13*s,12*s],[-13*s,12*s]],'#e8c46a');
  c.restore();
  // lotus base
  for(let i=0;i<7;i++){const a=Math.PI*(1.08+i*.12);
    _p([[-40*s,86*s],[Math.cos(a)*62*s,Math.sin(a)*24*s+72*s],[40*s,86*s]],i%2?_shade(acc[1],2.1):_shade(acc[1],1.5))}
  c.restore()};

/* OTHER — ascetic's staff, kamandalu and rosary: the sages' own mantras */
SIG.other=()=>{const acc=D.other,{cx,cy,R,s}=plate(acc);
  c.save();c.translate(cx,cy);
  halo(0,-6*s,96*s,acc[0],.18);
  _lm(20*s,96*s,-4*s,-58*s,5.5*s,_shade(acc[0],1.05),'#4a4460');
  // rosary coiled at the top
  for(let i=0;i<12;i++){const a=i*TAU/12;
    _e(-4*s+Math.cos(a)*17*s,-78*s+Math.sin(a)*17*s,3.1*s,3.1*s,i%3?'#e8dcb8':'#ffd98a')}
  _arc(-4*s,-78*s,17*s,0,TAU,'rgba(232,220,184,.5)',1.2*s);
  // kamandalu
  _p([[-46*s,26*s],[-12*s,26*s],[-17*s,74*s],[-41*s,74*s]],_v(26*s,74*s,_shade(acc[0],1.0),_shade(acc[0],.35)));
  _p([[-40*s,70*s],[-18*s,70*s],[-20*s,80*s],[-38*s,80*s]],_shade(acc[1],1.5));
  _arc(-29*s,22*s,15*s,Math.PI,TAU,'#e8dcb8',2.6*s);
  _l(-29*s,20*s,-29*s,8*s,'#e8dcb8',2.2*s);
  _e(-29*s,5*s,4.5*s,4.5*s,_g(-29*s,5*s,7*s,'#fff4d8','#8a7a5a'));
  c.restore()};

const names=Object.keys(SIG);
if(require.main===module){
  const out=L.mk(300*4+50,300*3+40);
  bind(out.A);
  c.fillStyle='#07050a';c.fillRect(0,0,out.cv.width,out.cv.height);
  names.forEach((n,i)=>{
    const col=i%4,row=(i/4)|0;
    const t=L.mk(300,300);bind(t.A);
    SIG[n]();
    bind(out.A);
    c.drawImage(t.cv,col*310+5,row*310+5);
    c.fillStyle='#e8d7a8';c.font='bold 15px sans-serif';c.textAlign='center';
    c.fillText(n.toUpperCase(),col*310+155,row*310+296);
  });
  out.cv.toFile('/tmp/render/sigils.png').then(()=>console.log('WROTE'),e=>console.log('ERR',e.message));
}
module.exports={SIG,D,names};
