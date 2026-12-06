"use strict";
let teamOffset=0,teamPending=true,teamView='assigned',teamActive=null;
const teamLabels=['SAME_EVENT','FOLLOW_UP_EVENT','UNRELATED_EVENT','UNSURE'];
function teamArticle(card,c){
 const grid=el('div',undefined,'grid');
 for(const [i,a] of [c.article_a,c.article_b].entries()){
  const column=el('section');column.append(el('h3',a.title),el('p',a.language+' · '+(a.published_at||'Date unknown')),el('p',a.text,'article-text'),citationLink(c.source_urls[i]));grid.append(column);
 }card.append(grid);
}
function teamChoice(value){const select=el('select');select.setAttribute('aria-label','Independent relationship');
 for(const [i,label] of teamLabels.entries()){const option=el('option',`${i+1}: ${label==='UNRELATED_EVENT'?'UNRELATED_EVENTS':label}`);option.value=label;option.selected=label===value;select.append(option);}return select;}
async function teamAnnotation(){
 title('Independent team annotation');teamActive=null;
 const data=await api(`review/team?offset=${teamOffset}&pending=${teamPending}`);
 content.replaceChildren();status.textContent=`${data.username} · ${data.progress.submitted}/${data.progress.assigned} independently submitted`;
 content.append(el('p','Blind review: automatic suggestions and other reviewers’ labels are hidden. SAME_EVENT = one occurrence. FOLLOW_UP_EVENT = a distinct, directly linked development. UNRELATED_EVENTS = no established direct link. Shared people or topics alone do not establish a link. Choose UNSURE when evidence or language understanding is insufficient.','warning'),el('p','Read the original articles; do not infer missing dates. Use 1–4 to choose a class outside text fields; Ctrl/⌘+S saves a draft, Ctrl/⌘+Enter submits. Independent submission is not final ground truth; the owner explicitly adjudicates.','muted'));
 const actions=el('div',undefined,'actions');actions.append(button('My pending assignments',()=>{teamView='assigned';teamPending=true;teamOffset=0;return teamAnnotation();}),button('My saved reviews',()=>{teamView='assigned';teamPending=false;teamOffset=0;return teamAnnotation();}),button('Previous',()=>{teamOffset=Math.max(0,teamOffset-1);return teamAnnotation();}),button('Next',()=>{teamOffset++;return teamAnnotation();}),link('Approved JSON','/api/v1/cs6120/review/export?format=json'),link('Approved CSV','/api/v1/cs6120/review/export?format=csv'));
 if(data.role==='owner')actions.append(button('Adjudication queue',()=>{teamView='adjudicate';teamOffset=0;return teamAnnotation();}),button('Team progress and agreement',async()=>{const stats=await api('review/team/agreement');content.append(details('Actual human review counts and agreement',stats));}));content.append(actions);
 if(teamView==='adjudicate'){await teamAdjudication();return;}
 for(const row of data.rows){
  const c=row.candidate,card=section(c.pair_id);teamArticle(card,c);card.append(el('p',`Batch: ${row.batch} · own state: ${row.state} · final state: ${row.final_state} · version ${row.version}`));
  const select=teamChoice(row.label),notes=el('textarea');notes.value=row.notes;notes.maxLength=2000;notes.setAttribute('aria-label','Independent review notes');card.append(select,notes);
  const save=async state=>{await api('review/team/vote/'+c.pair_id,{version:row.version,label:select.value,notes:notes.value,state});await teamAnnotation();};
  const draft=button('Save draft',()=>save('draft')),submit=button('Submit independent review',()=>save('submitted'));
  if(row.state==='submitted'||['approved','rejected'].includes(row.final_state)){draft.disabled=true;submit.disabled=true;}
  card.append(draft,submit);content.append(card);teamActive={select,draft,submit};
 }if(!data.rows.length)content.append(el('p','No assignments in this view. Use Previous or My pending assignments. No labels have been fabricated.'));
}
async function teamAdjudication(){
 const data=await api(`review/team/adjudication?offset=${teamOffset}`);
 for(const row of data.rows){const card=section('Adjudicate '+row.id);teamArticle(card,row.candidate);
  card.append(table(['Reviewer','Independent label','Notes'],row.reviews.map(r=>[r.reviewer,r.label,r.notes])));
  const disagreement=new Set(row.reviews.map(r=>r.label)).size>1;card.append(el('p',disagreement?'DISAGREEMENT — resolve from article evidence.':'Reviews agree; explicitly verify before final approval.','warning'));
  const select=teamChoice('UNSURE'),notes=el('textarea');notes.maxLength=2000;notes.setAttribute('aria-label','Adjudication rationale');card.append(select,notes);
  for(const [name,reject] of [['Adjudicate and approve',false],['Reject unusable pair',true]])card.append(button(name,async()=>{if(select.value==='UNSURE'||!notes.value.trim())throw Error('Choose a final class and provide a rationale; unresolved pairs must remain unapproved.');await api('review/team/adjudication/'+row.id,{version:row.version,signature:row.signature,label:select.value,notes:notes.value,reject});await teamAnnotation();}));content.append(card);
 }if(!data.rows.length)content.append(el('p','No complete independent reviews are ready for adjudication. Finish assigned reviews first.'));
}
document.addEventListener('keydown',event=>{
 if(location.pathname!=='/annotation'||!teamActive)return;
 const editing=['INPUT','TEXTAREA','SELECT'].includes(event.target.tagName);
 if(!editing&&!event.ctrlKey&&!event.metaKey&&/^[1-4]$/.test(event.key)){teamActive.select.value=teamLabels[Number(event.key)-1];event.preventDefault();}
 if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='s'){event.preventDefault();if(!teamActive.draft.disabled)teamActive.draft.click();}
 if((event.ctrlKey||event.metaKey)&&event.key==='Enter'){event.preventDefault();if(!teamActive.submit.disabled)teamActive.submit.click();}
});
