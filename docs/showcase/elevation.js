/* View selection and navigation for recorded evidence. No uploaded data is stored. */
(() => {
  'use strict';
  const labels = {calibrated_pace:'Calibrated payment pace',training_km:'Training Kaplan–Meier',pace_cox:'Pace Cox',pace_trend_variability_cox:'Expanded Cox'};
  function describeMethod(receipt, id) {
    if (!receipt || !Object.prototype.hasOwnProperty.call(labels,id) || !receipt.models?.[id]) return null;
    const row=receipt.models[id], expected=Math.round(receipt.paths*row.mean_predicted_payoff);
    if (![receipt.paths,receipt.observed_paid,row.brier,row.mean_predicted_payoff].every(Number.isFinite)) return null;
    return {id,label:labels[id],expected,gap:expected-receipt.observed_paid,brier:row.brier,probability:row.mean_predicted_payoff};
  }
  if (typeof module !== 'undefined' && module.exports) module.exports={describeMethod};
  if (typeof document === 'undefined') return;
  const count=new Intl.NumberFormat('en-US'), method=document.getElementById('merchant-method');
  const receipt=window.SurvivalElevationReceipt;
  const storageKey='survival-elevation-view:'+location.pathname;
  const ids=['forecast-study','forecast-day','model','horizon','disagreement','cross-month'];
  const radioNames=['pair','payoff','retention'];
  let restoring=false;
  function readState(){
    if(history.state?.survivalElevation)return history.state.survivalElevation;
    try{return JSON.parse(sessionStorage.getItem(storageKey)||'null');}catch{return null;}
  }
  function snapshot(){
    const controls={};
    ids.forEach(id=>{const node=document.getElementById(id);if(node)controls[id]=node.value;});
    radioNames.forEach(name=>{const node=document.querySelector('input[name="'+name+'"]:checked');controls['radio:'+name]=node?.value??null;});
    const open=Array.from(document.querySelectorAll('main details[id][open]')).map(node=>node.id);
    return {controls,open,method:method?.value||null};
  }
  function retain(){
    if(restoring)return;
    const state=snapshot();
    try{sessionStorage.setItem(storageKey,JSON.stringify(state));}catch{}
    try{history.replaceState({...history.state,survivalElevation:state},'',location.href);}catch{}
  }
  function renderMethod(id){
    if(!method)return;
    const view=describeMethod(receipt,id),host=document.getElementById('merchant-method-result');
    if(!view){
      method.disabled=true;
      document.getElementById('merchant-method-status').textContent='The interactive receipt is unavailable. The retained four-method table and original receipt below remain available.';
      return;
    }
    method.value=id;
    const h=document.createElement('h3');h.textContent=view.label;
    const dl=document.createElement('dl');
    [['Individual probability error ↓',view.brier.toFixed(4)],['Rounded payoff forecast',count.format(view.expected)],['Forecast minus '+count.format(receipt.observed_paid)+' recorded',(view.gap>=0?'+':'−')+count.format(Math.abs(view.gap))]].forEach(([label,value])=>{
      const group=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=value;group.append(dt,dd);dl.append(group);
    });
    const p=document.createElement('p');
    p.textContent=id==='calibrated_pace'
      ?'Lowest individual probability error in this comparison; the rounded total is '+count.format(view.gap)+' above the recorded count.'
      :id==='training_km'
      ?'Closest rounded aggregate total in this comparison, while assigning every path the same probability. Its individual probability error is higher than the other three methods.'
      :'This saved method has higher individual probability error than calibrated pace. Its rounded forecast is '+count.format(Math.abs(view.gap))+(view.gap>=0?' above':' below')+' the recorded count.';
    host.replaceChildren(h,dl,p);
    document.querySelectorAll('tr[data-method]').forEach(row=>row.classList.toggle('judgment-highlight',row.dataset.method===id));
  }
  function restore(state){
    restoring=true;
    if(state?.controls){
      ids.forEach(id=>{const node=document.getElementById(id),value=state.controls[id];if(node&&value!==undefined&&Array.from(node.options||[]).some(o=>o.value===value)){node.value=value;node.dispatchEvent(new Event('change',{bubbles:true}));}});
    }
    radioNames.forEach(name=>{
      const nodes=Array.from(document.querySelectorAll('input[name="'+name+'"]'));
      const value=state?.controls?.['radio:'+name];
      nodes.forEach(node=>{node.checked=node.value===value;});
      // Missing (older) or explicit null choices restore the initial explanation as well.
      const changed=nodes.find(node=>node.checked)||nodes[0];
      if(changed)changed.dispatchEvent(new Event('change',{bubbles:true}));
    });
    if(Array.isArray(state?.open))document.querySelectorAll('main details[id]').forEach(node=>{node.open=state.open.includes(node.id);});
    if(method){
      const requested=new URL(location.href).searchParams.get('forecast-method');
      let selected=requested||state?.method||'calibrated_pace';
      const status=document.getElementById('merchant-method-status');
      if(!describeMethod(receipt,selected)&&receipt){selected='calibrated_pace';status.textContent='That method is not part of the recorded comparison. Showing calibrated payment pace; choose another saved method above.';}
      else status.textContent='';
      renderMethod(selected);
    }
    restoring=false;
  }
  function revealFragment(scroll){
    let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
    const target=document.getElementById(id);if(!target)return;
    let drawer=target.closest('details'),changed=false;
    while(drawer){if(!drawer.open){drawer.open=true;changed=true;}drawer=drawer.parentElement?.closest('details');}
    if(scroll&&changed)requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
  }
  document.querySelectorAll('.portfolio-contents').forEach(menu=>{
    menu.addEventListener('click',event=>{if(event.target.closest('nav a'))menu.open=false;});
    document.addEventListener('click',event=>{if(!menu.contains(event.target))menu.open=false;});
    document.addEventListener('keydown',event=>{if(event.key==='Escape'&&menu.open){menu.open=false;menu.querySelector('summary').focus();}});
  });
  if(method)method.addEventListener('change',()=>{
    document.getElementById('merchant-method-status').textContent='';
    renderMethod(method.value);
    const url=new URL(location.href);url.searchParams.set('forecast-method',method.value);
    try{history.pushState({...history.state,survivalElevation:snapshot()},'',url.href);}catch{}
    retain();
  });
  document.addEventListener('change',event=>{if(ids.includes(event.target.id)||radioNames.includes(event.target.name))retain();});
  document.querySelectorAll('main details[id]').forEach(node=>node.addEventListener('toggle',retain));
  window.addEventListener('pagehide',retain);
  window.addEventListener('popstate',()=>{restore(readState());revealFragment(true);});
  window.addEventListener('hashchange',()=>{revealFragment(true);retain();});
  document.addEventListener('click',event=>{const link=event.target.closest('a[href^="#"]');if(!link)return;let target;try{target=document.getElementById(decodeURIComponent(link.hash.slice(1)));}catch{return;}let d=target?.closest('details');while(d){d.open=true;d=d.parentElement?.closest('details');}});
  restore(readState());revealFragment(true);retain();
})();
