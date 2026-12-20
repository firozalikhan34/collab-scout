import React from 'react';
import './story.css';

const ageGroups = [
  { label: '18–24', value: 36 },
  { label: '25–34', value: 33 },
  { label: '35–44', value: 20 },
  { label: '45+', value: 11 },
];

const locations = [
  { label: 'India', value: 62, color: 'green' },
  { label: 'South Asia', value: 23, color: 'peach' },
  { label: 'Elsewhere', value: 15, color: 'lilac' },
];

export function AudienceSnapshot() {
  return <section className="audience-section"><div className="audience-inner"><div className="audience-copy"><span className="eyebrow"><span className="eyebrow-line"/> AUDIENCE DEMOGRAPHICS</span><h2>Every audience has<br/><em>its own story.</em></h2><p>From age groups to places, creators bring together communities with different interests and points of view.</p><div className="audience-tags"><span>Food & Cooking</span><span>Instagram</span><span>Mumbai</span></div><span className="audience-context">An illustrative creator audience profile</span></div><div className="audience-panel" aria-label="Illustrative audience profile"><div className="audience-panel-head"><div><small>AUDIENCE PROFILE</small><h3>Get to know the community</h3></div><span className="audience-panel-symbol">✳</span></div><div className="audience-visual-grid"><div className="audience-age"><div className="audience-subhead"><strong>Age range</strong><span>Share of audience</span></div>{ageGroups.map(group => <div className="age-row" key={group.label}><span>{group.label}</span><div className="age-track"><i style={{ width: `${group.value}%` }}/></div><strong>{group.value}%</strong></div>)}</div><div className="audience-location"><div className="audience-subhead"><strong>Where they are</strong><span>Audience location</span></div><div className="audience-donut" role="img" aria-label="Location example: India 62 percent, South Asia 23 percent, elsewhere 15 percent"><div><strong>62%</strong><span>India</span></div></div><div className="audience-legend">{locations.map(item => <div key={item.label}><span className={`legend-dot ${item.color}`}/><span>{item.label}</span><strong>{item.value}%</strong></div>)}</div></div></div><div className="audience-panel-foot"><span>✦</span> A closer look at the people behind the numbers.</div></div></div></section>;
}

const perspectives = [
  { mark: 'F', category: 'Food & Cooking creator', color: 'peach', quote: 'A brand that understands my niche is worth more than a long list of random leads.', theme: 'Finding the right fit' },
  { mark: 'T', category: 'Travel & History creator', color: 'lilac', quote: 'The most interesting collaborations often start with a local business and a good story.', theme: 'Starting close to home' },
  { mark: 'V', category: 'Video creator', color: 'lime', quote: 'Having a clear place to start the conversation makes outreach feel much more approachable.', theme: 'Making the first move' },
];

export function CreatorPerspectives() {
  return <section className="perspectives-section"><div className="perspectives-inner"><div className="perspectives-heading"><div><span className="eyebrow"><span className="eyebrow-line"/> CREATOR PERSPECTIVES</span><h2>What a good fit<br/><em>feels like.</em></h2></div><p>Example perspectives on what makes a brand connection meaningful to different creators.</p></div><div className="perspective-grid">{perspectives.map(item => <article className="perspective-card" key={item.category}><span className="perspective-quote-mark" aria-hidden="true">“</span><blockquote>{item.quote}</blockquote><div className="perspective-person"><span className={`perspective-avatar ${item.color}`}>{item.mark}</span><div><strong>{item.category}</strong><small>{item.theme}</small></div></div></article>)}</div></div></section>;
}
