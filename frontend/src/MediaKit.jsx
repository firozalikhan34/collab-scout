import React,{useEffect,useRef,useState} from 'react';
import {createPortal} from 'react-dom';
import {Link,useNavigate} from 'react-router-dom';
import {Icon} from './Marketing.jsx';
import {MEDIA_KIT_HANDOFF,platforms,periods,blankMetric,blankOffering,safeLink,emptyKit,cleanKit,metricRows,metricNumber} from './mediaKitModel.js';
import './media-kit.css';

const themes=[['classic','Forest / classic'],['editorial','Sand / editorial'],['minimal','Ink / minimal']];
const exampleServices=['Sponsored reel','YouTube integration','Dedicated video','UGC content','Facebook post','Event coverage'];
function dateLabel(value){if(!value)return '';const date=new Date(value);return Number.isNaN(date.getTime())?'':date.toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'});}
export function KitPreview({kit,accounts,publicView=false}){
  const rows=metricRows(kit,accounts);
  const offerings=kit.offerings.filter(x=>x.service.trim());
  const links=kit.social_links.map(safeLink).filter(Boolean);
  return <article className={'cs-mk-sheet cs-mk-theme-'+kit.theme}>
    <div className="cs-mk-cover"><span className="cs-mk-sheet-kicker">CREATOR MEDIA KIT</span><div className="cs-mk-monogram" aria-hidden="true">{(kit.display_name.trim()||'C').slice(0,1).toUpperCase()}</div><h2>{kit.display_name.trim()||'Your creator name'}</h2>{kit.niche&&<p className="cs-mk-niche">{kit.niche}</p>}<p className="cs-mk-meta">{[kit.location,kit.language].filter(Boolean).join(' · ')}</p></div>
    <div className="cs-mk-sheet-body">{kit.bio.trim()&&<section><h3>About me</h3><p className="cs-mk-preline">{kit.bio}</p></section>}
    {!!rows.length&&<section><h3>My audience</h3><div className="cs-mk-stat-grid">{rows.map(row=><div className="cs-mk-stat" key={row.key}><span className="cs-mk-stat-platform">{row.platform}</span>{row.name&&<strong className="cs-mk-account-name">{row.name}</strong>}<div className="cs-mk-stat-pair"><div><strong>{metricNumber(row.audience)}</strong><small>{row.audienceLabel}</small></div><div><strong>{metricNumber(row.views)}</strong><small>Views · {row.viewsPeriod}</small></div></div><p>{row.source}{row.syncedAt&&dateLabel(row.syncedAt)?' · '+dateLabel(row.syncedAt):''}{row.syncError?' · Refresh unavailable':''}</p></div>)}</div></section>}
    {!!offerings.length&&<section><h3>Ways to work together</h3><div className="cs-mk-offers">{offerings.map((o,i)=><div key={i}><strong>{o.service}</strong><span>{o.rate||'On request'}</span></div>)}</div><small>Rates are creator-provided and open to discussion.</small></section>}
    {(kit.contact_email||links.length>0)&&<section><h3>Let’s connect</h3>{kit.contact_email&&<p>{kit.contact_email}</p>}{links.map((url,i)=><p key={i}><a href={url} target="_blank" rel="noreferrer">{url}</a></p>)}</section>}
    {!rows.length&&!kit.bio.trim()&&!offerings.length&&!kit.contact_email&&!links.length&&<p className="cs-mk-placeholder">Add your story, audience and collaboration details to build your media kit.</p>}</div>
    <footer className="cs-mk-sheet-footer">Created with CollabScout <span>{publicView?'Creator-provided public details':'Creator-provided details & selected social snapshots'}</span></footer>
  </article>
}
export default function MediaKit({guest=false,me=null,accounts=[],request}){
  const navigate=useNavigate(),formRef=useRef(null);
  const [kit,setKit]=useState(()=>emptyKit(me?.profile,accounts)),[loading,setLoading]=useState(!guest),[loadFailed,setLoadFailed]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[savedAt,setSavedAt]=useState(null),[importDraft,setImportDraft]=useState(null);
  useEffect(()=>{
    if(!guest)return;
    const prev=document.title,tag=document.querySelector('meta[name="description"]'),desc=tag?.getAttribute('content');
    document.title='Free Creator & Influencer Media Kit Maker | CollabScout';
    if(tag)tag.setAttribute('content','Create a free influencer media kit for Instagram, YouTube or Facebook. Preview your creator portfolio, audience metrics and collaboration rates.');
    window.scrollTo(0,0);
    return()=>{document.title=prev;if(tag&&desc!==null)tag.setAttribute('content',desc);}
  },[guest]);
  useEffect(()=>{
    if(guest||!request)return;
    let active=true;
    request('/me/media-kit').then(data=>{
      if(!active)return;
      let pending=null;
      try{const raw=sessionStorage.getItem(MEDIA_KIT_HANDOFF);if(raw){pending=JSON.parse(raw);sessionStorage.removeItem(MEDIA_KIT_HANDOFF);if(!pending||typeof pending.display_name!=='string'||!Array.isArray(pending.manual_metrics))pending=null;}}catch{}
      if(data.draft){setKit(data.draft);setSavedAt(data.updated_at);if(pending)setImportDraft(pending);}
      else if(pending)setKit({...emptyKit(me?.profile,accounts),...pending,selected_account_ids:accounts.map(x=>x.id).slice(0,10)});
      else setKit(emptyKit(me?.profile,accounts));
    }).catch(e=>{if(active){setError(e.message);setLoadFailed(true)}}).finally(()=>{if(active)setLoading(false)});
    return()=>{active=false};
    // The workspace supplies its initial profile and snapshot list before mounting this route.
  },[guest,request]);
  function update(k,v){setKit(s=>({...s,[k]:v}));setNotice('');}
  function updateRow(field,index,key,value){setKit(s=>({...s,[field]:s[field].map((item,i)=>i===index?{...item,[key]:value}:item)}));setNotice('');}
  function removeRow(field,i){setKit(s=>({...s,[field]:s[field].filter((_,j)=>i!==j)}));setNotice('');}
  function validate(){
    if(!formRef.current?.reportValidity())return null;
    const data=cleanKit(kit,accounts);
    if(!data.display_name){setError('Enter a creator name.');return null;}
    if(data.social_links.some(x=>!safeLink(x))){setError('Use HTTPS for all portfolio and social links.');return null;}
    setError('');return data;
  }
  async function submit(e){
    e.preventDefault();const data=validate();if(!data)return;
    if(guest){
      try{sessionStorage.setItem(MEDIA_KIT_HANDOFF,JSON.stringify(data));}
      catch{setError('Your browser blocked draft transfer. Enable session storage and try again.');return;}
      navigate(sessionStorage.getItem('token')?'/dashboard/media-kit':'/register?next=media-kit');return;
    }
    if(loadFailed)return;
    setBusy(true);
    try{const result=await request('/me/media-kit','PUT',data);setKit(result.draft);setSavedAt(result.updated_at);setNotice('Private media kit saved.');}
    catch(e){setError(e.message)}finally{setBusy(false);}
  }
  function print(){
    if(!validate())return;
    const oldTitle=document.title;
    document.title=(kit.display_name.trim()||'Creator')+' - Media Kit';
    const cleanup=()=>{document.body.classList.remove('cs-mk-printing');document.title=oldTitle;window.removeEventListener('afterprint',cleanup)};
    window.addEventListener('afterprint',cleanup,{once:true});document.body.classList.add('cs-mk-printing');
    try{window.print()}finally{cleanup()}
  }
  async function remove(){
    if(!window.confirm('Delete the saved media kit draft? This does not remove your creator profile.'))return;
    setBusy(true);setError('');
    try{await request('/me/media-kit','DELETE');setKit(emptyKit(me?.profile,accounts));setSavedAt(null);setNotice('Saved draft deleted.');}catch(e){setError(e.message)}finally{setBusy(false);}
  }
  const input=(label,key,max,extra={})=><label>{label}<input value={kit[key]} maxLength={max} onChange={e=>update(key,e.target.value)} {...extra}/></label>;
  if(loading)return <div className="work-loading">Loading your media kit…</div>;
  if(loadFailed)return <section className="work-card"><h2>Media kit unavailable</h2><p role="alert">{error}</p><button className="work-button outline" onClick={()=>window.location.reload()}>Try again</button></section>;
  return <div className={'cs-mk'+(guest?' cs-mk-public':'')}>
    <div className="cs-mk-heading"><div><span className="cs-mk-eyebrow">FREE CREATOR TOOL</span><h1>{guest?'Free media kit maker.':'Your media kit.'}</h1><p>Make your first impression count. Create a professional creator portfolio with your story, audience and collaboration rates.</p></div><span className="cs-mk-free">Free · No AI required</span></div>
    {guest&&<div className="cs-mk-note">Preview without an account. A free CollabScout account is required to save your kit and export it as a PDF. Your draft stays in this browser until you choose to continue.</div>}
    {!guest&&<div className="cs-mk-note">Your draft is private. Only include contact details and statistics you want to share in the exported document. Connected metrics use existing snapshots, not new API requests.</div>}
    {importDraft&&<div className="cs-mk-note"><p>A preview draft is available from the public media kit maker. Loading it replaces your current editor contents but does not overwrite the saved draft until you click Save.</p><button type="button" className="cs-mk-button secondary" onClick={()=>{setKit({...emptyKit(me?.profile,accounts),...importDraft,selected_account_ids:accounts.map(a=>a.id).slice(0,10)});setImportDraft(null)}}>Load preview draft</button> <button type="button" className="cs-mk-button secondary" onClick={()=>setImportDraft(null)}>Discard preview</button></div>}
    <div className="cs-mk-layout"><form className="cs-mk-editor" ref={formRef} onSubmit={submit}>
      <fieldset><legend>01 / Your story</legend><div className="cs-mk-fields">{input('Creator or channel name','display_name',100,{required:true,placeholder:'Your creator name'})}{input('Niche','niche',100,{placeholder:'Travel, fashion, technology…'})}{input('Location','location',200)}{input('Content language','language',100)}<label className="cs-mk-wide">Short bio<textarea value={kit.bio} maxLength={900} rows={4} onChange={e=>update('bio',e.target.value)} placeholder="Tell brands what you create and why your audience follows you."/><small>{kit.bio.length}/900</small></label>{input('Public collaboration email (optional)','contact_email',254,{type:'email',placeholder:'business@example.com'})}<label>Design<select value={kit.theme} onChange={e=>update('theme',e.target.value)}>{themes.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label></div></fieldset>
      <fieldset><legend>02 / Audience &amp; platforms</legend>{!guest&&<><p className="cs-mk-help">Select the connected accounts to include. Unavailable metrics are shown as a dash.</p>{accounts.length?accounts.map(a=><label className="cs-mk-check" key={a.id}><input type="checkbox" checked={kit.selected_account_ids.includes(a.id)} onChange={e=>update('selected_account_ids',e.target.checked?[...kit.selected_account_ids,a.id]:kit.selected_account_ids.filter(i=>i!==a.id))}/><span>{platforms[a.platform]||a.platform} · {a.name||'Connected account'}</span></label>):<p className="cs-mk-help"><Link to="/dashboard/social">Connect a social account</Link> or enter figures manually.</p>}</>}
      <p className="cs-mk-help">Optional manual figures are clearly labelled self-reported, even if you add a connected account too.</p>{kit.manual_metrics.map((row,i)=><div className="cs-mk-repeat" key={i}><div className="cs-mk-repeat-title"><strong>Manual account {i+1}</strong><button type="button" onClick={()=>removeRow('manual_metrics',i)} className="cs-mk-text-button">Remove</button></div><div className="cs-mk-fields"><label>Platform<select value={row.platform} onChange={e=>updateRow('manual_metrics',i,'platform',e.target.value)}>{Object.entries(platforms).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select></label><label>Account name<input value={row.name} maxLength={100} onChange={e=>updateRow('manual_metrics',i,'name',e.target.value)}/></label><label>{row.platform==='youtube'?'Subscribers':'Followers'}<input type="number" min="0" max="10000000000" step="1" value={row.audience??''} onChange={e=>updateRow('manual_metrics',i,'audience',e.target.value===''?null:Number(e.target.value))}/></label><label>Views<input type="number" min="0" max="10000000000" step="1" value={row.views??''} onChange={e=>updateRow('manual_metrics',i,'views',e.target.value===''?null:Number(e.target.value))}/></label><label className="cs-mk-wide">Views period<select value={row.views_period} onChange={e=>updateRow('manual_metrics',i,'views_period',e.target.value)}>{Object.entries(periods).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select></label></div></div>)}
      <button type="button" className="cs-mk-button secondary" disabled={kit.manual_metrics.length>=5} onClick={()=>update('manual_metrics',[...kit.manual_metrics,blankMetric()])}>+ Add manual account</button></fieldset>
      <fieldset><legend>03 / Collaboration services</legend><p className="cs-mk-help">Set your own prices or leave the rate blank for “On request”.</p><datalist id="cs-mk-services">{exampleServices.map(x=><option key={x} value={x}/>)}</datalist>{kit.offerings.map((o,i)=><div className="cs-mk-repeat" key={i}><div className="cs-mk-repeat-title"><strong>Service {i+1}</strong><button type="button" className="cs-mk-text-button" onClick={()=>removeRow('offerings',i)}>Remove</button></div><div className="cs-mk-fields"><label>Service<input list="cs-mk-services" maxLength={100} value={o.service} onChange={e=>updateRow('offerings',i,'service',e.target.value)} placeholder="Sponsored reel"/></label><label>Rate (optional)<input maxLength={80} value={o.rate} onChange={e=>updateRow('offerings',i,'rate',e.target.value)} placeholder="e.g. ₹5,000"/></label></div></div>)}<button type="button" className="cs-mk-button secondary" disabled={kit.offerings.length>=6} onClick={()=>update('offerings',[...kit.offerings,blankOffering()])}>+ Add service</button></fieldset>
      <fieldset><legend>04 / Public links</legend><p className="cs-mk-help">Only links added here will appear in the PDF.</p>{kit.social_links.map((url,i)=><div className="cs-mk-link-row" key={i}><label>Link {i+1}<input type="url" maxLength={500} value={url} onChange={e=>update('social_links',kit.social_links.map((x,j)=>i===j?e.target.value:x))} placeholder="https://…"/></label><button type="button" className="cs-mk-text-button" onClick={()=>removeRow('social_links',i)}>Remove</button></div>)}<button type="button" className="cs-mk-button secondary" disabled={kit.social_links.length>=10} onClick={()=>update('social_links',[...kit.social_links,''])}>+ Add link</button></fieldset>
      {error&&<p className="cs-mk-error" role="alert">{error}</p>}{notice&&<p className="cs-mk-note" role="status">{notice}</p>}
      <div className="cs-mk-actions"><button className="cs-mk-button primary" disabled={busy}>{guest?'Continue with a free account':busy?'Saving…':'Save private draft'}</button>{!guest&&<><button type="button" className="cs-mk-button secondary" onClick={print}>Print / Save as PDF</button><Link className="cs-mk-button secondary" to="/dashboard/tools/portfolio">Publish portfolio</Link></>}</div>
      {!guest&&savedAt&&<div className="cs-mk-saved"><span>Last saved {dateLabel(savedAt)}</span><button type="button" disabled={busy} className="cs-mk-text-button" onClick={remove}>Delete saved draft</button></div>}
      {guest&&<small>Already registered? Continue with a free account, then select Log in.</small>}
    </form><aside className="cs-mk-preview"><div className="cs-mk-preview-heading"><span>LIVE PREVIEW</span><small>Updates as you type</small></div><KitPreview kit={kit} accounts={accounts}/>{!guest&&<p className="cs-mk-help">Choose “Save as PDF” in your browser print dialog. No paid PDF service is used.</p>}</aside></div>
    {!guest&&createPortal(<div className="cs-mk-print-root"><KitPreview kit={kit} accounts={accounts}/></div>,document.body)}
  </div>
}
