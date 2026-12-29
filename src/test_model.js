// Node test of the pure model layer extracted from index.html. Usage: node src/test_model.js
const fs=require("fs"), path=require("path");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
const grab=id=>{ const m=html.match(new RegExp('<script id="'+id+'">([\\s\\S]*?)</script>')); if(!m) throw new Error("no script "+id); return m[1]; };
const code=grab("data")+"\n"+grab("model")+"\nreturn {IO,prepareModel,compute,thetaStar,headroom,runMC,validate,DEFAULTS};";
const api=new Function("module",code)(undefined);
const {IO,prepareModel,compute,thetaStar,headroom,runMC,validate,DEFAULTS}=api;
const M=prepareModel(IO);
const ref=JSON.parse(fs.readFileSync(path.join(__dirname,"reference_cases.json"),"utf8"));
let pass=0,fail=0; const log=[];
function T(name,ok,detail){ (ok?pass++:fail++); log.push(`${ok?"PASS":"FAIL"}  ${name}${detail?"  | "+detail:""}`); }
const close=(a,b,tol=1e-9)=>Math.abs(a-b)<=tol*Math.max(1,Math.abs(b));
// TC1-TC9: JS vs independent numpy reference
ref.forEach((r,i)=>{
  const c=r.case, inp=Object.assign({},DEFAULTS);
  Object.keys(c).forEach(k=>{ if(k==="customBasis") inp.basis=c[k]; else if(k==="customValue") inp.value=c[k]; else if(k==="ny") inp.nyears=c[k]; else if(k==="scn") inp.scn=c[k]; else inp[k]=c[k]; });
  const o=compute(M,inp);
  const ok=close(o.E,r.E)&&close(o.sigma,r.sigma)&&close(o.loss,r.loss,1e-8)&&close(o.plus,r.plus,1e-8)&&close(o.net,r.net,1e-8);
  T(`Reference case ${i+1} ${JSON.stringify(c)}`,ok,`loss JS ${o.loss.toFixed(3)} vs PY ${r.loss.toFixed(3)}; net ${o.net.toFixed(3)} vs ${r.net.toFixed(3)}`);
});
// default scenario vs the author's 180-sector Ghosh file (S2, theta=1 -> -75.47 bn baht)
{ const o=compute(M,Object.assign({},DEFAULTS,{theta:1})); const d=o.loss/1000;
  T("Default (S2, theta=1) vs 180-sector file (-75.47 bn): within 2%",Math.abs(d+75.47)/75.47<0.02,`DSS ${d.toFixed(2)} bn`);
  const o3=compute(M,Object.assign({},DEFAULTS,{scn:"S3",theta:1})); T("S3 theta=1 vs file (-130.38 bn): within 2%",Math.abs(o3.loss/1000+130.38)/130.38<0.02,`DSS ${(o3.loss/1000).toFixed(2)} bn`);
  const o0=compute(M,Object.assign({},DEFAULTS,{scn:"S0",theta:0.1})); T("S0 theta=0.1 vs file (-0.79 bn): within 3%",Math.abs(o0.loss/1000+0.79)/0.79<0.03,`DSS ${(o0.loss/1000).toFixed(3)} bn`); }
// accounting identities of the aggregated table
{ let maxd=0; for(let i=0;i<M.n;i++) for(let j=0;j<M.n;j++){ let s=0; for(let k=0;k<M.n;k++) s+=M.G[i][k]*((k===j?1:0)-M.B[k][j]); maxd=Math.max(maxd,Math.abs(s-(i===j?1:0))); }
  T("G(I-B)=I",maxd<1e-9,"max dev "+maxd.toExponential(2));
  const minG=Math.min(...M.G.flat()); T("Hawkins-Simon: G>=0",minG>=-1e-12,"min "+minG.toExponential(2)); }
// economic direction tests
const base=Object.assign({},DEFAULTS);
T("Higher theta -> larger loss",compute(M,{...base,theta:0.9}).loss<compute(M,{...base,theta:0.3}).loss);
T("Higher PUE -> larger energy",compute(M,{...base,pue:2}).E>compute(M,{...base,pue:1.3}).E);
T("Bigger data center -> larger loss and larger gain",(()=>{const a=compute(M,{...base,scn:"S1"}),b=compute(M,{...base,scn:"S3"});return b.loss<a.loss&&b.plus>a.plus;})());
T("Higher cost per MW -> larger gain, same loss",(()=>{const a=compute(M,{...base,cost:100}),b=compute(M,{...base,cost:300});return b.plus>a.plus&&close(a.loss,b.loss);})());
T("Larger N -> smaller annual gain",compute(M,{...base,nyears:12}).net<compute(M,base).net);
T("theta=0 -> zero loss, net equals annual gain",(()=>{const o=compute(M,{...base,theta:0});return o.loss===0&&close(o.net,o.plus/6);})());
T("S0 with increment mode -> zero shock and zero investment",(()=>{const o=compute(M,{...base,scn:"S0",inc:"inc"});return o.loss===0&&o.plus===0;})());
T("Shock recovered: dx_e equals -sigma*x_e",(()=>{const o=compute(M,base);return close(o.dx[M.e],o.dxe,1e-12);})());
{ const ts=thetaStar(M,base); const o=compute(M,{...base,theta:ts.value}); T("theta* gives Net=0",ts.value!==null&&Math.abs(o.net)<1e-6,`theta*=${ts.value&&ts.value.toFixed(4)} net=${o.net.toExponential(2)}`); }
// extreme input
{ const o=compute(M,{...base,scn:"CUSTOM",basis:"GROSS",value:150000,theta:1}); T("Extreme size: sigma clamped at 1 and flagged, results finite",o.clamped&&o.sigma===1&&Number.isFinite(o.net),`sigmaRaw ${o.sigmaRaw.toFixed(2)}`);
  const o2=compute(M,{...base,scn:"CUSTOM",basis:"IT",value:0.001,theta:1}); T("Extreme tiny size: finite",Number.isFinite(o2.net)); }
// invalid input
{ const e1=validate({...base,theta:2}); T("Invalid theta=2 rejected",e1.length>0,e1.join(";"));
  const e2=validate({...base,pue:NaN}); T("Invalid PUE=NaN rejected",e2.length>0,e2.join(";"));
  const e3=validate({...base,pmin:2,pmax:1.2}); T("PUE min>max rejected",e3.length>0);
  const e4=validate({...base,scn:"CUSTOM",value:-5}); T("Negative size rejected",e4.length>0);
  const e5=validate({...base,nyears:2.5}); T("Non-integer N rejected",e5.length>0);
  T("Default inputs valid",validate(base).length===0); }
// Monte Carlo reproducibility
{ const a=runMC(M,{...base,draws:500,seed:7}),b=runMC(M,{...base,draws:500,seed:7}),c=runMC(M,{...base,draws:500,seed:8});
  T("MC same seed -> identical",JSON.stringify(a.net)===JSON.stringify(b.net)); T("MC different seed -> different",JSON.stringify(a.net)!==JSON.stringify(c.net));
  T("MC P5<=P50<=P95",a.statsNet.p05<=a.statsNet.p50&&a.statsNet.p50<=a.statsNet.p95); T("MC prob in [0,1]",a.probNeg>=0&&a.probNeg<=1); }
// headroom
{ const h=headroom(M,base); T("Headroom finite and positive",h.maxIT>0&&Number.isFinite(h.maxIT),`maxIT ${h.maxIT.toFixed(0)} MW binding ${h.binding}`); }
console.log(log.join("\n")); console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail?1:0);
