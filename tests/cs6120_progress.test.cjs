const test=require('node:test');const assert=require('node:assert/strict');
const {progressHeadline}=require('../frontend/cs6120-progress.js');
test('rejected pairs never appear as 500 human-approved',()=>{
 assert.notEqual(progressHeadline({all_pairs_human_approved:false,total_candidate_pairs:500,human_approved_pairs:497,pending_pairs:0}),'Human Annotation Completed');
 assert.equal(progressHeadline({all_pairs_human_approved:true,total_candidate_pairs:500,human_approved_pairs:500,pending_pairs:0}),'Human Annotation Completed');
 assert.notEqual(progressHeadline({all_pairs_human_approved:true,total_candidate_pairs:500,human_approved_pairs:497,pending_pairs:0}),'Human Annotation Completed');
});
test('completed review tasks are distinct from the approval rate',()=>{
 const d={assigned_reviews:560,completed_reviewer_assignments:560,total_candidate_pairs:500,human_approved_pairs:497,pending_pairs:0,all_pairs_human_approved:false};
 assert.equal(progressHeadline(d),'Human Annotation Completed');
 assert.equal(d.human_approved_pairs/d.total_candidate_pairs,0.994);
 assert.notEqual(progressHeadline({...d,completed_reviewer_assignments:559}),'Human Annotation Completed');
});
