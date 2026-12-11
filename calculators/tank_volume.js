// slug: tank-volume-calculator
(function(){
  // core-start
  // o: shape (vcyl, hcyl, rect), d (diameter or width), l (length; height for vcyl), w (depth of rect), h (liquid level), all in metres
  function seg(r,h){h=Math.max(0,Math.min(2*r,h));return r*r*Math.acos((r-h)/r)-(r-h)*Math.sqrt(2*r*h-h*h);}
  function tank(o){
    var tot, liq, top;
    if(o.shape==='vcyl'){var a=Math.PI*o.d*o.d/4;tot=a*o.l;top=o.l;liq=a*Math.max(0,Math.min(o.l,o.h));}
    else if(o.shape==='hcyl'){var r=o.d/2;tot=Math.PI*r*r*o.l;top=o.d;liq=seg(r,o.h)*o.l;}
    else{tot=o.d*o.l*o.w;top=o.w;liq=o.d*o.l*Math.max(0,Math.min(o.w,o.h));}
    return {total:tot,liquid:liq,pct:tot>0?liq/tot*100:NaN,top:top,over:o.h>top};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={tank:tank};return;}
  function el(id){return document.getElementById(id);}
  var UF={m:1,mm:0.001,cm:0.01,ft:0.3048,'in':0.0254};
  function f(x,d){return isFinite(x)?x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d}):'–';}
  function vol(m3){return f(m3,m3<10?3:1)+' m³ · '+f(m3*1000,0)+' L · '+f(m3*264.172052,0)+' US gal';}
  function calc(){
    var s=el('tv-shape').value, k=UF[el('tv-u').value];
    el('tv-ld').textContent=s==='rect'?'Width':'Diameter';
    el('tv-ll').textContent=s==='vcyl'?'Height':'Length';
    el('tv-fw').style.display=s==='rect'?'':'none';
    var o={shape:s,d:parseFloat(el('tv-d').value)*k,l:parseFloat(el('tv-l').value)*k,w:parseFloat(el('tv-w').value)*k,h:parseFloat(el('tv-h').value)*k};
    if(!(o.d>0&&o.l>0&&(s!=='rect'||o.w>0)&&o.h>=0)){['tv-tot','tv-liq','tv-pct','tv-free'].forEach(function(i){el(i).textContent='–';});el('tv-msg').textContent='Fill in every size with a number above zero.';return;}
    var r=tank(o);
    el('tv-tot').textContent=vol(r.total); el('tv-liq').textContent=vol(r.liquid);
    el('tv-pct').textContent=f(r.pct,1)+'%'; el('tv-free').textContent=vol(r.total-r.liquid);
    el('tv-msg').textContent=r.over?'The level is above the top of the tank, so the tank is counted as full.':'Flat ends assumed. Dished or cone heads add volume; see the notes below.';
  }
  document.querySelectorAll('#avc-tv input,#avc-tv select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  calc();
})();
