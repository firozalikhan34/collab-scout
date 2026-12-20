import React, { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Icon } from './Marketing.jsx';
import './legal.css';

const contactEmail = import.meta.env.VITE_LEGAL_CONTACT_EMAIL?.trim();
const operatorName = import.meta.env.VITE_LEGAL_BUSINESS_NAME?.trim() || 'CollabScout';
const updated = '20 December 2026';

export const legalPages = [
  { path: '/privacy', title: 'Privacy Policy', summary: 'What we collect, why we use it, and the choices available to you.' },
  { path: '/terms', title: 'Terms & Conditions', summary: 'The rules for using CollabScout and its brand discovery tools.' },
  { path: '/refund-policy', title: 'Return, Refund & Cancellation', summary: 'Digital subscriptions, no-refund policy, cancellations and payment issues.' },
  { path: '/cookies', title: 'Cookie & Storage Policy', summary: 'How your browser session and third-party services work.' },
  { path: '/data-deletion', title: 'Data Deletion', summary: 'How to disconnect social accounts and request removal of account data.' },
];

function Contact({ purpose = 'privacy or account request' }) {
  return contactEmail
    ? <p>For a {purpose}, email <a href={`mailto:${contactEmail}`}>{contactEmail}</a> from your account email address. We may ask you to verify that the account belongs to you before acting.</p>
    : <p>The public support and grievance email must be added before launch. Until then, account deletion and privacy requests cannot be submitted through this page.</p>;
}

function Section({ id, title, children }) {
  return <section className="legal-section" id={id}><h2>{title}</h2>{children}</section>;
}

function Privacy() {
  return <>
    <Section id="who" title="Who this policy covers"><p>{operatorName} provides a creator workspace for discovering business prospects, saving contacts, and tracking outreach. This policy applies to the website, creator accounts, and connected social accounts.</p></Section>
    <Section id="data" title="Information we collect and why"><div className="legal-table-wrap"><table><thead><tr><th>Information</th><th>How we use it</th></tr></thead><tbody>
      <tr><td>Account email and password hash, or Google sign-in identity</td><td>To create and secure your account, sign you in, and recover access.</td></tr>
      <tr><td>Creator name, city, country, language, niche, and social profile links</td><td>To build your profile and guide brand discovery.</td></tr>
      <tr><td>Optional media kit bio, business email, public links, self-reported metrics, rates and selected social account IDs</td><td>To save a private media kit draft and let you export it locally. The public preview is not submitted to the server unless you sign in and save it.</td></tr>
      <tr><td>Optional published portfolio slug and selected media kit details</td><td>To display your explicitly published portfolio to anyone with the link. You can unpublish it. The calculator and pitch generator process their inputs in the browser without sending them to our API.</td></tr>
      <tr><td>Creator referral code, invitation relationships and bonus credit balances</td><td>To attribute qualifying referrals, prevent duplicate rewards and apply earned contact credits. Invitees’ email addresses are not shown to referrers.</td></tr>
      <tr><td>Business account and submitted company name, contact person, website, location, niche, description and review notes</td><td>To create and review a brand account. Submitted profiles are visible to authorized reviewers and are not automatically published or added to brand discovery.</td></tr>
      <tr><td>Published campaign details, private campaign applications, chosen contact email, pitch, portfolio URL and quote</td><td>To moderate business campaigns, display approved opportunities and share submitted applications only with the posting brand and applicant. Withdrawing a pending application hides it from the brand workspace, but cannot erase copies already received.</td></tr>
      <tr><td>Searches, saved brands, unlocked contacts, and outreach stages</td><td>To show your history, apply plan limits, and keep your workspace organized.</td></tr>
      <tr><td>Connected channel or page identity, public profile image, audience metrics, and encrypted authorization tokens</td><td>To display social statistics and refresh them while a connection is active.</td></tr>
      <tr><td>Order ID, plan, amount, and payment status; checkout phone number and account email sent to Cashfree</td><td>To process and verify purchases, activate access, and maintain payment records.</td></tr>
      <tr><td>Technical request information such as IP address and browser data</td><td>To operate the service, limit abuse, and diagnose errors. Hosting and server logs may record this information.</td></tr>
    </tbody></table></div></Section>
    <Section id="social" title="Google, YouTube, Facebook, and Instagram"><p>Google sign-in uses your verified Google identity and email to authenticate you. If you separately connect YouTube, Facebook, or Instagram, we request the permissions shown by that provider to read eligible channel, page, or account details and audience statistics. We do not use these connections to publish posts or send messages.</p><p>Authorization tokens are stored encrypted on the server. Social statistics appear in your private workspace. You can disconnect an account from the Social accounts page; that removes its stored connection, token, and locally collected metric history. Revoking access at the provider is an additional step you can take in the provider’s settings.</p></Section>
    <Section id="discovery" title="Brand discovery and public business data"><p>We store business contact details sourced from public listings or official websites so creators can review prospects. A niche suggestion may send a profile name or link to a search provider. Brand discovery can send niche and location search terms to OpenStreetMap services or Brave Search. Search results are prospects, not confirmed sponsorship offers, and public contact information may change.</p></Section>
    <Section id="sharing" title="When information is shared"><p>Cashfree receives the details needed for hosted checkout, including your account email, checkout phone number, order identifier, and amount. Google and Meta receive authorization requests when you choose to connect their services. Our hosting and infrastructure providers process data needed to run the site. We do not provide your private creator dashboard or connected social metrics to listed brands. If you explicitly apply to a campaign, the posting brand receives the details you enter for that application.</p></Section>
    <Section id="storage" title="Storage, security, and retention"><p>Passwords are stored as hashes. Your login token is kept in browser session storage and expires; signing out removes it from that browser session. Connected social tokens are encrypted before database storage. No internet service can promise absolute security.</p><p>We retain account and workspace data while your account is active. Social connection data is removed when you disconnect that connection. If you request full account deletion, some transaction or security records may need to be retained where required by law or to resolve a dispute.</p></Section>
    <Section id="choices" title="Your choices and requests"><p>You can edit your creator profile, delete your saved media kit, unpublish your public portfolio, remove saved brands, and disconnect social accounts in your dashboard. Unpublishing removes our public page but cannot remove copies previously made by others. Disconnecting stops further collection through that connection. For access, correction, grievance, or full account deletion requests, see our <Link to="/data-deletion">Data Deletion page</Link>.</p><Contact/></Section>
    <Section id="changes" title="Changes to this policy"><p>We may update this policy when the product or legal requirements change. The date at the top of this page shows the latest version.</p></Section>
  </>;
}

