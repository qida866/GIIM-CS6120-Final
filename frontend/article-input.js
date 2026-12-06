"use strict";
function articlePublicationDate(day, original){
 if(!day)return null;
 if(original&&original.slice(0,10)===day)return original;
 return day+'T00:00:00Z'; // A manually entered date has day precision, not a known time.
}
if(typeof module!=='undefined')module.exports={articlePublicationDate};
