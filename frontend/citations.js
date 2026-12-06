"use strict";
function safeCitationUrl(value){
 if(!value)return {status:'Missing original URL',url:null};
 try {const u=new URL(value);const host=u.hostname;
 if(!['http:','https:'].includes(u.protocol)||u.username||u.password||/[\x00-\x20]/.test(value)||!host.includes('.')||host==='localhost'||/\.(local|localhost|internal)$/.test(host)||/^(127\.|10\.|192\.168\.|169\.254\.|0\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host)||host.includes(':'))throw Error();
 return {status:'Accessibility not checked; open original to verify',url:u.href};
 }catch{return {status:'Invalid or unsafe original URL',url:null};}
}
function citationLink(value,title='Open original article'){
 const state=safeCitationUrl(value),wrap=document.createElement('p');wrap.className='citation';
 if(state.url){const link=document.createElement('a');link.textContent=title;link.href=state.url;link.target='_blank';link.rel='noopener noreferrer';wrap.append(link,document.createTextNode(' · '+state.status));}
 else wrap.textContent=state.status;
 return wrap;
}
if(typeof module!=='undefined')module.exports={safeCitationUrl,citationLink};
