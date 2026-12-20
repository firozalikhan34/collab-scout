import React, { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { AudienceSnapshot, CreatorPerspectives } from './AudienceAndVoices.jsx';

export const plans = [
  { name: 'Starter', price: 449, searches: 5, contacts: 50 },
  { name: 'Growth', price: 799, searches: 15, contacts: 150 },
  { name: 'Professional', price: 1499, searches: 40, contacts: 400 },
];

export function Icon({ name, size = 20 }) {
  const paths = {
    arrow: <><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></>,
    external: <><path d="M7 17 17 7M8 7h9v9"/></>,
    spark: <path d="m12 2 2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2L12 2Z"/>,
    search: <><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></>,
    pin: <><path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.3"/></>,
    mail: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 7 9-7"/></>,
    check: <path d="m4 12 5 5L20 6"/>,
    menu: <path d="M4 7h16M4 12h16M4 17h16"/>,
    close: <path d="M5 5l14 14M19 5 5 19"/>,
    lock: <><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

export function PlatformIcon({ platform, size = 20 }) {
  const paths = {
    instagram: <><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></>,
    youtube: <><rect x="2" y="5" width="20" height="14" rx="4"/><path d="m10 9 5 3-5 3V9Z" fill="currentColor" stroke="none"/></>,
    facebook: <path d="M14.5 21v-8h3l.5-4h-3.5V7c0-1.1.5-1.5 1.6-1.5H18V2.1A21 21 0 0 0 15.4 2C11.7 2 10 4 10 7.5V9H7v4h3v8"/>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-label={platform}>{paths[platform]}</svg>;
}

const platformNames = ['instagram', 'youtube', 'facebook'];
const Button = ({ children, to = '/register', light = false }) => <Link className={`button ${light ? 'button-lime' : 'button-dark'}`} to={to}>{children}<Icon name="arrow" size={18}/></Link>;
const Eyebrow = ({ children }) => <span className="eyebrow"><span className="eyebrow-line"/>{children}</span>;

function BrandLogo() {
  return <Link className="brand-logo" to="/" aria-label="CollabScout home"><span className="brand-logo-mark"><Icon name="spark" size={20}/></span><span>collab<span className="brand-logo-accent">scout</span><span className="brand-logo-dot">.</span></span></Link>;
}

export function Header() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);
  return <header className="site-header"><div className="header-inner"><BrandLogo/><button className="menu-button" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} onClick={() => setOpen(!open)}><Icon name={open ? 'close' : 'menu'} size={24}/></button><nav className={open ? 'site-nav open' : 'site-nav'} aria-label="Main navigation"><NavLink onClick={close} to="/how-it-works">How it works</NavLink><NavLink onClick={close} to="/creators">For creators</NavLink><NavLink onClick={close} to="/pricing">Pricing</NavLink><NavLink onClick={close} to="/about">About</NavLink><div className="mobile-nav-actions"><Link onClick={close} to="/login">Log in</Link><Button>Start for free</Button></div></nav><div className="header-actions"><Link className="login-link" to="/login">Log in</Link><Button>Start for free</Button></div></div></header>;
}

export function Footer() {
  return <footer className="site-footer"><div className="footer-main">
    <div><BrandLogo/><p>Good partnerships start with a good fit.<br/>Find brands worth reaching out to.</p><div className="footer-socials" aria-label="Supported social platforms">{platformNames.map(p => <span key={p} title={p}><PlatformIcon platform={p} size={18}/></span>)}</div></div>
    <div className="footer-links"><div><strong>Explore</strong><Link to="/how-it-works">How it works</Link><Link to="/creators">For creators</Link><Link to="/register?type=brand">Register a brand</Link><Link to="/campaigns">Live campaigns</Link><Link to="/tools">Free creator tools</Link><Link to="/media-kit-maker">Free media kit maker</Link><Link to="/sponsorship-calculator">Sponsorship calculator</Link><Link to="/pricing">Pricing</Link></div><div><strong>CollabScout</strong><Link to="/about">About us</Link><Link to="/register">Get started</Link><Link to="/login">Log in</Link></div><div><strong>Legal</strong><Link to="/privacy">Privacy Policy</Link><Link to="/terms">Terms & Conditions</Link><Link to="/refund-policy">Return, Refund & Cancellation</Link><Link to="/cookies">Cookie Policy</Link><Link to="/data-deletion">Data Deletion</Link></div></div>
  </div><div className="footer-bottom"><span>&copy; {new Date().getFullYear()} CollabScout</span><Link to="/legal">View all policies</Link></div></footer>;
}

function DemoCard() {
  return <div className="demo-wrap"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="demo-card"><div className="demo-top"><span className="demo-dots"><i/><i/><i/></span><span>Brand discovery</span><Icon name="spark" size={17}/></div><div className="demo-content"><div className="demo-heading"><div><span className="demo-label">YOUR SEARCH</span><h3>Find your next fit<span>.</span></h3></div><span className="demo-avatar">✦</span></div><div className="demo-filters"><span><Icon name="search" size={16}/> Food & lifestyle</span><span><Icon name="pin" size={16}/> Local</span></div><div className="demo-result-title"><span>Brands you might like</span><span>01 / 03</span></div><div className="demo-brand"><span className="demo-brand-logo logo-peach">b.</span><div><strong>Bloom & Brew</strong><small>Café · Mumbai, India</small></div><span className="match-pill">Great fit <Icon name="spark" size={12}/></span></div><div className="demo-brand"><span className="demo-brand-logo logo-lilac">n.</span><div><strong>Nomad Goods</strong><small>Lifestyle · India</small></div><Icon name="external" size={17}/></div><div className="demo-brand"><span className="demo-brand-logo logo-yellow">s.</span><div><strong>Sunroom Studio</strong><small>Home & living · Worldwide</small></div><Icon name="external" size={17}/></div></div></div><div className="floating-note note-top"><span className="note-icon"><Icon name="spark" size={18}/></span><span>Made for your niche</span></div><div className="floating-note note-bottom"><span className="note-avatars">◎ ◉ ▶</span><span>Creators, meet brands.</span></div></div>;
}

function Intro({ eyebrow, title, copy }) {
  return <div className="section-intro"><Eyebrow>{eyebrow}</Eyebrow><h2>{title}</h2>{copy && <p>{copy}</p>}</div>;
}

function CallToAction() {
  return <section className="cta-section"><span className="cta-spark spark-a">✳</span><span className="cta-spark spark-b">✦</span><Eyebrow>YOUR NEXT OPPORTUNITY IS OUT THERE</Eyebrow><h2>Ready to find<br/><em>your kind of brand?</em></h2><p>Create your profile and explore your first two contacts for free.</p><Button light>Start discovering</Button></section>;
}

export function Home() {
  return <><section className="hero"><div className="hero-inner"><div className="hero-copy"><Eyebrow>YOUR NEXT COLLAB STARTS HERE</Eyebrow><h1>Find brands that <em>get</em> your content<span className="period">.</span></h1><p>Discover businesses that fit your niche, from local favourites to global names. Find public contact details and make the first move.</p><div className="hero-actions"><Button light>Discover brands free</Button><Link className="text-link" to="/how-it-works">See how it works <Icon name="external" size={17}/></Link></div><div className="hero-proof"><span className="proof-avatars">{platformNames.map(p => <span key={p}><PlatformIcon platform={p} size={17}/></span>)}</span><span>Built for creators across platforms<br/><strong>Start with 2 free contacts</strong></span></div></div><DemoCard/></div><div className="hero-bottom"><span>DISCOVER</span><span className="hero-bottom-star">✳</span><span>CONNECT</span><span className="hero-bottom-star">✳</span><span>GROW</span></div></section><section className="platform-strip"><span>FOR CREATORS ON</span><div>{platformNames.map(p => <span key={p}><PlatformIcon platform={p} size={23}/>{p[0].toUpperCase() + p.slice(1)}</span>)}</div></section><section className="section-pad features-section"><Intro eyebrow="A BETTER WAY TO FIND YOUR FIT" title={<>Less searching.<br/><em>More creating.</em></>} copy="A clear path from your content niche to businesses worth getting to know."/><div className="feature-grid"><article className="feature-card feature-lime"><span className="feature-icon"><Icon name="search" size={25}/></span><span className="feature-number">01 / DISCOVER</span><h3>Brands that make sense for you.</h3><p>Explore businesses matched to your niche and the kind of content you make.</p><div className="feature-art art-search"><span>Food & lifestyle</span><Icon name="search" size={24}/></div></article><article className="feature-card feature-peach"><span className="feature-icon"><Icon name="pin" size={25}/></span><span className="feature-number">02 / EXPLORE</span><h3>Think local. Go further.</h3><p>Search nearby opportunities, across your country, or around the world.</p><div className="feature-art art-locations"><span>Local</span><span>National</span><span>Worldwide</span></div></article><article className="feature-card feature-lilac"><span className="feature-icon"><Icon name="mail" size={25}/></span><span className="feature-number">03 / CONNECT</span><h3>Save, connect, keep track.</h3><p>Shortlist brands, unlock the contacts you choose, and track conversations you start.</p><div className="feature-art art-contact"><Icon name="mail" size={22}/><span>Let's work together!</span><Icon name="arrow" size={19}/></div></article></div></section><section className="split-section"><div className="split-visual"><span className="split-visual-ring"/><div className="creator-card"><span className="creator-card-label">YOUR CREATOR PROFILE</span><span className="creator-portrait">✳</span><strong>Your story is your edge.</strong><span>Food · Lifestyle · Mumbai</span><div className="creator-platforms">{platformNames.map(p => <span key={p}><PlatformIcon platform={p} size={19}/></span>)}</div></div><span className="split-sticker">made for<br/><em>your</em> world ✦</span></div><div className="split-copy"><Eyebrow>FOR THE INDEPENDENT CREATOR</Eyebrow><h2>You bring the voice.<br/><em>We'll help you find the fit.</em></h2><p>Whether you post videos, share daily moments, or build a community around what you love, your next collaboration can start with a relevant introduction.</p><ul className="check-list"><li><Icon name="check"/> Built around your confirmed niche</li><li><Icon name="check"/> Discover local to international brands</li><li><Icon name="check"/> You choose who to contact</li></ul><Button to="/creators">Explore for creators</Button></div></section><AudienceSnapshot/><CreatorPerspectives/><CallToAction/></>;
}

function InteriorHero({ eyebrow, title, copy }) {
  return <section className="interior-hero"><Eyebrow>{eyebrow}</Eyebrow><h1>{title}</h1><p>{copy}</p><span className="interior-decoration">✳</span></section>;
}

export function HowItWorks() {
  const steps = [['01', 'Create your profile', 'Tell us about yourself and add your social profile links. Your story sets the direction.', 'spark'], ['02', 'Confirm your niche', 'Review suggested niches and choose the one that best represents your content.', 'check'], ['03', 'Explore brands', 'Search local, national, or worldwide businesses that may fit your niche.', 'search'], ['04', 'Save and track outreach', 'Shortlist brands, unlock the contacts you choose, and track conversations you start yourself.', 'mail']];
  return <><InteriorHero eyebrow="SIMPLE BY DESIGN" title={<>From your profile to <em>possibilities.</em></>} copy="A straightforward way to discover brands and take the next step on your own terms."/><section className="section-pad steps-section"><div className="steps-list">{steps.map(([num, title, copy, icon]) => <article className="step-row" key={num}><span className="step-num">{num}</span><span className="step-icon"><Icon name={icon} size={26}/></span><div><h2>{title}</h2><p>{copy}</p></div><Icon name="external" size={21}/></article>)}</div></section><div className="notice-band"><Icon name="spark" size={20}/><span>CollabScout helps you discover prospects. Partnerships are always between you and the brand.</span></div><CallToAction/></>;
}

export function Creators() {
  return <><InteriorHero eyebrow="CREATORS FIRST" title={<>Your content has a world of <em>possibility.</em></>} copy="For people building communities, telling stories, and creating things worth sharing."/><section className="section-pad creator-types"><Intro eyebrow="YOUR PLATFORM, YOUR PATH" title="Make your next connection count." copy="CollabScout supports creators with YouTube channels, Instagram accounts, and Facebook pages."/><div className="creator-type-grid">{platformNames.map((p, i) => <article className={`creator-type platform-${p}`} key={p}><span className="creator-type-icon"><PlatformIcon platform={p} size={32}/></span><span className="creator-type-num">0{i + 1}</span><h3>{p === 'youtube' ? 'Video storytellers' : p === 'instagram' ? 'Visual creators' : 'Community builders'}</h3><p>{p === 'youtube' ? 'Find brands relevant to the videos and audiences you build.' : p === 'instagram' ? 'Explore businesses that align with your visual style and niche.' : 'Discover businesses connected to the communities you reach.'}</p></article>)}</div></section><section className="creator-message"><div><Eyebrow>BIG IDEAS START SMALL</Eyebrow><h2>Independent doesn't mean <em>on your own.</em></h2><p>Find a starting point for the outreach you want to make. You stay in control of the conversation.</p><Button light>Build your profile</Button><p><Link to="/media-kit-maker" className="text-link">Try the free media kit maker <Icon name="arrow" size={16}/></Link></p><p><Link to="/sponsorship-calculator" className="text-link">Estimate your sponsorship rate <Icon name="arrow" size={16}/></Link></p><p><Link to="/campaigns" className="text-link">Browse collaboration campaigns <Icon name="arrow" size={16}/></Link></p><p><Link to="/tools" className="text-link">Explore free creator tools <Icon name="arrow" size={16}/></Link></p></div><div className="creator-message-art"><span>YOUR NICHE</span><strong>YOUR VOICE</strong><em>YOUR NEXT MOVE ✳</em></div></section></>;
}

export function Pricing() {
  return <><InteriorHero eyebrow="CLEAR, SIMPLE PRICING" title={<>Room to grow, <em>at your pace.</em></>} copy="Start with two free brand contacts. Choose a 30-day plan when you're ready to explore more."/><section className="section-pad pricing-section"><div className="free-callout"><span className="free-callout-icon"><Icon name="spark" size={23}/></span><div><strong>Start with 2 free contacts</strong><span>Explore the platform before choosing a plan.</span></div><Link to="/register">Get started <Icon name="arrow" size={17}/></Link></div><div className="pricing-grid">{plans.map((plan, i) => <article className={i === 1 ? 'price-card featured' : 'price-card'} key={plan.name}>{i === 1 && <span className="popular-badge">POPULAR CHOICE</span>}<span className="price-name">{plan.name}</span><p>{i === 0 ? 'For a fresh start.' : i === 1 ? 'For consistent discovery.' : 'For a bigger search.'}</p><div className="price-amount"><span>₹</span>{plan.price}<small>/ 30 days</small></div><div className="price-divider"/><ul><li><Icon name="check"/>{plan.searches} new searches per month</li><li><Icon name="check"/>{plan.contacts} contacts per month</li><li><Icon name="check"/>{plan.name === 'Starter' ? 'Local & national discovery' : 'Local, national & worldwide discovery'}</li></ul><Button light={i === 1}>Choose {plan.name}</Button></article>)}</div><p className="pricing-note">Unlock contacts one brand at a time. Availability depends on public business information; a match does not guarantee a partnership.</p></section><CallToAction/></>;
}

export function About() {
  return <><InteriorHero eyebrow="MEET COLLABSCOUT" title={<>Good partnerships start with <em>a good fit.</em></>} copy="We're building a simpler way for creators to find businesses worth connecting with."/><section className="section-pad about-section"><div className="about-statement"><span>✳</span><h2>More room for <em>real connections.</em></h2></div><div className="about-copy"><p>Finding the right brand can take time. CollabScout helps independent creators discover relevant businesses by niche and location, then find available public contact details.</p><p>You're in charge of your outreach, your voice, and the relationships you build. We make discovery easier; the conversation is yours.</p><Button>Start exploring</Button></div></section><section className="section-pad values-section"><Intro eyebrow="WHAT GUIDES US" title="A clearer way forward."/><div className="values-grid"><article><span>01</span><h3>Relevant discovery</h3><p>Start with a niche you confirm and search where it matters to you.</p></article><article><span>02</span><h3>Creator control</h3><p>Choose the businesses you want to contact and make your own introduction.</p></article><article><span>03</span><h3>Clear expectations</h3><p>We show public business contacts when available. No promised sponsorships.</p></article></div></section><CallToAction/></>;
}