function Terms() {
  return <>
    <Section id="service" title="The service"><p>CollabScout helps creators discover businesses, view available public contact information, save prospects, and track outreach. You decide whether and how to contact a business. We do not send outreach on your behalf, represent a brand, or guarantee a response, sponsorship, or sale.</p></Section>
    <Section id="accounts" title="Your account"><p>Provide accurate account and profile information, keep your login details private, and use the service only if you can enter into an agreement under applicable law. You are responsible for activity under your account. Tell us if you believe it has been accessed without permission.</p></Section>
    <Section id="use" title="Acceptable use"><p>Use business contacts respectfully and follow applicable marketing, privacy, and anti-spam rules. Do not misuse public contact details, harass people, scrape or resell the database, bypass plan limits, impersonate a person or brand, or interfere with the service or other users.</p></Section>
    <Section id="campaigns" title="Campaign marketplace"><p>Brands must submit genuine opportunities and truthful budgets and requirements. Creator applications are shared with the posting brand only after consent. Moderation does not guarantee identity, performance, sponsorship or payment. Brands and creators agree contracts, deliverables, applicable disclosures and payments directly; CollabScout does not hold funds or provide escrow. Do not request fees or sensitive credentials from applicants. Report suspected abuse through our contact channel.</p></Section>
    <Section id="prospects" title="Prospect information"><p>Brand details may be incomplete, outdated, or unavailable. Check the business and its contact channel before outreach. Saving a brand or unlocking a contact does not create a partnership or imply endorsement by that brand.</p></Section>
    <Section id="plans" title="Free and paid plans"><p>Current paid plans grant 30 days of access after a successful payment is verified. The current checkout creates a one-time order; it does not automatically renew your plan. Search, contact, and social connection limits depend on the plan shown at checkout and in your dashboard. When a paid term ends, the account returns to the free plan unless you purchase another term.</p><p>Pricing is displayed in Indian rupees. Payment processing is handled by Cashfree. See the <Link to="/refund-policy">Return, Refund & Cancellation Policy</Link> for payment problems and refund requests.</p></Section>
    <Section id="availability" title="Availability and changes"><p>Third-party search, payment, and social services can be unavailable or change their permissions. We may update features, plan limits for future purchases, or these terms. We will not treat an unverified payment as an active purchase.</p></Section>
    <Section id="ownership" title="Content and rights"><p>You keep rights in the profile information and links you provide. CollabScout’s website, design, and software remain the property of their respective owners. Public business information remains subject to its original source and applicable rights.</p></Section>
    <Section id="contact" title="Questions or complaints"><Contact purpose="service or billing question"/></Section>
  </>;
}

