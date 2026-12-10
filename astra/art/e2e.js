// Extract the ARTX factory from the REAL game file and exercise it exactly
// as the game does: one instance bound to the render context, one per sigil.
const fs=require('fs'),path=require('path');
const L=require(path.join(__dirname,'lib.js'));
const html=fs.readFileSync(path.join(__dirname,'..','ASTRA_The_Asura_War_v7.html'),'utf8');

const a=html.indexOf('function ARTX(c){');
if(a<0){ console.log('FACTORY NOT FOUND IN FILE'); process.exit(1) }
// find the matching close: the factory ends with 'return {SIG,BOSS,DEVPAL};}'  then newline
const endMark='return {SIG,BOSS,DEVPAL};\n}';
const b=html.indexOf(endMark,a);
if(b<0){ console.log('FACTORY END NOT FOUND'); process.exit(1) }
const src=html.slice(a,b+endMark.length);
console.log('extracted factory:',src.length,'chars');

const ARTX=new Function(src+'\nreturn ARTX;')();
const out=L.mk(1200,700);const g=out.A.ctx;
g.fillStyle='#0b0910';g.fillRect(0,0,1200,700);

// --- sigil path, mirroring paintSigil() ---
const probe=ARTX(g);
function paintSigil(cv,key){
  const gg=cv.getContext('2d'),S=cv.width,art=ARTX(gg);
  const fn=art.SIG[key]||art.SIG.other;
  gg.setTransform(1,0,0,1,0,0);gg.clearRect(0,0,S,S);
  gg.save();gg.scale(S/300,S/300);
  try{fn()}catch(e){console.log('  SIGIL FAIL',key,e.message)}
  gg.restore();
}
const keys=Object.keys(probe.SIG);
let fails=0;
keys.forEach((k,i)=>{
  const t=L.mk(300,300);
  paintSigil(t.cv,k);
  const x=(i%6)*196+14,y=Math.floor(i/6)*205+12;
  g.drawImage(t.cv,x,y,178,178);
  g.fillStyle='#e8d7a8';g.font='bold 12px sans-serif';g.textAlign='center';
  g.fillText(k.toUpperCase(),x+89,y+196);
});
// --- boss path, mirroring the hook ---
const PAL={KHARA:['#c05a40','#6a241a'],KUMBHAKARNA:['#a0604a','#5a2a1e'],
           MAHISHASURA:['#b0683a','#5a2e16'],SIMHIKA:['#5a4a7a','#241a3a']};
const bnames=Object.keys(probe.BOSS);
bnames.forEach((n,i)=>{
  const t=L.mk(280,320);const bg=t.A.ctx;
  bg.fillStyle='#12101a';bg.fillRect(0,0,280,320);
  bg.save();bg.translate(140,310);bg.scale(2.15,2.15);bg.lineCap='round';bg.lineJoin='round';
  const art=ARTX(bg);
  try{art.BOSS[n](...PAL[n])}catch(e){console.log('  BOSS FAIL',n,e.message);fails++}
  bg.restore();
  g.drawImage(t.cv,i*290+16,455,215,200);
  g.fillStyle='#e8d7a8';g.font='bold 12px sans-serif';g.textAlign='center';
  g.fillText(n,i*290+123,672);
});
console.log('sigils:',keys.length,'bosses:',bnames.length,'failures:',fails);
const outDir=path.join(__dirname,'..','..','render');
try{fs.mkdirSync(outDir,{recursive:true})}catch(e){}
out.cv.toFile(path.join(outDir,'e2e.png')).then(()=>console.log('E2E RENDER OK'),e=>console.log('ERR',e.message));
