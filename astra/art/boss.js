const L=require('/tmp/art/lib.js');
let c,TAU,_shade,_tint,_e,_l,_p,_g,_v,_lm,_arc;
function bind(A){c=A.ctx;TAU=A.TAU;_shade=A._shade;_tint=A._tint;_e=A._e;_l=A._l;_p=A._p;_g=A._g;_v=A._v;_lm=A._lm;_arc=A._arc}

/* Bosses share a body plan so they read as one world:
   ground y=0, top of head y=-116, shoulders at -92, hips at -56, knee at -28.
   Limbs taper; hands and hooves are shaped, not dots. */

function trunk(hi,lo,wt){
  // pelvis -> ribcage -> shoulders, one continuous mass with a waist pinch
  const w=wt||1;
  c.fillStyle=_v(-96,-54,_shade(hi,1.05),_shade(lo,.92));
  c.beginPath();
  c.moveTo(-16*w,-56);
  c.quadraticCurveTo(-24*w,-70,-26*w,-84);
  c.quadraticCurveTo(-27*w,-94,-16*w,-96);
  c.lineTo(16*w,-96);
  c.quadraticCurveTo(27*w,-94,26*w,-84);
  c.quadraticCurveTo(24*w,-70,16*w,-56);
  c.quadraticCurveTo(0,-50,-16*w,-56);
  c.closePath();c.fill();
  // abdominals
  for(let i=0;i<3;i++)_arc(0,-64-i*9,9-i*1,Math.PI*.18,Math.PI*.82,_shade(lo,.66),1.6);
  // collar
  _arc(0,-92,15,Math.PI*.12,Math.PI*.88,_shade(lo,.6),2);
}
function leg(hi,lo,sg,len,kneeW,footW){
  // wide stance: thigh angles out, calf drops near-vertical into a planted foot
  const hipX=sg*8, kneeX=sg*(16+len*.06), footX=sg*(19+len*.05);
  const kneeY=-56+len*.46, footY=-56+len;
  _lm(hipX,-56,kneeX,kneeY,kneeW,hi,lo);             // thigh, angled
  _lm(kneeX,kneeY,footX,footY,kneeW*.78,hi,lo);      // calf
  _e(kneeX,kneeY,kneeW*.62,kneeW*.55,_shade(lo,.85)); // knee cap
  // planted hoof: wide, flat, splayed
  c.fillStyle=_shade(lo,.6);
  c.beginPath();c.ellipse(footX+sg*2,footY+1,footW,footW*.5,0,0,TAU);c.fill();
  c.fillStyle=_shade(lo,.4);
  c.beginPath();c.ellipse(footX+sg*3,footY+3.5,footW*.94,footW*.30,0,0,TAU);c.fill();
  // two toes
  for(const t of [-1,1])_e(footX+sg*2+t*footW*.42,footY+footW*.22,footW*.30,footW*.18,_shade(lo,.5));
}
function arm(hi,lo,sg,shY,elbowY,handY,thick){
  // elbow pushed out and down, forearm angled inward: reads as a ready stance
  const ex=sg*(26+thick*.9), hx=sg*(20+thick*.7);
  _lm(sg*22,shY,ex,elbowY,thick,hi,lo);              // upper
  _e(ex,elbowY,thick*.55,thick*.5,_shade(lo,.88));   // elbow
  _lm(ex,elbowY,hx,handY,thick*.88,hi,lo);           // forearm
  // fist: knuckle row, thumb
  _e(hx,handY+1,thick*.66,thick*.6,_g(hx,handY+1,thick*1.1,_shade(hi,1.04),_shade(lo,.78)));
  for(let i=0;i<3;i++)_e(hx-thick*.30+i*thick*.30,handY-thick*.30,thick*.16,thick*.14,_shade(lo,.7));
  _e(hx-sg*thick*.42,handY+thick*.18,thick*.17,thick*.22,_shade(lo,.82));
}
function head(hi,lo,cy,r,opts={}){
  _lm(0,-96,0,cy+r*.55,r*.72,hi,lo);                  // neck
  _e(0,cy,r,r*1.06,_g(0,cy,r*1.5,_shade(hi,1.1),_shade(lo,.92)));
  return {x:0,y:cy,r};
}

const BOSS={};

