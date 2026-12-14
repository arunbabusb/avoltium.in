// slug: pressure-head-converter
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Convert to pascals", "Unit factors from NIST SP 811: 1 bar = 100,000 Pa, 1 psi = 6,894.757 Pa, 1 kgf/cm² = 98,066.5 Pa, 1 atm = 101,325 Pa, 1 mmHg = 133.3224 Pa. Head to pressure: p = ρ g h."],
    ["Head of this liquid", "Hydrostatics: h = p ÷ (ρ g), g = 9.80665 m/s², standard gravity (NIST SP 811)."],
    ["Head in feet", "1 ft = 0.3048 m exactly (NIST SP 811)."],
    ["Every other unit", "Same NIST SP 811 factors."],
    ["Specific gravity", "Relative to pure water at about 4 °C, 999.97 kg/m³."]
  ];
  // core-start
  var G=9.80665;
  var PA={bar:1e5,kpa:1e3,mpa:1e6,psi:6894.757293,kgfcm2:98066.5,atm:101325,mmhg:133.322387};
  // o: v (value), u (bar, kpa, mpa, psi, kgfcm2, atm, mmhg, m, ft), rho (kg/m³)
  function conv(o){
    var pa=o.u==='m'?o.v*o.rho*G:(o.u==='ft'?o.v*0.3048*o.rho*G:o.v*PA[o.u]);
    var r={pa:pa,m:pa/(o.rho*G),sg:o.rho/999.97};
    r.ft=r.m/0.3048;
    for(var k in PA){r[k]=pa/PA[k];}
    return r;
  }
  // core-end
  if(typeof document==='undefined'){module.exports={conv:conv};return;}
  function el(id){return document.getElementById(id);}
  function f(x){if(!isFinite(x))return '–';var a=Math.abs(x),d=a>=1000?0:(a>=100?1:(a>=1?3:4));return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function calc(){
    var liq=el('ph-liq').value;
    if(liq!=='own'){el('ph-rho').value=liq;}
    el('ph-rho').readOnly=liq!=='own';
    var v=parseFloat(el('ph-v').value), rho=parseFloat(el('ph-rho').value);
    var ids=['ph-bar','ph-kpa','ph-mpa','ph-psi','ph-kgf','ph-atm','ph-mmhg','ph-m','ph-ft'];
    if(!(isFinite(v)&&rho>0)){ids.forEach(function(i){el(i).textContent='–';});el('ph-msg').textContent='Type a value and a density above zero.';AVS.steps('avc-ph',[]);return;}
    var r=conv({v:v,u:el('ph-u').value,rho:rho});
    el('ph-bar').textContent=f(r.bar)+' bar'; el('ph-kpa').textContent=f(r.kpa)+' kPa'; el('ph-mpa').textContent=f(r.mpa)+' MPa';
    el('ph-psi').textContent=f(r.psi)+' psi'; el('ph-kgf').textContent=f(r.kgfcm2)+' kgf/cm²'; el('ph-atm').textContent=f(r.atm)+' atm';
    el('ph-mmhg').textContent=f(r.mmhg)+' mmHg'; el('ph-m').textContent=f(r.m)+' m'; el('ph-ft').textContent=f(r.ft)+' ft';
    var N=AVS.n, uu=el('ph-u').value, F={bar:'× 100,000',kpa:'× 1,000',mpa:'× 1,000,000',psi:'× 6,894.757',kgfcm2:'× 98,066.5',atm:'× 101,325',mmhg:'× 133.3224'};
    var st=[['Convert to pascals (Pa)',uu==='m'?N(v)+' m × '+N(rho,1)+' × 9.80665':(uu==='ft'?N(v)+' ft × 0.3048 × '+N(rho,1)+' × 9.80665':N(v)+' '+uu+' '+F[uu]),N(r.pa)+' Pa'],
      ['Head of this liquid  h = P ÷ (ρ g)',N(r.pa)+' ÷ ('+N(rho,1)+' × 9.80665)',N(r.m,4)+' m'],
      ['Head in feet  h ÷ 0.3048',N(r.m,4)+' ÷ 0.3048',N(r.ft,4)+' ft'],
      ['Every other unit = Pa ÷ size of the unit','1 bar = 100,000 Pa · 1 psi = 6,894.757 Pa · 1 kgf/cm² = 98,066.5 Pa · 1 atm = 101,325 Pa · 1 mmHg = 133.322 Pa',''],
      ['Specific gravity  ρ ÷ 999.97',N(rho,1)+' ÷ 999.97',N(r.sg,4)]];
    AVS.steps('avc-ph',st,BASIS);
    el('ph-msg').textContent='Head is in metres or feet of a liquid with density '+f(rho)+' kg/m³ (specific gravity '+r.sg.toFixed(3)+'). A gauge pressure gives a gauge head; add the atmosphere for absolute.';
  }
  document.querySelectorAll('#avc-ph input,#avc-ph select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-ph',calc,false);
  calc();
})();
