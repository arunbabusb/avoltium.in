// slug: npsh-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Water properties at", "Water vapour pressure from the IAPWS-IF97 saturation equation (region 4); density from Kell (1975), J. Chem. Eng. Data 20, 97; viscosity from a Vogel-type correlation."],
    ["Surface pressure in kPa abs", "Unit factors from NIST SP 811: 1 bar = 100 kPa, 1 psi = 6.894757 kPa; gauge pressure + 101.325 kPa = absolute."],
    ["Flow in m³/s", "Unit factors from NIST SP 811: 1 m³/h = 1/3,600 m³/s, 1 L/s = 0.001 m³/s, and 1 US gpm = 6.30902 × 10⁻⁵ m³/s (the US gallon is exactly 3.785411784 L)."],
    ["Pipe area", "Area of a circle, A = π d² ÷ 4, using the inside diameter."],
    ["Velocity  v", "Continuity for a full pipe: Q = v × A."],
    ["Velocity head", "Velocity head v² ÷ 2g from the Bernoulli equation; g = 9.80665 m/s², standard gravity (NIST SP 811)."],
    ["Reynolds number", "Reynolds number Re = ρvd ÷ μ. The flow is treated as laminar below about 2,300."],
    ["Friction factor", "Turbulent flow: Colebrook equation (C. F. Colebrook, J. Inst. Civil Eng. 11, 133, 1939), solved by iteration. Laminar flow: f = 64 ÷ Re (Hagen–Poiseuille)."],
    ["Suction line loss", "Darcy–Weisbach equation for the pipe plus resistance coefficients (K) for fittings; typical K values are in Crane Technical Paper 410."],
    ["Pressure head", "Pressure as head: h = p ÷ (ρ g), using absolute pressure."],
    ["Vapour pressure head", "Vapour pressure (IAPWS-IF97 for water, or your value) as head: h = pv ÷ (ρ g)."],
    ["NPSH available", "NPSHA = absolute pressure head + static height − vapour pressure head − suction losses, referred to the pump datum, as defined in ANSI/HI 9.6.1."],
    ["Margin and ratio", "Compare NPSHA with the pump’s NPSH3 from its test curve. ANSI/HI 9.6.1 gives the minimum NPSHA ÷ NPSH3 ratio for each kind of service."]
  ];
  // core-start
  var G=9.80665;
  // Water at temperature t (°C): saturation pressure (kPa abs, IAPWS-IF97 region 4),
  // density (kg/m³, Kell 1975, 0–150 °C) and dynamic viscosity (Pa·s, Vogel form).
  function water(t){
    var n=[0,0.11670521452767e4,-0.72421316703206e6,-0.17073846940092e2,0.12020824702470e5,-0.32325550322333e7,0.14915108613530e2,-0.48232657361591e4,0.40511340542057e6,-0.23855557567849,0.65017534844798e3];
    var T=t+273.15, th=T+n[9]/(T-n[10]);
    var A=th*th+n[1]*th+n[2], B=n[3]*th*th+n[4]*th+n[5], C=n[6]*th*th+n[7]*th+n[8];
    var pv=Math.pow(2*C/(-B+Math.sqrt(B*B-4*A*C)),4)*1000;
    var rho=(999.83952+16.945176*t-7.9870401e-3*t*t-46.170461e-6*Math.pow(t,3)+105.56302e-9*Math.pow(t,4)-280.54253e-12*Math.pow(t,5))/(1+16.879850e-3*t);
    var mu=2.414e-5*Math.pow(10,247.8/(T-140));
    return {pv:pv,rho:rho,mu:mu};
  }
  function friction(re,rr){
    if(re<2300){return 64/re;}
    var f=0.25/Math.pow(Math.log10(rr/3.7+5.74/Math.pow(re,0.9)),2);
    for(var i=0;i<30;i++){f=Math.pow(-2*Math.log10(rr/3.7+2.51/(re*Math.sqrt(f))),-2);}
    return f;
  }
  // o: p (kPa abs), z (m), pv (kPa abs), rho (kg/m³), mu (Pa·s), q (m³/s), d (m), l (m), e (m), k, r (m or NaN)
  function npsh(o){
    var area=Math.PI*o.d*o.d/4, v=o.q/area, vh=v*v/(2*G), re=o.rho*v*o.d/o.mu;
    var f=friction(re,o.e/o.d), hf=(f*o.l/o.d+o.k)*vh;
    var hp=o.p*1000/(o.rho*G), hvp=o.pv*1000/(o.rho*G), a=hp+o.z-hvp-hf;
    return {v:v,vh:vh,re:re,f:f,hf:hf,hp:hp,hvp:hvp,a:a,margin:o.r>0?a-o.r:NaN,ratio:o.r>0?a/o.r:NaN};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={water:water,npsh:npsh};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  var outs=['np-v','np-f','np-hf','np-hp','np-hvp','np-a','np-mg','np-ra'];
  function blank(msg){outs.forEach(function(i){el(i).textContent='–';});el('np-re').textContent='';el('np-msg').textContent=msg;AVS.steps('avc-npsh',[]);}
  function calc(){
    var liq=el('np-liq').value, t=v('np-t');
    var isW=liq==='water';
    ['np-rho','np-pv','np-mu'].forEach(function(i){el(i).readOnly=isW;});
    if(isW){
      if(!(t>=0&&t<=150)){blank('Water properties are built in for 0 to 150 °C. Choose "Other liquid" to enter them yourself.');return;}
      var w=water(t);
      el('np-rho').value=w.rho.toFixed(1); el('np-pv').value=w.pv.toFixed(2); el('np-mu').value=(w.mu*1000).toFixed(3);
    }
    var pu=el('np-pu').value, p=v('np-p');
    var pk=pu==='kpa'?p:(pu==='bara'?p*100:(pu==='barg'?p*100+101.325:p*6.894757));
    var qu=el('np-qu').value, q=v('np-q');
    var qs=qu==='m3h'?q/3600:(qu==='ls'?q/1000:q*6.30902e-5);
    var o={p:pk,z:v('np-z'),pv:v('np-pv'),rho:v('np-rho'),mu:v('np-mu')/1000,q:qs,d:v('np-d')/1000,l:v('np-l'),e:v('np-e')/1000,k:v('np-k'),r:v('np-r')};
    if(!(o.p>0&&isFinite(o.z)&&o.pv>=0&&o.rho>0&&o.mu>0&&o.q>0&&o.d>0&&o.l>=0&&o.e>=0&&o.k>=0)){blank('Fill in every field with a positive number (the liquid level can be negative).');return;}
    if(o.pv>=o.p){blank('The vapour pressure is at or above the surface pressure: the liquid would boil in the tank. Check the pressure and temperature.');return;}
    var r=npsh(o);
    var U=function(k,x,d){return AVS.u('avc-npsh',k,x,d);}, N=AVS.n;
    el('np-v').textContent=U('vel',r.v,2);
    el('np-f').textContent=f(r.f,4); el('np-re').textContent='Re '+f(r.re,0);
    el('np-hf').textContent=U('head',r.hf,2);
    el('np-hp').textContent=U('head',r.hp,2);
    el('np-hvp').textContent=U('head',r.hvp,2);
    el('np-a').textContent=U('head',r.a,2);
    el('np-mg').textContent=isFinite(r.margin)?U('head',r.margin,2):'–';
    var st=[];
    if(isW){st.push(['Water properties at '+N(t)+' °C (IAPWS-IF97, Kell, Vogel)','','density '+N(o.rho,1)+' kg/m³, vapour pressure '+N(o.pv,3)+' kPa abs, viscosity '+N(o.mu*1000,3)+' mPa·s']);}
    var ptxt={kpa:N(p)+' kPa abs',bara:N(p)+' bar abs × 100',barg:N(p)+' bar g × 100 + 101.325',psia:N(p)+' psia × 6.894757'}[pu]||(N(p)+' ('+pu+')');
    if(pu!=='kpa'){st.push(['Surface pressure in kPa abs',ptxt,N(pk,2)+' kPa abs']);}
    st.push(['Flow in m³/s',{m3h:N(q)+' m³/h ÷ 3,600',ls:N(q)+' L/s ÷ 1,000',gpm:N(q)+' US gpm × 0.0000630902'}[qu],N(qs,5)+' m³/s']);
    st.push(['Pipe area  A = π × d² ÷ 4','π × '+N(o.d,4)+'² ÷ 4',N(Math.PI*o.d*o.d/4,6)+' m²']);
    st.push(['Velocity  v = Q ÷ A',N(qs,5)+' ÷ '+N(Math.PI*o.d*o.d/4,6),N(r.v,3)+' m/s']);
    st.push(['Velocity head  v² ÷ 2g',N(r.v,3)+'² ÷ (2 × 9.80665)',N(r.vh,4)+' m']);
    st.push(['Reynolds number  Re = ρ v d ÷ μ',N(o.rho,1)+' × '+N(r.v,3)+' × '+N(o.d,4)+' ÷ '+N(o.mu,6),N(r.re,0)+(r.re<2300?' (laminar: f = 64 ÷ Re)':' (turbulent: Colebrook-White)')]);
    st.push(['Friction factor f (roughness '+N(o.e*1000,3)+' mm)','',N(r.f,4)]);
    st.push(['Suction line loss  hf = (f L/d + ΣK) × v²/2g','('+N(r.f,4)+' × '+N(o.l)+' ÷ '+N(o.d,4)+' + '+N(o.k)+') × '+N(r.vh,4),N(r.hf,3)+' m']);
    st.push(['Pressure head  hp = p ÷ (ρ g)',N(o.p,2)+' × 1,000 ÷ ('+N(o.rho,1)+' × 9.80665)',N(r.hp,3)+' m']);
    st.push(['Vapour pressure head  hvp = pv ÷ (ρ g)',N(o.pv,3)+' × 1,000 ÷ ('+N(o.rho,1)+' × 9.80665)',N(r.hvp,3)+' m']);
    st.push(['NPSH available = hp + z − hvp − hf',N(r.hp,3)+' + '+N(o.z,2)+' − '+N(r.hvp,3)+' − '+N(r.hf,3),N(r.a,2)+' m ('+N(r.a/0.3048,2)+' ft)']);
    if(isFinite(r.margin)){st.push(['Margin and ratio against NPSH required',N(r.a,2)+' − '+N(o.r,2)+'  and  '+N(r.a,2)+' ÷ '+N(o.r,2),N(r.margin,2)+' m, ratio '+N(r.ratio,2)]);}
    AVS.steps('avc-npsh',st,BASIS);
    el('np-ra').textContent=isFinite(r.ratio)?f(r.ratio,2):'–';
    var m=[];
    if(r.a<=0){m.push('NPSH available is zero or negative: the liquid will flash before it reaches the impeller.');}
    else if(isFinite(r.ratio)){
      if(r.ratio<1){m.push('NPSH available is below NPSH required: expect cavitation and loss of head.');}
      else if(r.ratio<1.1){m.push('Almost no margin. Expect cavitation damage in service.');}
      else{m.push('Compare the ratio with the minimum margin ANSI/HI 9.6.1 gives for your service and suction energy.');}
    }
    if(r.v>2){m.push('Suction velocity is above 2 m/s; many specifications keep suction lines slower.');}
    if(r.re>=2300&&r.re<4000){m.push('Flow is in the laminar-to-turbulent transition; the friction factor is uncertain.');}
    m.push('Preliminary check only. Use the minimum liquid level, the highest temperature and the highest flow.');
    el('np-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-npsh input,#avc-npsh select').forEach(function(e){e.addEventListener('input',calc);e.addEventListener('change',calc);});
  AVS.init('avc-npsh',calc,true);
  calc();
})();
