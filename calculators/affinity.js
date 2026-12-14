// slug: pump-affinity-laws-calculator
(function(){
  // Standard or source behind each step, shown as a "Basis" line (label prefix, text).
  var BASIS=[
    ["Ratio", "Speed ratio N2 ÷ N1, or impeller diameter ratio D2 ÷ D1 for a trim."],
    ["Flow", "Affinity law Q ∝ N (I. J. Karassik et al., Pump Handbook, 4th ed.). For an impeller trim it holds only for small trims."],
    ["Head", "Affinity law H ∝ N² (Karassik, Pump Handbook)."],
    ["Power  P2", "Affinity law P ∝ N³, at constant pump efficiency (Karassik, Pump Handbook)."],
    ["Power change", "True on a system curve with no static head. Static head reduces the real saving from slowing the pump."]
  ];
  // core-start
  // o: x1, x2 (speed or impeller diameter), q1, h1, p1
  function affinity(o){
    var r=o.x2/o.x1;
    return {r:r,q:o.q1*r,h:o.h1*r*r,p:o.p1>0?o.p1*r*r*r:NaN,save:o.p1>0?1-r*r*r:NaN};
  }
  // core-end
  if(typeof document==='undefined'){module.exports={affinity:affinity};return;}
  function el(id){return document.getElementById(id);}
  function v(id){var x=parseFloat(el(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  var outs=['af-r','af-q2','af-h2','af-p2','af-s'];
  function calc(){
    var sp=el('af-mode').value==='speed', u=sp?' rpm':' mm';
    el('af-l1').textContent=sp?'Original speed (rpm)':'Original impeller diameter (mm)';
    el('af-l2').textContent=sp?'New speed (rpm)':'New impeller diameter (mm)';
    var o={x1:v('af-x1'),x2:v('af-x2'),q1:v('af-q'),h1:v('af-h'),p1:v('af-p')};
    if(!(o.x1>0&&o.x2>0&&o.q1>0&&o.h1>0)){outs.forEach(function(i){el(i).textContent='–';});el('af-msg').textContent='Fill in the original and new values, flow and head.';AVS.steps('avc-af',[]);return;}
    var r=affinity(o), qu=el('af-qu').value==='ls'?' L/s':(el('af-qu').value==='gpm'?' US gpm':' m³/h');
    el('af-r').textContent=f(r.r,3);
    el('af-q2').textContent=f(r.q,1)+qu;
    var U=function(k,x,d){return AVS.u('avc-af',k,x,d);}, N=AVS.n;
    el('af-h2').textContent=U('head',r.h,1);
    el('af-p2').textContent=isFinite(r.p)?U('power',r.p,2):'–';
    var st=[['Ratio  r = new ÷ original',N(o.x2)+u+' ÷ '+N(o.x1)+u,N(r.r,4)],
      ['Flow  Q2 = Q1 × r',N(o.q1)+qu+' × '+N(r.r,4),N(r.q,2)+qu],
      ['Head  H2 = H1 × r²',N(o.h1)+' m × '+N(r.r,4)+'²',N(r.h,2)+' m ('+N(r.h/0.3048,1)+' ft)']];
    if(isFinite(r.p)){st.push(['Power  P2 = P1 × r³',N(o.p1)+' kW × '+N(r.r,4)+'³',N(r.p,2)+' kW ('+N(r.p*1.341022,2)+' hp)']);st.push(['Power change  1 − r³','1 − '+N(r.r*r.r*r.r,4),N(r.save*100,1)+'%']);}
    AVS.steps('avc-af',st,BASIS);
    el('af-s').textContent=isFinite(r.save)?(r.save>=0?f(r.save*100,0)+'% less':f(-r.save*100,0)+'% more'):'–';
    var m=[];
    if(!sp&&(r.r<0.85||r.r>1)){m.push(r.r>1?'A bigger impeller than the original is outside what the affinity laws can predict; use the vendor’s curve.':'Trims of more than about 10 to 15% change the pump’s efficiency; the results become rough.');}
    if(sp&&r.r>1.1){m.push('Running faster than rated: check the motor, the seals and the pump’s maximum allowed speed.');}
    m.push('These points slide along the pump curve. Where the system has static head, the real flow at the new speed is lower than this; plot it against your system curve.');
    el('af-msg').textContent=m.join(' ');
  }
  document.querySelectorAll('#avc-af input,#avc-af select').forEach(function(x){x.addEventListener('input',calc);x.addEventListener('change',calc);});
  AVS.init('avc-af',calc,true);
  calc();
})();
