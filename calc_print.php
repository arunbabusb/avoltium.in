/**
 * Avoltium calculators: Save as PDF, Print and Copy link with my inputs.
 *
 * Adds three buttons to each calculator and a plain A4 print sheet (Arial,
 * black text, grey D9D9D9 table headers) built from the page's own inputs,
 * results, step-by-step working and standards. Reads the page only; no
 * calculator maths is touched. Switched on page by page through AVP_LIVE.
 * Deactivate this snippet to remove the buttons; nothing else changes.
 */
if (!defined('AVP_LIVE')) {
    define('AVP_LIVE', 'pump-power-calculator,npsh-calculator,pump-affinity-laws-calculator,pipe-pressure-drop-calculator,valve-cv-calculator,pressure-head-converter,tank-volume-calculator,ro-recovery-calculator,hydrogen-storage-calculator,hydrogen-unit-converter,electrolyzer-calculator,water-consumption-treatment-calculator,lcoh-calculator');
}

add_action('wp_footer', function () {
    if (!is_page()) { return; }
    $slug = get_post_field('post_name', get_queried_object_id());
    $live = array_map('trim', explode(',', AVP_LIVE));
    if (!in_array($slug, $live, true)) { return; }
    echo '<style id="avp-css">' . <<<'CSS'
.avp-wrap{margin:0 0 18px}
.avp-bar{display:flex;flex-wrap:wrap;gap:8px}
.avp-btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:9px;border:1px solid #4A5058;background:transparent;color:#F5F3EE;font:600 14px Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer;line-height:1}
.avp-btn:hover{border-color:#C8F04A}
.avp-btn:focus-visible{outline:2px solid #C8F04A;outline-offset:2px}
.avp-btn.avp-main{background:#C8F04A;border-color:#C8F04A;color:#15171A}
.avp-btn.avp-main:hover{background:#B8E23A}
.avp-btn svg{flex:none}
.avp-hint{margin:8px 0 0!important;font-size:13px;color:#B9BEC4;min-height:0}
.avp-hint:empty{display:none}
#avp-sheet{display:none}
@media print{
@page{size:A4;margin:0}
html.avp-printing body>*:not(#avp-sheet){display:none!important}
ins.adsbygoogle,.adsbygoogle,.google-auto-placed,.adsbygoogle-noablate,iframe[id^="aswift"],iframe[id^="google_ads"],iframe[src*="googlesyndication"],div[id^="google_ads"],#google_vignette{display:none!important}
html.avp-printing{background:#fff!important}
html.avp-printing body{background:#fff!important;margin:0!important;padding:0!important}
html.avp-printing #avp-sheet{display:block!important}
html.avp-printing #avp-sheet{width:auto!important;max-width:none!important;margin:0!important;float:none!important}
html.avp-printing #avp-sheet,html.avp-printing #avp-sheet *{visibility:visible!important}
#avp-sheet{padding:14mm;-webkit-box-decoration-break:clone;box-decoration-break:clone;font-family:Arial,Helvetica,sans-serif;color:#000;font-size:10.5pt;line-height:1.4;background:#fff}
#avp-sheet *{color:#000!important;background:transparent;box-shadow:none!important}
#avp-sheet .avp-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-bottom:1.5pt solid #000;padding:0 0 6pt;margin:0 0 8pt}
#avp-sheet .avp-k{margin:0;font-size:8.5pt;letter-spacing:.08em}
#avp-sheet h1{margin:2pt 0 0;font:700 15pt Arial,Helvetica,sans-serif}
#avp-sheet .avp-meta{text-align:right;font-size:8.5pt;white-space:nowrap}
#avp-sheet .avp-lead{margin:0 0 8pt;font-size:9pt}
#avp-sheet h2{margin:12pt 0 4pt;font:700 11pt Arial,Helvetica,sans-serif;break-after:avoid;page-break-after:avoid}
#avp-sheet table{width:100%;border-collapse:collapse;margin:0 0 4pt}
#avp-sheet th{background:#D9D9D9!important;-webkit-print-color-adjust:exact;print-color-adjust:exact;border:.75pt solid #000;padding:3pt 5pt;text-align:left;font-weight:700}
#avp-sheet td{border:.75pt solid #000;padding:3pt 5pt;vertical-align:top;white-space:pre-line}
#avp-sheet tr{break-inside:avoid;page-break-inside:avoid}
#avp-sheet ol,#avp-sheet ul{margin:0 0 4pt;padding-left:16pt}
#avp-sheet li{margin:0 0 2pt}
#avp-sheet .avp-foot{display:flex;justify-content:space-between;gap:12px;border-top:.75pt solid #000;margin:14pt 0 0;padding:5pt 0 0;font-size:8pt}
}
CSS
    . "</style>\n<script id=\"avp-js\">\n" . <<<'JS'
// Avoltium calculator print sheet: "Save as PDF", "Print" and "Copy link with my inputs".
// Builds a plain A4 calculation sheet (Arial, black text, grey D9D9D9 table headers) from
// what is on the page: inputs, results, step-by-step working and the standards. It reads
// the page only; no calculator maths or input is changed. Ctrl+P prints the same sheet.
(function(){
  function q(s,r){return (r||document).querySelector(s);}
  function qa(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));}
  function txt(e){return e?String(e.textContent||'').replace(/\s+/g,' ').trim():'';}
  function vis(e){return !!(e&&(e.offsetWidth||e.offsetHeight||e.getClientRects().length));}
  function findRoot(){
    var c=qa('.avc,#avt-ely,#avt-water,#avt-lcoh,.avo-calc-wrapper,.avo-water-wrapper,.lcoh-capacity');
    for(var i=0;i<c.length;i++){if(!c[i].hasAttribute('hidden')&&c[i].querySelector('input,select'))return c[i];}
    return null;
  }
  var root=findRoot(); if(!root)return;
  function el(tag,attrs,text){var e=document.createElement(tag);if(attrs){for(var k in attrs){e.setAttribute(k,attrs[k]);}}if(text!==undefined&&text!==null){e.textContent=text;}return e;}

  // ---- what the page shows ----
  function ctlValue(c){
    if(c.tagName==='SELECT'){var o=c.options[c.selectedIndex];return o?txt(o):'';}
    if(c.type==='checkbox'||c.type==='radio'){return c.checked?'Yes':'No';}
    return String(c.value||'').trim();
  }
  function inputs(){
    var rows=[],seen=[];
    qa('label',root).forEach(function(l){
      if(!vis(l))return;
      var box=l.closest('.f')||l.parentElement, ctls=qa('input,select,textarea',box).filter(function(c){return c.type!=='hidden'&&c.type!=='button'&&vis(c)&&seen.indexOf(c)<0;});
      if(!ctls.length&&l.htmlFor){var t=document.getElementById(l.htmlFor);if(t&&seen.indexOf(t)<0)ctls=[t];}
      if(!ctls.length)return;
      var v=ctls.map(ctlValue).filter(function(x){return x!=='';}).join(' ');
      ctls.forEach(function(c){seen.push(c);});
      var lc=l.cloneNode(true); qa('.rv',lc).forEach(function(x){x.parentNode.removeChild(x);});
      var name=txt(lc).replace(/\s*\*$/,'');
      if(name&&v)rows.push([name,v]);
    });
    return rows;
  }
  // An all-capitals label reads as a sentence, keeping acronyms and units as written.
  var KEEP=/^(IEC|API|ISO|LHV|HHV|NPSH|NPSHA|NPSHR|NPSH3|RO|SWRO|TDS|LCOH|CAPEX|OPEX|SI|US|PEM|SOEC|AEM|KOH|O₂|H₂|H₂O|CO₂|KLD|MW|KW|KWH|MWH|GWH)$/;
  function label(a){
    if(!a||a!==a.toUpperCase())return a;
    return a.toLowerCase().split(' ').map(function(w,i){
      var core=w.replace(/[^A-Za-z0-9₂]/g,''), up=core.toUpperCase();
      if(KEEP.test(up)){var fix={KW:'kW',KWH:'kWh',MWH:'MWh',GWH:'GWh'}[up]||up;return w.replace(new RegExp(core,'i'),fix);}
      if(up==='CV'||up==='KV'){return w.replace(new RegExp(core,'i'),up.charAt(0)+'v');}
      return i===0?w.charAt(0).toUpperCase()+w.slice(1):w;
    }).join(' ');
  }
  function results(){
    var rows=[];
    qa('.out .r, .hero, .tile, .rb, .result-card',root).forEach(function(r){
      if(!vis(r))return;
      var k=r.querySelector('span,.lb,.label,h4'), v=r.querySelector('b,.v,.value,strong'), x=r.querySelector('.s2,.inr');
      var a=label(txt(k)), b=lines(v).replace(/\n/g,' · ')+(x&&txt(x)?' ('+txt(x).replace(/^\(|\)$/g,'')+')':'');
      if(a&&b&&a!==b)rows.push([a,b]);
    });
    return rows;
  }
  // Text with line breaks kept (for working shown over several lines).
  function lines(e){
    if(!e)return '';
    var c=e.cloneNode(true);
    qa('br',c).forEach(function(b){b.parentNode.replaceChild(document.createTextNode('\n'),b);});
    return String(c.textContent||'').split('\n').map(function(x){return x.replace(/\s+/g,' ').trim();}).filter(function(x){return x;}).join('\n');
  }
  function steps(){
    var rows=[];
    qa('.avs li',root).forEach(function(li){
      var b=li.querySelector('b'),c=li.querySelector('code'),e=li.querySelector('.eq'),r=li.querySelector('.ref');
      var basis=txt(r).replace(/^Basis\s*/,'');
      rows.push([txt(b),txt(c),txt(e).replace(/^=\s*/,''),basis]);
    });
    if(!rows.length){qa('.rb,.step',root).forEach(function(b){
      if(!vis(b))return;
      var t=b.querySelector('.t,.lb'),m=b.querySelector('.math'),v=b.querySelector('.v'),r=b.querySelector('.ref');
      rows.push([txt(t),lines(m),lines(v),txt(r).replace(/^(Basis|Method)\s*/,'').replace(/\[\d+\]/g,'').replace(/\s+([.,;])/g,'$1').trim()]);
    });}
    return rows;
  }
  function notes(){
    return qa('[id$="-msg"],.err,.warn',root).filter(vis).map(txt).filter(function(x){return x;});
  }
  function standards(){
    var li=qa('.avx-src li');
    if(!li.length)li=qa('.note ol li, .refs ol li',root);
    if(!li.length)li=qa('.note ul li',root);
    return li.map(txt).filter(function(x){return x;});
  }
  function title(){
    var h=q('h1.entry-title, h1.tdb-title-text, main h1, h1')||root.querySelector('h2');
    return txt(h)||document.title;
  }

  // ---- the sheet ----
  function table(head,rows,widths){
    var t=el('table',{'class':'avp-t'}),tr=el('tr');
    head.forEach(function(h,i){var th=el('th',widths&&widths[i]?{style:'width:'+widths[i]}:null,h);tr.appendChild(th);});
    t.appendChild(tr);
    rows.forEach(function(r){var row=el('tr');r.forEach(function(c){row.appendChild(el('td',null,c));});t.appendChild(row);});
    return t;
  }
  function build(){
    // Chrome can fire beforeprint more than once; read the page with it fully shown again.
    pgStop();document.documentElement.classList.remove('avp-printing');
    var hid=root.querySelector('.res'), go=root.querySelector('button.go');
    if(hid&&go&&!vis(hid)){try{go.click();}catch(e){}}
    var old=document.getElementById('avp-sheet'); if(old)old.parentNode.removeChild(old);
    var s=el('div',{id:'avp-sheet','aria-hidden':'true'}), n=1;
    var now=new Date(), date=now.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})+', '+now.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});
    var head=el('div',{'class':'avp-head'}), left=el('div'), right=el('div',{'class':'avp-meta'});
    left.appendChild(el('p',{'class':'avp-k'},'AVOLTIUM · ENGINEERING CALCULATION SHEET'));
    left.appendChild(el('h1',null,title()));
    right.appendChild(el('div',null,'Date: '+date));
    right.appendChild(el('div',null,'Ref: ______________________'));
    head.appendChild(left); head.appendChild(right); s.appendChild(head);
    s.appendChild(el('p',{'class':'avp-lead'},'Prepared with the free calculator at '+location.host+location.pathname+'. Results are for early studies; check them against vendor data and your project specification.'));
    var ins=inputs(), res=results(), st=steps(), no=notes(), sd=standards();
    if(ins.length){s.appendChild(el('h2',null,(n++)+'. Inputs'));s.appendChild(table(['Input','Value'],ins,['50%']));}
    if(res.length){s.appendChild(el('h2',null,(n++)+'. Results'));s.appendChild(table(['Result','Value'],res,['50%']));}
    if(no.length){s.appendChild(el('h2',null,(n++)+'. Notes and warnings'));var ul=el('ul');no.forEach(function(x){ul.appendChild(el('li',null,x));});s.appendChild(ul);}
    if(st.length){s.appendChild(el('h2',null,(n++)+'. Step-by-step working'));s.appendChild(table(['Step','Working','Result','Basis'],st,['24%','','16%','26%']));}
    if(sd.length){s.appendChild(el('h2',null,(n++)+'. Standards and references'));var ol=el('ol');sd.forEach(function(x){ol.appendChild(el('li',null,x));});s.appendChild(ol);}
    var foot=el('div',{'class':'avp-foot'});
    foot.appendChild(el('span',null,'Checked by: ________________   Approved by: ________________'));
    foot.appendChild(el('span',null,'avoltium.in · Free engineering calculators'));
    s.appendChild(foot);
    document.body.appendChild(s);
    document.documentElement.classList.add('avp-printing');
    pgStart(s);
  }
  // Ads (auto, anchor and side-rail) carry inline display:block!important and can be
  // re-shown or added while printing, so a watcher keeps everything but the sheet hidden.
  // Print guard: while printing, everything except the printed sheet is hidden with an inline
  // "display:none !important". Ads set their own inline "!important" styles and can come back
  // when the page is resized for printing, so a watcher re-hides anything that reappears.
  var pgSaved=[],pgObs=null,pgKeep=null;
  function pgHide(el){
    if(!el||el.tagName==='SCRIPT'||el.tagName==='STYLE'||el.tagName==='LINK'||el===document.head||el===document.body){return;}
    for(var i=0;i<pgSaved.length;i++){if(pgSaved[i][0]===el){if(el.style.getPropertyValue('display')!=='none'||el.style.getPropertyPriority('display')!=='important'){el.style.setProperty('display','none','important');}return;}}
    pgSaved.push([el,el.getAttribute('style')]);el.style.setProperty('display','none','important');
  }
  function pgEnforce(){
    if(!pgKeep){return;}
    var chain=[],n=pgKeep;
    while(n&&n!==document.documentElement){chain.push(n);n=n.parentNode;}
    for(var c=document.documentElement.firstElementChild;c;c=c.nextElementSibling){if(c!==document.body){pgHide(c);}}
    for(var k=0;k<chain.length;k++){var p=chain[k].parentNode;if(!p||p===document.documentElement){continue;}
      for(var s=p.firstElementChild;s;s=s.nextElementSibling){if(s!==chain[k]){pgHide(s);}}}
  }
  function pgStart(keep){
    pgStop();pgKeep=keep;pgEnforce();
    if(window.MutationObserver){pgObs=new MutationObserver(pgEnforce);pgObs.observe(document.documentElement,{childList:true,subtree:true,attributes:true,attributeFilter:['style','class','hidden']});}
  }
  function pgStop(){
    if(pgObs){pgObs.disconnect();pgObs=null;}
    for(var i=0;i<pgSaved.length;i++){var el=pgSaved[i][0],st=pgSaved[i][1];if(st===null){el.removeAttribute('style');}else{el.setAttribute('style',st);}}
    pgSaved=[];pgKeep=null;
  }
  function clear(){pgStop();document.documentElement.classList.remove('avp-printing');}
  window.addEventListener('beforeprint',build);
  window.addEventListener('afterprint',clear);

  // ---- link with inputs ----
  function ctlsWithId(){return qa('input[id],select[id],textarea[id]',root).filter(function(c){return c.type!=='hidden'&&c.type!=='button'&&!c.readOnly;});}
  function shareUrl(){
    var p=[];ctlsWithId().forEach(function(c){var v=(c.type==='checkbox')?(c.checked?'1':'0'):c.value;if(v!=='')p.push(encodeURIComponent(c.id)+'='+encodeURIComponent(v));});
    return location.origin+location.pathname+'?'+p.join('&');
  }
  function restore(){
    var sp; try{sp=new URLSearchParams(location.search);}catch(e){return;}
    var hit=0;
    ctlsWithId().forEach(function(c){
      if(!sp.has(c.id))return; var v=sp.get(c.id);
      if(c.type==='checkbox'){c.checked=v==='1';}else{c.value=v;}
      c.dispatchEvent(new Event('change',{bubbles:true}));
      c.dispatchEvent(new Event('input',{bubbles:true}));
      hit++;
    });
    return hit;
  }

  // ---- buttons ----
  var bar=el('div',{'class':'avp-bar',role:'group','aria-label':'Save, print or share this calculation'});
  var b1=el('button',{type:'button','class':'avp-btn avp-main'}),b2=el('button',{type:'button','class':'avp-btn'}),b3=el('button',{type:'button','class':'avp-btn'});
  b1.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg><span>Save as PDF</span>';
  b2.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4v-7h16v7h-2M8 14h8v7H8z"/></svg><span>Print</span>';
  b3.appendChild(el('span',null,'Copy link with my inputs'));
  var hint=el('p',{'class':'avp-hint','aria-live':'polite'},'');
  bar.appendChild(b1);bar.appendChild(b2);bar.appendChild(b3);
  b1.addEventListener('click',function(){hint.textContent='In the print window, choose "Save as PDF" as the printer.';setTimeout(function(){window.print();},60);});
  b2.addEventListener('click',function(){hint.textContent='';window.print();});
  b3.addEventListener('click',function(){
    var u=shareUrl(),done=function(){hint.textContent='Link copied. Anyone who opens it sees your inputs.';};
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(done,function(){window.prompt('Copy this link:',u);});}
    else{window.prompt('Copy this link:',u);}
  });
  var anchor=root.querySelector('.grid,.cols,.card')||root.firstElementChild;
  var wrap=el('div',{'class':'avp-wrap'});wrap.appendChild(bar);wrap.appendChild(hint);
  if(anchor&&anchor.parentNode){anchor.parentNode.insertBefore(wrap,anchor);}else{root.insertBefore(wrap,root.firstChild);}
  if(location.search){if(document.readyState==='complete'){restore();}else{window.addEventListener('load',function(){setTimeout(restore,50);});}}
})();
JS
    . "\n</script>\n";
}, 60);
