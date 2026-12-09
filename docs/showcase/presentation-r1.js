/* Navigation ownership and accessible table wrapping; no history rewrite or analytical work. */
(() => {
 'use strict';
 const tabs=Array.from(document.querySelectorAll('.sps-nav [data-section]'));
 const index=!!document.getElementById('opening');
 const ownerSets={Evidence:['model-judgment','forecast','portfolio-check','day30','payoff-evidence','merchant-measurements'],Applications:['field-studies','applications','pilot','retention','challengers','treasury'],Methods:['lesson','method-depth'],'Use & downloads':['run','apply','question-studio','portable-models','tools']};
 function nav(){
  if(!index)return;
  let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{id='';}
  let target=document.getElementById(id),owner='Overview';
  for(let e=target;e;e=e.parentElement){const match=Object.entries(ownerSets).find(([,ids])=>ids.includes(e.id));if(match){owner=match[0];break;}}
  tabs.forEach(a=>{a.removeAttribute('aria-current');if(a.dataset.section===owner)a.setAttribute('aria-current','location');});
 }
 function tables(root=document){
  root.querySelectorAll('table').forEach(t=>{const p=t.parentElement;if(p.classList.contains('table-wrap')||p.classList.contains('table-scroll')){p.tabIndex=0;p.setAttribute('role','region');p.setAttribute('aria-label',t.caption?.textContent?.trim()||'Recorded evidence table');return;}const wrap=document.createElement('div');wrap.className='table-wrap';wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label',t.caption?.textContent?.trim()||'Recorded evidence table');t.before(wrap);wrap.append(t);});
 }
 function start(){nav();tables();['hashchange','popstate','pageshow'].forEach(e=>window.addEventListener(e,nav));const forecast=document.getElementById('forecast-results');if(forecast)new MutationObserver(()=>tables(forecast)).observe(forecast,{childList:true});}
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
