// slug: ro-recovery-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Feed flow", "Recovery = permeate flow ÷ feed flow (FilmTec Reverse Osmosis Technical Manual, system design)."],
    ["Permeate TDS", "Salt passage = 1 − rejection, applied to the average feed-side TDS."],
    ["Permeate", "Recovery = permeate flow ÷ feed flow (FilmTec Technical Manual)."],
    ["Concentrate TDS", "Salt mass balance: Qf Cf = Qp Cp + Qc Cc."],
    ["Concentrate", "Flow balance: feed = permeate + concentrate."],
    ["Average feed-side TDS", "Log-mean concentration factor ln(1 ÷ (1 − R)) ÷ R, the average the membranes see from inlet to outlet (FilmTec Technical Manual)."],
    ["Concentration factor", "Concentrate TDS ÷ feed TDS; it drives scaling risk."],
    ["Osmotic pressure", "Rule of thumb for brackish water: about 1 psi per 100 mg/L of TDS (0.0007 bar per mg/L). Seawater and other ion mixes differ."]
  ];
  // core-start
  // o: qf (feed flow), r (recovery, 0–1), cf (feed TDS mg/L), sr (salt rejection, 0–1)
  // Permeate TDS uses the average feed-side concentration, cf × ln(1/(1−r)) / r.
  function ro(o){
    var qp=o.qf*o.r, qc=o.qf-qp, avg=o.cf*Math.log(1/(1-o.r))/o.r;
    var cp=(1-o.sr)*avg, cc=(o.qf*o.cf-qp*cp)/qc;
    return {qp:qp,qc:qc,cp:cp,cc:cc,cfc:cc/o.cf,avg:avg,pic:0.0007*cc};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={ro:ro};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  var outs=['ro-qf','ro-qp','ro-qc','ro-cp','ro-cc','ro-cfc','ro-pi'];
  function calc(){
    var basis=el('ro-b').value, q=v('ro-q'), r=v('ro-r')/100, cf=v('ro-tds'), sr=v('ro-sr')/100;
    var unit=' '+el('ro-qu').options[el('ro-qu').selectedIndex].text;
    if(!(q>0&&r>0&&r<1&&cf>0&&sr>0&&sr<1)){outs.forEach(function(i){el(i).textContent='–';});el('ro-msg').textContent='Fill in the flow, a recovery between 0 and 100%, the feed TDS and a rejection between 0 and 100%.';AVS.steps('avc-ro',[]);return;}
    var qf=basis==='feed'?q:q/r, x=ro({qf:qf,r:r,cf:cf,sr:sr});
    el('ro-qf').textContent=f(qf,2)+unit;
    el('ro-qp').textContent=f(x.qp,2)+unit;
    el('ro-qc').textContent=f(x.qc,2)+unit;
    el('ro-cp').textContent=f(x.cp,x.cp<100?1:0)+' mg/L';
    el('ro-cc').textContent=f(x.cc,0)+' mg/L';
    el('ro-cfc').textContent=f(x.cfc,2)+'×';
    el('ro-pi').textContent='about '+AVS.u('avc-ro','bar',x.pic,1);
    var N=AVS.n, st=[];
    if(basis!=='feed'){st.push(['Feed flow  Qf = Qp ÷ recovery',N(q)+unit+' ÷ '+N(r,3),N(qf,3)+unit]);}
    st.push(['Permeate  Qp = Qf × recovery',N(qf,3)+' × '+N(r,3),N(x.qp,3)+unit]);
    st.push(['Concentrate  Qc = Qf − Qp',N(qf,3)+' − '+N(x.qp,3),N(x.qc,3)+unit]);
    st.push(['Average feed-side TDS  Cf × ln(1 ÷ (1 − R)) ÷ R',N(cf)+' × ln(1 ÷ '+N(1-r,3)+') ÷ '+N(r,3),N(x.avg,0)+' mg/L']);
    st.push(['Permeate TDS  (1 − rejection) × average',N(1-sr,4)+' × '+N(x.avg,0),N(x.cp,1)+' mg/L']);
    st.push(['Concentrate TDS by mass balance  (Qf Cf − Qp Cp) ÷ Qc','('+N(qf,3)+' × '+N(cf)+' − '+N(x.qp,3)+' × '+N(x.cp,1)+') ÷ '+N(x.qc,3),N(x.cc,0)+' mg/L']);
    st.push(['Concentration factor  Cc ÷ Cf',N(x.cc,0)+' ÷ '+N(cf),N(x.cfc,2)+'×']);
    st.push(['Osmotic pressure (rule of thumb ≈ 0.0007 bar per mg/L)','0.0007 × '+N(x.cc,0),N(x.pic,1)+' bar = '+N(x.pic*14.50377,0)+' psi']);
    AVS.steps('avc-ro',st,BASIS);
    var m=[];
    if(r>0.85){m.push('Recovery above about 85% usually needs a second pass on the concentrate or very careful scaling control.');}
    if(x.cfc>=4){m.push('The concentrate is four or more times the feed: check calcium carbonate, calcium sulfate and silica scaling with the membrane maker’s software.');}
    m.push('Mass balance only. Feed pressure must exceed the concentrate’s osmotic pressure plus the membrane and pipe losses.');
    el('ro-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-ro input,#avc-ro select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-ro',calc,true);
  calc();
})();
