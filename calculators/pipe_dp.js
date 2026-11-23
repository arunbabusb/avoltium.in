// slug: pipe-pressure-drop-calculator
(function(){
  // core-start
  var G=9.80665;
  // Water at t °C: density (kg/m³, Kell 1975, 0–150 °C) and viscosity (Pa·s, Vogel form).
  function water(t){
    var T=t+273.15;
    var rho=(999.83952+16.945176*t-7.9870401e-3*t*t-46.170461e-6*Math.pow(t,3)+105.56302e-9*Math.pow(t,4)-280.54253e-12*Math.pow(t,5))/(1+16.879850e-3*t);
    return {rho:rho,mu:2.414e-5*Math.pow(10,247.8/(T-140))};
  }
  function friction(re,rr){
    if(re<2300){return 64/re;}
    var f=0.25/Math.pow(Math.log10(rr/3.7+5.74/Math.pow(re,0.9)),2);
    for(var i=0;i<30;i++){f=Math.pow(-2*Math.log10(rr/3.7+2.51/(re*Math.sqrt(f))),-2);}
    return f;
  }
  // o: rho (kg/m³), mu (Pa·s), q (m³/s), d (m), l (m), e (m), k, dz (m, outlet above inlet)
  function dp(o){
    var area=Math.PI*o.d*o.d/4, v=o.q/area, vh=v*v/(2*G), re=o.rho*v*o.d/o.mu;
    var f=friction(re,o.e/o.d), hpipe=f*o.l/o.d*vh, hfit=o.k*vh, hl=hpipe+hfit;
    var dpf=o.rho*G*hl/1000, dps=o.rho*G*o.dz/1000;
    return {v:v,re:re,f:f,hpipe:hpipe,hfit:hfit,hl:hl,dpf:dpf,per100:o.l>0?dpf*100/o.l*hpipe/hl:NaN,dps:dps,total:dpf+dps};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={water:water,dp:dp};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function kp(id,x){el(id).textContent=f(x,1)+' kPa';el(id+'-s').textContent=f(x/100,3)+' bar';}
  var outs=['pd-v','pd-re','pd-f','pd-hl','pd-dpf','pd-100','pd-dps','pd-tot'];
  function blank(msg){outs.forEach(function(i){el(i).textContent='–';});['pd-tot','pd-dpf','pd-dps','pd-re'].forEach(function(i){el(i+'-s').textContent='';});el('pd-msg').textContent=msg;}
  function calc(e){
    if(e&&e.target&&e.target.id==='pd-size'&&el('pd-size').value){el('pd-d').value=el('pd-size').value;}
    if(e&&e.target&&e.target.id==='pd-d'){el('pd-size').value='';}
    var isW=el('pd-liq').value==='water', t=v('pd-t');
    ['pd-rho','pd-mu'].forEach(function(i){el(i).readOnly=isW;});
    if(isW){
      if(!(t>=0&&t<=150)){blank('Water properties are built in for 0 to 150 °C. Choose "Other liquid" to enter them yourself.');return;}
      var w=water(t); el('pd-rho').value=w.rho.toFixed(1); el('pd-mu').value=(w.mu*1000).toFixed(3);
    }
    var qu=el('pd-qu').value, q=v('pd-q');
    var qs=qu==='m3h'?q/3600:(qu==='ls'?q/1000:q*6.30902e-5);
    var o={rho:v('pd-rho'),mu:v('pd-mu')/1000,q:qs,d:v('pd-d')/1000,l:v('pd-l'),e:v('pd-e')/1000,k:v('pd-k'),dz:v('pd-z')};
    if(!(o.rho>0&&o.mu>0&&o.q>0&&o.d>0&&o.l>=0&&o.e>=0&&o.k>=0&&isFinite(o.dz))){blank('Fill in every field with a positive number (the height change can be negative).');return;}
    var r=dp(o);
    el('pd-v').textContent=f(r.v,2)+' m/s';
    el('pd-re').textContent=f(r.re,0); el('pd-re-s').textContent=r.re<2300?'laminar':(r.re<4000?'transition':'turbulent');
    el('pd-f').textContent=f(r.f,4);
    el('pd-hl').textContent=f(r.hl,2)+' m';
    kp('pd-dpf',r.dpf);
    el('pd-100').textContent=isFinite(r.per100)?f(r.per100,1)+' kPa':'–';
    kp('pd-dps',r.dps);
    kp('pd-tot',r.total);
    var m=[];
    if(r.v>3){m.push('Velocity is above 3 m/s: expect noise and erosion in most liquid services; check the line size.');}
    else if(r.v<0.5){m.push('Velocity is below 0.5 m/s: solids may settle, and the line may be larger than it needs to be.');}
    if(r.re>=2300&&r.re<4000){m.push('Flow is in the laminar-to-turbulent transition; the friction factor is uncertain.');}
    m.push('Single-phase liquid, full pipe, constant density. Not for gas lines with large pressure drops.');
    el('pd-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-dp input,#avc-dp select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  calc();
})();
