// Shared by every calculator (build_calc_js.py puts it in front of each page's script).
// AVS.init(rootId, calc, units): adds a "Step-by-step working" panel and, when
// units is true, a "Results in: SI / US customary" switch that re-runs calc.
// AVS.steps(rootId, rows, basis): rows of [what, working, result]; [] clears the panel.
//   basis (optional): [[labelPrefix, text], ...]. Each step whose label starts with a
//   prefix gets a "Basis" line naming the standard or source behind that step.
// AVS.u(rootId, kind, siValue, decimals): a value in the units the reader chose.
var AVS=(function(){
  var US={
    power:{k:1.341022,u:'hp',si:'kW'},head:{k:1/0.3048,u:'ft',si:'m'},len:{k:1/0.3048,u:'ft',si:'m'},
    kpa:{k:0.1450377,u:'psi',si:'kPa'},bar:{k:14.50377,u:'psi',si:'bar'},vel:{k:1/0.3048,u:'ft/s',si:'m/s'},
    m3h:{k:4.402868,u:'US gpm',si:'m³/h'},m3:{k:264.1721,u:'US gal',si:'m³'},kg:{k:2.204623,u:'lb',si:'kg'},
    dens:{k:0.06242796,u:'lb/ft³',si:'kg/m³'}
  };
  var sys={};
  function n(x,d){
    if(!isFinite(x))return '–';
    if(d===undefined&&x===Math.round(x)&&Math.abs(x)<1e9){d=0;}
    if(d===undefined){var a=Math.abs(x);d=a>=1000?0:(a>=100?1:(a>=1?2:(a>=0.01?4:6)));}
    return x.toLocaleString(undefined,{minimumFractionDigits:d,maximumFractionDigits:d});
  }
  function css(){
    if(document.getElementById('avs-css'))return;
    var s=document.createElement('style');s.id='avs-css';
    s.textContent='.avs{margin:18px 0 0;background:#0F1113;border:1px solid #2F343A;border-radius:10px;padding:12px 14px}'
      +'.avs summary{cursor:pointer;font-weight:700;color:#C8F04A;font-size:15px}'
      +'.avs ol{margin:10px 0 0;padding-left:22px}.avs li{margin:0 0 9px;color:#F5F3EE;font-size:14.5px;line-height:1.45}'
      +'.avs li b{color:#F5F3EE}.avs li code{display:block;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;color:#B9BEC4;background:#15171A;border-radius:6px;padding:4px 8px;margin:3px 0;overflow-x:auto;white-space:pre-wrap}'
      +'.avs li .eq{color:#C8F04A;font-weight:700}.avs .empty{color:#B9BEC4;font-size:14px;margin:8px 0 0}'
      +'.avs li .ref{display:block;font-size:12.5px;line-height:1.5;color:#9CA3AA;margin:4px 0 0}.avs li .ref i{font-style:normal;font-weight:700;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#C8F04A;margin:0 3px 0 0}.avs .basis-note{font-size:12.5px;color:#9CA3AA;margin:4px 0 0}'
      +'.avs-sys{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 14px;font-size:13px;color:#B9BEC4}'
      +'.avs-sys button{background:#1B1E22;color:#F5F3EE;border:1px solid #4A5058;border-radius:999px;padding:6px 12px;font-size:13px;cursor:pointer;min-height:36px}'
      +'.avs-sys button[aria-pressed=true]{background:#C8F04A;color:#15171A;border-color:#C8F04A;font-weight:700}';
    document.head.appendChild(s);
  }
  function init(id,calc,units){
    var root=document.getElementById(id);if(!root)return;css();
    sys[id]='si';
    try{var saved=localStorage.getItem('avs-sys');if(saved==='us'||saved==='si')sys[id]=saved;}catch(e){}
    if(units){
      var bar=document.createElement('div');bar.className='avs-sys';bar.setAttribute('role','group');bar.setAttribute('aria-label','Units for the results');
      bar.innerHTML='Results in: <button type="button" data-s="si">SI / metric</button><button type="button" data-s="us">US customary</button>';
      var out=root.querySelector('.out');root.insertBefore(bar,out||null);
      var mark=function(){bar.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-s')===sys[id]?'true':'false');});};
      bar.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){sys[id]=b.getAttribute('data-s');try{localStorage.setItem('avs-sys',sys[id]);}catch(e){}mark();calc();});});
      mark();
    }
    var d=document.createElement('details');d.className='avs';d.open=true;
    d.innerHTML='<summary>Step-by-step working, with the standard behind each step</summary><ol></ol><p class="empty" hidden>Fill in the fields above to see each step.</p>';
    var note=root.querySelector('.note');root.insertBefore(d,note?note.nextSibling:null);
  }
  function esc(s){return String(s).replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c];});}
  function ref(label,basis){
    if(!basis)return '';
    for(var i=0;i<basis.length;i++){if(String(label).indexOf(basis[i][0])===0)return '<span class="ref"><i>Basis</i> '+esc(basis[i][1])+'</span>';}
    return '';
  }
  function steps(id,rows,basis){
    var root=document.getElementById(id);if(!root)return;var d=root.querySelector('.avs');if(!d)return;
    var ol=d.querySelector('ol'),em=d.querySelector('.empty');
    ol.innerHTML=rows.map(function(r){return '<li><b>'+esc(r[0])+'</b>'+(r[1]?'<code>'+esc(r[1])+'</code>':'')+(r[2]?'<span class="eq">'+(r[1]?'':' ')+'= '+esc(r[2])+'</span>':'')+ref(r[0],basis)+'</li>';}).join('');
    em.hidden=rows.length>0;
  }
  function u(id,kind,x,d){
    var k=US[kind];
    if(sys[id]==='us'&&k)return n(x*k.k,d)+' '+k.u;
    return n(x,d)+(k?' '+k.si:'');
  }
  function us(id){return sys[id]==='us';}
  return {init:init,steps:steps,u:u,n:n,us:us};
})();
