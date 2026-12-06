const test=require('node:test'),assert=require('node:assert/strict');
const {safeCitationUrl}=require('../frontend/citations.js');
test('unsafe or absent original links are explicit',()=>{for(const url of [null,'','javascript:alert(1)','https://a:b@example.org/a','http://127.0.0.1/a','https://localhost/a','http://10.1.2.3/a','https://x.internal/a'])assert.equal(safeCitationUrl(url).url,null);});
test('real article path is preserved without claiming availability',()=>{const url='https://en.wikinews.org/wiki/A%20report';assert.equal(safeCitationUrl(url).url,url);assert.match(safeCitationUrl(url).status,/not checked/);});
test('citation renders a safe original in a new isolated tab and reports missing URLs',()=>{global.document={createElement:tag=>({tag,children:[],append(...items){this.children.push(...items);}}),createTextNode:text=>({text})};const {citationLink}=require('../frontend/citations.js');const result=citationLink('https://en.wikinews.org/wiki/Original');assert.equal(result.children[0].target,'_blank');assert.equal(result.children[0].rel,'noopener noreferrer');assert.equal(result.children[0].href,'https://en.wikinews.org/wiki/Original');assert.match(citationLink(null).textContent,/Missing/);delete global.document;});

test('article date preserves source timestamp and unknown dates',()=>{
 const {articlePublicationDate}=require('../frontend/article-input.js');
 assert.equal(articlePublicationDate('2010-06-01','2010-06-01T14:23:00Z'),'2010-06-01T14:23:00Z');
 assert.equal(articlePublicationDate('',null),null);
 assert.equal(articlePublicationDate('2010-06-02','2010-06-01T14:23:00Z'),'2010-06-02T00:00:00Z');
});
