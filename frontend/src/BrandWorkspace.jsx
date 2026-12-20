import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Icon } from './Marketing.jsx';
import './brand-workspace.css';
import {brandMatch,rankBrands} from './brandMatchModel.js';
import './growth-tools.css';

export const stages = [
  ['saved', 'Saved'],
  ['contacted', 'Contacted'],
  ['replied', 'Replied'],
  ['negotiating', 'Negotiating'],
  ['won', 'Won'],
  ['lost', 'Lost'],
];

function safeHttps(value) {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : null; } catch { return null; }
}

export function BrandMark({ brand }) {
  const [failed, setFailed] = useState(false);
  const website = safeHttps(brand.website);
  const favicon = website ? `${new URL(website).origin}/favicon.ico` : null;
  return <span className="brand-mark">{favicon && !failed ? <img src={favicon} alt="" onError={() => setFailed(true)}/> : <span>{brand.name?.[0]?.toUpperCase() || 'B'}</span>}</span>;
}

export function BrandLinks({ brand }) {
  const website = safeHttps(brand.website);
  const source = !brand.locked && safeHttps(brand.source);
  return <div className="brand-links">{website && <a href={website} target="_blank" rel="noreferrer">Website <Icon name="external" size={14}/></a>}{source && <a href={source} target="_blank" rel="noreferrer">Contact source <Icon name="external" size={14}/></a>}</div>;
}

export function ContactDetails({ brand }) {
  if (brand.locked) return <div className="brand-locked"><Icon name="lock" size={15}/> Contact details stay hidden until you unlock them.</div>;
  return <div className="brand-contact-details">{brand.email && <a href={`mailto:${brand.email}`}><Icon name="mail" size={15}/>{brand.email}</a>}{brand.phone && <a href={`tel:${brand.phone}`}>{brand.phone}</a>}</div>;
}

function MatchReasons({brand,profile}){
  const match=brandMatch(brand,profile);
  if(match.score===null)return null;
  return <div className="cs-growth-match"><div className="cs-growth-match-top"><strong>{match.score}/100 relevance</strong><small>Rule-based, not a sponsorship probability</small></div><div className="cs-growth-match-track" role="meter" aria-label="Brand relevance score" aria-valuemin={0} aria-valuemax={100} aria-valuenow={match.score}><span style={{width:match.score+'%'}}/></div><div className="brand-reasons">{match.reasons.map(r=><span key={r.label}><Icon name="check" size={13}/>{r.label} · +{r.points}</span>)}</div></div>;
}

function BrandCard({ brand, profile, saved, onSave, onUnlock, busy }) {
  const sourced = brand.sourced_at ? new Date(brand.sourced_at).toLocaleDateString() : null;
  return <article className="brand-result-card">
    <div className="brand-result-top"><BrandMark brand={brand}/><div className="brand-result-identity"><h3>{brand.name}</h3><span>{[brand.city, brand.country].filter(Boolean).join(', ') || 'Location unavailable'}</span></div><span className={brand.locked ? 'brand-lock-tag' : 'brand-lock-tag open'}>{brand.locked ? 'Contact locked' : 'Contact unlocked'}</span></div>
    <MatchReasons brand={brand} profile={profile}/>
    <div className="brand-result-meta"><span>{brand.niche || 'Business'}</span><span>{(brand.contact_types || []).map(type => type === 'email' ? 'Email' : 'Phone').join(' + ') || 'Contact available'}</span></div>
    <ContactDetails brand={brand}/>
    <div className="brand-source-meta">Source: {brand.source_host || 'Public listing'} · {sourced ? `added ${sourced}` : 'date unavailable'}</div>
    <BrandLinks brand={brand}/>
    <div className="brand-result-actions"><button type="button" className="work-button outline" disabled={Boolean(busy) || saved} onClick={() => onSave?.(brand.brand_id)}>{saved ? 'Saved to shortlist' : 'Save brand'}</button>{brand.locked && <button type="button" className="work-button primary" disabled={Boolean(busy)} onClick={() => onUnlock?.(brand.brand_id)}>Unlock contact <Icon name="arrow" size={15}/></button>}</div>
  </article>;
}

export function ResultList({ search, profile, savedBrands = [], onSave, onUnlock, busy }) {
  const [saving, setSaving] = useState(null);
  const [error, setError] = useState('');
  const [sort, setSort] = useState('recommended');
  if (!search) return null;
  const saved = new Set(savedBrands.map(item => item.brand_id));
  const results=sort==='score'?rankBrands(search.results,profile):search.results;
  async function save(brandId) { setSaving(brandId); setError(''); try { await onSave(brandId); } catch (e) { setError(e.message); } finally { setSaving(null); } }
  return <section className="work-card work-results"><div className="work-card-heading"><div><span className="work-eyebrow">SEARCH RESULTS</span><h2>{search.niche}</h2><p>{search.id ? `${new Date(search.created_at).toLocaleDateString()} · ` : ''}{search.results.length} {search.results.length === 1 ? 'brand' : 'brands'}</p></div><Link className="brand-view-shortlist" to="/dashboard/saved">View shortlist <Icon name="arrow" size={15}/></Link></div>{error && <p className="brand-inline-error" role="alert">{error}</p>}{search.results.length ? <><div className="cs-growth-sort"><label>Sort results<select value={sort} onChange={e=>setSort(e.target.value)}><option value="recommended">Discovery order</option><option value="score">Highest relevance</option></select></label><small>Score uses niche, geography, public contact, website and recency. A listing is not proof of an active sponsorship.</small></div><div className="brand-result-grid">{results.map(brand => <BrandCard key={brand.brand_id} brand={brand} profile={profile} saved={saved.has(brand.brand_id)} onSave={save} onUnlock={onUnlock} busy={busy || saving === brand.brand_id}/>)}</div></> : <div className="work-empty"><h3>No brands found this time</h3><p>{search.message || 'Try another region. No search credit was used.'}</p></div>}</section>;
}

export function StageSelect({ brand, onChange, disabled }) {
  return <label className="brand-stage-select">Outreach stage<select value={brand.status} disabled={disabled} onChange={event => onChange(brand.brand_id, event.target.value)}>{stages.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>;
}

