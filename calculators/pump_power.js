// slug: pump-power-calculator
(function(){
  var IEC=[0.37,0.55,0.75,1.1,1.5,2.2,3,4,5.5,7.5,11,15,18.5,22,30,37,45,55,75,90,110,132,160,200,250,315,355,400,450,500,560,630,710,800,900,1000];
  function v(id){var x=parseFloat(document.getElementById(id).value);return isFinite(x)?x:NaN;}
  function f(x,d){return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});}
  function calc(){
    var q=v('pp-q'),h=v('pp-h'),rho=v('pp-rho'),ep=v('pp-ep')/100,em=v('pp-em')/100,hr=v('pp-hr'),c=v('pp-c');
    var qu=document.getElementById('pp-qu').value,hu=document.getElementById('pp-hu').value,mg=document.getElementById('pp-mg').value;
    var ids=['pp-ph','pp-ps','pp-pe','pp-m','pp-en','pp-co'];
    if(!(q>0&&h>0&&rho>0&&ep>0&&ep<=1&&em>0&&em<=1)){ids.forEach(function(i){document.getElementById(i).textContent='–';});return;}
    var qs=qu==='m3h'?q/3600:(qu==='ls'?q/1000:q*6.30902e-5);
    var hm=hu==='m'?h:h*0.3048;
    var ph=rho*9.80665*qs*hm/1000, ps=ph/ep, pe=ps/em;
    var m=mg==='api'?(ps<=22?0.25:(ps<=55?0.15:0.10)):parseFloat(mg)/100;
    var need=ps*(1+m), motor=null;
    for(var i=0;i<IEC.length;i++){if(IEC[i]>=need-1e-9){motor=IEC[i];break;}}
    document.getElementById('pp-ph').textContent=f(ph,2)+' kW';
    document.getElementById('pp-ps').textContent=f(ps,2)+' kW';
    document.getElementById('pp-pe').textContent=f(pe,2)+' kW';
    document.getElementById('pp-m').textContent=motor?(f(motor,motor<10?2:0).replace(/\.00$/,'')+' kW'):'over 1,000 kW';
    var en=pe*(hr>0?hr:0);
    document.getElementById('pp-en').textContent=f(en,0)+' kWh';
    document.getElementById('pp-co').textContent=c>=0?f(en*c,0):'–';
  }
  document.querySelectorAll('#avc-pump input,#avc-pump select').forEach(function(e){e.addEventListener('input',calc);e.addEventListener('change',calc);});
  calc();
})();
