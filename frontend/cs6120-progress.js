"use strict";
function progressHeadline(d) {
 if (d.assigned_reviews > 0 && d.completed_reviewer_assignments === d.assigned_reviews && d.pending_pairs === 0) return 'Human Annotation Completed';
 if (d.all_pairs_human_approved && d.total_candidate_pairs > 0 && d.human_approved_pairs === d.total_candidate_pairs) return 'Human Annotation Completed';
 if (d.pending_pairs === 0 && d.total_candidate_pairs > 0) return 'Human review finalized — approved and rejected pairs distinguished';
 return 'Human Annotation Progress';
}
async function humanProgress(parent) {
 const d=await api('progress'),panel=section(progressHeadline(d));panel.id='human-progress';
 panel.append(el('p',`${d.completed_reviewer_assignments} / ${d.assigned_reviews} reviews completed · ${d.review_completion_percentage}% annotation task completion`,'stat'));
 panel.append(el('p',`${d.total_candidate_pairs-d.pending_pairs} candidate pairs reviewed; approval rate is reported separately below.`));
 panel.append(el('p',`${d.human_approved_pairs} / ${d.total_candidate_pairs} human-approved news pairs`, 'stat'));
 const bar=el('progress');bar.max=d.total_candidate_pairs||1;bar.value=d.human_approved_pairs;bar.setAttribute('aria-label','Human-approved pairs');panel.append(bar,el('p',`${d.completion_percentage}% approved · ${d.finalization_percentage}% finalized · ${d.rejected_pairs} rejected`));
 panel.append(table(['Measure','Live count'],[
 ['Reviewer assignments submitted',`${d.completed_reviewer_assignments} / ${d.assigned_reviews}`],
 ['Pairs awaiting final approval or rejection',d.pending_pairs],['Independently double-reviewed pairs',d.double_reviewed_pairs],
 ['Unresolved disagreements',d.unresolved_disagreements],['Unresolved uncertainty flags',d.unresolved_unsure_pairs],
 ['Approved pairs before held-out split checks',d.eligible_approved_pairs]]));
 panel.append(el('p',d.note,'muted'),el('p','Read from the review database at '+new Date(d.checked_at).toLocaleTimeString()+'. Public totals contain no reviewer identities.','muted'));
 if(d.evaluation_split?.status==='FROZEN_VERIFIED')panel.append(el('p',`${d.evaluation_split.test_pairs} held-out test pairs · ${d.evaluation_split.validation_pairs} validation pairs (frozen human-approved dataset).`));
 const old=document.getElementById('human-progress');if(old)old.replaceWith(panel);else parent.prepend(panel);
}
if(typeof module!=='undefined')module.exports={progressHeadline};
