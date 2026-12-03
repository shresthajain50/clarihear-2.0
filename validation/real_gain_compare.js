// Gain discrepancy: NAL-R gains from app-measured thresholds vs from the real audiogram (per NHANES ear).
const fs=require('fs'),F=require('./build/audiology/fitting');
const [S,tag]=process.argv.slice(2);
const P=Object.fromEntries(JSON.parse(fs.readFileSync(`data/profiles_${S}.json`)).map(p=>[p.id,p]));
const fn=F.nalrGains||F.prescribe||Object.values(F).find(f=>typeof f==='function');
let n=0,sa=0,sb=0,mx=0,w3=0;
for(const r of JSON.parse(fs.readFileSync(`results/real_${S}.${tag}.json`))){
  const t=P[r.id].left.slice(), e=r.left.est.slice();
  t[0]=t[1]; e[0]=e[1];                      // NHANES has no 250 Hz: exclude below
  const gt=fn(t), ge=fn(e);
  for(let i=1;i<6;i++){const d=ge[i]-gt[i]; n++; sa+=Math.abs(d); sb+=d; mx=Math.max(mx,Math.abs(d)); if(Math.abs(d)<=3)w3++;}
}
console.log(`${S}/${tag} gain error vs real-audiogram NAL-R: MAE=${(sa/n).toFixed(2)} dB bias=${(sb/n).toFixed(2)} within3dB=${(100*w3/n).toFixed(1)}% max=${mx.toFixed(1)}`);
