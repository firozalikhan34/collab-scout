// Local deterministic tools; no network or AI dependencies.
export const quoteDefaults={views:'10000',production:'1000',lowCPM:'150',highCPM:'350',usage:'0',exclusivity:'0',interactions:''};
const numeric=(value,max,label,optional=false)=>{
  if(value===''||value===null||value===undefined){if(optional)return null;throw Error('Enter '+label+'.');}
  const n=Number(value);
  if(!Number.isFinite(n)||n<0||n>max)throw Error(label+' must be between 0 and '+max.toLocaleString('en-IN')+'.');
  return n;
};
export function sponsorshipQuote(input){
  const views=numeric(input.views,1e10,'Average views');
  if(!Number.isInteger(views))throw Error('Average views must be a whole number.');
  const production=numeric(input.production,1e7,'Production fee');
  const lowCPM=numeric(input.lowCPM,1e7,'Lower rate per 1,000 views');
  const highCPM=numeric(input.highCPM,1e7,'Upper rate per 1,000 views');
  const usage=numeric(input.usage,1e7,'Usage rights fee');
  const exclusivity=numeric(input.exclusivity,1e7,'Exclusivity fee');
  const interactions=numeric(input.interactions,1e10,'Average interactions',true);
  if(interactions!==null&&!Number.isInteger(interactions))throw Error('Average interactions must be a whole number.');
  if(highCPM<lowCPM)throw Error('Upper rate must be at least the lower rate.');
  const fixed=production+usage+exclusivity;
  const low=views/1000*lowCPM,high=views/1000*highCPM;
  return {low:Math.round(fixed+low),target:Math.round(fixed+(low+high)/2),high:Math.round(fixed+high),
    production,usage,exclusivity,reachLow:Math.round(low),reachHigh:Math.round(high),
    engagement:interactions!==null&&views>0?interactions/views*100:null};
}
export const money=value=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(value);
export const slugify=value=>String(value||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,50).replace(/-+$/,'');
const single=value=>String(value||'').trim().replace(/\s+/g,' ');
const paragraph=value=>String(value||'').trim();

export function buildPitch(input){
  const creator=single(input.creator),brand=single(input.brand);
  if(!creator||!brand)throw Error('Enter your creator name and the brand name.');
  const niche=single(input.niche),platform=single(input.platform),service=single(input.service)||'a collaboration';
  const fit=paragraph(input.fit),proof=paragraph(input.proof),quote=single(input.quote),portfolio=single(input.portfolio);
  const tone=input.tone==='friendly'?'friendly':input.tone==='concise'?'concise':'professional';
  const hello=tone==='friendly'?'Hi '+brand+' team!':'Hello '+brand+' team,';
  const intro=niche?'I’m '+creator+', a creator focused on '+niche+'.':'I’m '+creator+', a content creator.';
  const offer='I’d like to explore '+service+(platform?' on '+platform:'')+' with '+brand+'.';
  const sign=tone==='friendly'?'Thanks!':tone==='concise'?'Thank you,':'Best regards,';
  const optional=[fit,proof,quote?'My indicative quote is '+quote+' (open to discussion).':'',portfolio?'Portfolio: '+portfolio:''].filter(Boolean);
  const cta=tone==='friendly'?'Would you be open to discussing ideas together?':'Would you be open to a brief discussion about your campaign goals and deliverables?';
  if(input.format==='followup'){
    return {subject:'Following up — '+creator+' × '+brand,body:[hello,'I’m following up on my previous collaboration message. If '+service+' is still relevant, I’d be happy to discuss your current priorities.',...optional, 'Please let me know if you’re interested or if another contact would be more appropriate.',sign+'\n'+creator].join('\n\n')};
  }
  if(input.format==='dm'){
    const parts=[hello,intro,offer,...optional,cta,creator];
    return {subject:'',body:parts.join('\n\n')};
  }
  const parts=tone==='concise'?[hello,intro+' '+offer,...optional,cta,sign+'\n'+creator]:[hello,intro,offer,...optional,cta,sign+'\n'+creator];
  return {subject:'Collaboration proposal — '+creator+' × '+brand,body:parts.join('\n\n')};
}
