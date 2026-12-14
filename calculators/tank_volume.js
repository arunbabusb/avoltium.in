// slug: tank-volume-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Sizes in metres", "1 ft = 0.3048 m and 1 in = 25.4 mm, both exact (NIST SP 811)."],
    ["Floor area", "Area of a circle, π d² ÷ 4."],
    ["Total volume  area", "Cylinder volume = floor area × height (flat bottom)."],
    ["Liquid volume  area", "In a flat-bottomed vertical tank the volume grows in step with the level."],
    ["Total volume  π", "Cylinder volume π r² × length, with flat ends. Dished heads add volume."],
    ["Wetted end area", "Area of a circular segment of height h (standard geometry)."],
    ["Liquid volume  wetted", "Segment area × length, for flat ends."],
    ["Total volume  width", "Box volume = width × length × depth."],
    ["Liquid volume  width", "Box volume up to the liquid level."],
    ["Fill level", "Liquid volume ÷ total volume."],
    ["Units", "1 US gallon = 3.785411784 L and 1 imperial gallon = 4.54609 L, both exact (NIST SP 811)."]
  ];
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
    if(!(o.d>0&&o.l>0&&(s!=='rect'||o.w>0)&&o.h>=0)){['tv-tot','tv-liq','tv-pct','tv-free'].forEach(function(i){el(i).textContent='–';});el('tv-msg').textContent='Fill in every size with a number above zero.';AVS.steps('avc-tv',[]);return;}
    var r=tank(o);
    el('tv-tot').textContent=vol(r.total); el('tv-liq').textContent=vol(r.liquid);
    el('tv-pct').textContent=f(r.pct,1)+'%'; el('tv-free').textContent=vol(r.total-r.liquid);
    var N=AVS.n, uu=el('tv-u').value, st=[];
    if(uu!=='m'){st.push(['Sizes in metres (× '+N(k,4)+' per '+uu+')','',(s==='rect'?'width '+N(o.d,4)+' m, length '+N(o.l,4)+' m, depth '+N(o.w,4)+' m':'diameter '+N(o.d,4)+' m, '+(s==='vcyl'?'height ':'length ')+N(o.l,4)+' m')+', level '+N(o.h,4)+' m']);}
    if(s==='vcyl'){var A=Math.PI*o.d*o.d/4;st.push(['Floor area  π d² ÷ 4','π × '+N(o.d,4)+'² ÷ 4',N(A,4)+' m²']);st.push(['Total volume  area × height',N(A,4)+' × '+N(o.l,4),N(r.total,4)+' m³']);st.push(['Liquid volume  area × level',N(A,4)+' × '+N(Math.min(o.h,o.l),4),N(r.liquid,4)+' m³']);}
    else if(s==='hcyl'){var R=o.d/2;st.push(['Total volume  π r² × length','π × '+N(R,4)+'² × '+N(o.l,4),N(r.total,4)+' m³']);st.push(['Wetted end area  r² acos((r − h)/r) − (r − h) √(2rh − h²)','r = '+N(R,4)+' m, h = '+N(Math.min(o.h,o.d),4)+' m',N(r.liquid/o.l,4)+' m²']);st.push(['Liquid volume  wetted area × length',N(r.liquid/o.l,4)+' × '+N(o.l,4),N(r.liquid,4)+' m³']);}
    else{st.push(['Total volume  width × length × depth',N(o.d,4)+' × '+N(o.l,4)+' × '+N(o.w,4),N(r.total,4)+' m³']);st.push(['Liquid volume  width × length × level',N(o.d,4)+' × '+N(o.l,4)+' × '+N(Math.min(o.h,o.w),4),N(r.liquid,4)+' m³']);}
    st.push(['Fill level  liquid ÷ total',N(r.liquid,4)+' ÷ '+N(r.total,4),N(r.pct,1)+'%']);
    st.push(['Units  1 m³ = 1,000 L = 264.172 US gal = 219.969 imperial gal','',N(r.liquid*1000,0)+' L = '+N(r.liquid*264.172052,0)+' US gal = '+N(r.liquid*219.969,0)+' imp gal']);
    AVS.steps('avc-tv',st,BASIS);
    el('tv-msg').textContent=r.over?'The level is above the top of the tank, so the tank is counted as full.':'Flat ends assumed. Dished or cone heads add volume; see the notes below.';
  }
  document.querySelectorAll('#avc-tv input,#avc-tv select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-tv',calc,false);
  calc();
})();