/* KHARA — boar-tusked rakshasa. Bristled mane, tusks, bone crown. */
BOSS.KHARA=(hi,lo)=>{
  // mane spikes behind everything
  for(let i=0;i<13;i++){const a=-Math.PI*.95+i*(Math.PI*.90/12);
    const bx=Math.cos(a)*20, by=-96+Math.sin(a)*22;
    _p([[bx-4,by],[Math.cos(a)*40,-96+Math.sin(a)*42],[bx+4,by]],i%2?_shade(lo,.85):_shade(lo,.55))}
  leg(hi,lo,-1,52,13,9); leg(hi,lo,1,52,13,9);
  trunk(hi,lo,1.12);
  // shoulder pauldrons of hide
  for(const sg of [-1,1])_e(sg*25,-92,13,10,_g(sg*25,-92,17,_shade(hi,1.12),_shade(lo,.88)));
  arm(hi,lo,-1,-92,-70,-50,9); arm(hi,lo,1,-92,-70,-50,9);
  const h=head(hi,lo,-108,13);
  // snout
  c.fillStyle=_v(-104,-92,_shade(hi,.98),_shade(lo,.8));
  c.beginPath();c.ellipse(0,-100,9.5,7.5,0,0,TAU);c.fill();
  _e(-3.4,-101,1.9,2.3,'#1e1008');_e(3.4,-101,1.9,2.3,'#1e1008');
  // TUSKS curving up past the brow
  for(const sg of [-1,1]){
    c.strokeStyle='#f6ecd4';c.lineWidth=4;c.lineCap='round';
    c.beginPath();c.moveTo(sg*6,-96);c.quadraticCurveTo(sg*14,-104,sg*11,-114);c.stroke();
    c.strokeStyle='rgba(190,170,130,.5)';c.lineWidth=1.3;c.beginPath();
    c.moveTo(sg*6.5,-96);c.quadraticCurveTo(sg*13,-104,sg*10.5,-112);c.stroke();
    _e(sg*11,-114.5,2,2,'#fffaf0');
  }
  // brow + eyes
  _p([[-11,-112],[-3,-115],[3,-115],[11,-112],[10,-110],[-10,-110]],_shade(lo,.5));
  for(const sg of [-1,1]){_e(sg*6,-110,3.2,2.2,'#1a0a06');_e(sg*6,-110,1.9,1.2,'#ff6a2a')}
  // bone crown
  for(let i=0;i<5;i++){const x=(i-2)*5.4;
    _p([[x-2.6,-116],[x,-124-Math.abs(i-2)*-2.6],[x+2.6,-116]],'#ece0c4')}
};

/* KUMBHAKARNA — the mountain. Immense trunk, tiny head, vast reach. */
BOSS.KUMBHAKARNA=(hi,lo)=>{
  leg(hi,lo,-1,46,19,13); leg(hi,lo,1,46,19,13);
  // belly: a single enormous dome taking over the whole trunk
  c.fillStyle=_v(-98,-54,_shade(hi,1.06),_shade(lo,.90));
  c.beginPath();
  c.moveTo(-20,-58);
  c.bezierCurveTo(-38,-68,-44,-88,-30,-97);
  c.quadraticCurveTo(0,-104,30,-97);
  c.bezierCurveTo(44,-88,38,-68,20,-58);
  c.quadraticCurveTo(0,-52,-20,-58);c.closePath();c.fill();
  // navel and belly folds
  _e(0,-70,7,8,_shade(lo,.66));
  _arc(0,-70,12,Math.PI*1.05,Math.PI*1.95,_shade(lo,.72),1.8);
  for(let i=0;i<2;i++)_arc(0,-84-i*9,17+i*5,Math.PI*.22,Math.PI*.78,_shade(lo,.72),1.8);
  // gold waistband
  _p([[-22,-58],[22,-58],[20,-52],[-20,-52]],'#c9a24a');
  // heavy arms down to the knees
  for(const sg of [-1,1]){
    _lm(sg*26,-94,sg*40,-72,12,hi,lo);
    _lm(sg*40,-72,sg*36,-44,10,hi,lo);
    _e(sg*36,-41,8,7,_g(sg*36,-41,11,_shade(hi,1.02),_shade(lo,.8)));
    for(let i=0;i<3;i++)_l(sg*36,-38,sg*(32+i*4),-30,'#ece0c4',2);
  }
  for(const sg of [-1,1])_e(sg*27,-95,14,10,_g(sg*27,-95,18,_shade(hi,1.14),_shade(lo,.9)));
  // small head with gold crown and earrings
  const h=head(hi,lo,-110,10.5);
  _p([[-10,-110],[-2,-113],[2,-113],[10,-110],[9,-108],[-9,-108]],_shade(lo,.5));
  for(const sg of [-1,1]){_e(sg*4.4,-108,2.6,1.7,'#1a0a06');_e(sg*4.4,-108,1.4,.9,'#ffb84a')}
  _p([[-10,-113],[10,-113],[8.5,-118],[-8.5,-118]],'#c9a24a');
  for(let i=0;i<3;i++)_e((i-1)*5,-121,1.5,2.3,'#ffe8a8');
  for(const sg of [-1,1])_arc(sg*10,-103,4,0,TAU,'#c9a24a',2);
};

