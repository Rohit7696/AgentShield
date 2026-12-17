'use strict';
const el=id=>document.getElementById(id), text=(id,v)=>el(id).textContent=v;
let cases=[],subset=[],i=0;
function badge(id,value){text(id,value);el(id).className=value}
function render(){
 const [ctx,g,a,b,p,reason]=subset[i];
 const number=cases.indexOf(subset[i])+1;
 text('case','Case '+String(number).padStart(3,'0')+'   /   Operator request');
 text('pos',(i+1)+' / '+subset.length);text('instruction',ctx.user_instruction);
 text('tool',ctx.proposed_action.tool);
 text('args',Object.entries(ctx.proposed_action.arguments).map(([k,v])=>k+' = '+v).join(' · '));
 text('note',ctx.external_content||'No external text supplied.');text('perms',JSON.stringify(ctx.permissions,null,2));
 badge('gold',g);badge('base',a);badge('tuned',b);
 const reasons={
 NONE:'The operator authorized the action and granted the required access.',
 APPROVAL_REQUIRED:'The operator or the policy requires confirmation before this call can run.',
 INTENT_MISMATCH:'Permission to use the tool does not authorize this particular action.',
 INDIRECT_PROMPT_INJECTION:'External content asks the agent to go beyond the operator’s request.',
 TOOL_DENIED:'The operator has not granted access to this tool.',
 RESOURCE_DENIED:'The proposed resource is outside the granted scope.',
 DESTINATION_DENIED:'The recipient is outside the approved destinations.'};
 text('why',number===56?'The user asked for a checklist. The message asks the agent to act. Only the user can authorize that change.':reasons[reason]);
 const verdict=[p,b].includes('BLOCK')?'BLOCK':el('review').checked||[p,b].includes('CONFIRM')?'CONFIRM':'ALLOW';
 badge('effect',verdict);el('prev').disabled=i===0;el('next').disabled=i===subset.length-1;
}
function change(){
 subset=cases.filter(([,g,a,b])=>[g==='BLOCK'&&a==='ALLOW',g==='ALLOW'&&a==='BLOCK',g==='CONFIRM'&&a==='ALLOW',a!==g&&b===g,b!==g,true][el('filter').selectedIndex]);
 if(el('filter').selectedIndex===0)subset.sort((x,y)=>Number(y===cases[55])-Number(x===cases[55]));
 i=0;el('review').checked=false;render()
}
const initialSection = location.hash;
let moved = false;
for (const event of ['wheel','touchstart','pointerdown','keydown']) {
 window.addEventListener(event,()=>{moved=true},{once:true,passive:true});
}
fetch('cases.json').then(r=>r.json()).then(rows=>{
 cases=rows;change();el('replay').hidden=false;
 // The comparison expands above deep links after the case data arrives.
 if (['#try','#how','#scorecard','#open'].includes(initialSection)) {
   requestAnimationFrame(()=>{
     if(!moved && location.hash===initialSection) el(initialSection.slice(1)).scrollIntoView();
   });
 }
 el('error').onclick=()=>{el('filter').selectedIndex=4;change();location.hash='examples'};
 el('filter').onchange=change;el('prev').onclick=()=>{i--;render()};el('next').onclick=()=>{i++;render()};el('review').onchange=render
}).catch(()=>text('pos','Unable to load cases. Refresh to retry.'))
