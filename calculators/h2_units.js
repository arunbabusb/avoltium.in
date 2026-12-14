// slug: hydrogen-unit-converter
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Convert what you typed", "Unit factors from NIST SP 811; gas volumes through real-gas density (Lemmon, Huber and Leachman, J. Res. NIST 113, 341, 2008)."],
    ["Tonnes", "1 tonne = 1,000 kg."],
    ["Normal cubic metres", "Real-gas density at 0 °C and 1.01325 bar (Lemmon et al. 2008)."],
    ["Standard cubic feet", "Real-gas density at 60 °F and 14.696 psia (Lemmon et al. 2008); 1 ft³ = 0.028316847 m³."],
    ["Energy (LHV)", "Lower heating value 120.0 MJ/kg = 33.33 kWh/kg (US DOE Hydrogen Program; H2 Tools Hydrogen Data Book)."],
    ["Energy (HHV)", "Higher heating value 141.9 MJ/kg = 39.41 kWh/kg (same sources)."],
    ["Water used", "Stoichiometry of 2H₂O → 2H₂ + O₂ with IUPAC standard atomic weights. Real plants use a little more."],
    ["Oxygen made", "Same stoichiometry: 7.94 kg of oxygen per kg of hydrogen."],
    ["Electricity", "Your system figure in kWh/kg. US DOE’s 2022 status for PEM and alkaline systems is 55 kWh/kg."]
  ];
  // core-start
  // Real-gas density from the same NIST equation as the storage calculator:
  // Lemmon, Huber and Leachman (2008), J. Res. NIST 113, 341.
  var A=[0.05888460,-0.06136111,-0.002650473,0.002731125,0.001802374,-0.001150707,0.9588528e-4,-0.1109040e-6,0.1264403e-9];
  var B=[1.325,1.87,2.5,2.8,2.938,3.14,3.37,3.75,4.0];
  var C=[1.0,1.0,2.0,2.0,2.42,2.63,3.0,4.0,5.0];
  var M=2.01588e-3, R=8.314462618;
  function rho(tk,pmpa){var s=1;for(var i=0;i<9;i++){s+=A[i]*Math.pow(100/tk,B[i])*Math.pow(pmpa,C[i]);}return pmpa*1e6*M/(s*R*tk);}
  var RHO_N=rho(273.15,0.101325);            // Nm³: 0 °C, 101.325 kPa
  var RHO_S=rho(288.7056,0.101325)*0.028316846592; // kg per scf: 60 °F, 14.696 psia
  var LHV=33.33, HHV=39.41;                  // kWh/kg (120.0 and 141.9 MJ/kg)
  var H2O=18.01528/2.01588, O2=15.9994/2.01588; // kg water used and kg oxygen made per kg H2
  var PER={total:0,h:1,d:24,y:8760};
  // o: q (amount), u (kg, t, nm3, scf, mwh_lhv, gj_lhv, mmbtu_hhv), per (total, h, d, y), sec (kWh/kg)
  function conv(o){
    var kg={kg:o.q,t:o.q*1000,nm3:o.q*RHO_N,scf:o.q*RHO_S,mwh_lhv:o.q*1000/LHV,gj_lhv:o.q*1e6/3600/LHV,mmbtu_hhv:o.q*293.07107/HHV}[o.u];
    var r={kg:kg,t:kg/1000,nm3:kg/RHO_N,scf:kg/RHO_S,mwh_lhv:kg*LHV/1000,mwh_hhv:kg*HHV/1000,gj_lhv:kg*LHV*0.0036,
      water:kg*H2O,o2:kg*O2,elec:o.sec>0?kg*o.sec/1000:NaN,rhoN:RHO_N,kgScf:RHO_S};
    var h=PER[o.per];
    r.mw=h>0&&o.sec>0?kg*o.sec/h/1000:NaN;   // average electrical load for that rate
    return r;
  }
  // core-end
  if(typeof document==='undefined'){module.exports={conv:conv,rho:rho};return;}
  function el(id){return document.getElementById(id);}
  function f(x,d){if(!isFinite(x))return '–';var a=Math.abs(x);if(d===undefined){d=a>=1000?0:(a>=10?1:(a>=1?2:3));}return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function calc(){
    var q=parseFloat(el('hu-q').value), sec=parseFloat(el('hu-sec').value);
    var per=el('hu-per').value, sfx={total:'',h:' /h',d:' /day',y:' /yr'}[per];
    if(!(q>0)){['hu-kg','hu-t','hu-nm3','hu-scf','hu-lhv','hu-hhv','hu-gj','hu-w','hu-o2','hu-e','hu-mw'].forEach(function(i){el(i).textContent='–';});el('hu-msg').textContent='Type an amount above zero.';AVS.steps('avc-hu',[]);return;}
    var r=conv({q:q,u:el('hu-u').value,per:per,sec:isFinite(sec)?sec:NaN});
    el('hu-kg').textContent=f(r.kg)+' kg'+sfx;
    el('hu-t').textContent=f(r.t)+' t'+sfx;
    el('hu-nm3').textContent=f(r.nm3)+' Nm³'+sfx;
    el('hu-scf').textContent=f(r.scf)+' scf'+sfx;
    el('hu-lhv').textContent=f(r.mwh_lhv)+' MWh'+sfx;
    el('hu-hhv').textContent=f(r.mwh_hhv)+' MWh'+sfx;
    el('hu-gj').textContent=f(r.gj_lhv)+' GJ'+sfx;
    el('hu-w').textContent=f(r.water)+' kg'+sfx;
    el('hu-o2').textContent=f(r.o2)+' kg'+sfx;
    el('hu-e').textContent=f(r.elec)+' MWh'+sfx;
    el('hu-mw').textContent=per==='total'?'pick a rate':f(r.mw)+' MW';
    var N=AVS.n, uu=el('hu-u').value;
    var st=[['Convert what you typed to kilograms ('+uu+')','',N(r.kg,4)+' kg'],
      ['Tonnes  kg ÷ 1,000',N(r.kg,4)+' ÷ 1,000',N(r.t,6)+' t'],
      ['Normal cubic metres  kg ÷ '+N(r.rhoN,5)+' kg/Nm³ (0 °C, 1.01325 bar, real gas)','',N(r.nm3,2)+' Nm³'],
      ['Standard cubic feet  kg × '+N(1/r.kgScf,1)+' scf/kg (60 °F, 14.696 psia)','',N(r.scf,0)+' scf'],
      ['Energy (LHV)  kg × 33.33 kWh/kg ÷ 1,000',N(r.kg,4)+' × 33.33 ÷ 1,000',N(r.mwh_lhv,4)+' MWh = '+N(r.gj_lhv,3)+' GJ'],
      ['Energy (HHV)  kg × 39.41 kWh/kg ÷ 1,000',N(r.kg,4)+' × 39.41 ÷ 1,000',N(r.mwh_hhv,4)+' MWh'],
      ['Water used  kg × 8.937 (18.015 ÷ 2.016)',N(r.kg,4)+' × 8.937',N(r.water,2)+' kg'],
      ['Oxygen made  kg × 7.937 (15.999 ÷ 2.016)',N(r.kg,4)+' × 7.937',N(r.o2,2)+' kg']];
    if(isFinite(r.elec)){st.push(['Electricity  kg × '+N(sec,1)+' kWh/kg ÷ 1,000',N(r.kg,4)+' × '+N(sec,1)+' ÷ 1,000',N(r.elec,4)+' MWh']);}
    AVS.steps('avc-hu',st,BASIS);
    el('hu-msg').textContent='Gas volumes use real-gas density: '+f(r.rhoN,5)+' kg/Nm³ at 0 °C and 1.01325 bar, and '+f(1/r.kgScf,1)+' scf per kg at 60 °F and 14.696 psia.';
  }
  document.querySelectorAll('#avc-hu input,#avc-hu select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-hu',calc,false);
  calc();
})();
