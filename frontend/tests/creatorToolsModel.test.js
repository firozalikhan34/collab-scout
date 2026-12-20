import {test} from 'node:test';
import assert from 'node:assert/strict';
import {quoteDefaults,sponsorshipQuote,slugify,buildPitch} from '../src/creatorToolsModel.js';

test('quote uses reach rate plus fixed fees and separate optional engagement',()=>{
  const quote=sponsorshipQuote({...quoteDefaults,views:'10000',production:'1000',lowCPM:'150',highCPM:'350',usage:'500',exclusivity:'250',interactions:'400'});
  assert.equal(quote.low,3250);
  assert.equal(quote.target,4250);
  assert.equal(quote.high,5250);
  assert.equal(quote.engagement,4);
});
test('quote validates missing, negative and reversed rates',()=>{
  for(const values of [{views:''},{views:'-10'},{views:'1.2'},{lowCPM:'500',highCPM:'100'},{production:'Infinity'}]){
    assert.throws(()=>sponsorshipQuote({...quoteDefaults,...values}));
  }
  assert.equal(sponsorshipQuote({...quoteDefaults,views:'0',interactions:'0'}).engagement,null);
});
test('slug uses safe URL characters',()=>{
  assert.equal(slugify('  Café & Travel !! '),'cafe-travel');
  assert.equal(slugify('a'.repeat(70)).length,50);
});
test('pitch personalizes without inventing metrics, prices or prior partnerships',()=>{
  const input={creator:'Creator',brand:'Brand',platform:'YouTube',service:'a sponsored video',niche:'travel',tone:'professional',format:'email'};
  const draft=buildPitch(input);
  assert.match(draft.subject,/Creator × Brand/);
  assert.match(draft.body,/a sponsored video on YouTube/);
  assert.doesNotMatch(draft.body,/followers|subscribers|guarantee|quote is/);
  assert.equal(buildPitch({...input,format:'dm'}).subject,'');
  assert.match(buildPitch({...input,format:'followup'}).body,/previous collaboration message/);
  assert.match(buildPitch({...input,quote:'₹5,000',proof:'My channel has 100 subscribers.'}).body,/₹5,000/);
  assert.throws(()=>buildPitch({...input,brand:''}));
  assert.doesNotMatch(buildPitch({...input,brand:'Brand\nHeader'}).subject,/\n/);
});
