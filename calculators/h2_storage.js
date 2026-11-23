// slug: hydrogen-storage-calculator
(function(){
  // core-start
  // Hydrogen compressibility: Lemmon, Huber and Leachman (2008), J. Res. NIST 113, 341.
  // Stated range 220–1000 K, up to 70 MPa.
  var A=[0.05888460,-0.06136111,-0.002650473,0.002731125,0.001802374,-0.001150707,0.9588528e-4,-0.1109040e-6,0.1264403e-9];
  var B=[1.325,1.87,2.5,2.8,2.938,3.14,3.37,3.75,4.0];
  var C=[1.0,1.0,2.0,2.0,2.42,2.63,3.0,4.0,5.0];
  var M=2.01588e-3, R=8.314462618;
  function z(tk,pmpa){var s=1;for(var i=0;i<9;i++){s+=A[i]*Math.pow(100/tk,B[i])*Math.pow(pmpa,C[i]);}return s;}
  function rho(tk,pmpa){return pmpa<=0?0:pmpa*1e6*M/(z(tk,pmpa)*R*tk);}
  // o: vol (m³ per vessel), n, p, pmin (MPa abs), t (°C)
  function store(o){
    var tk=o.t+273.15, d=rho(tk,o.p), dmin=o.pmin>0?rho(tk,o.pmin):0;
    var m=d*o.vol*o.n, mu=(d-dmin)*o.vol*o.n, ideal=o.p*1e6*M/(R*tk)*o.vol*o.n;
    return {z:z(tk,o.p),rho:d,m:m,usable:mu,ideal:ideal,nm3:m/M*0.0224140,kwh:mu*33.33};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={z:z,rho:rho,store:store};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function mpa(x,u){return u==='barg'?(x+1.01325)/10:(u==='bara'?x/10:(u==='mpa'?x:(x*0.0689476+1.01325)/10));}
  function kg(x){return x<10?f(x,3)+' kg':(x<1000?f(x,1)+' kg':f(x,0)+' kg');}
  var outs=['h2-rho','h2-z','h2-m','h2-u','h2-e','h2-nm','h2-id'];
  function calc(){
    var u=el('h2-pu').value, vol=v('h2-v')*(el('h2-vu').value==='l'?0.001:1);
    var o={vol:vol,n:v('h2-n'),p:mpa(v('h2-p'),u),pmin:isFinite(v('h2-pm'))?mpa(v('h2-pm'),u):0,t:v('h2-t')};
    if(!(o.vol>0&&o.n>=1&&o.p>0&&o.t>-53&&o.t<=150)){outs.forEach(function(i){el(i).textContent='–';});el('h2-msg').textContent='Fill in the volume, number of vessels, pressure and a temperature between −53 and 150 °C.';return;}
    if(o.pmin>=o.p){outs.forEach(function(i){el(i).textContent='–';});el('h2-msg').textContent='The minimum pressure must be below the storage pressure.';return;}
    var r=store(o);
    el('h2-rho').textContent=f(r.rho,2)+' kg/m³';
    el('h2-z').textContent=f(r.z,3);
    el('h2-m').textContent=kg(r.m);
    el('h2-u').textContent=kg(r.usable);
    el('h2-e').textContent=f(r.kwh,r.kwh<100?1:0)+' kWh';
    el('h2-nm').textContent=f(r.nm3,r.nm3<100?1:0)+' Nm³';
    el('h2-id').textContent='+'+f((r.ideal/r.m-1)*100,0)+'%';
    var m=[];
    if(o.p>70){m.push('Above 700 bar the density fit is outside its stated range; expect a small extra error.');}
    m.push('Gas at a uniform temperature. Fast filling heats the gas, so a tank filled to full pressure while hot holds less once it cools.');
    el('h2-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-h2 input,#avc-h2 select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  calc();
})();
