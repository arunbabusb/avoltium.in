// slug: pump-power-calculator
(function(){
  var IEC=[0.37,0.55,0.75,1.1,1.5,2.2,3,4,5.5,7.5,11,15,18.5,22,30,37,45,55,75,90,110,132,160,200,250,315,355,400,450,500,560,630,710,800,900,1000];
  function v(id){var x=parseFloat(document.getElementById(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function calc(){
    var q=v('pp-q'),h=v('pp-h'),rho=v('pp-rho'),ep=v('pp-ep')/100,em=v('pp-em')/100,hr=v('pp-hr'),c=v('pp-c');
    var qu=document.getElementById('pp-qu').value,hu=document.getElementById('pp-hu').value,mg=document.getElementById('pp-mg').value;
    var ids=['pp-ph','pp-ps','pp-pe','pp-m','pp-en','pp-co'];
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
    document.getElementById('pp-co').textContent=c>=0?f(en*c,0):'–';
    var qtxt={m3h:N(q)+' m³/h ÷ 3,600',ls:N(q)+' L/s ÷ 1,000',gpm:N(q)+' US gpm × 0.0000630902'}[qu];
    var st=[['Convert the flow to m³/s',qtxt,N(qs,5)+' m³/s']];
    if(hu==='ft'){st.push(['Convert the head to metres',N(h)+' ft × 0.3048',N(hm,2)+' m']);}
    st.push(['Hydraulic power  Ph = ρ × g × Q × H',N(rho,1)+' × 9.80665 × '+N(qs,5)+' × '+N(hm,2)+' ÷ 1,000',N(ph,2)+' kW'+(AVS.us('avc-pump')?' ('+N(ph*1.341022,2)+' hp)':'')]);
    st.push(['Shaft power  Ps = Ph ÷ pump efficiency',N(ph,2)+' ÷ '+N(ep,2),N(ps,2)+' kW']);
    st.push(['Electrical input  Pe = Ps ÷ motor efficiency',N(ps,2)+' ÷ '+N(em,2),N(pe,2)+' kW']);
    st.push(['Motor margin'+(mg==='api'?' (API 610 style: '+(ps<=22?'25% up to 22 kW':(ps<=55?'15% from 22 to 55 kW':'10% above 55 kW'))+')':''),N(ps,2)+' × (1 + '+N(m,2)+')',N(need,2)+' kW → next IEC size: '+mtxt]);
    if(hr>0){st.push(['Energy per year',N(pe,2)+' kW × '+N(hr,0)+' h',N(en,0)+' kWh']);}
    if(hr>0&&c>=0){st.push(['Energy cost per year',N(en,0)+' kWh × '+N(c,3)+' per kWh',N(en*c,0)]);}
    st.push(['1 kW = 1.341 hp · 1 m³/h = 4.403 US gpm · 1 m = 3.281 ft','','']);
    AVS.steps('avc-pump',st);
  }
  document.querySelectorAll('#avc-pump input,#avc-pump select').forEach(function(e){e.addEventListener('input',calc);e.addEventListener('change',calc);});
  AVS.init('avc-pump',calc,true);
  calc();
})();
