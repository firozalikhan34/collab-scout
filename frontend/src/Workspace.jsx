import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { Link, NavLink, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import { Icon, PlatformIcon, plans } from './Marketing.jsx';
import { ResultList } from './BrandWorkspace.jsx';
import { ShortlistPage, PipelinePage } from './BrandJourneyPages.jsx';
import WorkspaceOverview from './WorkspaceOverview.jsx';
import MediaKit from './MediaKit.jsx';
import CreatorTools from './CreatorTools.jsx';
import {Referrals} from './GrowthAccounts.jsx';
import {CampaignBrowser} from './Marketplace.jsx';
import './workspace.css';
import './workspace-polish.css';

const api = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const WorkspaceContext = createContext(null);
const useWorkspace = () => useContext(WorkspaceContext);
const platformNames = ['instagram', 'youtube', 'facebook'];
const limits = { free: 1, starter: 1, growth: 3, professional: 10 };

function WIcon({ name, size = 20 }) {
  const paths = {
    home: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
    user: <><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
    clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    card: <><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/></>,
    chart: <><path d="M3 20V4M3 20h18M7 15l4-4 3 2 5-7"/></>,
    globe: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 5-5 13 0 18M12 3c5 5 5 13 0 18"/></>,
    logout: <><path d="M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M14 8l4 4-4 4M9 12h9"/></>,
    chevron: <path d="m9 6 6 6-6 6"/>,
    refresh: <><path d="M20 11a8 8 0 1 0-2 6M20 4v7h-7"/></>,
    plus: <path d="M12 5v14M5 12h14"/>,
    trash: <><path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6"/></>,
    info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

function Logo() {
  return <Link className="work-logo" to="/dashboard"><span><Icon name="spark" size={20}/></span>collab<b>scout.</b></Link>;
}

function PageHeading({ eyebrow, title, copy, action }) {
  return <div className="work-page-heading"><div><span className="work-eyebrow">{eyebrow}</span><h1>{title}</h1>{copy && <p>{copy}</p>}</div>{action && <div className="work-heading-action">{action}</div>}</div>;
}

function Card({ children, className = '' }) { return <section className={`work-card ${className}`}>{children}</section>; }
function Empty({ icon = 'spark', title, copy, action }) { return <div className="work-empty"><span className="work-empty-icon"><Icon name={icon} size={23}/></span><h3>{title}</h3><p>{copy}</p>{action}</div>; }
function Status({ children, kind = 'info' }) { return children ? <div className={`work-status ${kind}`} role={kind === 'error' ? 'alert' : 'status'}><WIcon name="info" size={18}/><span>{children}</span></div> : null; }

export default function Workspace() {
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [me, setMe] = useState(null);
  const [searches, setSearches] = useState([]);
  const [payments, setPayments] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [savedBrands, setSavedBrands] = useState([]);
  const [socialConfig, setSocialConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState(null);
  const handledReturn = useRef(false);
  const flash = useCallback((message, kind = 'success') => setNotice({ message, kind }), []);
  const request = useCallback(async (path, method = 'GET', body) => {
    const response = await fetch(api + path, { method, headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${sessionStorage.getItem('token')}` }, ...(body !== undefined ? { body: JSON.stringify(body) } : {}) });
    if (response.status === 401) { sessionStorage.removeItem('token'); navigate('/login', { replace: true }); throw Error('Please log in again.'); }
    let data;
    try { data = await response.json(); } catch { throw Error('The server returned an unexpected response.'); }
    if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Please try again.');
    return data;
  }, [navigate]);
  const refreshMe = useCallback(async () => setMe(await request('/me')), [request]);
  const refreshSearches = useCallback(async () => setSearches(await request('/searches')), [request]);
  const refreshPayments = useCallback(async () => setPayments(await request('/payments')), [request]);
  const refreshAccounts = useCallback(async () => setAccounts(await request('/social')), [request]);
  const refreshSavedBrands = useCallback(async () => setSavedBrands(await request('/saved-brands')), [request]);
  const saveBrand = useCallback(async brandId => { await request('/saved-brands', 'POST', { brand_id: brandId }); await refreshSavedBrands(); flash('Brand added to your shortlist.'); }, [request, refreshSavedBrands, flash]);
  const updateBrandStatus = useCallback(async (brandId, status) => { await request(`/saved-brands/${brandId}`, 'PATCH', { status }); await refreshSavedBrands(); flash('Outreach stage updated.'); }, [request, refreshSavedBrands, flash]);
  const removeSavedBrand = useCallback(async brandId => { await request(`/saved-brands/${brandId}`, 'DELETE'); await refreshSavedBrands(); flash('Brand removed from shortlist.'); }, [request, refreshSavedBrands, flash]);
  const unlockSavedBrand = useCallback(async (searchId, brandId) => { await request(`/searches/${searchId}/unlock/${brandId}`, 'POST'); await Promise.all([refreshSearches(), refreshSavedBrands()]); flash('Contact unlocked.'); }, [request, refreshSearches, refreshSavedBrands, flash]);

  useEffect(() => {
    if (!sessionStorage.getItem('token')) { navigate('/login', { replace: true }); return; }
    let active = true;
    Promise.allSettled([request('/me'), request('/searches'), request('/payments'), request('/social'), request('/social/config'), request('/saved-brands')]).then(results => {
      if (!active) return;
      if (results[0].status === 'fulfilled' && results[0].value.account_type === 'brand') { navigate('/brand/dashboard',{replace:true}); return; }
      if (results[0].status === 'fulfilled') setMe(results[0].value);
      if (results[1].status === 'fulfilled') setSearches(results[1].value);
      if (results[2].status === 'fulfilled') setPayments(results[2].value);
      if (results[3].status === 'fulfilled') setAccounts(results[3].value);
      if (results[4].status === 'fulfilled') setSocialConfig(results[4].value);
      if (results[5].status === 'fulfilled') setSavedBrands(results[5].value);
      const failure = results.find(x => x.status === 'rejected');
      if (failure) flash(failure.reason.message, 'error');
      setLoading(false);
    });
    return () => { active = false; };
  }, [navigate, request, flash]);

  useEffect(() => {
    if (loading || handledReturn.current) return;
    const params = new URLSearchParams(location.search);
    const order = params.get('order_id');
    const social = params.get('social');
    const socialDestination = sessionStorage.getItem('socialConnectReturn') === '/dashboard' ? '/dashboard' : '/dashboard/social';
    if (!order && !social) return;
    handledReturn.current = true;
    (async () => {
      try {
        if (order) {
          const result = await request(`/payments/${encodeURIComponent(order)}/verify`, 'POST');
          await Promise.all([refreshMe(), refreshPayments()]);
          flash(result.status === 'paid' ? (result.entitlement_granted===false?'Sandbox payment verified; no paid access activated.':'Your membership is active.') : 'Payment is pending. You can verify it from Billing.', result.status === 'paid' ? 'success' : 'info');
          navigate('/dashboard/billing', { replace: true });
        } else {
          await refreshAccounts();
          sessionStorage.removeItem('socialConnectReturn');
          flash(social === 'updated' ? 'Social accounts connected successfully.' : 'Social authorization failed or no eligible accounts were found.', social === 'updated' ? 'success' : 'error');
          navigate(socialDestination, { replace: true });
        }
      } catch (error) {
        if (social) sessionStorage.removeItem('socialConnectReturn');
        flash(error.message, 'error');
        navigate(order ? '/dashboard/billing' : socialDestination, { replace: true });
      }
    })();
  }, [loading, location.search, request, refreshMe, refreshPayments, refreshAccounts, navigate, flash]);

  const navItems = [
    { to: '/dashboard', label: 'Overview', icon: 'home', end: true },
    { to: '/dashboard/profile', label: 'Creator profile', icon: 'user' },
    { to: '/dashboard/media-kit', label: 'Media kit', icon: 'card' },
    { to: '/dashboard/tools', label: 'Creator tools', icon: 'chart' },
    { to: '/dashboard/referrals', label: 'Refer & earn', icon: 'plus' },
    { to: '/dashboard/discover', label: 'Discover brands', icon: 'search' },
    { to: '/dashboard/campaigns', label: 'Campaign marketplace', icon: 'globe' },
    { to: '/dashboard/saved', label: 'Shortlist', icon: 'plus' },
    { to: '/dashboard/pipeline', label: 'Outreach tracker', icon: 'chart' },
    { to: '/dashboard/social', label: 'Social accounts', icon: 'chart' },
    { to: '/dashboard/history', label: 'Search history', icon: 'clock' },
    { to: '/dashboard/billing', label: 'Billing & plans', icon: 'card' },
  ];
  const titles = { campaigns: 'Campaign marketplace', referrals: 'Refer & earn', tools: 'Creator tools', 'media-kit': 'Media kit', profile: 'Creator profile', discover: 'Discover brands', saved: 'Shortlist', pipeline: 'Outreach tracker', social: 'Social accounts', history: 'Search history', billing: 'Billing & plans' };
  const pageTitle = titles[location.pathname.split('/')[2]] || 'Overview';
  useEffect(() => { document.title = `${pageTitle} | CollabScout`; window.scrollTo(0, 0); }, [pageTitle, location.pathname]);
  const logout = () => { sessionStorage.removeItem('token'); navigate('/login', { replace: true }); };
  const value = { me, setMe, searches, setSearches, payments, setPayments, accounts, setAccounts, savedBrands, socialConfig, request, refreshMe, refreshSearches, refreshPayments, refreshAccounts, refreshSavedBrands, saveBrand, updateBrandStatus, removeSavedBrand, flash };

  return <WorkspaceContext.Provider value={value}><div className="work-app"><aside className={menuOpen ? 'work-sidebar open' : 'work-sidebar'}><div className="work-sidebar-top"><Logo/><button className="work-menu-close" onClick={() => setMenuOpen(false)} aria-label="Close navigation"><Icon name="close" size={22}/></button></div><div className="work-nav-label">WORKSPACE</div><nav className="work-nav" aria-label="Workspace navigation">{navItems.map(item => <NavLink key={item.to} to={item.to} end={item.end} onClick={() => setMenuOpen(false)} className={({ isActive }) => isActive ? 'active' : ''}>{item.icon === 'search' ? <Icon name="search" size={19}/> : <WIcon name={item.icon} size={19}/>}<span>{item.label}</span></NavLink>)}</nav><div className="work-sidebar-bottom"><div className="work-plan-box"><span><Icon name="spark" size={17}/> YOUR PLAN</span><strong>{me?.plan || 'free'}</strong><Link to="/dashboard/billing" onClick={() => setMenuOpen(false)}>Explore plans <Icon name="arrow" size={15}/></Link></div><button className="work-logout" type="button" onClick={logout}><WIcon name="logout" size={18}/> Log out</button><Link className="work-sidebar-legal" to="/legal" onClick={() => setMenuOpen(false)}>Policies & privacy</Link></div></aside>{menuOpen && <button className="work-overlay" onClick={() => setMenuOpen(false)} aria-label="Close navigation"/>}<div className="work-main"><header className="work-topbar"><div className="work-topbar-left"><button className="work-menu-button" onClick={() => setMenuOpen(true)} aria-label="Open navigation"><Icon name="menu" size={23}/></button><span>Workspace</span><WIcon name="chevron" size={15}/><strong>{pageTitle}</strong></div><div className="work-account"><span className="work-account-email">{me?.email || ''}</span><span className="work-avatar">{(me?.profile?.name || me?.email || 'C')[0].toUpperCase()}</span><button className="work-topbar-logout" type="button" onClick={logout} aria-label="Log out"><WIcon name="logout" size={17}/><span>Log out</span></button></div></header><div className="work-content">{me?.email_verification_available&&!me.email_verified&&<div className="work-status info" role="status"><span>Verify your email to secure your account.</span><button className="work-button outline" type="button" onClick={async()=>{try{await request('/auth/resend-verification','POST');flash('Verification email sent.','success')}catch(e){flash(e.message,'error')}}}>Resend email</button></div>}{notice && <div className={`work-toast ${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}><WIcon name="info" size={18}/><span>{notice.message}</span><button onClick={() => setNotice(null)} aria-label="Dismiss message"><Icon name="close" size={17}/></button></div>}{loading ? <div className="work-loading"><span className="work-spinner"/>Loading your workspace…</div> : <Routes><Route index element={<Overview/>}/><Route path="profile" element={<ProfilePage/>}/><Route path="media-kit" element={<MediaKit me={me} accounts={accounts} request={request}/>}/><Route path="tools/*" element={<CreatorTools me={me} request={request} savedBrands={savedBrands}/>}/><Route path="referrals" element={<Referrals me={me} request={request} refreshMe={refreshMe}/>}/><Route path="campaigns" element={<CampaignBrowser api={api} request={request} me={me}/>}/><Route path="discover" element={<DiscoverPage/>}/><Route path="saved" element={<ShortlistPage brands={savedBrands} onRemove={removeSavedBrand} onStatus={updateBrandStatus} onUnlock={unlockSavedBrand}/>}/><Route path="pipeline" element={<PipelinePage brands={savedBrands} onStatus={updateBrandStatus}/>}/><Route path="social" element={<SocialPage/>}/><Route path="history" element={<HistoryPage/>}/><Route path="history/:searchId" element={<HistoryPage/>}/><Route path="billing" element={<BillingPage/>}/><Route path="*" element={<Overview/>}/></Routes>}</div></div></div></WorkspaceContext.Provider>;
}

function OverviewSocial() {
  const { me, accounts, socialConfig, request, flash } = useWorkspace();
  const [busy, setBusy] = useState('');
  const atLimit = accounts.length >= (limits[me?.plan] || 1);
  async function connect(platform) {
    if (!socialConfig?.[platform]?.ready) return;
    setBusy(platform);
    try {
      const data = await request(`/social/${platform}/connect`, 'POST');
      sessionStorage.setItem('socialConnectReturn', '/dashboard');
      window.location.assign(data.url);
    } catch (error) {
      sessionStorage.removeItem('socialConnectReturn');
      flash(error.message, 'error');
      setBusy('');
    }
  }
  return <Card className="work-overview-social"><div className="work-card-heading"><div><span className="work-eyebrow">YOUR PLATFORMS</span><h2>Connect your social accounts</h2><p>Bring your official audience statistics into your workspace.</p></div><Link to="/dashboard/social">View details <Icon name="arrow" size={16}/></Link></div><div className="work-overview-social-grid">{platformNames.map(platform => { const connected = accounts.filter(x => x.platform === platform); const limitReached = !connected.length && atLimit; const setupReady = socialConfig?.[platform]?.ready === true; return <div className={`work-overview-platform ${platform}`} key={platform}><span className="work-platform-icon"><PlatformIcon platform={platform} size={23}/></span><div className="work-overview-platform-copy"><strong>{platform[0].toUpperCase() + platform.slice(1)}</strong><small>{connected.length ? `${connected.length} connected${connected[0].name ? ` · ${connected[0].name}` : ''}` : !setupReady ? 'Connection setup pending' : limitReached ? 'Plan connection limit reached' : 'Not connected yet'}</small></div>{limitReached && setupReady ? <Link className="work-platform-action" to="/dashboard/billing">Upgrade <Icon name="arrow" size={15}/></Link> : <button className="work-platform-action" disabled={Boolean(busy) || !setupReady} onClick={() => connect(platform)}>{busy === platform ? 'Opening...' : !setupReady ? 'Setup required' : connected.length ? 'Reconnect' : 'Connect'} <Icon name="arrow" size={15}/></button>}</div>; })}</div></Card>;
}

function Overview() {
  const { me, searches, accounts, savedBrands } = useWorkspace();
  return <WorkspaceOverview me={me} searches={searches} accounts={accounts} savedBrands={savedBrands} social={<OverviewSocial/>}/>;
}

function ProfilePage() {
  const { me, refreshMe, request, flash } = useWorkspace();
  const [step, setStep] = useState(1);
  const [form, setForm] = useState({ name: '', city: '', country: 'India', language: '', social_links: [''], niche: '' });
  const [suggestions, setSuggestions] = useState([]);
  const [niches, setNiches] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (me?.profile) setForm({ ...me.profile, social_links: me.profile.social_links?.length ? me.profile.social_links : [''] }); }, [me?.profile]);
  const update = (key, value) => setForm(x => ({ ...x, [key]: value }));
  const linkLimit = limits[me?.plan] || 1;
  function next(e) { e.preventDefault(); if (!form.name.trim() || !form.city.trim() || !form.country.trim()) { setError('Enter your name, city, and country to continue.'); return; } setError(''); setStep(2); }
  function setLink(index, value) { update('social_links', form.social_links.map((x, i) => i === index ? value : x)); }
  async function suggest() { setBusy(true); setError(''); try { const data = await request('/niches', 'POST', { name: form.name.trim(), link: form.social_links[0]?.trim() || '' }); setSuggestions(data.suggestions || []); setNiches(data.all || []); if (!form.niche && data.suggestions?.length) update('niche', data.suggestions[0]); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  async function save(e) {
    e.preventDefault(); setError('');
    const links = form.social_links.map(x => x.trim()).filter(Boolean);
    if (!links.length) { setError('Add at least one social profile link.'); return; }
    if (links.length > linkLimit) { setError(`Your plan supports up to ${linkLimit} social ${linkLimit === 1 ? 'link' : 'links'}.`); return; }
    if (links.some(x => { try { const url = new URL(x); return url.protocol !== 'https:' || !url.hostname || Boolean(url.username || url.password); } catch { return true; } })) { setError('Enter valid HTTPS links for your social profiles.'); return; }
    if (!form.niche) { setError('Choose a niche to continue.'); return; }
    setBusy(true);
    try { await request('/me/profile', 'PUT', { name: form.name.trim(), city: form.city.trim(), country: form.country.trim(), language: form.language.trim(), social_links: links, niche: form.niche }); await refreshMe(); flash('Your creator profile has been saved.'); } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  return <><PageHeading eyebrow="YOUR FOUNDATION" title="Creator profile" copy="Help CollabScout understand your content and where you create."/><div className="work-form-layout"><div><Card className="work-profile-card"><div className="work-stepper"><div className={step === 1 ? 'active' : 'complete'}><span>{step === 1 ? '1' : <Icon name="check" size={16}/>}</span><strong>About you</strong></div><i/><div className={step === 2 ? 'active' : ''}><span>2</span><strong>Content & niche</strong></div></div>{step === 1 ? <form onSubmit={next}><div className="work-card-heading"><div><span className="work-eyebrow">STEP 01 OF 02</span><h2>Tell us about yourself</h2><p>These details help locate opportunities near you.</p></div></div><div className="work-field-grid"><label>Creator name <em>*</em><input value={form.name} maxLength="100" onChange={e => update('name', e.target.value)} placeholder="Your name or creator name" required/></label><label>Content language<input value={form.language} maxLength="50" onChange={e => update('language', e.target.value)} placeholder="e.g. English, Hindi"/></label><label>City <em>*</em><input value={form.city} maxLength="100" onChange={e => update('city', e.target.value)} placeholder="Your city" required/></label><label>Country <em>*</em><input value={form.country} maxLength="100" onChange={e => update('country', e.target.value)} placeholder="Your country" required/></label></div><Status kind="error">{error}</Status><div className="work-form-actions"><button className="work-button primary" type="submit">Continue <Icon name="arrow" size={17}/></button></div></form> : <form onSubmit={save}><div className="work-card-heading"><div><span className="work-eyebrow">STEP 02 OF 02</span><h2>Your content & niche</h2><p>Add your social profiles and confirm what you create.</p></div></div><div className="work-link-heading"><label>Social profile links <em>*</em></label><small>{form.social_links.filter(Boolean).length} / {linkLimit} allowed on your plan</small></div>{form.social_links.map((link, index) => <div className="work-link-field" key={index}><input type="url" value={link} onChange={e => setLink(index, e.target.value)} placeholder="https://instagram.com/yourprofile" aria-label={`Social profile link ${index + 1}`}/>{form.social_links.length > 1 && <button type="button" onClick={() => update('social_links', form.social_links.filter((_, i) => i !== index))} aria-label={`Remove social link ${index + 1}`}><WIcon name="trash" size={17}/></button>}</div>)}{form.social_links.length < linkLimit && <button className="work-inline-button" type="button" onClick={() => update('social_links', [...form.social_links, ''])}><WIcon name="plus" size={16}/> Add another link</button>}<div className="work-niche-area"><div className="work-link-heading"><label htmlFor="creator-niche">Confirmed niche <em>*</em></label><button className="work-inline-button" type="button" disabled={busy} onClick={suggest}><Icon name="spark" size={16}/>{busy ? 'Finding niches…' : 'Suggest niches'}</button></div>{suggestions.length > 0 && <div className="work-suggestions" aria-label="Suggested niches">{suggestions.map(n => <button type="button" className={form.niche === n ? 'selected' : ''} key={n} onClick={() => update('niche', n)}>{n}</button>)}</div>}<select id="creator-niche" value={form.niche} onChange={e => update('niche', e.target.value)} required><option value="">{niches.length ? 'Choose your niche' : 'Use “Suggest niches” to load options'}</option>{[...new Set([form.niche, ...niches].filter(Boolean))].map(n => <option key={n} value={n}>{n}</option>)}</select><small>Choose the niche that best represents your content. You make the final choice.</small></div><Status kind="error">{error}</Status><div className="work-form-actions"><button className="work-button outline" type="button" onClick={() => { setError(''); setStep(1); }}>Back</button><button className="work-button primary" type="submit" disabled={busy}>{busy ? 'Saving…' : 'Save profile'} <Icon name="check" size={17}/></button></div></form>}</Card></div><aside className="work-help-card"><span className="work-help-icon"><Icon name="spark" size={22}/></span><h3>Good profiles find better starting points.</h3><p>Your confirmed niche, city, and country guide the brand searches you choose to run.</p><div><strong>Current plan</strong><span className="capitalize">{me?.plan || 'Free'}</span></div><div><strong>Social links allowed</strong><span>{linkLimit}</span></div><Link to="/dashboard/billing">See plan options <Icon name="arrow" size={16}/></Link></aside></div></>;
}

function DiscoverPage() {
  const { me, request, refreshSearches, refreshSavedBrands, savedBrands, saveBrand, flash } = useWorkspace();
  const [region, setRegion] = useState('local');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const worldwideAllowed = !['free', 'starter'].includes(me?.plan);
  async function runSearch(e) { e.preventDefault(); setBusy(true); setError(''); setResult(null); try { const data = await request('/searches', 'POST', { region }); setResult(data); if (data.id) await refreshSearches(); if (data.message) flash(data.message, 'info'); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  async function unlock(brandId) { setBusy(true); setError(''); try { const data = await request(`/searches/${result.id}/unlock/${brandId}`, 'POST'); setResult(data); await Promise.all([refreshSearches(), refreshSavedBrands()]); flash('Contact unlocked.'); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  return <><PageHeading eyebrow="FIND YOUR FIT" title="Discover brands" copy="Choose where to look. Your confirmed niche guides each search." action={<Link className="work-button outline" to="/dashboard/history">Search history <WIcon name="clock" size={17}/></Link>}/><div className="work-discover-steps" aria-label="How brand discovery works"><div><span>01</span><strong>Choose a region</strong><small>Search where your audience is</small></div><div><span>02</span><strong>Save good fits</strong><small>Build a focused shortlist</small></div><div><span>03</span><strong>Start a conversation</strong><small>Unlock contact when ready</small></div></div>{!me?.profile?.niche ? <Empty icon="spark" title="Complete your profile first" copy="Confirm your content niche and location before searching for brands." action={<Link className="work-button primary" to="/dashboard/profile">Complete profile <Icon name="arrow" size={17}/></Link>}/> : <><Card className="work-discovery-form"><div className="work-card-heading"><div><span className="work-eyebrow">NEW SEARCH</span><h2>Where would you like to explore?</h2><p>Searching for <strong>{me.profile.niche}</strong> from {me.profile.city}, {me.profile.country}.</p></div><span className="work-niche-badge"><Icon name="spark" size={16}/>{me.profile.niche}</span></div><form onSubmit={runSearch}><fieldset className="work-region-grid"><legend>Search region</legend>{[['local', 'Local', 'Businesses in your city', 'pin'], ['national', 'National', 'Across your country', 'globe'], ['worldwide', 'Worldwide', 'Explore globally', 'globe']].map(([value, title, copy, icon]) => <label className={region === value ? 'work-region selected' : 'work-region'} key={value}><input type="radio" name="region" value={value} checked={region === value} disabled={value === 'worldwide' && !worldwideAllowed} onChange={() => setRegion(value)}/><span className="work-region-icon">{icon === 'pin' ? <Icon name="pin" size={22}/> : <WIcon name="globe" size={22}/>}</span><strong>{title}</strong><small>{copy}</small>{value === 'worldwide' && !worldwideAllowed && <em>Growth plan or higher</em>}</label>)}</fieldset><Status kind="error">{error}</Status><div className="work-form-actions"><span>Contact credits are used only when you unlock a contact. <Link to="/dashboard/referrals">Earn bonus credits</Link>.</span><button className="work-button primary" disabled={busy}>{busy ? 'Searching…' : 'Find brands'} <Icon name="arrow" size={17}/></button></div></form></Card><ResultList search={result} profile={me?.profile} savedBrands={savedBrands} onSave={saveBrand} onUnlock={unlock} busy={busy}/><p className="work-footnote">Brand suggestions are prospects, not confirmed sponsorship offers. You choose who to contact.</p></>}</>;
}

function HistoryPage() {
  const { searches, me, request, refreshSearches, refreshSavedBrands, savedBrands, saveBrand, flash } = useWorkspace();
  const { searchId } = useParams();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const selected = searches.find(x => String(x.id) === searchId);
  async function unlock(brandId) { setBusy(true); setError(''); try { await request(`/searches/${selected.id}/unlock/${brandId}`, 'POST'); await Promise.all([refreshSearches(), refreshSavedBrands()]); flash('Contact unlocked.'); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  return <><PageHeading eyebrow="YOUR ACTIVITY" title="Search history" copy="Revisit the brands and contacts you've discovered." action={<Link className="work-button primary" to="/dashboard/discover">New search <Icon name="arrow" size={17}/></Link>}/>{!searches.length ? <Empty icon="search" title="No searches yet" copy="Your completed searches will appear here." action={<Link className="work-button primary" to="/dashboard/discover">Discover brands <Icon name="arrow" size={17}/></Link>}/> : <div className="work-history-layout"><Card className="work-history-list"><div className="work-card-heading"><h2>Past searches</h2><span>{searches.length} total</span></div>{searches.map(x => <button className={String(x.id) === searchId ? 'work-history-row active' : 'work-history-row'} key={x.id} onClick={() => navigate(`/dashboard/history/${x.id}`)}><span className="work-recent-icon"><Icon name="search" size={18}/></span><span><strong>{x.niche}</strong><small>{new Date(x.created_at).toLocaleDateString()} · {x.results.length} results</small></span><WIcon name="chevron" size={17}/></button>)}</Card><div>{selected ? <><Status kind="error">{error}</Status><ResultList search={selected} profile={me?.profile} savedBrands={savedBrands} onSave={saveBrand} onUnlock={unlock} busy={busy}/></> : <Card><Empty icon="search" title="Select a search" copy="Choose a past search to see its brand results and contact sources."/></Card>}</div></div>}</>;
}

function GrowthChart({ account }) {
  const { request } = useWorkspace();
  const [rows, setRows] = useState([]), [metric, setMetric] = useState(account.platform === 'youtube' ? 'subscribers' : 'followers'), [error, setError] = useState('');
  useEffect(() => { let active = true; request(`/social/${account.id}/history`).then(x => { if (active) setRows(x); }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, [account.id, account.synced_at, request]);
  const points = rows.filter(x => x[metric] != null);
  const values = points.map(x => Number(x[metric]));
  const lo = Math.min(...values), hi = Math.max(...values);
  const coords = values.map((v, i) => [12 + i * 276 / Math.max(1, values.length - 1), 108 - (v - lo) * 96 / Math.max(1, hi - lo)]);
  return <div className="work-chart"><div className="work-chart-head"><strong>Growth trend</strong><select aria-label="Growth metric" value={metric} onChange={e => setMetric(e.target.value)}><option value={account.platform === 'youtube' ? 'subscribers' : 'followers'}>{account.platform === 'youtube' ? 'Subscribers' : 'Followers'}</option><option value="views">Views</option></select></div>{points.length < 2 ? <p>Two daily snapshots are needed to show a trend.</p> : <><svg viewBox="0 0 300 120" width="100%" role="img" aria-label={`${metric} trend from ${points[0].day} to ${points.at(-1).day}`}><polyline points={coords.map(p => p.join(',')).join(' ')} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>{coords.map(([x, y], i) => <circle key={i} cx={x} cy={y} r="3.5" fill="currentColor"><title>{points[i].day}: {values[i].toLocaleString()}</title></circle>)}</svg><div className="work-chart-foot"><span>{points[0].day} – {points.at(-1).day}</span><strong>{values.at(-1) - values[0] >= 0 ? '+' : ''}{(values.at(-1) - values[0]).toLocaleString()}</strong></div></>}{error && <Status kind="error">{error}</Status>}</div>;
}

function SocialPage() {
  const { me, accounts, socialConfig, request, refreshAccounts, flash } = useWorkspace();
  const [busy, setBusy] = useState('');
  const atLimit = accounts.length >= (limits[me?.plan] || 1);
  async function connect(platform) { if (!socialConfig?.[platform]?.ready) return; setBusy(platform); try { const data = await request(`/social/${platform}/connect`, 'POST'); sessionStorage.setItem('socialConnectReturn', '/dashboard/social'); window.location.assign(data.url); } catch (e) { sessionStorage.removeItem('socialConnectReturn'); flash(e.message, 'error'); setBusy(''); } }
  async function refresh(id) { setBusy(`refresh-${id}`); try { await request(`/social/${id}/refresh`, 'POST'); await refreshAccounts(); flash('Statistics refreshed.'); } catch (e) { flash(e.message, 'error'); } finally { setBusy(''); } }
  async function disconnect(id, name) { if (!window.confirm(`Disconnect ${name}? Its statistics and growth history will be removed.`)) return; setBusy(`disconnect-${id}`); try { await request(`/social/${id}`, 'DELETE'); await refreshAccounts(); flash('Account disconnected.'); } catch (e) { flash(e.message, 'error'); } finally { setBusy(''); } }
  const fmt = value => value == null ? 'Unavailable' : Number(value).toLocaleString();
  return <><PageHeading eyebrow="YOUR REACH" title="Social accounts" copy="Connect your platforms and see official audience statistics in one place."/><div className="work-social-grid">{platformNames.map(platform => { const matches = accounts.filter(x => x.platform === platform); const setupReady = socialConfig?.[platform]?.ready === true; return <Card className={`work-social-card ${platform}`} key={platform}><div className="work-social-head"><span className="work-platform-icon"><PlatformIcon platform={platform} size={24}/></span><div><h2>{platform[0].toUpperCase() + platform.slice(1)}</h2><small>{matches.length ? `${matches.length} connected` : 'Not connected'}</small></div></div>{matches.map(account => <div className="work-social-account" key={account.id}><div className="work-account-name">{account.picture ? <img src={account.picture} width="42" height="42" alt="" referrerPolicy="no-referrer"/> : <span className="work-account-placeholder">{account.name?.[0] || 'A'}</span>}<div><strong>{account.name}</strong><small>Last synced {new Date(account.synced_at).toLocaleString()}</small></div></div><div className="work-metric-pair"><div><strong>{fmt(platform === 'youtube' ? account.subscribers : account.followers)}</strong><span>{platform === 'youtube' ? 'Subscribers' : 'Followers'}</span></div><div><strong>{fmt(account.views)}</strong><span>Views ({account.views_period})</span></div></div>{account.sync_error && <Status kind="error">{account.sync_error}</Status>}<GrowthChart account={account}/><div className="work-social-actions"><button disabled={Boolean(busy)} onClick={() => refresh(account.id)}><WIcon name="refresh" size={15}/> Refresh</button><button disabled={Boolean(busy)} onClick={() => disconnect(account.id, account.name)}><WIcon name="trash" size={15}/> Disconnect</button></div></div>)}{!matches.length && <p>{setupReady ? `Connect your ${platform} account to view official statistics and growth over time.` : 'This connection is being set up.'}</p>}{!matches.length && atLimit && setupReady ? <Link className="work-button outline work-connect" to="/dashboard/billing">Upgrade to connect more <Icon name="arrow" size={16}/></Link> : <button className="work-button outline work-connect" disabled={Boolean(busy) || !setupReady} onClick={() => connect(platform)}>{!setupReady ? 'Setup required' : matches.length ? 'Reconnect account' : 'Connect account'} <Icon name="arrow" size={16}/></button>}</Card>; })}</div><p className="work-footnote">Statistics refresh daily when the sync job is enabled. Historical growth begins after connection.</p></>;
}

function BillingPage() {
  const { me, payments, request, refreshPayments, refreshMe, flash } = useWorkspace();
  const [selected, setSelected] = useState('growth');
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function checkout(e) { e.preventDefault(); setError(''); if (!/^[6-9][0-9]{9}$/.test(phone.trim())) { setError('Enter a valid 10-digit Indian mobile number.'); return; } setBusy(true); try { const data = await request('/payments/checkout', 'POST', { plan: selected, phone: phone.trim() }); if (!window.Cashfree) throw Error('Cashfree checkout is unavailable.'); await window.Cashfree({ mode: data.mode }).checkout({ paymentSessionId: data.payment_session_id, redirectTarget: '_self' }); } catch (e) { setError(e.message); setBusy(false); } }
  async function verify(id) { setBusy(true); try { const data = await request(`/payments/${id}/verify`, 'POST'); await Promise.all([refreshPayments(), refreshMe()]); flash(data.status === 'paid' ? (data.entitlement_granted===false?'Sandbox payment verified; no paid access activated.':'Your membership is active.') : 'Payment is still pending.', data.status === 'paid' ? 'success' : 'info'); } catch (e) { flash(e.message, 'error'); } finally { setBusy(false); } }
  return <><PageHeading eyebrow="YOUR MEMBERSHIP" title="Billing & plans" copy="Choose a plan that matches how often you want to discover."/><div className="work-current-plan"><span className="work-current-icon"><Icon name="spark" size={23}/></span><div><small>CURRENT PLAN</small><strong className="capitalize">{me?.plan || 'Free'}</strong></div><span>{me?.plan === 'free' ? 'Free accounts include 2 contacts and 1 search.' : 'Manage your plan and review past payments here.'}</span></div><div className="work-plan-grid">{plans.map(plan => <button type="button" className={`work-plan-card ${selected === plan.name.toLowerCase() ? 'selected' : ''}`} key={plan.name} onClick={() => setSelected(plan.name.toLowerCase())} aria-pressed={selected === plan.name.toLowerCase()}><span className="work-plan-radio"/><strong>{plan.name}</strong><span className="work-plan-price">₹{plan.price}<small>/30 days</small></span><span>{plan.searches} searches · {plan.contacts} contacts</span><span>{plan.name === 'Starter' ? 'Local & national discovery' : 'Local, national & worldwide discovery'}</span></button>)}</div><div className="work-billing-grid"><Card className="work-checkout-card"><div className="work-card-heading"><div><span className="work-eyebrow">CHECKOUT DETAILS</span><h2>Continue with {plans.find(x => x.name.toLowerCase() === selected)?.name}</h2><p>You'll complete payment in Cashfree's secure checkout.</p></div></div><form onSubmit={checkout}><label>Indian mobile number <em>*</em><input type="tel" inputMode="numeric" autoComplete="tel" pattern="[6-9][0-9]{9}" maxLength="10" value={phone} onChange={e => setPhone(e.target.value)} placeholder="10-digit mobile number" required/></label><Status kind="error">{error}</Status><button className="work-button primary" disabled={busy}>{busy ? 'Opening checkout…' : 'Continue to checkout'} <Icon name="arrow" size={17}/></button></form><p className="work-checkout-legal">One-time 30-day access. Review our <Link to="/terms">Terms</Link> and <Link to="/refund-policy">Refund & Cancellation Policy</Link> before paying.</p></Card><Card className="work-payment-history"><div className="work-card-heading"><div><span className="work-eyebrow">ACCOUNT ACTIVITY</span><h2>Payment history</h2></div></div>{payments.length ? payments.map(payment => <div className="work-payment-row" key={payment.id}><div><strong className="capitalize">{payment.plan}</strong><small>{payment.id}{payment.mode==='sandbox'?' · Sandbox':''}</small></div><strong>₹{payment.amount}</strong><span className={`work-payment-status ${payment.status}`}>{payment.status}</span>{payment.status !== 'paid' && <button disabled={busy} onClick={() => verify(payment.id)}>Verify</button>}</div>) : <Empty icon="spark" title="No payments yet" copy="Your payment history will appear here after checkout."/>}</Card></div></>;
}