function Refunds() {
  return <>
    <Section id="purchase" title="How paid access works"><p>Starter, Growth, and Professional plans are currently purchased as individual 30-day terms. Payment does not renew automatically. A new payment is required for another term. The amount and plan are shown before checkout.</p></Section>
    <Section id="failed" title="Payment succeeded but access is missing"><p>If your bank or payment provider shows a charge but the plan is not active, open Billing in your dashboard and verify the order. If access still does not appear, contact us with your account email, order ID, payment date, and a description of the issue. Do not send full card details or passwords.</p></Section>
    <Section id="cancel" title="Cancellation"><p>Because the current plans do not automatically renew, there is no recurring payment to cancel. You may stop using the service at any time. Leaving the site or signing out does not itself reverse a completed payment.</p></Section>
    <Section id="refund" title="No returns or refunds"><p>CollabScout is a digital service; no physical goods are shipped or returned. Completed purchases are final and non-refundable for change of mind, unused access, unused search credits, or voluntary cancellation. This does not limit mandatory consumer rights or refunds required by applicable law, including eligible duplicate charges or failure to deliver purchased access. Report payment errors promptly with your order ID. Any refund required by law is processed through the original payment method where possible.</p><Contact purpose="refund or payment request"/></Section>
  </>;
}

function Cookies() {
  return <>
    <Section id="local" title="Browser storage used by CollabScout"><p>The current web app keeps its login token in browser session storage so you can stay signed in during your session. It also temporarily stores where to return after a social account connection. If you choose to carry a public media kit preview into signup, the draft is temporarily stored in session storage until loaded in your private workspace. Signing out clears the login token from that session. We do not currently run first-party advertising or analytics cookies in the app code.</p></Section>
    <Section id="third-party" title="Third-party services"><p>Google Sign-In loads when you visit an authentication page, and Cashfree’s checkout script is included on the site. These services may use their own cookies or similar storage under their policies when you interact with them. Their controls and retention practices are managed by those providers.</p></Section>
    <Section id="controls" title="Your controls"><p>You can clear browser site data through your browser settings. Doing so may sign you out or interrupt an in-progress checkout or connection. You can also avoid connecting optional social accounts.</p></Section>
    <Section id="contact" title="Questions"><Contact purpose="browser storage question"/></Section>
  </>;
}

function Deletion() {
  return <>
    <Section id="disconnect" title="Disconnect a social account"><p>Sign in, open <Link to="/dashboard/social">Social accounts</Link>, and choose Disconnect for the account. This removes its locally stored connection, encrypted token, and collected metric history from CollabScout. You can also revoke CollabScout’s access from your Google or Meta account settings.</p></Section>
    <Section id="workspace" title="Remove individual workspace items"><p>You can remove saved brands from your Shortlist. This does not erase an earlier search or any payment record. Editing your profile replaces the profile information shown in your account.</p></Section>
    <Section id="account" title="Request full account deletion"><p>Full account deletion is handled by request rather than a dashboard button. Send the request from the email address associated with your account, state that you want your CollabScout account deleted, and include no password or payment card number. We will verify ownership before processing it. Some payment records may need to be retained when required by law.</p><Contact purpose="full account deletion request"/></Section>
    <Section id="provider" title="Provider-side data"><p>Deleting data from CollabScout does not delete your Google, YouTube, Facebook, or Instagram account. To remove the app’s provider-side authorization, also revoke access in that provider’s account settings.</p></Section>
  </>;
}

const content = { '/privacy': Privacy, '/terms': Terms, '/refund-policy': Refunds, '/cookies': Cookies, '/data-deletion': Deletion };

export function LegalIndex() {
  useEffect(() => { document.title = 'Policies & legal | CollabScout'; window.scrollTo(0, 0); }, []);
  return <div className="legal-page"><div className="legal-hero"><div className="legal-hero-inner"><span className="legal-kicker">CLEAR INFORMATION</span><h1>Policies &amp; <em>legal.</em></h1><p>Find the information you need about your data, your account, and paid access.</p></div></div><div className="legal-index-grid">{legalPages.map((page, index) => <Link className="legal-index-card" to={page.path} key={page.path}><span>{String(index + 1).padStart(2, '0')}</span><h2>{page.title}</h2><p>{page.summary}</p><Icon name="arrow" size={18}/></Link>)}</div></div>;
}

export function LegalPage({ path }) {
  const location = useLocation();
  const page = legalPages.find(item => item.path === path);
  const Content = content[path];
  useEffect(() => { document.title = `${page.title} | CollabScout`; window.scrollTo(0, 0); }, [page.title, location.pathname]);
  return <div className="legal-page"><div className="legal-hero"><div className="legal-hero-inner"><Link className="legal-back" to="/legal">All policies <Icon name="arrow" size={15}/></Link><span className="legal-kicker">COLLABSCOUT POLICIES</span><h1>{page.title}<span>.</span></h1><p>{page.summary}</p><small>Last updated {updated}</small></div></div><div className="legal-layout"><aside className="legal-sidebar"><strong>On this site</strong><nav aria-label="Policy pages">{legalPages.map(item => <Link className={item.path === path ? 'active' : ''} to={item.path} key={item.path}>{item.title}</Link>)}</nav></aside><article className="legal-content"><Content/><div className="legal-end"><strong>Need another policy?</strong><Link to="/legal">Browse all policies <Icon name="arrow" size={16}/></Link></div></article></div></div>;
}
