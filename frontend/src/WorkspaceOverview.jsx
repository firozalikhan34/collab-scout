import React from 'react';
import { Link } from 'react-router-dom';
import { Icon } from './Marketing.jsx';

const journey = [
  { label: 'Set up your profile', to: '/dashboard/profile' },
  { label: 'Discover brands', to: '/dashboard/discover' },
  { label: 'Build a shortlist', to: '/dashboard/saved' },
  { label: 'Track your outreach', to: '/dashboard/pipeline' },
];

function Metric({ label, value, detail, to, tone }) {
  return <Link className={`work-metric ${tone}`} to={to}><span className="work-metric-label">{label}</span><strong>{value}</strong><span className="work-metric-detail">{detail}<Icon name="arrow" size={15}/></span></Link>;
}

export default function WorkspaceOverview({ me, searches, accounts, savedBrands, social }) {
  const profile = me?.profile;
  const activeOutreach = savedBrands.filter(brand => !['saved', 'lost'].includes(brand.status)).length;
  const completed = [Boolean(profile?.niche), searches.length > 0, savedBrands.length > 0, activeOutreach > 0];
  const completedCount = completed.filter(Boolean).length;
  const nextIndex = completed.findIndex(done => !done);
  const next = nextIndex < 0
    ? { title: 'Keep your momentum going', copy: 'Revisit your pipeline or discover more brands that fit your content.', to: '/dashboard/pipeline', action: 'Open tracker' }
    : [
        { title: 'Make your profile yours', copy: 'Add your niche and location so brand discovery starts in the right place.', to: '/dashboard/profile', action: 'Complete profile' },
        { title: 'Find brands worth meeting', copy: 'Search businesses in your niche and explore their public contact options.', to: '/dashboard/discover', action: 'Discover brands' },
        { title: 'Save the best fits', copy: 'Shortlist promising brands before you spend a contact credit.', to: '/dashboard/discover', action: 'Find brands to save' },
        { title: 'Move a conversation forward', copy: 'Keep your brand outreach organized from first contact to outcome.', to: '/dashboard/pipeline', action: 'Open tracker' },
      ][nextIndex];

  return <div className="work-overview-page">
    <section className="work-hero" aria-labelledby="work-hero-title">
      <div className="work-hero-copy"><span className="work-hero-eyebrow"><span/> CREATOR WORKSPACE</span><h1 id="work-hero-title">Welcome back{profile?.name ? `, ${profile.name.split(' ')[0]}` : ''}<span>.</span></h1><p>Your next brand connection starts with a good fit. Pick up where you left off.</p><div className="work-hero-actions"><Link className="work-button primary" to={next.to}>{next.action} <Icon name="arrow" size={17}/></Link><Link className="work-hero-secondary" to="/dashboard/saved">View shortlist <Icon name="arrow" size={16}/></Link></div></div>
      <div className="work-journey"><div className="work-journey-head"><span>YOUR CREATOR JOURNEY</span><strong>{completedCount} of 4 steps</strong></div><div className="work-journey-progress" role="progressbar" aria-valuenow={completedCount} aria-valuemin="0" aria-valuemax="4" aria-label="Creator journey progress"><span style={{ width: `${completedCount * 25}%` }}/></div><div className="work-journey-list">{journey.map((step, index) => <Link to={step.to} key={step.to} className={completed[index] ? 'done' : index === nextIndex ? 'current' : ''}><span>{completed[index] ? <Icon name="check" size={15}/> : String(index + 1).padStart(2, '0')}</span><strong>{step.label}</strong><Icon name="arrow" size={15}/></Link>)}</div></div>
    </section>

    <div className="work-metrics" aria-label="Workspace at a glance"><Metric label="BRANDS SAVED" value={savedBrands.length} detail="Open shortlist" to="/dashboard/saved" tone="mint"/><Metric label="OUTREACH IN MOTION" value={activeOutreach} detail="View pipeline" to="/dashboard/pipeline" tone="peach"/><Metric label="SEARCHES MADE" value={searches.length} detail="See history" to="/dashboard/history" tone="lavender"/><Metric label="SOCIAL ACCOUNTS" value={accounts.length} detail="Manage connections" to="/dashboard/social" tone="cream"/></div>

    <div className="work-overview-grid"><section className="work-card work-focus-card"><div className="work-card-heading"><div><span className="work-eyebrow">UP NEXT</span><h2>{next.title}</h2><p>{next.copy}</p></div><span className="work-focus-spark"><Icon name="spark" size={24}/></span></div><Link className="work-button primary" to={next.to}>{next.action} <Icon name="arrow" size={16}/></Link></section><section className="work-card work-recent"><div className="work-card-heading"><div><span className="work-eyebrow">LATEST ACTIVITY</span><h2>Recent searches</h2></div><Link to="/dashboard/history">View all <Icon name="arrow" size={16}/></Link></div>{searches.length ? searches.slice(0, 3).map(search => <Link className="work-recent-row" key={search.id} to={`/dashboard/history/${search.id}`}><span className="work-recent-icon"><Icon name="search" size={18}/></span><span><strong>{search.niche}</strong><small>{new Date(search.created_at).toLocaleDateString()} · {search.results.length} brands</small></span><Icon name="arrow" size={16}/></Link>) : <div className="work-recent-empty"><p>Your first search will appear here.</p><Link to="/dashboard/discover">Explore brands <Icon name="arrow" size={15}/></Link></div>}</section></div>
    {social}
  </div>;
}
