import {test} from 'node:test';
import assert from 'node:assert/strict';
import {brandMatch,rankBrands} from '../src/brandMatchModel.js';

const now=Date.parse('2026-12-20T12:00:00Z');
const profile={niche:'Travel',city:'Indore',country:'India'};
const base={name:'Brand',niche:'travel',city:' indore ',country:'INDIA',website:'https://example.com',contact_types:['email'],sourced_at:'2026-12-01T12:00:00'};
test('matching explains full score with real evidence only',()=>{
  const result=brandMatch(base,profile,now);
  assert.equal(result.score,100);
  assert.equal(result.reasons.reduce((n,r)=>n+r.points,0),100);
  assert.equal(brandMatch({...base,city:'Other'},profile,now).score,90);
});
test('missing or future evidence does not earn points',()=>{
  const result=brandMatch({...base,country:'',website:'javascript:alert(1)',contact_types:[],sourced_at:'2027-01-01T12:00:00Z'},profile,now);
  assert.equal(result.score,40);
  assert.equal(brandMatch(base,{},now).score,null);
  assert.equal(brandMatch({niche:'Travel'},profile,now).score,40);
});
test('rank preserves original order for tied scores',()=>{
  const brands=[{...base,name:'low',city:'Other'}, {...base,name:'first'}, {...base,name:'second'}];
  assert.deepEqual(rankBrands(brands,profile,now).map(b=>b.name),['first','second','low']);
  assert.equal(brands[0].name,'low');
});
