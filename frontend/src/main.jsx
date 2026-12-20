import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import {BrowserRouter,Routes,Route,Link,Navigate,useNavigate,useLocation} from 'react-router-dom';
import './style.css';
import './design.css';
import {Header,Footer,Home,HowItWorks,Creators,Pricing,About} from './Marketing.jsx';
import {LegalIndex,LegalPage,legalPages} from './LegalPages.jsx';
import Workspace from './Workspace.jsx';
import MediaKit from './MediaKit.jsx';
import {PublicPortfolio,SponsorshipCalculator} from './CreatorTools.jsx';
import AdminTools from './AdminTools.jsx';
import {BrandWorkspace,BrandAccountsAdmin} from './GrowthAccounts.jsx';
import {CampaignBrowser,CampaignAdmin} from './Marketplace.jsx';
import ApiBudgetAdmin from './ApiBudgetAdmin.jsx';
import {FreeToolsIndex,EngagementTool,UgcTool,PublicPitchTool} from './FreeTools.jsx';
const api=import.meta.env.VITE_API_URL||'http://localhost:8000';
function App(){return <BrowserRouter><AppContent/></BrowserRouter>}
function AppContent(){const location=useLocation();const dashboard=location.pathname.startsWith('/dashboard');return <>{!dashboard&&<Header/>}<main className={dashboard?'dashboard-host':undefined}><Routes><Route path="/" element={<Home/>}/><Route path="/how-it-works" element={<HowItWorks/>}/><Route path="/creators" element={<Creators/>}/><Route path="/media-kit-maker" element={<MediaKit guest/>}/><Route path="/sponsorship-calculator" element={<SponsorshipCalculator/>}/><Route path="/campaigns" element={<CampaignBrowser api={api} guest/>}/><Route path="/tools" element={<FreeToolsIndex/>}/><Route path="/tools/engagement-calculator" element={<EngagementTool/>}/><Route path="/tools/ugc-rate-calculator" element={<UgcTool/>}/><Route path="/tools/sponsorship-email-generator" element={<PublicPitchTool/>}/><Route path="/creator/:slug" element={<PublicPortfolio api={api}/>}/><Route path="/pricing" element={<Pricing/>}/><Route path="/about" element={<About/>}/><Route path="/legal" element={<LegalIndex/>}/>{legalPages.map(page=><Route key={page.path} path={page.path} element={<LegalPage path={page.path}/>}/>)}<Route path="/register" element={<Auth/>}/><Route path="/login" element={<Auth login/>}/><Route path="/dashboard/*" element={<Workspace/>}/><Route path="/brand/dashboard" element={<BrandWorkspace api={api}/>}/><Route path="/forgot-password" element={<EmailFlow mode="forgot"/>}/><Route path="/reset-password" element={<EmailFlow mode="reset"/>}/><Route path="/verify-email" element={<EmailFlow mode="verify"/>}/><Route path="/admin" element={<Admin/>}/></Routes></main>{!dashboard&&<Footer/>}</>}
function authOptions(search){
  const p=new URLSearchParams(search);
  const type=p.get('type')==='brand'?'brand':'creator';
  const ref=type==='creator'?(p.get('ref')||'').trim().slice(0,32):'';
  const next=type==='creator'&&['media-kit','campaigns'].includes(p.get('next'))?p.get('next'):'';
  const q=new URLSearchParams();
  if(type==='brand')q.set('type','brand');
  if(ref)q.set('ref',ref);
  if(next)q.set('next',next);
  return {type,ref,next,suffix:q.size?'?'+q.toString():''};
}
function authDestination(result,next){return result.account_type==='brand'?'/brand/dashboard':next==='media-kit'?'/dashboard/media-kit':next==='campaigns'?'/dashboard/campaigns':'/dashboard'}
function Auth({login=false}){
  const nav=useNavigate(),location=useLocation(),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const options=authOptions(location.search),isBrand=options.type==='brand';
  async function submit(e){e.preventDefault();setError('');setBusy(true);
    const data=Object.fromEntries(new FormData(e.target));
    if(!login){data.account_type=options.type;data.referral_code=options.ref;}
    try{const r=await fetch(api+'/auth/'+(login?'login':'register'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:'Check your details');sessionStorage.setItem('token',j.access_token);nav(authDestination(j,options.next));}catch(e){setError(e.message)}finally{setBusy(false)}
  }
  const creatorHref=(login?'/login':'/register')+(options.type==='creator'?options.suffix:'');
  return <section className="form"><h1>{login?'Welcome back':isBrand?'Register your brand':'Create your account'}</h1><div className="cs-growth-auth-switch" aria-label="Account type"><Link to={creatorHref} aria-current={!isBrand}>Creator</Link><Link to={(login?'/login':'/register')+'?type=brand'} aria-current={isBrand}>Brand / business</Link></div>
  {!login&&isBrand&&<p>Register your business for free. Complete your profile and submit it for review.</p>}{!login&&options.ref&&<p>Creator invitation applied. Complete your verified profile to qualify for referral credits, subject to the invite cap.</p>}
  <form onSubmit={submit}><label>Email<input name="email" type="email" required/></label><label>Password<input name="password" type="password" minLength="8" maxLength="128" required/></label><button className="btn" disabled={busy}>{login?'Log in':isBrand?'Register brand free':'Register free'}</button><p role="alert">{error}</p></form>
  <GoogleButton options={options} login={login}/><p className="auth-legal">Read our <Link to="/terms">Terms & Conditions</Link> and <Link to="/privacy">Privacy Policy</Link>.</p>{login&&<p><Link to="/forgot-password">Forgot password?</Link></p>}<Link to={(login?'/register':'/login')+options.suffix}>{login?'Create account':'Already registered? Log in'}</Link></section>
}

function EmailFlow({mode}){const [msg,setMsg]=useState(''),[busy,setBusy]=useState(false);async function submit(e){e.preventDefault();setBusy(true);try{const body=Object.fromEntries(new FormData(e.target));if(mode!=='forgot')body.token=location.hash.slice(1);const r=await fetch(api+'/auth/'+mode,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:'Request failed');setMsg(j.status);if(mode!=='forgot')window.history.replaceState(null,'',location.pathname)}catch(e){setMsg(e.message)}finally{setBusy(false)}}return <section className="form"><h1>{mode==='forgot'?'Forgot password':mode==='reset'?'Reset password':'Verify email'}</h1><form onSubmit={submit}>{mode==='forgot'&&<label>Email<input name="email" type="email" required/></label>}{mode==='reset'&&<label>New password<input name="password" type="password" minLength="8" required/></label>}<button className="btn" disabled={busy}>Continue</button></form><p role="status">{msg}</p><Link to="/login">Log in</Link></section>}
function GoogleButton({options,login=false}){
  const ref=React.useRef(null),nav=useNavigate(),[error,setError]=useState('');
  const {type,ref:referralCode,next}=options;
  React.useEffect(()=>{const client=import.meta.env.VITE_GOOGLE_CLIENT_ID;if(!client)return;let active=true;function init(){if(!active||!window.google?.accounts?.id||!ref.current)return;window.google.accounts.id.initialize({client_id:client,callback:async response=>{if(!active)return;try{const r=await fetch(api+'/auth/google',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({credential:response.credential,account_type:type,referral_code:referralCode})});const j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:'Google login failed');sessionStorage.setItem('token',j.access_token);nav(authDestination(j,next))}catch(e){if(active)setError(e.message)}}});ref.current.replaceChildren();window.google.accounts.id.renderButton(ref.current,{theme:'outline',size:'large'})}if(window.google?.accounts?.id)init();else{let script=document.querySelector('script[data-google]');if(!script){script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.async=true;script.dataset.google='1';document.head.appendChild(script)}script.addEventListener('load',init,{once:true});script.addEventListener('error',()=>{if(active)setError('Google login unavailable')},{once:true})}return()=>{active=false}},[type,referralCode,next,nav]);return <div><div ref={ref}/><p role="alert">{error}</p></div>
}