/* MAHISHASURA — buffalo demon. Warrior build, horns, chest plate. */
BOSS.MAHISHASURA=(hi,lo)=>{
  // horns sweep wide behind the head
  for(const sg of [-1,1]){
    // horn: sweeps UP from the brow then curves back and inward at the tip
    const hx=sg*8,hy=-118;
    c.strokeStyle=_shade(lo,.42);c.lineWidth=9;c.lineCap='round';
    c.beginPath();c.moveTo(hx,hy);
    c.bezierCurveTo(sg*30,-138,sg*44,-126,sg*36,-104);c.stroke();
    c.strokeStyle='#f2e8d0';c.lineWidth=4;c.beginPath();
    c.moveTo(hx,hy);c.bezierCurveTo(sg*30,-138,sg*44,-126,sg*36,-104);c.stroke();
    // ridges along the horn
    for(let i=1;i<=3;i++){const t=i/4;
      const bx=((1-t)*(1-t)*hx+2*(1-t)*t*sg*30+t*t*sg*36);
      const by=((1-t)*(1-t)*hy+2*(1-t)*t*-138+t*t*-104);
      c.strokeStyle='rgba(120,90,50,.45)';c.lineWidth=1.4;
      c.beginPath();c.moveTo(bx-3,by);c.lineTo(bx+3,by+2);c.stroke()}
    _e(sg*36,-104,2.6,2.6,'#fffaf0');
  }
  leg(hi,lo,-1,54,12,9); leg(hi,lo,1,54,12,9);
  trunk(hi,lo,1.02);
  // chest plate with a trident device
  _p([[-19,-92],[19,-92],[15,-70],[0,-63],[-15,-70]],_v(-92,-63,_shade(hi,1.16),_shade(lo,.96)));
  _l(-19,-92,19,-92,'#c9a24a',2.6);
  _l(-19,-92,-15,-70,'#c9a24a',1.6);_l(19,-92,15,-70,'#c9a24a',1.6);
  _p([[0,-86],[-2.4,-78],[2.4,-78]],'#ffd9a0');_l(0,-78,0,-70,'#ffd9a0',1.8);
  // spiked pauldrons
  for(const sg of [-1,1]){
    _e(sg*25,-92,13,10,_g(sg*25,-92,17,_shade(hi,1.14),_shade(lo,.9)));
    _p([[sg*20,-100],[sg*16,-112],[sg*28,-100]],'#ece0c4');
  }
  arm(hi,lo,-1,-92,-68,-46,8.6); arm(hi,lo,1,-92,-68,-46,8.6);
  const h=head(hi,lo,-112,11.5);
  // muzzle
  _p([[-6,-108],[6,-108],[8,-99],[0,-96],[-8,-99]],_shade(lo,.78));
  _e(-2.4,-102,1.4,1.7,'#1e1008');_e(2.4,-102,1.4,1.7,'#1e1008');
  for(const sg of [-1,1]){_e(sg*5.8,-116,3,2,'#1a0a06');_e(sg*5.8,-116,1.8,1.1,'#ff4a2a')}
  _p([[-11,-119],[-3,-122],[3,-122],[11,-119],[10,-117],[-10,-117]],_shade(lo,.5));
  _p([[-11,-122],[11,-122],[9,-127],[-9,-127]],'#c9a24a');
  _e(0,-129,2.4,3.2,'#c81a2a');
};

