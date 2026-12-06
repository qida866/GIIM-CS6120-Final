"use strict";
const $=id=>document.getElementById(id);
let examples=[],lastResult=null,lastJob=null,busy=false,selectedIds={},selectedDates={};
const node=(tag,text,cls)=>{const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;};
async function api(route,body){
 const response=await fetch('/api/v1/event-lab/'+route,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(305000)});
 const result=await response.json();
 if(!response.ok){const d=result.detail;throw new Error(typeof d==='string'?d:JSON.stringify(d));}return result;
}
function article(side){return {article_id:selectedIds[side]||null,title:$('title-'+side).value,text:$('text-'+side).value,language:$('language-'+side).value,published_at:articlePublicationDate($('date-'+side).value,selectedDates[side])};}
function payload(){return {article_a:article('a'),article_b:article('b'),model:$('model').value||null,inference_mode:$('mode').value==='compare'?'LLM_WITH_RAG':$('mode').value,top_k:Number($('top-k').value),context_budget:Number($('budget').value),include_undated:$('include-undated').checked,as_of:$('as-of').value+'T23:59:59Z'};}
function encoding(enc){$('encoding').replaceChildren(node('h2','Natural language encoding'),node('p',`${enc.model} · ${enc.dimension} dimensions · cosine similarity ${enc.semantic_similarity.toFixed(4)}`),node('p',`Tokenizer counts A/B: ${enc.input_tokens.join(' / ')} · chunks: ${enc.chunks.join(' / ')} · encoding ${enc.latency_ms.toFixed(0)} ms`,'lab-meta'));}
function panel(result){
 const card=node('article','','lab-card');card.append(node('h3',result.inference_mode.replaceAll('_',' ')),node('span',result.prediction||'No prediction','lab-label'));
 card.append(node('p',result.error||result.explanation,result.error?'lab-error':''));if(result.uncertainty)card.append(node('p',result.uncertainty));
 card.append(node('p',`${result.provider} / ${result.model} · inference ${result.timing.inference_ms.toFixed(0)} ms · total ${result.timing.total_ms.toFixed(0)} ms`,'lab-meta'),node('p',`Retrieval: ${result.retrieval_status} · citation check: ${result.citation_validation}`,'lab-meta'));
 for(const warning of result.warnings)card.append(node('p',warning.replaceAll('_',' '),'lab-meta'));return card;
}
function evidence(result){
 $('evidence').replaceChildren(node('h2','Retrieved evidence'),node('p',`${result.retrieved_evidence.length} context items · conservative token upper bound ${result.context_token_upper_bound} · retrieval ${result.timing.retrieval_ms.toFixed(0)} ms`));
 for(const item of result.retrieved_evidence){const div=node('article','','lab-evidence');div.append(node('h3',`${item.rank}. ${item.title}`),node('p',`${item.language} · ${item.source} · ${item.published_at||'Publication date unknown'} · score ${item.retrieval_score.toFixed(4)} · ${result.evidence_ids.includes(item.evidence_id)?'Cited':'Not cited'}`,'lab-meta'),node('blockquote',item.content_excerpt));div.append(citationLink(item.source_url));if(item.license_url)div.append(citationLink(item.license_url,'License / attribution'));$('evidence').append(div);}
}
async function run(operation){
 if(busy||!$('lab-form').reportValidity())return;busy=true;lastResult=null;lastJob=null;$('export').disabled=true;for(const id of ['analyze','encode','clear','examples'])$(id).disabled=true;
 $('status').textContent='Encoding and analyzing locally… this can take up to five minutes.';$('results').replaceChildren();$('comparison').replaceChildren();$('evidence').replaceChildren();
 try{const result=await analysis(operation,payload());lastResult=result;$('export').disabled=false;
 if(operation==='encode')encoding(result);else if(result.without_rag){encoding(result.without_rag.encoding);$('results').append(panel(result.without_rag),panel(result.with_rag));$('comparison').textContent=result.prediction_changed===null?'Comparison incomplete: inspect errors.':`${result.prediction_changed?'Prediction changed.':'Prediction unchanged.'} ${result.note}`;evidence(result.with_rag);}else{encoding(result.encoding);$('results').append(panel(result));evidence(result);}
 $('status').textContent='Execution completed. Review evidence and limitations below.';
 }catch(error){$('status').textContent='Analysis failed: '+error.message;}finally{busy=false;for(const id of ['analyze','encode','clear','examples'])$(id).disabled=false;}
}
async function refresh(){try{const [health,models]=await Promise.all([api('health'),api('models')]);$('health').textContent=`Local model available · ${health.model.name}`;$('model').replaceChildren(...models.models.map(m=>{const opt=node('option',m.name);opt.value=m.name;return opt;}));}catch(error){$('health').textContent='Local model unavailable: '+error.message;}}
$('lab-form').addEventListener('submit',e=>{e.preventDefault();run($('mode').value==='compare'?'compare':'classify');});$('encode').onclick=()=>run('encode');$('refresh').onclick=refresh;
$('clear').onclick=()=>{if(busy)return;$('lab-form').reset();selectedIds={};selectedDates={};$('input-sources').replaceChildren();$('as-of').value=new Date().toISOString().slice(0,10);for(const id of ['results','encoding','evidence','comparison'])$(id).replaceChildren();$('status').textContent='';lastResult=null;lastJob=null;$('export').disabled=true;};
$('examples').onchange=()=>{if($('examples').value==='')return;const ex=examples[Number($('examples').value)];if(!ex)return;for(const [side,a] of [['a',ex.article_a],['b',ex.article_b]]){ $('text-'+side).value=a.text;$('title-'+side).value=a.title;if(!Array.from($('language-'+side).options).some(o=>o.value===a.language)){const o=node('option',a.language);o.value=a.language;$('language-'+side).append(o);}$('language-'+side).value=a.language;selectedIds[side]=a.article_id;selectedDates[side]=a.published_at;$('date-'+side).value=a.published_at?.slice(0,10)||'';}$('as-of').value=ex.as_of.slice(0,10);$('include-undated').checked=Boolean(ex.include_undated);$('input-sources').replaceChildren(...(ex.source_urls||[]).map((u,i)=>citationLink(u,'Original article '+('AB'[i]))));$('status').textContent=ex.provenance||'Authored fictional inputs; results are computed by the backend.';};
$('export').onclick=()=>{if(lastResult&&lastJob)window.location.assign('/api/v1/cs6120/analyses/'+encodeURIComponent(lastJob)+'/export');};
$('as-of').value=new Date().toISOString().slice(0,10);refresh();Promise.all([api('examples'),fetch('/api/v1/cs6120/examples').then(r=>r.json()).catch(()=>({examples:[]}))]).then(data=>{examples=[...data[1].examples,...data[0].examples];examples.forEach((ex,i)=>{const o=node('option',ex.name);o.value=String(i);$('examples').append(o);});}).catch(error=>{$('status').textContent='Examples unavailable: '+error.message;});

for(const side of ['a','b'])for(const field of ['text','title'])$(field+'-'+side).addEventListener('input',()=>{selectedIds[side]=null;});

async function analysis(operation,pair){
 const call=async(path,body)=>{const r=await fetch('/api/v1/cs6120/analyses'+path,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(15000)});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:JSON.stringify(d.detail));return d;};
 const job=await call('',{operation,pair});lastJob=job.job_id;lastResult=null;$('export').disabled=true;const deadline=Date.now()+310000;
 while(Date.now()<deadline){await new Promise(resolve=>setTimeout(resolve,1500));const state=await call('/'+job.job_id);if(state.status==='COMPLETED')return state.result;if(state.status==='FAILED')throw Error(typeof state.error==='string'?state.error:JSON.stringify(state.error));}
 throw Error('Analysis polling deadline reached. Do not immediately submit another request; the server may still be finishing.');
}
