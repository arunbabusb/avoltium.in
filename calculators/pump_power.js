// slug: pump-power-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Convert the flow", "Unit factors from NIST SP 811: 1 m³/h = 1/3,600 m³/s, 1 L/s = 0.001 m³/s, and 1 US gpm = 6.30902 × 10⁻⁵ m³/s (the US gallon is exactly 3.785411784 L)."],
    ["Convert the head", "1 ft = 0.3048 m exactly (NIST SP 811)."],
    ["Hydraulic power", "Pump power output Pu = ρ g Q H, as defined in ISO 9906 (pump acceptance tests); g = 9.80665 m/s², standard gravity (NIST SP 811)."],
    ["Shaft power", "Pump efficiency = power output ÷ shaft power (ISO 9906). Take it from the pump curve at the duty point."],
    ["Electrical input", "Motor efficiency at the running load; IEC 60034-30-1 sets the IE1 to IE4 efficiency classes."],
    ["Motor margin", "API 610 (ISO 13709) asks for a motor rated at least 125% of pump power up to 22 kW, 115% from 22 to 55 kW and 110% above 55 kW. Motor sizes from the IEC 60072-1 output series."],
    ["Energy per year", "Energy (kWh) = electrical input (kW) × running hours."],
    ["Energy cost per year", "Energy × tariff. Dollars and rupees convert at the European Central Bank reference rate (live, via Frankfurter), or a fixed rate if it cannot load."],
    ["Currency conversion", "European Central Bank reference rate, fetched live through Frankfurter; a fixed early-December-2026 rate is used if it cannot load."],
    ["1 kW = 1.341 hp", "Unit factors from NIST SP 811 (1 hp = 745.7 W, 1 ft = 0.3048 m, 1 US gallon = 3.785411784 L)."]
  ];
  var IEC=[0.37,0.55,0.75,1.1,1.5,2.2,3,4,5.5,7.5,11,15,18.5,22,30,37,45,55,75,90,110,132,160,200,250,315,355,400,450,500,560,630,710,800,900,1000];
  function v(id){var x=parseFloat(document.getElementById(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  // Money: the tariff is in US$ or rupees; the other currency is shown in brackets at the
  // ECB reference rate (Frankfurter), or a fixed rate if it cannot load.
  var FX={rate:93.0,live:false,date:'early December 2026'}, lastCur='usd';
  function cur(){var e=document.getElementById('pp-cur');return e?e.value:'usd';}
  function inr(x){var a=Math.abs(x);
    if(a>=1e7)return '₹'+(x/1e7).toLocaleString('en-IN',{maximumFractionDigits:2})+' crore';
    if(a>=1e5)return '₹'+(x/1e5).toLocaleString('en-IN',{maximumFractionDigits:2})+' lakh';
    return '₹'+x.toLocaleString('en-IN',{minimumFractionDigits:a<100?2:0,maximumFractionDigits:a<100?2:0});}
  function usd(x){var a=Math.abs(x);return '$'+x.toLocaleString('en-US',{minimumFractionDigits:a<100?2:0,maximumFractionDigits:a<100?(a<1?4:2):0});}
  function money(x,c){return c==='inr'?inr(x)+' (≈ '+usd(x/FX.rate)+')':usd(x)+' (≈ '+inr(x*FX.rate)+')';}
  function rateText(){return '1 USD = ₹'+FX.rate.toFixed(2)+(FX.live?', live ECB reference rate ('+FX.date+')':', fixed rate from '+FX.date+' (live rate unavailable)');}
  function calc(){
    var q=v('pp-q'),h=v('pp-h'),rho=v('pp-rho'),ep=v('pp-ep')/100,em=v('pp-em')/100,hr=v('pp-hr'),c=v('pp-c');
    var qu=document.getElementById('pp-qu').value,hu=document.getElementById('pp-hu').value,mg=document.getElementById('pp-mg').value;
    var ids=['pp-ph','pp-ps','pp-pe','pp-m','pp-en','pp-co'];
    var cu=cur(), hintEl=document.getElementById('pp-chint');
    if(hintEl){hintEl.textContent=(c>=0?'≈ '+(cu==='inr'?usd(c/FX.rate):inr(c*FX.rate))+' per kWh · ':'')+rateText();}
    if(!(q>0&&h>0&&rho>0&&ep>0&&ep<=1&&em>0&&em<=1)){ids.forEach(function(i){document.getElementById(i).textContent='–';});AVS.steps('avc-pump',[]);return;}
    var qs=qu==='m3h'?q/3600:(qu==='ls'?q/1000:q*6.30902e-5);
    var hm=hu==='m'?h:h*0.3048;
    var ph=rho*9.80665*qs*hm/1000, ps=ph/ep, pe=ps/em;
    var m=mg==='api'?(ps<=22?0.25:(ps<=55?0.15:0.10)):parseFloat(mg)/100;
    var need=ps*(1+m), motor=null;
    for(var i=0;i<IEC.length;i++){if(IEC[i]>=need-1e-9){motor=IEC[i];break;}}
    var U=function(k,x,d){return AVS.u('avc-pump',k,x,d);}, N=AVS.n;
    document.getElementById('pp-ph').textContent=U('power',ph,2);
    document.getElementById('pp-ps').textContent=U('power',ps,2);
    document.getElementById('pp-pe').textContent=U('power',pe,2);
    var mtxt=motor?(f(motor,motor<10?2:0).replace(/\.00$/,'')+' kW'):'over 1,000 kW';
    document.getElementById('pp-m').textContent=motor&&AVS.us('avc-pump')?mtxt+' ('+N(motor*1.341022,1)+' hp)':mtxt;
    var en=pe*(hr>0?hr:0);
    document.getElementById('pp-en').textContent=f(en,0)+' kWh';
    document.getElementById('pp-co').textContent=c>=0?money(en*c,cu):'–';
    var qtxt={m3h:N(q)+' m³/h ÷ 3,600',ls:N(q)+' L/s ÷ 1,000',gpm:N(q)+' US gpm × 0.0000630902'}[qu];
    var st=[['Convert the flow to m³/s',qtxt,N(qs,5)+' m³/s']];
    if(hu==='ft'){st.push(['Convert the head to metres',N(h)+' ft × 0.3048',N(hm,2)+' m']);}
    st.push(['Hydraulic power  Ph = ρ × g × Q × H',N(rho,1)+' × 9.80665 × '+N(qs,5)+' × '+N(hm,2)+' ÷ 1,000',N(ph,2)+' kW'+(AVS.us('avc-pump')?' ('+N(ph*1.341022,2)+' hp)':'')]);
    st.push(['Shaft power  Ps = Ph ÷ pump efficiency',N(ph,2)+' ÷ '+N(ep,2),N(ps,2)+' kW']);
    st.push(['Electrical input  Pe = Ps ÷ motor efficiency',N(ps,2)+' ÷ '+N(em,2),N(pe,2)+' kW']);
    st.push(['Motor margin'+(mg==='api'?' (API 610 style: '+(ps<=22?'25% up to 22 kW':(ps<=55?'15% from 22 to 55 kW':'10% above 55 kW'))+')':''),N(ps,2)+' × (1 + '+N(m,2)+')',N(need,2)+' kW → next IEC size: '+mtxt]);
    if(hr>0){st.push(['Energy per year',N(pe,2)+' kW × '+N(hr,0)+' h',N(en,0)+' kWh']);}
    if(hr>0&&c>=0){
      st.push(['Energy cost per year',N(en,0)+' kWh × '+(cu==='inr'?'₹'+N(c,2):'$'+N(c,3))+' per kWh',(cu==='inr'?inr(en*c):usd(en*c))]);
      st.push(['Currency conversion',cu==='inr'?inr(en*c)+' ÷ '+FX.rate.toFixed(2):usd(en*c)+' × '+FX.rate.toFixed(2),cu==='inr'?usd(en*c/FX.rate):inr(en*c*FX.rate)]);
    }
    st.push(['1 kW = 1.341 hp · 1 m³/h = 4.403 US gpm · 1 m = 3.281 ft','','']);
    AVS.steps('avc-pump',st,BASIS);
  }
  var curEl=document.getElementById('pp-cur'), cEl=document.getElementById('pp-c');
  if(curEl){curEl.addEventListener('change',function(){
    var x=parseFloat(cEl.value), now=curEl.value;
    if(isFinite(x)){if(now!==lastCur){cEl.value=(now==='inr'?(x*FX.rate).toFixed(2):(x/FX.rate).toFixed(4));}}
    lastCur=now;
  });}
  if(window.fetch){fetch('https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR').then(function(r){return r.json();}).then(function(j){
    var v=j&&j.rates?j.rates.INR:null;
    if(typeof v==='number'&&v>50&&v<200){FX.rate=v;FX.live=true;FX.date=j.date||'today';calc();}
  }).catch(function(){});}
  document.querySelectorAll('#avc-pump input,#avc-pump select').forEach(function(e){e.addEventListener('input',calc);e.addEventListener('change',calc);});
  AVS.init('avc-pump',calc,true);
  calc();
})();