function Admin(){const [data,setData]=useState(null),[error,setError]=useState(''),[rows,setRows]=useState([]),[tab,setTab]=useState('users'),[offset,setOffset]=useState(0);React.useEffect(()=>{fetch(api+'/admin/'+tab+'?offset='+offset,{headers:{Authorization:'Bearer '+sessionStorage.getItem('token')}}).then(async r=>{if(!r.ok)throw Error('Unable to load records');return r.json()}).then(setRows).catch(e=>setError(e.message))},[tab,offset]);React.useEffect(()=>{fetch(api+'/admin/overview',{headers:{Authorization:'Bearer '+sessionStorage.getItem('token')}}).then(async r=>{if(!r.ok)throw Error('Administrator access required');return r.json()}).then(setData).catch(e=>setError(e.message))},[]);return <section><small>ADMINISTRATION</small><h1>Platform overview</h1><p role="alert">{error}</p>{data&&<><AdminTools api={api} onBrandSaved={()=>{fetch(api+'/admin/brands?offset=0',{headers:{Authorization:'Bearer '+sessionStorage.getItem('token')}}).then(r=>r.ok?r.json():[]).then(v=>{setTab('brands');setOffset(0);setRows(v)}).catch(e=>setError(e.message))}}/><div className="grid">{Object.entries(data).filter(([k])=>k!=='recent_payments').map(([k,v])=><article key={k}><small>{k.replaceAll('_',' ')}</small><h2>{v}</h2></article>)}</div><BrandAccountsAdmin api={api}/><CampaignAdmin api={api}/><ApiBudgetAdmin api={api}/><h2>Platform records</h2>{["users","brands","searches"].map(t=><button key={t} onClick={()=>{setTab(t);setOffset(0)}}>{t}</button>)}<div style={{overflowX:"auto"}}><table><thead><tr>{Object.keys(rows[0]||{}).map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>{rows.map(r=><tr key={r.id}>{Object.values(r).map((v,i)=><td key={i}>{String(v??"")}</td>)}</tr>)}</tbody></table></div><button disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-50))}>Previous</button><button disabled={rows.length<50} onClick={()=>setOffset(offset+50)}>Next</button><h2>Recent payments</h2>{data.recent_payments.map(p=><article key={p.id}>{p.id} · {p.plan} · ₹{p.amount} · {p.status}</article>)}</>}</section>}
createRoot(document.getElementById('root')).render(<App/>);
