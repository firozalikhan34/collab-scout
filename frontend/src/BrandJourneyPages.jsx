import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Icon } from './Marketing.jsx';
import { stages, BrandMark, BrandLinks, ContactDetails, StageSelect } from './BrandWorkspace.jsx';

const filters = [
  ['all', 'All brands'],
  ['saved', 'To contact'],
  ['active', 'In progress'],
  ['closed', 'Completed'],
];

function PageIntro({ eyebrow, title, description, action, to }) {
  return <div className="work-page-heading brand-page-intro"><div><span className="work-eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div><Link className="work-button outline" to={to}>{action}<Icon name="arrow" size={16}/></Link></div>;
}

function EmptyJourney({ title, copy }) {
  return <section className="work-card brand-journey-empty"><span className="brand-empty-symbol"><Icon name="spark" size={27}/></span><h2>{title}</h2><p>{copy}</p><Link className="work-button primary" to="/dashboard/discover">Discover brands <Icon name="arrow" size={16}/></Link></section>;
}

export function ShortlistPage({ brands, onRemove, onStatus, onUnlock }) {
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('all');
  const [query, setQuery] = useState('');
  const active = brands.filter(brand => !['saved', 'won', 'lost'].includes(brand.status)).length;
  const unlocked = brands.filter(brand => !brand.locked).length;
  const visible = brands.filter(brand => {
    const byStage = filter === 'all' || (filter === 'active' ? !['saved', 'won', 'lost'].includes(brand.status) : filter === 'closed' ? ['won', 'lost'].includes(brand.status) : brand.status === 'saved');
    const byQuery = `${brand.name} ${brand.niche || ''} ${brand.city || ''} ${brand.country || ''}`.toLowerCase().includes(query.trim().toLowerCase());
    return byStage && byQuery;
  });
  async function run(brandId, action) {
    setBusy(brandId); setError('');
    try { await action(); } catch (e) { setError(e.message); } finally { setBusy(null); }
  }
  return <div className="brand-journey-page">
    <PageIntro eyebrow="YOUR PICKS" title="Brand shortlist" description="Keep the best fits in one place, then move each conversation forward." action="View outreach tracker" to="/dashboard/pipeline"/>
    <div className="brand-summary" aria-label="Shortlist summary"><div><span>Saved brands</span><strong>{brands.length}</strong></div><div><span>Contacts unlocked</span><strong>{unlocked}</strong></div><div><span>In progress</span><strong>{active}</strong></div></div>
    {error && <p className="brand-inline-error" role="alert">{error}</p>}
    {!brands.length ? <EmptyJourney title="Start with a brand you believe in" copy="Explore prospects, save promising fits, and return here whenever you are ready to reach out."/> : <>
      <div className="brand-shortlist-toolbar"><div className="brand-filter-tabs" role="group" aria-label="Filter shortlist">{filters.map(([value, label]) => <button type="button" key={value} className={filter === value ? 'active' : ''} aria-pressed={filter === value} onClick={() => setFilter(value)}>{label}</button>)}</div><label className="brand-search"><Icon name="search" size={16}/><span className="sr-only">Search saved brands</span><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search brands"/></label></div>
      {visible.length ? <div className="brand-shortlist-grid">{visible.map(brand => <article className="work-card brand-shortlist-card" key={brand.brand_id}><div className="brand-result-top"><BrandMark brand={brand}/><div className="brand-result-identity"><h2>{brand.name}</h2><span>{[brand.city, brand.country].filter(Boolean).join(', ') || 'Location unavailable'}</span></div><span className={`brand-stage-pill ${brand.status}`}>{stages.find(([value]) => value === brand.status)?.[1] || 'Saved'}</span></div><div className="brand-result-meta"><span>{brand.niche || 'Business'}</span><span>{brand.locked ? 'Contact locked' : 'Contact unlocked'}</span></div><ContactDetails brand={brand}/><BrandLinks brand={brand}/><div className="brand-shortlist-bottom"><StageSelect brand={brand} disabled={busy === brand.brand_id} onChange={(id, status) => run(id, () => onStatus(id, status))}/><div className="brand-shortlist-actions">{brand.locked && brand.search_id && <button type="button" className="work-button primary" disabled={busy === brand.brand_id} onClick={() => run(brand.brand_id, () => onUnlock(brand.search_id, brand.brand_id))}>Unlock contact</button>}<button type="button" className="work-button outline" disabled={busy === brand.brand_id} onClick={() => { if (window.confirm(`Remove ${brand.name} from your shortlist?`)) run(brand.brand_id, () => onRemove(brand.brand_id)); }}>Remove</button></div></div></article>)}</div> : <div className="work-card brand-filter-empty">No brands match this view. Try another filter or search.</div>}
    </>}
  </div>;
}

export function PipelinePage({ brands, onStatus }) {
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState('');
  const [activeStage, setActiveStage] = useState('saved');
  async function change(brandId, status) {
    setBusy(brandId); setError('');
    try { await onStatus(brandId, status); setActiveStage(status); } catch (e) { setError(e.message); } finally { setBusy(null); }
  }
  return <div className="brand-journey-page">
    <PageIntro eyebrow="YOUR OUTREACH" title="Outreach tracker" description="Follow each brand from your first message to the final outcome. You send messages directly to brands." action="Manage shortlist" to="/dashboard/saved"/>
    {error && <p className="brand-inline-error" role="alert">{error}</p>}
    {!brands.length ? <EmptyJourney title="Your first conversation starts here" copy="Save a brand from Discover, then track your progress through each outreach stage."/> : <>
      <div className="brand-pipeline-intro"><div><strong>{brands.length} {brands.length === 1 ? 'brand' : 'brands'} in your tracker</strong><span>Choose a stage on any card to update its progress.</span></div><Link to="/dashboard/discover">Find more brands <Icon name="arrow" size={16}/></Link></div>
      <div className="brand-stage-tabs" role="group" aria-label="Outreach stages">{stages.map(([value, label]) => <button type="button" key={value} aria-pressed={activeStage === value} className={activeStage === value ? 'active' : ''} onClick={() => setActiveStage(value)}>{label}<span>{brands.filter(brand => brand.status === value).length}</span></button>)}</div>
      <div className="brand-pipeline-board">{stages.map(([value, label]) => { const items = brands.filter(brand => brand.status === value); return <section className={`brand-pipeline-column ${activeStage === value ? 'mobile-active' : ''}`} key={value} aria-label={`${label} brands`}><div className="brand-pipeline-head"><h2>{label}</h2><span>{items.length}</span></div>{items.length ? items.map(brand => <article className="brand-pipeline-item" key={brand.brand_id}><div className="brand-pipeline-identity"><BrandMark brand={brand}/><div><h3>{brand.name}</h3><small>{[brand.city, brand.country].filter(Boolean).join(', ') || brand.niche || 'Business'}</small></div></div><p>{brand.niche || 'Business'}</p><ContactDetails brand={brand}/><BrandLinks brand={brand}/><StageSelect brand={brand} disabled={busy === brand.brand_id} onChange={change}/></article>) : <p className="brand-pipeline-empty">No brands in this stage yet</p>}</section>; })}</div>
    </>}
  </div>;
}
