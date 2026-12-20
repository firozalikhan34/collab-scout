import {test} from 'node:test';
import assert from 'node:assert/strict';
import {emptyKit,cleanKit,safeLink,metricRows,metricNumber,blankMetric} from '../src/mediaKitModel.js';

test('profile import never exposes login email; HTTPS only',()=>{
  const data=emptyKit({name:'Creator',email:'private@example.com',social_links:['https://example.com/channel','javascript:alert(1)']});
  assert.equal(data.contact_email,'');
  assert.equal(data.social_links.length,1);
  assert.equal(safeLink('https://user:password@example.com'),null);
  assert.equal(safeLink('javascript:alert(1)'),null);
});
test('connected and manual metrics keep source and period distinct',()=>{
  const accounts=[{id:1,platform:'youtube',name:'Channel',subscribers:1000,views:0,views_period:'lifetime'},{id:2,platform:'instagram',name:'Unselected',followers:5}];
  const data=emptyKit({},accounts);
  data.selected_account_ids=[1];
  data.manual_metrics=[{...blankMetric(),platform:'facebook',audience:0,views:null}];
  const rows=metricRows(data,accounts);
  assert.equal(rows.length,2);
  assert.equal(rows[0].source,'Connected account snapshot');
  assert.equal(rows[0].viewsPeriod,'lifetime');
  assert.equal(rows[1].source,'Self-reported');
  assert.equal(metricNumber(rows[1].audience),'0');
  assert.equal(metricNumber(rows[1].views),'—');
});
test('save strips disconnected IDs and blank repeatable fields',()=>{
  const data=emptyKit({},[{id:1},{id:2}]);
  data.display_name='  Creator  ';
  data.social_links=['https://example.com',''];
  data.manual_metrics=[blankMetric()];
  data.offerings=[{service:' ',rate:''},{service:'Reel',rate:' On request '}];
  const cleaned=cleanKit(data,[{id:1}]);
  assert.equal(cleaned.display_name,'Creator');
  assert.deepEqual(cleaned.selected_account_ids,[1]);
  assert.deepEqual(cleaned.social_links,['https://example.com']);
  assert.deepEqual(cleaned.manual_metrics,[]);
  assert.deepEqual(cleaned.offerings,[{service:'Reel',rate:'On request'}]);
});
