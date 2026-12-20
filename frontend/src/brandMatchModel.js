// Explainable ranking from data already available in search results.
const normal=value=>String(value??'').trim().toLowerCase();
const same=(a,b)=>Boolean(normal(a)&&normal(b)&&normal(a)===normal(b));
function validWebsite(value){try{const u=new URL(value);return ['https:','http:'].includes(u.protocol)&&Boolean(u.hostname)&&!u.username&&!u.password}catch{return false}}
export function brandMatch(brand,profile,now=Date.now()){
  if(!profile?.niche||!brand?.niche)return {score:null,reasons:[]};
  const reasons=[];
  const add=(label,points)=>reasons.push({label,points});
  if(same(brand.niche,profile.niche))add('Same content niche',40);
  if(same(brand.country,profile.country)){
    if(same(brand.city,profile.city))add('Same city and country',25);
    else add('Same country',15);
  }
  if(Array.isArray(brand.contact_types)&&brand.contact_types.some(t=>t==='email'||t==='phone'))add('Public contact listed',15);
  if(validWebsite(brand.website))add('Business website listed',10);
  const sourced=brand.sourced_at;
  const dated=typeof sourced==='string'?Date.parse(/(?:Z|[+-]\d\d:\d\d)$/.test(sourced)?sourced:sourced+'Z'):NaN;
  const age=now-dated;
  if(Number.isFinite(age)&&age>=0&&age<=90*86400000)add('Added within 90 days',10);
  return {score:reasons.reduce((sum,r)=>sum+r.points,0),reasons};
}
export function rankBrands(brands,profile,now=Date.now()){
  return brands.map((brand,index)=>({brand,index,match:brandMatch(brand,profile,now)}))
    .sort((a,b)=>(b.match.score??-1)-(a.match.score??-1)||a.index-b.index).map(x=>x.brand);
}
