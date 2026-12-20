export const MEDIA_KIT_HANDOFF = 'collabscout.media-kit.handoff.v1';
export const platforms = { instagram:'Instagram', youtube:'YouTube', facebook:'Facebook', other:'Other platform' };
export const periods = { last_28_days:'Last 28 days', last_30_days:'Last 30 days', lifetime:'Lifetime', average_per_post:'Average per post' };
export const blankMetric = () => ({platform:'instagram',name:'',audience:null,views:null,views_period:'last_30_days'});
export const blankOffering = () => ({service:'',rate:''});
export function safeLink(value) {
  try { const u=new URL(value); return u.protocol==='https:'&&u.hostname&&!u.username&&!u.password&&!/\s/.test(value)&&value.length<=500?u.href:null; } catch { return null; }
}
export function emptyKit(profile={},accounts=[]) {
  return {display_name:profile.name||'',bio:'',niche:profile.niche||'',location:[profile.city,profile.country].filter(Boolean).join(', '),language:profile.language||'',contact_email:'',theme:'classic',social_links:(profile.social_links||[]).filter(safeLink).slice(0,10),selected_account_ids:accounts.map(a=>a.id).slice(0,10),manual_metrics:[],offerings:[]};
}
export function cleanKit(kit,accounts=[]) {
  const owned=new Set(accounts.map(a=>a.id));
  return {...kit,display_name:kit.display_name.trim(),bio:kit.bio.trim(),niche:kit.niche.trim(),location:kit.location.trim(),language:kit.language.trim(),contact_email:kit.contact_email.trim(),
    social_links:[...new Set(kit.social_links.map(s=>s.trim()).filter(Boolean))],
    selected_account_ids:[...new Set(kit.selected_account_ids.filter(i=>owned.has(i)))],
    manual_metrics:kit.manual_metrics.filter(m=>m.name.trim()||m.audience!==null||m.views!==null).map(m=>({...m,name:m.name.trim()})),
    offerings:kit.offerings.filter(o=>o.service.trim()).map(o=>({service:o.service.trim(),rate:o.rate.trim()}))};
}
export function metricRows(kit,accounts=[]) {
  const official=accounts.filter(a=>kit.selected_account_ids.includes(a.id)).map(a=>({
    key:'official-'+a.id,platform:platforms[a.platform]||a.platform,name:a.name,
    audience:a.platform==='youtube'?a.subscribers:a.followers,
    audienceLabel:a.platform==='youtube'?'Subscribers':'Followers',views:a.views,
    viewsPeriod:a.views_period||'Period not reported',source:'Connected account snapshot',syncedAt:a.synced_at,syncError:a.sync_error
  }));
  return [...official,...kit.manual_metrics.filter(m=>m.name.trim()||m.audience!==null||m.views!==null).map((m,i)=>({key:'manual-'+i,platform:platforms[m.platform],name:m.name,audience:m.audience,audienceLabel:m.platform==='youtube'?'Subscribers':'Followers',views:m.views,viewsPeriod:periods[m.views_period],source:'Self-reported'}))];
}
export function metricNumber(value) {
  return typeof value==='number'&&Number.isFinite(value)&&value>=0?value.toLocaleString('en-IN'):'—';
}
