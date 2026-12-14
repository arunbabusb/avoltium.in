// slug: valve-cv-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Water properties at", "Water density from Kell (1975); vapour pressure from IAPWS-IF97; critical pressure 22.064 MPa (IAPWS)."],
    ["Flow in m³/h", "Unit factors from NIST SP 811: 1 L/s = 3.6 m³/h, 1 US gpm = 0.2271247 m³/h."],
    ["Pressures in bar abs", "Unit factors from NIST SP 811; gauge pressure + 1.01325 bar = absolute."],
    ["Pressure drop", "Differential pressure across the valve, ΔP = P1 − P2 (IEC 60534-2-1)."],
    ["Specific gravity", "Relative density ρ1 ÷ ρ0, with ρ0 the density of water at 15 °C (IEC 60534-2-1)."],
    ["Liquid critical pressure ratio", "FF = 0.96 − 0.28 √(pv ÷ pc), IEC 60534-2-1."],
    ["Choked pressure drop", "Choked-flow limit ΔPmax = FL² (P1 − FF pv), IEC 60534-2-1. FL comes from the valve data sheet."],
    ["Sizing pressure drop", "Beyond ΔPmax the flow is choked: more pressure drop gives no more flow (IEC 60534-2-1)."],
    ["Kv = Q", "Turbulent, non-choked liquid flow, IEC 60534-2-1 (also ANSI/ISA-75.01.01): N1 = 1 for m³/h and bar, Fp = 1 for a valve the same size as the pipe."],
    ["Cv = 1.156", "Cv = 1.156 × Kv (IEC 60534-1)."],
    ["Share of the rated Cv", "Required Cv ÷ the valve’s rated Cv at full travel, from its data sheet."]
  ];
  // core-start
  // Water at t °C: vapour pressure (bar abs, IAPWS-IF97 region 4) and density (kg/m³, Kell 1975, 0–150 °C).
  function water(t){
    var n=[0,0.11670521452767e4,-0.72421316703206e6,-0.17073846940092e2,0.12020824702470e5,-0.32325550322333e7,0.14915108613530e2,-0.48232657361591e4,0.40511340542057e6,-0.23855557567849,0.65017534844798e3];
    var T=t+273.15, th=T+n[9]/(T-n[10]);
    var A=th*th+n[1]*th+n[2], B=n[3]*th*th+n[4]*th+n[5], C=n[6]*th*th+n[7]*th+n[8];
    var pv=Math.pow(2*C/(-B+Math.sqrt(B*B-4*A*C)),4)*10;
    var rho=(999.83952+16.945176*t-7.9870401e-3*t*t-46.170461e-6*Math.pow(t,3)+105.56302e-9*Math.pow(t,4)-280.54253e-12*Math.pow(t,5))/(1+16.879850e-3*t);
    return {pv:pv,rho:rho};
  }
  // IEC 60534-2-1 incompressible flow, valve the same size as the pipe (Fp = 1).
  // o: q (m³/h), p1, p2, pv, pc (bar abs), rho (kg/m³), fl, rated (Cv or NaN)
  function size(o){
    var dp=o.p1-o.p2, sg=o.rho/999.1;
    var ff=0.96-0.28*Math.sqrt(o.pv/o.pc), dpmax=o.fl*o.fl*(o.p1-ff*o.pv);
    var choked=dp>=dpmax, dps=Math.min(dp,dpmax);
    var kv=o.q*Math.sqrt(sg/dps), cv=kv*1.156;
    return {dp:dp,sg:sg,ff:ff,dpmax:dpmax,choked:choked,flashing:o.p2<o.pv,kv:kv,cv:cv,use:o.rated>0?cv/o.rated:NaN};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={water:water,size:size};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  var outs=['cv-cv','cv-kv','cv-dp','cv-max','cv-st','cv-use'];
  function blank(msg){outs.forEach(function(i){el(i).textContent='–';});el('cv-msg').textContent=msg;AVS.steps('avc-cv',[]);}
  function bara(x,u){return u==='barg'?x+1.01325:(u==='bara'?x:(u==='kpa'?x/100:(u==='psig'?x*0.0689476+1.01325:x*0.0689476)));}
  function calc(){
    var isW=el('cv-liq').value==='water', t=v('cv-t');
    ['cv-rho','cv-pv','cv-pc'].forEach(function(i){el(i).readOnly=isW;});
    if(isW){
      if(!(t>=0&&t<=150)){blank('Water properties are built in for 0 to 150 °C. Choose "Other liquid" to enter them yourself.');return;}
      var w=water(t); el('cv-rho').value=w.rho.toFixed(1); el('cv-pv').value=w.pv.toFixed(4); el('cv-pc').value='220.64';
    }
    var qu=el('cv-qu').value, q=v('cv-q');
    var qm=qu==='m3h'?q:(qu==='ls'?q*3.6:q*0.2271247);
    var u=el('cv-pu').value;
    var o={q:qm,p1:bara(v('cv-p1'),u),p2:bara(v('cv-p2'),u),pv:v('cv-pv'),pc:v('cv-pc'),rho:v('cv-rho'),fl:v('cv-fl'),rated:v('cv-r')};
    if(!(o.q>0&&o.p1>0&&o.p2>0&&o.pv>=0&&o.pc>0&&o.rho>0&&o.fl>0&&o.fl<=1)){blank('Fill in every field with a positive number; F_L is between 0 and 1.');return;}
    if(o.p2>=o.p1){blank('Outlet pressure must be below inlet pressure.');return;}
    if(o.p1<=o.pv){blank('Inlet pressure is at or below the vapour pressure: the liquid is already boiling at the valve inlet.');return;}
    var r=size(o);
    el('cv-cv').textContent=f(r.cv,1);
    el('cv-kv').textContent=f(r.kv,1);
    var U=function(k,x,d){return AVS.u('avc-cv',k,x,d);}, N=AVS.n;
    el('cv-dp').textContent=U('bar',r.dp,2);
    el('cv-max').textContent=U('bar',r.dpmax,2);
    var st=[];
    if(isW){st.push(['Water properties at '+N(t)+' °C','','density '+N(o.rho,1)+' kg/m³, vapour pressure '+N(o.pv,4)+' bar abs, critical pressure 220.64 bar abs']);}
    if(qu!=='m3h'){st.push(['Flow in m³/h',qu==='ls'?N(q)+' L/s × 3.6':N(q)+' US gpm × 0.2271247',N(qm,3)+' m³/h']);}
    if(u!=='bara'){st.push(['Pressures in bar abs ('+u+')','','P1 = '+N(o.p1,4)+', P2 = '+N(o.p2,4)+' bar abs']);}
    st.push(['Pressure drop  ΔP = P1 − P2',N(o.p1,4)+' − '+N(o.p2,4),N(r.dp,3)+' bar']);
    st.push(['Specific gravity  SG = ρ ÷ 999.1',N(o.rho,1)+' ÷ 999.1',N(r.sg,4)]);
    st.push(['Liquid critical pressure ratio  FF = 0.96 − 0.28 √(pv ÷ pc)','0.96 − 0.28 × √('+N(o.pv,4)+' ÷ '+N(o.pc,2)+')',N(r.ff,4)]);
    st.push(['Choked pressure drop  ΔPmax = FL² (P1 − FF pv)',N(o.fl,2)+'² × ('+N(o.p1,4)+' − '+N(r.ff,4)+' × '+N(o.pv,4)+')',N(r.dpmax,3)+' bar']);
    st.push(['Sizing pressure drop = smaller of ΔP and ΔPmax','',N(Math.min(r.dp,r.dpmax),3)+' bar'+(r.choked?' (choked)':'')]);
    st.push(['Kv = Q √(SG ÷ ΔP)  (IEC 60534-2-1, Fp = 1)',N(qm,3)+' × √('+N(r.sg,4)+' ÷ '+N(Math.min(r.dp,r.dpmax),3)+')',N(r.kv,2)]);
    st.push(['Cv = 1.156 × Kv','1.156 × '+N(r.kv,2),N(r.cv,2)]);
    if(isFinite(r.use)){st.push(['Share of the rated Cv',N(r.cv,2)+' ÷ '+N(o.rated,1),N(r.use*100,0)+'%']);}
    AVS.steps('avc-cv',st,BASIS);
    el('cv-st').textContent=r.flashing?'Flashing':(r.choked?'Choked':'Not choked');
    el('cv-use').textContent=isFinite(r.use)?f(r.use*100,0)+'%':'–';
    var m=[];
    if(r.flashing){m.push('Outlet pressure is below the vapour pressure: the liquid flashes. Size on the choked pressure drop and ask the vendor about flashing trim and outlet velocity.');}
    else if(r.choked){m.push('The pressure drop is beyond the choked limit, so the Cv is sized on the choked drop. Expect cavitation: discuss anti-cavitation trim with the vendor.');}
    else if(r.dp>0.5*r.dpmax){m.push('Cavitation usually starts well before choked flow. Ask the vendor to check the cavitation index for this duty.');}
    if(isFinite(r.use)){
      if(r.use>1){m.push('The required Cv is above the valve’s rated Cv: the valve is too small.');}
      else if(r.use>0.8||r.use<0.2){m.push('Many engineers aim for the duty Cv to sit between about 20% and 80% of the rated Cv, to leave control range.');}
    }
    m.push('Valve the same size as the pipe (no reducers). Preliminary sizing only; confirm with the vendor’s sizing program.');
    el('cv-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-cv input,#avc-cv select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-cv',calc,true);
  calc();
})();
