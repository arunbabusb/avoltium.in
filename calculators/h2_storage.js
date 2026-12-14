// slug: hydrogen-storage-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Pressure in MPa abs", "Unit factors from NIST SP 811; gauge pressure + 0.101325 MPa = absolute."],
    ["Temperature in kelvin", "T (K) = t (°C) + 273.15, by definition."],
    ["Compressibility Z", "E. W. Lemmon, M. L. Huber and J. W. Leachman, J. Res. NIST 113, 341 (2008): hydrogen gas density equation, valid 220 to 1,000 K and up to 70 MPa."],
    ["Density", "Real-gas law ρ = pM ÷ (ZRT), with M = 2.01588 g/mol (IUPAC) and R = 8.314462618 J/(mol·K) (CODATA, exact)."],
    ["Stored mass", "Mass = gas density × internal (water) volume of the vessels."],
    ["Usable mass", "Gas left at the minimum outlet pressure cannot be delivered."],
    ["Energy", "Lower heating value 120.0 MJ/kg = 33.33 kWh/kg (US DOE Hydrogen Program)."],
    ["Normal volume", "Ideal-gas molar volume 0.022414 m³/mol at 0 °C and 1 atm (CODATA)."],
    ["Ideal-gas estimate", "At high pressure hydrogen’s Z is above 1, so the ideal-gas law overstates the stored mass."]
  ];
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
    if(!(o.vol>0&&o.n>=1&&o.p>0&&o.t>-53&&o.t<=150)){outs.forEach(function(i){el(i).textContent='–';});el('h2-msg').textContent='Fill in the volume, number of vessels, pressure and a temperature between −53 and 150 °C.';AVS.steps('avc-h2',[]);return;}
    if(o.pmin>=o.p){outs.forEach(function(i){el(i).textContent='–';});el('h2-msg').textContent='The minimum pressure must be below the storage pressure.';AVS.steps('avc-h2',[]);return;}
    var r=store(o);
    var U=function(k2,x,d){return AVS.u('avc-h2',k2,x,d);}, N=AVS.n, tk=o.t+273.15;
    el('h2-rho').textContent=U('dens',r.rho,AVS.us('avc-h2')?3:2);
    el('h2-z').textContent=f(r.z,3);
    el('h2-m').textContent=AVS.us('avc-h2')?U('kg',r.m,1):kg(r.m);
    el('h2-u').textContent=AVS.us('avc-h2')?U('kg',r.usable,1):kg(r.usable);
    var st=[['Pressure in MPa abs ('+u+')','',N(o.p,4)+' MPa abs'+(o.pmin>0?', minimum '+N(o.pmin,4)+' MPa abs':'')],
      ['Temperature in kelvin',N(o.t)+' + 273.15',N(tk,2)+' K'],
      ['Compressibility Z (NIST, Lemmon et al. 2008)','',N(r.z,4)],
      ['Density  ρ = p M ÷ (Z R T)',N(o.p*1e6)+' × 0.00201588 ÷ ('+N(r.z,4)+' × 8.314463 × '+N(tk,2)+')',N(r.rho,3)+' kg/m³'],
      ['Stored mass  ρ × volume × vessels',N(r.rho,3)+' × '+N(o.vol,4)+' m³ × '+N(o.n),N(r.m,2)+' kg ('+N(r.m*2.204623,1)+' lb)']];
    if(o.pmin>0){st.push(['Usable mass  (ρ − ρ at minimum pressure) × volume × vessels','',N(r.usable,2)+' kg']);}
    st.push(['Energy  usable mass × 33.33 kWh/kg (LHV)',N(r.usable,2)+' × 33.33',N(r.kwh,1)+' kWh']);
    st.push(['Normal volume  moles × 0.022414 Nm³/mol',N(r.m,2)+' ÷ 0.00201588 × 0.022414',N(r.nm3,1)+' Nm³']);
    st.push(['Ideal-gas estimate overstates the mass by','',N((r.ideal/r.m-1)*100,1)+'%']);
    AVS.steps('avc-h2',st,BASIS);
    el('h2-e').textContent=f(r.kwh,r.kwh<100?1:0)+' kWh';
    el('h2-nm').textContent=f(r.nm3,r.nm3<100?1:0)+' Nm³';
    el('h2-id').textContent='+'+f((r.ideal/r.m-1)*100,0)+'%';
    var m=[];
    if(o.p>70){m.push('Above 700 bar the density fit is outside its stated range; expect a small extra error.');}
    m.push('Gas at a uniform temperature. Fast filling heats the gas, so a tank filled to full pressure while hot holds less once it cools.');
    el('h2-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-h2 input,#avc-h2 select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-h2',calc,true);
  calc();
})();
