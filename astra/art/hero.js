// Full hero figure — bespoke geometry, replacing the stick-figure drawHuman for
// the player character only. Local space: feet at y=0, head top near y=-60,
// facing +x when the internal `face` is 1. Every mark is a path or gradient.
//
// Exported as source text so it can be evaluated inside a scope that binds the
// drawing helpers to a real context (same technique as the ARTX factory).

const HERO_SRC = String.raw`
function drawHeroFull(c,x,y,aim,scale,body,trim,time,sq){
 const mv=time?1:0, w=time*9, s1=Math.sin(w), ab=Math.abs(s1), legSwing=s1*mv;
 const face=Math.cos(aim)>=0?1:-1;
 const breath=Math.sin(elapsed*2.2+x*.013)*.012;
 const bob=ab*1.6*mv;
 const sc=scale*(1+sq*.10);
 const dark=_shade(body,.45), mid=_shade(body,.72), lit=_tint(body,.16);
 const gold=trim, goldD=_shade(trim,.62), goldL=_tint(trim,.35);
 const skin='#d9a874', skinD='#a97a4e', skinL='#eec49a';
 const steel='#b9c4d0', steelD='#6e7a8a', steelL='#e6eef6';
 const armUp=-Math.sin(aim)*face;
 c.save(); c.translate(x,y);
 /* ---- cast shadow: flat on the ground plane ---- */
 c.save(); c.fillStyle='rgba(4,3,10,.32)';
 c.beginPath(); c.ellipse(3*face,1.5,13*sc,4.4*sc,.18,0,TAU); c.fill();
 c.fillStyle='rgba(4,3,10,.16)'; c.beginPath(); c.ellipse(3*face,1.5,19*sc,6.8*sc,.18,0,TAU); c.fill(); c.restore();
 if(camYaw)c.rotate(camYaw);
 c.scale(face*sc,sc*(1+breath)*FUH);
 c.translate(0,-bob);
 c.lineCap='round'; c.lineJoin='round';

 /* ================= LEGS: thigh + shin + greave + sandal ================= */
 for(const [dx,sw,far] of [[-2.8,-legSwing*4.4,1],[2.8,legSwing*4.4,0]]){
   const kn=dx+sw*.5, ft=dx+sw;
   const tcol=far?_shade(skinD,.88):skinD;
   _lm(dx,-26,kn,-13.5,5.0,tcol,_shade(skinD,.7));            // thigh
   _lm(kn,-13.5,ft,-2.2,4.4,far?_shade(skinL,.85):skinL,_shade(skinD,.8)); // shin
   // greave: armoured plate over the shin
   _p([[kn-3.2,-14],[kn+3.4,-14],[ft+3.6,-3.4],[ft-3.0,-3.4]], far?steelD:steel);
   _l(kn-2.4,-12.6,ft-2.0,-4.0, far?_shade(steelD,.8):steelL,1.4);
   // knee cop
   _e(kn,-13.4,3.3,2.6, goldD);
   // sandal
   _e(ft,-1.3,4.0,1.9,'#2b1d12');
   _e(ft+.4,-2.0,3.2,1.3,'#3d2a1a');
   _l(ft-2.6,-3.0,ft+2.4,-3.4, gold,1.1);
 }

 /* ================= DHOTI: layered cloth with folds ================= */
 _p([[-8.4,-28],[8.4,-28],[10.2,-15],[8.6,-10.5],[-9.4,-11.5],[-10.6,-16]],
    _v(-28,-10,body,mid));
 // fold shadows
 _l(-5.5,-27,-6.6,-11.5,_shade(body,.62),1.5);
 _l(-1.2,-27.4,-1.6,-11.2,_shade(body,.66),1.3);
 _l(3.4,-27.4,3.9,-11.6,_shade(body,.62),1.5);
 // gold hem, double
 _l(-9.2,-13.4,9.0,-12.2,gold,2.0);
 _l(-9.6,-11.6,8.8,-10.6,goldD,1.1);
 // front sash hanging from the waist
 _p([[2.6,-28],[7.2,-27.6],[6.0,-14.5],[3.4,-15.2]], _v(-28,-15,goldL,goldD));
 _p([[4.2,-27.4],[5.6,-27.2],[5.0,-16],[4.2,-16.2]], 'rgba(0,0,0,.18)');

 /* ================= TORSO: segmented chest plate ================= */
 _p([[-7.6,-45],[7.6,-45],[9.2,-36],[8.0,-27.6],[-8.0,-27.6],[-9.2,-36]],
    _v(-45,-27, lit, mid));
 // shadow side
 _p([[2.4,-45],[7.6,-45],[9.2,-36],[8.0,-27.6],[2.8,-27.6]],'rgba(0,0,0,.18)');
 // plate seams
 _l(-7.0,-40.5,7.0,-40.5,_shade(body,.55),1.3);
 _l(-7.6,-35.0,7.6,-35.0,_shade(body,.55),1.3);
 // pectoral arcs
 _arc(0,-41.5,6.4,Math.PI*1.06,Math.PI*1.94,gold,1.6);
 _arc(0,-36.0,6.2,Math.PI*1.10,Math.PI*1.90,goldD,1.2);
 // central medallion
 _e(0,-38.4,2.6,2.6,goldD); _e(-.4,-38.8,1.7,1.7,goldL);
 // waist belt
 _p([[-8.4,-29.4],[8.4,-29.4],[8.2,-27.2],[-8.2,-27.2]], _v(-29.4,-27.2,gold,goldD));
 _e(0,-28.3,2.0,1.3,goldL);

 /* ================= PAULDRONS: three layered plates each ================= */
 for(const sx of [-1,1]){
   const px=sx*7.4;
   _p([[px-sx*4.6,-47.4],[px+sx*4.8,-46.4],[px+sx*5.6,-42.6],[px-sx*5.0,-43.2]],
      sx<0?goldD:gold);
   _p([[px-sx*4.2,-43.6],[px+sx*5.2,-42.8],[px+sx*5.0,-39.8],[px-sx*4.4,-40.4]],
      sx<0?goldD:_shade(gold,.85));
   _p([[px-sx*3.6,-40.2],[px+sx*4.6,-39.6],[px+sx*4.0,-37.2],[px-sx*3.8,-37.6]],
      sx<0?goldD:_shade(gold,.72));
   // rivets
   _e(px+sx*2.6,-45.2,.9,.9,goldL);
   _e(px+sx*2.2,-41.6,.8,.8,goldL);
   // spike
   _p([[px+sx*4.6,-47.2],[px+sx*7.0,-50.8],[px+sx*5.2,-45.4]], sx<0?steelD:steelL);
 }

 /* ================= QUIVER over the shoulder ================= */
 c.save(); c.rotate(-.16);
 // the quiver sits AGAINST the back: its lower end tucks behind the torso
 _p([[-9.6,-48.5],[-6.0,-47.6],[-5.2,-31],[-8.8,-31.6]], _shade(trim,.52));
 _p([[-9.4,-48.2],[-8.2,-47.9],[-7.4,-31.4],[-8.6,-31.7]], 'rgba(255,255,255,.12)');
 _l(-8.0,-47.4,-6.9,-31.6, goldD,1.1);
 // strap across the chest
 _l(-8.2,-46.6,2.2,-37.2, _shade(trim,.5),2.4);
 _l(-8.0,-46.9,2.0,-37.6, gold,1.2);
 // arrows: shafts lean out over the shoulder, fletchings at the top
 for(let i=0;i<3;i++){
   const ax=-8.4+i*1.35, ay=-48.6-i*.5;
   _l(ax,ay,ax-1.0,ay-5.4,'#cbbb95',1.2);
   _p([[ax-1.0,ay-5.4],[ax-3.0,ay-8.2],[ax-.2,ay-6.6]], i%2?goldL:'#e8dcc0');
 }
 c.restore();

 /* ================= ARMS ================= */
 // rear arm: draws the string back near the jaw
 const rearHand=[-3.2,-46.5+armUp*1.2];
 _lm(-7.0,-44.6,-9.4,-38.4,4.4,skinD,_shade(skinD,.75));
 _lm(-9.4,-38.4,rearHand[0],rearHand[1],3.8,skinD,_shade(skinD,.75));
 // bracer
 _p([[-11.6,-40.6],[-7.8,-39.8],[-6.4,-44.4],[-10.2,-45.2]], steelD);
 _l(-9.6,-45.0,-7.6,-40.2,steelL,1.1);
 _e(rearHand[0],rearHand[1],2.2,2.2,skin);

 // front arm: holds the bow forward and slightly up
 const fhx=14.2, fhy=-41.0+armUp*2.2;
 // upper arm angled out and slightly down, so the shoulder-to-elbow reads clearly
 _lm(6.8,-44.8,10.6,-43.0,4.6,skinL,skinD);
 // forearm reaching forward to the grip
 _lm(10.6,-43.0,fhx-.6,fhy,4.0,skinL,skinD);
 // bracer on the forearm, with a bright edge
 _p([[9.6,-44.6],[12.6,-43.6],[13.6,-45.6],[10.8,-46.6]], steel);
 _l(10.2,-46.2,13.0,-44.4,steelL,1.2);
 // elbow joint highlight
 _e(10.7,-43.1,1.7,1.7,skinL);
 // fist gripping the riser
 _e(fhx-.4,fhy,2.4,2.4,skinL);
 _e(fhx-.9,fhy-.6,.9,.9,'#f3d4ac');

 /* ================= BOW: recurve, with a drawn string ================= */
 c.save();
 c.translate(fhx+1.2,fhy);
 c.rotate(-.04+aim*.10);
 const draw=Math.min(1,sq*1.1);
 const TOP=11.6, BELLY=5.4;
 // limbs: a slim recurve, belly forward
 c.strokeStyle='#6b4620'; c.lineWidth=2.2;
 c.beginPath(); c.moveTo(0,-TOP); c.quadraticCurveTo(BELLY,-TOP*.55,BELLY*.92,0);
 c.quadraticCurveTo(BELLY,TOP*.55,0,TOP); c.stroke();
 c.strokeStyle=goldD; c.lineWidth=.9;
 c.beginPath(); c.moveTo(0,-TOP); c.quadraticCurveTo(BELLY,-TOP*.55,BELLY*.92,0);
 c.quadraticCurveTo(BELLY,TOP*.55,0,TOP); c.stroke();
 // recurve tips flick back away from the archer
 _p([[0,-TOP],[-2.6,-TOP-2.6],[1.0,-TOP-.8]],goldD);
 _p([[0,TOP],[-2.6,TOP+2.6],[1.0,TOP+.8]],goldD);
 // riser: the thicker grip section at the middle
 _p([[BELLY*.55,-3.0],[BELLY*.92+.6,-2.2],[BELLY*.92+.6,2.2],[BELLY*.55,3.0]], gold);
 _e(BELLY*.7,0,1.1,1.1,goldL);
 // string, drawn back to the hand
 const sp=-4.2*draw;
 c.strokeStyle='rgba(255,255,255,.9)'; c.lineWidth=.9;
 c.beginPath(); c.moveTo(0,-TOP); c.quadraticCurveTo(sp,-TOP*.5,sp,0);
 c.quadraticCurveTo(sp,TOP*.5,0,TOP); c.stroke();
 // nocked arrow
 if(draw>.2){
   c.globalAlpha=Math.min(1,draw*1.3);
   _l(sp-.4,0,13.4,0,'#e8dcbc',1.3);
   _p([[13.4,0],[10.2,-2.0],[11.0,0],[10.2,2.0]],steelL);
   _p([[sp-.4,0],[sp-2.6,-1.8],[sp-2.2,0],[sp-2.6,1.8]], goldL);
   c.globalAlpha=1;
 }
 c.restore();

 /* ================= NECK + HEAD ================= */
 _l(-.6,-45.2,-.6,-48.6,4.6,skinD,4);
 // head: jaw tapered, cheek lit
 _p([[-4.6,-49],[-1.2,-48],[-1.0,-56.4],[-4.2,-56]],skinD);
 _e(.6,-52.4,5.2,5.9,skin);
 _e(.9,-52.0,4.4,5.0,_tint(skin,.12));
 // jawline
 _l(-2.6,-48.2,2.4,-48.6,skinD,1.2);
 // ear
 _e(-3.9,-52.2,1.3,2.0,skinD);
 // brow + eye
 _l(.8,-54.6,3.6,-54.2,_shade(skinD,.7),1.4);
 c.fillStyle='#1b1214'; c.beginPath(); c.arc(1.9*face,-52.9,1.05,0,TAU); c.fill();
 c.fillStyle='#ffffff'; c.beginPath(); c.arc(2.2*face,-53.2,.38,0,TAU); c.fill();
 // mouth
 _l(.4,-49.9,2.6,-50.0,_shade(skinD,.75),1.0);
 // hair: swept back mass behind the crown
 c.fillStyle='#1a1220';
 c.beginPath(); c.moveTo(-4.6,-56.6); c.quadraticCurveTo(-8.4,-54,-6.4,-48.4);
 c.quadraticCurveTo(-4.2,-46.6,-2.2,-47.6); c.quadraticCurveTo(-4.0,-51.6,-3.6,-55.4); c.fill();
 /* ---- crown: band, three points, centre gem ---- */
 _p([[-5.0,-57.4],[5.0,-57.4],[4.4,-60.0],[-4.4,-60.0]], _v(-60,-57,goldL,goldD));
 _p([[-4.6,-59.6],[-2.8,-63.4],[-1.0,-59.8]],gold);
 _p([[-1.1,-59.9],[0.6,-64.6],[2.3,-59.8]],goldL);
 _p([[2.1,-59.8],[4.0,-63.0],[4.7,-59.6]],gold);
 _e(.6,-61.6,1.5,1.6,'#ff6b8a');
 _e(.2,-62.0,.7,.7,'#ffd8e2');
 /* ---- rim light along the lit edge ---- */
 c.globalAlpha=.55; c.strokeStyle='#ffe6ae'; c.lineWidth=1.2;
 c.beginPath(); c.moveTo(-7.4,-44.4); c.lineTo(-8.0,-28.2); c.stroke();
 c.beginPath(); c.moveTo(4.4,-56.6); c.lineTo(5.0,-48.6); c.stroke();
 c.globalAlpha=1;
 c.restore();
}`;

module.exports = { HERO_SRC };
