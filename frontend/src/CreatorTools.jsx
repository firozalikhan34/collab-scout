import React,{useEffect,useState} from 'react';
import {Link,NavLink,Route,Routes,useLocation,useParams} from 'react-router-dom';
import {Icon} from './Marketing.jsx';
import {KitPreview} from './MediaKit.jsx';
import {safeLink} from './mediaKitModel.js';
import {quoteDefaults,sponsorshipQuote,money,slugify,buildPitch} from './creatorToolsModel.js';
import './creator-tools.css';

const tools=[{to:'portfolio',title:'Public portfolio',copy:'Publish a shareable version of your media kit and let brands contact you.',icon:'user'},
  {to:'calculator',title:'Sponsorship calculator',copy:'Estimate a quote using your own rates, expected views and usage rights.',icon:'spark'},
  {to:'pitch',title:'Smart pitch generator',copy:'Create personalized collaboration emails, DMs and follow-ups.',icon:'mail'}];
const base='/dashboard/tools';
const defaultOptions={include_contact:false,include_location:false,include_metrics:false,include_rates:false};
const optionsLabels={include_contact:'Public collaboration email',include_location:'City / location',include_metrics:'Self-reported audience figures',include_rates:'Creator-provided rates'};
function Heading({title,copy,kicker='FREE CREATOR TOOL'}){return <div className="cs-ct-heading"><span className="cs-ct-kicker">{kicker}</span><h1>{title}</h1><p>{copy}</p></div>}
function Feedback({error,notice}){return <>{error&&<p className="cs-ct-error" role="alert">{error}</p>}{notice&&<p className="cs-ct-note" role="status">{notice}</p>}</>}
function copyValue(value,setNotice,setError){setNotice('');setError('');if(!navigator.clipboard?.writeText){setError('Clipboard unavailable. Select the text and copy it manually.');return;}navigator.clipboard.writeText(value).then(()=>setNotice('Copied to clipboard.')).catch(()=>setError('Clipboard unavailable. Select the text and copy it manually.'))}
function PublicMeta({title,description,noindex=false}){
  useEffect(()=>{const old=document.title,meta=document.querySelector('meta[name="description"]'),oldDescription=meta?.getAttribute('content');
    document.title=title;
    if(meta&&description)meta.setAttribute('content',description);
    let robots=null;
    if(noindex){robots=document.createElement('meta');robots.name='robots';robots.content='noindex, nofollow';document.head.appendChild(robots);}
    window.scrollTo(0,0);
    return()=>{document.title=old;if(meta&&oldDescription!==null)meta.setAttribute('content',oldDescription);robots?.remove()};
  },[title,description,noindex]);
  return null;
}
export default function CreatorTools({me,request,savedBrands=[]}){
  return <div className="cs-ct"><Heading title="Creator tools." copy="Free tools to present your work, plan a quote and start a brand conversation." kicker="YOUR CREATOR WORKSPACE"/><nav className="cs-ct-nav" aria-label="Creator tools"><NavLink to={base} end>All tools</NavLink>{tools.map(t=><NavLink key={t.to} to={base+'/'+t.to}>{t.title}</NavLink>)}</nav><Routes>
    <Route index element={<div className="cs-ct-tool-grid">{tools.map(t=><Link className="cs-ct-card cs-ct-tool" key={t.to} to={base+'/'+t.to}><span className="cs-ct-kicker">FREE TOOL</span><h2>{t.title}</h2><p>{t.copy}</p><strong>Open tool <Icon name="arrow" size={16}/></strong></Link>)}</div>}/>
    <Route path="portfolio" element={<PortfolioEditor me={me} request={request}/>}/>
    <Route path="calculator" element={<SponsorshipCalculator embedded/>}/>
    <Route path="pitch" element={<PitchGenerator me={me} savedBrands={savedBrands}/>}/>
    <Route path="*" element={<Link to={base}>Return to creator tools</Link>}/>
  </Routes></div>
}
function portfolioPreview(kit,options){return {...kit,contact_email:options.include_contact?kit.contact_email:'',location:options.include_location?kit.location:'',manual_metrics:options.include_metrics?kit.manual_metrics:[],offerings:kit.offerings.map(o=>({...o,rate:options.include_rates?o.rate:''})),selected_account_ids:[]}}
function PortfolioEditor({me,request}){
  const [data,setData]=useState(null),[kit,setKit]=useState(null),[slug,setSlug]=useState(''),[options,setOptions]=useState(defaultOptions),[consent,setConsent]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true);
  useEffect(()=>{let active=true;Promise.all([request('/me/portfolio'),request('/me/media-kit')]).then(([p,m])=>{if(!active)return;setData(p);setKit(m.draft);setSlug(p.slug||slugify(m.draft?.display_name||me?.profile?.name));setOptions({...defaultOptions,...p.options})}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[request]);
  async function publish(e){e.preventDefault();if(!consent)return;setBusy(true);setError('');setNotice('');try{const result=await request('/me/portfolio','PUT',{slug,...options,confirm_public:true});setData(result);setConsent(false);setNotice('Your portfolio is published. You can now share the link.')}catch(e){setError(e.message)}finally{setBusy(false)}}
  async function unpublish(){if(!window.confirm('Remove your portfolio from public access? Your reserved URL and private media kit will remain.'))return;setBusy(true);setError('');setNotice('');try{await request('/me/portfolio','DELETE');setData(d=>({...d,published:false,portfolio:null}));setConsent(false);setNotice('Portfolio unpublished. Your private draft is unchanged.')}catch(e){setError(e.message)}finally{setBusy(false)}}
  if(loading)return <p role="status">Loading your portfolio…</p>;
  if(!data)return <Feedback error={error}/>;
  if(!kit)return <div className="cs-ct-card"><h2>Create a media kit first</h2><p>Your public portfolio uses a snapshot of your saved media kit. You control exactly what is published.</p><Link className="cs-ct-button primary" to="/dashboard/media-kit">Create free media kit</Link></div>;
  const link=data.slug?window.location.origin+'/creator/'+data.slug:'';
  const preview=portfolioPreview(kit,options);
  return <div className="cs-ct-split"><form className="cs-ct-card cs-ct-form" onSubmit={publish}><h2>Publish your portfolio</h2><p>Only the selected information from your saved media kit will be published. Updates to the private draft will not automatically change the public page.</p>
    {data.published&&<div className="cs-ct-note"><strong>Published</strong><label>Shareable link<input value={link} readOnly onFocus={e=>e.target.select()}/></label><div className="cs-ct-actions"><button type="button" className="cs-ct-button secondary" onClick={()=>copyValue(link,setNotice,setError)}>Copy link</button><Link className="cs-ct-button secondary" to={'/creator/'+data.slug} target="_blank" rel="noreferrer">Open public page</Link></div></div>}
    <label>Choose your URL slug<input value={slug} disabled={Boolean(data.slug)} minLength={3} maxLength={50} pattern="[a-z0-9]+(-[a-z0-9]+)*" required onChange={e=>{setSlug(e.target.value.toLowerCase());setConsent(false)}} placeholder="your-creator-name"/><small>/creator/{slug||'your-name'} · Letters, numbers and hyphens. Your first published URL stays reserved.</small></label>
    <div className="cs-ct-note">Name, bio, niche, language, public links and service names from the saved kit will be public. Connected social account metrics, login identity and tokens are never published.</div>
    <div className="cs-ct-check-list">{Object.entries(optionsLabels).map(([key,label])=><label key={key} className="cs-ct-check"><input type="checkbox" checked={options[key]} onChange={e=>{setOptions(o=>({...o,[key]:e.target.checked}));setConsent(false)}} disabled={key==='include_contact'&&!kit.contact_email}/><span>{label}{key==='include_contact'&&!kit.contact_email?' (add an email to the media kit first)':''}</span></label>)}</div>
    <Link to="/dashboard/media-kit">Edit private media kit</Link>
    <label className="cs-ct-check"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} required/><span>I have reviewed the preview and agree that these details can be seen and shared by anyone with the URL.</span></label>
    <Feedback error={error} notice={notice}/><div className="cs-ct-actions"><button className="cs-ct-button primary" disabled={busy||!consent}>{busy?'Saving…':data.published?'Publish updated snapshot':'Publish portfolio'}</button>{data.published&&<button type="button" className="cs-ct-button secondary" disabled={busy} onClick={unpublish}>Unpublish</button>}</div>
    <small>Unpublishing removes the page from CollabScout; it cannot remove copies previously saved by others.</small>
  </form><aside className="cs-ct-preview"><span className="cs-ct-kicker">PROPOSED PUBLIC PREVIEW</span><KitPreview kit={preview} accounts={[]} publicView/></aside></div>
}
export function PublicPortfolio({api}){
  const {slug}=useParams();const [result,setResult]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(true);
  useEffect(()=>{let active=true;const controller=new AbortController();setLoading(true);setResult(null);setError('');fetch(api+'/public/creators/'+encodeURIComponent(slug),{signal:controller.signal,cache:'no-store'}).then(async r=>{if(!r.ok)throw Error(r.status===404?'This portfolio is unavailable or unpublished.':'Unable to load the portfolio.');return r.json()}).then(p=>{if(active)setResult(p)}).catch(e=>{if(active&&e.name!=='AbortError')setError(e.message)}).finally(()=>{if(active)setLoading(false)});return()=>{active=false;controller.abort()}},[api,slug]);
  const kit=result?{...result.portfolio,selected_account_ids:[]}:null;
  return <div className="cs-ct cs-ct-public cs-ct-portfolio"><PublicMeta title={kit?kit.display_name+' | CollabScout portfolio':'Creator portfolio | CollabScout'} noindex/>
    {loading?<p role="status">Loading creator portfolio…</p>:error?<div className="cs-ct-card"><h1>Portfolio unavailable</h1><p role="alert">{error}</p><Link to="/media-kit-maker" className="cs-ct-button primary">Create your own media kit</Link></div>:kit&&<><div className="cs-ct-public-top"><span className="cs-ct-kicker">CREATOR PORTFOLIO</span><span>Shared by the creator</span></div><KitPreview kit={kit} accounts={[]} publicView/>{kit.contact_email&&<div className="cs-ct-card cs-ct-contact"><div><h2>Interested in a collaboration?</h2><p>Contact the creator directly through their chosen business email.</p></div><a className="cs-ct-button primary" href={'mailto:'+kit.contact_email}>Contact creator</a></div>}<div className="cs-ct-card cs-ct-contact"><div><h2>Build your own creator portfolio.</h2><p>Make a free media kit and publish a shareable link with CollabScout.</p></div><Link className="cs-ct-button primary" to="/media-kit-maker">Create free media kit</Link></div></>}
  </div>
}
const deliverables={Instagram:['Sponsored Reel','Story package','Feed post'],YouTube:['Dedicated video','Video integration','YouTube Short'],Facebook:['Sponsored Reel','Video post','Page post'],UGC:['UGC video','UGC photo package'],Other:['Sponsored content','Custom deliverable']};
export function SponsorshipCalculator({embedded=false}){
  const [platform,setPlatform]=useState('Instagram'),[service,setService]=useState(deliverables.Instagram[0]),[input,setInput]=useState(quoteDefaults),[notice,setNotice]=useState(''),[copyError,setCopyError]=useState('');
  let result=null,error='';try{result=sponsorshipQuote(input)}catch(e){error=e.message}
  const field=(label,key,help='',max=10000000,step='1')=><label>{label}<input type="number" min="0" max={max} step={step} value={input[key]} onChange={e=>{setInput(v=>({...v,[key]:e.target.value}));setNotice('')}}/>{help&&<small>{help}</small>}</label>;
  return <div className={embedded?'cs-ct-calculator':'cs-ct cs-ct-public cs-ct-calculator'}>
    {!embedded&&<><PublicMeta title="Free Influencer Sponsorship Rate Calculator | CollabScout" description="Estimate influencer and UGC collaboration quotes in INR using your own rates, expected views, production costs and usage rights."/><Heading title="Sponsorship rate calculator." copy="Build a transparent price range for your next collaboration — free, without AI."/></>}
    <div className="cs-ct-note"><strong>Illustrative assumptions, not market rates.</strong> The starting values are editable examples, not measured industry averages. Use your own costs, audience data and negotiation targets. All amounts are INR, before any applicable tax.</div>
    <div className="cs-ct-split"><div className="cs-ct-card cs-ct-form"><h2>Build your quote</h2><div className="cs-ct-fields"><label>Platform<select value={platform} onChange={e=>{setPlatform(e.target.value);setService(deliverables[e.target.value][0])}}>{Object.keys(deliverables).map(p=><option key={p}>{p}</option>)}</select></label><label>Deliverable<select value={service} onChange={e=>setService(e.target.value)}>{deliverables[platform].map(d=><option key={d}>{d}</option>)}</select></label>
    {field('Expected average views','views','Per deliverable, not lifetime views',1e10)}{field('Average interactions (optional)','interactions','Likes, comments, shares, etc. per deliverable',1e10)}
    {field('Production / creative fee (₹)','production','Your fixed effort and expenses')}{field('Lower rate / 1,000 views (₹)','lowCPM','Your minimum reach-based assumption',1e7,'0.01')}{field('Upper rate / 1,000 views (₹)','highCPM','Your higher reach-based assumption',1e7,'0.01')}{field('Usage rights fee (₹)','usage','Optional licensing or ad usage fee')}{field('Exclusivity fee (₹)','exclusivity','Optional category exclusivity fee')}</div>
    <button type="button" className="cs-ct-button secondary" onClick={()=>{setInput({...quoteDefaults});setNotice('');setCopyError('')}}>Reset example values</button><Feedback error={error||copyError} notice={notice}/></div>
    <aside className="cs-ct-card cs-ct-quote"><span className="cs-ct-kicker">YOUR INDICATIVE QUOTE</span><h2>{platform} · {service}</h2>{result?<><span className="cs-ct-quote-target">{money(result.target)}</span><small>Midpoint of your estimated range</small><div className="cs-ct-range"><div><small>Lower quote</small><strong>{money(result.low)}</strong></div><div><small>Upper quote</small><strong>{money(result.high)}</strong></div></div><dl className="cs-ct-breakdown"><div><dt>Production</dt><dd>{money(result.production)}</dd></div><div><dt>Reach-based fee</dt><dd>{money(result.reachLow)} – {money(result.reachHigh)}</dd></div><div><dt>Usage rights</dt><dd>{money(result.usage)}</dd></div><div><dt>Exclusivity</dt><dd>{money(result.exclusivity)}</dd></div>{result.engagement!==null&&<div><dt>Interactions per view</dt><dd>{result.engagement.toFixed(2)}%</dd></div>}</dl><p className="cs-ct-help">Formula: fixed production + usage rights + exclusivity + (expected views ÷ 1,000 × your assumed rate). Interactions per view is informational and does not change the quote.</p><div className="cs-ct-actions"><button type="button" className="cs-ct-button secondary" onClick={()=>copyValue(platform+' '+service+': '+money(result.low)+' – '+money(result.high)+'; target '+money(result.target)+' (indicative, before tax)',setNotice,setCopyError)}>Copy estimate</button>{embedded?<Link className="cs-ct-button primary" to={base+'/pitch'} state={{service,platform,quote:money(result.target)}}>Use in a pitch</Link>:<Link className="cs-ct-button primary" to="/register">Create free account</Link>}</div></>:<p>Enter valid values to see your estimate.</p>}</aside></div>
    {!embedded&&<div className="cs-ct-card cs-ct-contact"><div><h2>Present your rates professionally.</h2><p>Try the free media kit maker and save your portfolio with a free account.</p></div><Link className="cs-ct-button primary" to="/media-kit-maker">Free media kit maker</Link></div>}
  </div>
}
function PitchGenerator({me,savedBrands}){
  const loc=useLocation(),fromQuote=loc.state||{};
  const [input,setInput]=useState(()=>({creator:me?.profile?.name||'',brand:'',niche:me?.profile?.niche||'',platform:fromQuote.platform||'Instagram',service:fromQuote.service||'a sponsored reel',format:'email',tone:'professional',fit:'',proof:'',quote:fromQuote.quote||'',portfolio:''}));
  const [notice,setNotice]=useState(''),[copyError,setCopyError]=useState('');
  let draft=null,error='';try{if(input.portfolio&&!safeLink(input.portfolio))throw Error('Enter a valid HTTPS portfolio URL.');draft=buildPitch(input)}catch(e){error=e.message}
  const update=(key,value)=>{setInput(v=>({...v,[key]:value}));setNotice('');setCopyError('')};
  const field=(label,key,max=150,placeholder='')=><label>{label}<input value={input[key]} onChange={e=>update(key,e.target.value)} maxLength={max} placeholder={placeholder}/></label>;
  const text=(label,key,max,placeholder)=><label className="cs-ct-wide">{label}<textarea rows={3} value={input[key]} onChange={e=>update(key,e.target.value)} maxLength={max} placeholder={placeholder}/></label>;
  return <><div className="cs-ct-note">A template-based generator, not an AI service. Add only true claims and review the message before sending. No email, DM or automated outreach is sent by CollabScout.</div><div className="cs-ct-split"><div className="cs-ct-card cs-ct-form"><h2>Personalize your pitch</h2>
    {savedBrands.length>0&&<label>Use a shortlisted brand (optional)<select value="" onChange={e=>{const b=savedBrands.find(x=>String(x.brand_id)===e.target.value);if(b)update('brand',b.name||'')}}><option value="">Select a saved brand</option>{savedBrands.map(b=><option key={b.brand_id} value={b.brand_id}>{b.name}</option>)}</select></label>}
    <div className="cs-ct-fields">{field('Creator name','creator',100)}{field('Brand name','brand',200)}{field('Niche','niche',100)}{field('Platform','platform',80)}{field('Collaboration / deliverable','service',150)}{field('Indicative quote (optional)','quote',100)}
    <label>Message format<select value={input.format} onChange={e=>update('format',e.target.value)}><option value="email">Email proposal</option><option value="dm">Social DM</option><option value="followup">Follow-up email</option></select></label><label>Tone<select value={input.tone} onChange={e=>update('tone',e.target.value)}><option value="professional">Professional</option><option value="friendly">Friendly</option><option value="concise">Concise</option></select></label>
    {text('Why this brand is a good fit (optional)','fit',450,'Mention something specific about the brand or its products.')}{text('Relevant facts / audience proof (optional)','proof',450,'Only enter metrics or past work you can substantiate.')}{field('Public portfolio URL (optional)','portfolio',500,'https://…')}</div>
    <Link to={base+'/portfolio'}>Create or manage your portfolio</Link><Feedback error={copyError||(!draft&&input.brand?error:'')} notice={notice}/></div>
    <aside className="cs-ct-card cs-ct-message"><span className="cs-ct-kicker">GENERATED DRAFT</span><h2>{input.format==='dm'?'Direct message':input.format==='followup'?'Follow-up':'Collaboration email'}</h2>{draft?<>{draft.subject&&<label>Subject<input value={draft.subject} readOnly onFocus={e=>e.target.select()}/></label>}<label>Message<textarea readOnly value={draft.body} rows={16} onFocus={e=>e.target.select()}/></label><div className="cs-ct-actions">{draft.subject&&<button className="cs-ct-button secondary" onClick={()=>copyValue(draft.subject,setNotice,setCopyError)}>Copy subject</button>}<button className="cs-ct-button secondary" onClick={()=>copyValue(draft.body,setNotice,setCopyError)}>Copy message</button><button className="cs-ct-button primary" onClick={()=>copyValue((draft.subject?'Subject: '+draft.subject+'\n\n':'')+draft.body,setNotice,setCopyError)}>Copy full draft</button></div></>:<p className="cs-ct-help">{error||'Enter the creator and brand name to generate a draft.'}</p>}</aside></div></>
}
