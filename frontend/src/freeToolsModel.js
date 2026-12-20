function number(value,label,max=1e10){
  if(value===''||value===null||value===undefined)throw Error('Enter '+label+'.');
  const n=Number(value);
  if(!Number.isFinite(n)||n<0||n>max)throw Error(label+' must be between 0 and '+max+'.');
  return n;
}
export function engagementRate({interactions,posts,audience}){
  const total=number(interactions,'total interactions'),count=number(posts,'number of posts'),base=number(audience,'audience or views per post');
  if(!Number.isInteger(total)||!Number.isInteger(count)||!Number.isInteger(base)||count===0||base===0)throw Error('Use whole numbers; posts and audience must be greater than zero.');
  return {average:total/count,rate:total/(count*base)*100};
}
export function ugcQuote({hours,hourly,expenses,usage,exclusivity,margin}){
  const labor=number(hours,'production hours',10000)*number(hourly,'hourly rate',1000000);
  const costs=number(expenses,'other expenses',100000000);
  const rights=number(usage,'usage rights',100000000),exclusive=number(exclusivity,'exclusivity',100000000);
  const markup=number(margin,'markup percent',1000);
  const base=labor+costs;
  return {labor,costs,markup:base*markup/100,rights,exclusive,total:Math.round(base*(1+markup/100)+rights+exclusive)};
}