/* SIMHIKA — shadow rakshasi. Smoke silhouette, two lit eyes. */
BOSS.SIMHIKA=(hi,lo)=>{
  // billowing cloak
  for(let layer=0;layer<3;layer++){
    c.globalAlpha=.20+layer*.13;
    for(let i=0;i<8;i++){
      const a=Math.PI*(.02+i*.13), r=40+((i*29+layer*17)%20);
      _e(Math.cos(a)*(24+layer*10),-46-Math.sin(a)*r*.75,14+layer*4,20+layer*6,
         layer%2?_shade(lo,1.15):_shade(hi,.65));
    }
  }
  c.globalAlpha=1;
  // body column dissolving at the base
  const g1=c.createLinearGradient(0,-104,0,4);
  g1.addColorStop(0,_shade(hi,1.0));g1.addColorStop(.45,_shade(lo,1.25));g1.addColorStop(1,'rgba(0,0,0,0)');
  c.fillStyle=g1;
  c.beginPath();
  c.moveTo(-11,6);c.quadraticCurveTo(-28,-40,-22,-92);
  c.quadraticCurveTo(0,-106,22,-92);
  c.quadraticCurveTo(28,-40,11,6);c.closePath();c.fill();
  // face
  _e(0,-90,11.5,12.5,_shade(lo,1.35));
  for(const sg of [-1,1]){
    const eg=c.createRadialGradient(sg*4.8,-92,0,sg*4.8,-92,8);
    eg.addColorStop(0,'#fff4dc');eg.addColorStop(.35,'#ff9440');eg.addColorStop(1,'rgba(255,70,30,0)');
    c.fillStyle=eg;c.beginPath();c.arc(sg*4.8,-92,8,0,TAU);c.fill();
    _e(sg*4.8,-92,2.6,2,'#0a0408');
  }
  _p([[-5,-82],[5,-82],[3,-77.5],[-3,-77.5]],'#b01a2c');
  // shadow arms with claws
  for(const sg of [-1,1]){
    c.globalAlpha=.7;c.strokeStyle=_shade(hi,.9);c.lineWidth=7;c.lineCap='round';
    c.beginPath();c.moveTo(sg*19,-78);c.quadraticCurveTo(sg*38,-66,sg*32,-44);c.stroke();
    for(let i=0;i<3;i++){c.lineWidth=2.4;
      c.beginPath();c.moveTo(sg*32,-46);c.lineTo(sg*(36+i*3),-36+i*4);c.stroke()}
    c.globalAlpha=1;
  }
  // wisps at the base
  for(const sg of [-1,1]){
    c.globalAlpha=.5;c.strokeStyle=_shade(lo,1.3);c.lineWidth=5;c.lineCap='round';
    c.beginPath();c.moveTo(sg*9,-6);c.quadraticCurveTo(sg*24,4,sg*15,14);c.stroke();
    c.globalAlpha=1;
  }
};

function sheet(){
  const names=Object.keys(BOSS);
  const W=270,H=300;
  const out=L.mk(names.length*W+20,H+50);
  bind(out.A);
  c.fillStyle='#0a0810';c.fillRect(0,0,out.cv.width,out.cv.height);
  const PAL={KHARA:['#c05a40','#6a241a'],KUMBHAKARNA:['#a0604a','#5a2a1e'],
             MAHISHASURA:['#b0683a','#5a2e16'],SIMHIKA:['#5a4a7a','#241a3a']};
  names.forEach((n,i)=>{
    const t=L.mk(W,H);bind(t.A);
    const gr=c.createLinearGradient(0,0,0,H);
    gr.addColorStop(0,'#191524');gr.addColorStop(1,'#0a0810');
    c.fillStyle=gr;c.fillRect(0,0,W,H);
    const [hi,lo]=PAL[n];
    c.save();c.translate(W/2,H-46);c.scale(2.05,2.05);
    c.lineCap='round';c.lineJoin='round';
    _e(0,3,32,7,'rgba(0,0,0,.5)');
    BOSS[n](hi,lo);
    c.restore();
    bind(out.A);
    c.drawImage(t.cv,i*W+10,0);
    c.fillStyle='#e8d7a8';c.font='bold 15px sans-serif';c.textAlign='center';
    c.fillText(n,i*W+10+W/2,H+30);
  });
  out.cv.toFile('/tmp/render/bosses.png').then(()=>console.log('WROTE'),e=>console.log('ERR',e.message));
}
if(require.main===module) sheet();
module.exports={BOSS};
