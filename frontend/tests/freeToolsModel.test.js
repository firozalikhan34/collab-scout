import {test} from 'node:test';
import assert from 'node:assert/strict';
import {engagementRate,ugcQuote} from '../src/freeToolsModel.js';
test('engagement uses same-period average and denominator',()=>{
  assert.deepEqual(engagementRate({interactions:500,posts:5,audience:10000}),{average:100,rate:1});
  for(const values of [{interactions:-1,posts:5,audience:10},{interactions:5,posts:0,audience:10},{interactions:5,posts:1,audience:0},{interactions:5,posts:1.5,audience:10}])assert.throws(()=>engagementRate(values));
});
test('UGC quote uses production costs, markup and rights',()=>{
  const r=ugcQuote({hours:4,hourly:500,expenses:500,usage:1000,exclusivity:500,margin:20});
  assert.deepEqual(r,{labor:2000,costs:500,markup:500,rights:1000,exclusive:500,total:4500});
  assert.throws(()=>ugcQuote({hours:4,hourly:500,expenses:500,usage:0,exclusivity:0,margin:-1}));
});
