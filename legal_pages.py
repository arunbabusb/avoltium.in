#!/usr/bin/env python3
"""Policy pages for TechJobs360 and Avoltium: written, styled and published.

Arun, 22 Nov 2026: review every policy on both sites, add what is missing,
protect against money, copyright or damage claims, use hello@techjobs360.com
everywhere on TechJobs360, and make the pages look good (fonts, sizes, logo).

What this writes, per site (SITE=techjobs360 | avoltium):
  privacy-policy, terms (terms-of-service / terms-and-conditions), disclaimer,
  cookie-policy, copyright-policy, grievance-officer, and the contact page.
Laws reflected: the Information Technology Act 2000 and the IT (Intermediary
Guidelines and Digital Media Ethics Code) Rules 2021 (Grievance Officer: name
published, complaints acknowledged in 24 hours and resolved in 15 days), the
Digital Personal Data Protection Act 2023 and its Rules (notified 13-14 Nov
2025, in force in phases to May 2027), the Copyright Act 1957, and Google
AdSense's required privacy disclosures.

This is careful drafting, not legal advice; a lawyer's read is recommended.

Dry run by default: writes legal_preview/<slug>.html (standalone, styled) and
lists the email fixes. --execute saves every page's old content to
legal_backup.json, then updates or creates the pages.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = os.getenv("SITE", "techjobs360")
UPDATED = "22 November 2026"
OWNER = "Arun Babu"
PLACE = "Hosur, Krishnagiri District, Tamil Nadu, India"

CONFIG = {
    "techjobs360": {
        "name": "TechJobs360", "domain": "techjobs360.com", "email": "hello@techjobs360.com",
        "url": os.getenv("TECHJOBS_WP_URL", "https://www.techjobs360.com"),
        "user": os.getenv("TECHJOBS_WP_USERNAME", ""), "pw": os.getenv("TECHJOBS_WP_APP_PASSWORD", ""),
        "accent": "#6d28d9", "soft": "#f5f3ff", "terms_slug": "terms-of-service", "contact_slug": "contact",
        "operator": f"TechJobs360.com is owned and operated by {OWNER}, {PLACE}",
    },
    "avoltium": {
        "name": "Avoltium", "domain": "avoltium.in", "email": "hello@avoltium.in",
        "url": os.getenv("WP_URL", "https://www.avoltium.in"),
        "user": os.getenv("WP_USERNAME", ""), "pw": os.getenv("WP_APP_PASSWORD", ""),
        "accent": "#15803d", "soft": "#f0fdf4", "terms_slug": "terms-and-conditions", "contact_slug": "contact-us",
        "operator": f"Avoltium is the trade name of {OWNER}, a sole proprietor based in {PLACE}",
    },
}
C = CONFIG[SITE]
WP = C["url"].rstrip("/")
N, E, D = C["name"], C["email"], C["domain"]
MAIL = f'<a href="mailto:{E}">{E}</a>'

ICONS = {  # simple line icons, drawn in the accent colour
    "shield": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "scale": '<path d="M12 3v18M5 21h14M6 7h12"/><path d="M6 7l-3 6a3 3 0 006 0zM18 7l-3 6a3 3 0 006 0z"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "cookie": '<path d="M12 3a9 9 0 109 9 3 3 0 01-3-3 3 3 0 01-3-3 3 3 0 01-3-3z"/><circle cx="9" cy="13" r="1"/><circle cx="14" cy="16" r="1"/>',
    "copy": '<circle cx="12" cy="12" r="9"/><path d="M15 9.5a4 4 0 100 5"/>',
    "flag": '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
}

CSS = """@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
body:has(.lp) .td-page-title, body:has(.lp) .tdb-title-text, body:has(.lp) h1.entry-title,
body:has(.lp) .page-header .page-title, body:has(.lp) .entry-header h1 {display:none!important}
.lp{--accent:ACCENT;--soft:SOFT;--ink:#111827;--body:#1f2937;--muted:#4b5563;--line:#e5e7eb;
max-width:780px;margin:0 auto;padding:6px 2px 40px;font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;
color:var(--body);font-size:17px;line-height:1.75;-webkit-font-smoothing:antialiased}
.lp *{font-family:inherit;box-sizing:border-box}
.lp-hero{display:flex;align-items:center;gap:20px;padding:24px 26px;border-radius:16px;margin:0 0 24px;
background:linear-gradient(135deg,var(--soft) 0%,#ffffff 70%);border:1px solid var(--line)}
.lp-hero .lp-logo{height:54px;width:auto;flex:none}
.lp-hero svg{width:46px;height:46px;flex:none;stroke:var(--accent);fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.lp-kicker{font-size:13px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--accent);margin:0}
.lp h1{font-size:32px;line-height:1.2;font-weight:700;color:var(--ink);margin:4px 0 6px;letter-spacing:-.01em}
.lp-meta{font-size:14px;color:var(--muted);margin:0}
.lp-summary{background:#f9fafb;border-left:4px solid var(--accent);padding:14px 18px;border-radius:0 12px 12px 0;margin:0 0 24px}
.lp-summary p{margin:0;font-size:16.5px}
.lp-toc{border:1px solid var(--line);border-radius:14px;padding:16px 22px;margin:0 0 30px}
.lp-toc p{margin:0;font-size:13px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.lp-toc ol{margin:8px 0 0;padding-left:20px;columns:2;column-gap:30px;font-size:15px;line-height:1.9}
.lp-toc a{text-decoration:none}
.lp-toc li{margin:0 0 2px;break-inside:avoid}
.lp h2{font-size:23px;line-height:1.35;font-weight:700;color:var(--ink);margin:38px 0 12px;padding-top:20px;border-top:1px solid var(--line);scroll-margin-top:90px}
.lp h3{font-size:18.5px;line-height:1.4;font-weight:600;color:var(--ink);margin:24px 0 8px}
.lp p,.lp li{font-size:17px;color:var(--body)}
.lp p{margin:0 0 14px}
.lp ul,.lp ol{padding-left:22px;margin:0 0 16px}
.lp li{margin:6px 0}
.lp a{color:var(--accent);text-decoration:underline;text-underline-offset:3px}
.lp strong{color:var(--ink)}
.lp table{width:100%;border-collapse:collapse;margin:16px 0 20px;font-size:15.5px;line-height:1.55}
.lp th,.lp td{border:1px solid var(--line);padding:10px 12px;text-align:left;vertical-align:top}
.lp th{background:#f3f4f6;font-weight:600;color:var(--ink)}
.lp-box{border:1px solid var(--line);border-radius:14px;padding:16px 20px;margin:18px 0;background:#fff}
.lp-box p:last-child{margin:0}
.lp a{text-transform:none!important;letter-spacing:normal!important}
.lp-related{margin-top:40px;padding:18px 22px;border-radius:14px;background:#f9fafb;border:1px solid var(--line)}
.lp .lp-related p{margin:0 0 10px!important;font-size:13px!important;font-weight:600!important;letter-spacing:.08em!important;text-transform:uppercase!important;color:var(--muted)!important}
.lp .lp-related ul{list-style:none!important;margin:0!important;padding:0!important;display:flex!important;flex-wrap:wrap!important;gap:8px!important}
.lp .lp-related li{margin:0!important;padding:0!important;list-style:none!important}
.lp .lp-related li::before,.lp .lp-related li::marker{content:none!important}
.lp .lp-related a{display:inline-block!important;padding:8px 14px!important;border:1px solid var(--line)!important;border-radius:999px!important;background:#fff!important;color:var(--ink)!important;text-decoration:none!important;font-size:15px!important;font-weight:500!important;line-height:1.3!important}
.lp .lp-related a:hover{border-color:var(--accent)!important;color:var(--accent)!important}
@media (max-width:640px){.lp{font-size:16px}.lp p,.lp li{font-size:16px}
.lp-hero{flex-direction:column;align-items:flex-start;padding:20px}.lp h1{font-size:26px}
.lp h2{font-size:21px}.lp-toc ol{columns:1}.lp table{font-size:14.5px}}"""


# ── Shared wording ───────────────────────────────────────────────────────────

def grievance_block():
    return f"""<div class="lp-box"><p><strong>Grievance Officer:</strong> {OWNER}<br>
<strong>Email:</strong> {MAIL}<br><strong>Location:</strong> {PLACE}<br>
We acknowledge every complaint within 24 hours and aim to resolve it within 15 days of receipt.</p></div>"""


def adsense_section():
    return f"""<h2 id="advertising">Advertising</h2>
<p>{N} shows advertising served by Google AdSense. This is how the site stays free to use.</p>
<ul>
<li>Third-party vendors, including Google, use cookies to serve ads based on your previous visits to this website and to other websites.</li>
<li>Google's use of advertising cookies enables it and its partners to serve ads to you based on your visits to this site and/or other sites on the internet.</li>
<li>You can opt out of personalised advertising by visiting Google's <a href="https://adssettings.google.com/" rel="nofollow noopener" target="_blank">Ads Settings</a>. You can also opt out of some third-party vendors' use of cookies for personalised advertising at <a href="https://www.aboutads.info/choices/" rel="nofollow noopener" target="_blank">www.aboutads.info</a>.</li>
<li>Google explains how it uses information from sites that use its services at <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow noopener" target="_blank">policies.google.com/technologies/partner-sites</a>.</li>
</ul>
<p>Advertisers do not pay us to write about them, and an ad on a page is not an endorsement.</p>"""


def rights_section():
    return f"""<h2 id="your-rights">Your rights</h2>
<p>Under the Digital Personal Data Protection Act, 2023 you can ask us to:</p>
<ul>
<li>give you a summary of the personal data we hold about you and what we do with it;</li>
<li>correct, complete or update it;</li>
<li>erase it, unless we must keep it to meet a legal obligation;</li>
<li>withdraw any consent you have given (this does not affect what we did before you withdrew it);</li>
<li>nominate another person to exercise these rights if you die or become unable to; and</li>
<li>have a grievance about your personal data addressed.</li>
</ul>
<p>Email {MAIL} from the address you used with us. We may ask you to confirm your identity before we act. If you are not satisfied with our reply, you may complain to the Data Protection Board of India. Visitors outside India have the rights their own law gives them, and we will honour them in the same way.</p>"""


def law_section():
    return f"""<h2 id="governing-law">Governing law and disputes</h2>
<p>These terms are governed by the laws of India. Before going to court, please email {MAIL} so we can try to resolve the matter informally within 30 days. Any dispute that cannot be resolved this way is subject to the exclusive jurisdiction of the courts at Hosur and Krishnagiri, Tamil Nadu, India.</p>"""


def liability_section(extra=""):
    return f"""<h2 id="no-warranty">No warranties</h2>
<p>The site and everything on it are provided <strong>"as is" and "as available"</strong>, without warranties of any kind, express or implied, including accuracy, completeness, fitness for a particular purpose, availability, or freedom from errors, viruses or interruptions. {extra}</p>
<h2 id="liability">Limitation of liability</h2>
<p>To the fullest extent permitted by law:</p>
<ul>
<li>{N} and its owner are not liable for any indirect, incidental, special, consequential or punitive loss, or for any loss of income, profit, opportunity, data or goodwill, arising from your use of the site or reliance on its content, even if told such loss was possible;</li>
<li>we are not liable for the content, products, services, conduct or decisions of any third party, including employers, recruiters, advertisers and linked websites; and</li>
<li>our total liability for any claim connected with the site is limited to <strong>₹1,000 (one thousand Indian rupees)</strong> or the amount you paid us in the 12 months before the claim, whichever is lower.</li>
</ul>
<p>Nothing in these terms excludes liability that cannot be excluded under Indian law.</p>
<h2 id="indemnity">Indemnity</h2>
<p>You agree to indemnify and hold harmless {N} and its owner against any claim, loss, liability, cost or expense (including reasonable legal fees) arising from your misuse of the site, your breach of these terms, or content you submit.</p>"""


# ── Page bodies ──────────────────────────────────────────────────────────────

def tj_privacy():
    return ("This policy explains what personal data TechJobs360 collects, why, who we share it with, and how you can control it.", f"""
<h2 id="who-we-are">Who we are</h2>
<p>{C['operator']}. For this policy, we are the "data fiduciary" for the personal data described below. Contact: {MAIL}.</p>
<h2 id="what-we-collect">What we collect</h2>
<h3>Information you give us</h3>
<ul>
<li><strong>Messages:</strong> your name, email address and what you write when you email us or use a contact form.</li>
<li><strong>Job postings:</strong> if you submit a job, the employer and contact details you provide.</li>
<li><strong>Tools:</strong> what you enter into our CV builder or salary calculators is used only to produce the result on your screen. Do not enter sensitive information you do not want processed.</li>
</ul>
<h3>Information collected automatically</h3>
<ul>
<li><strong>Technical data:</strong> IP address, browser and device type, pages viewed, referring page and time of visit, recorded by our hosting and security services.</li>
<li><strong>Cookies and similar technologies:</strong> used for the site to work, to measure visits and to show advertising. See our <a href="/cookie-policy/">Cookie Policy</a>.</li>
</ul>
<h3>What we do not collect</h3>
<p>When you apply for a job, you apply on the employer's or job board's own website. Your application, CV and contact details go to them, not to us. Their privacy policy applies.</p>
<h2 id="how-we-use">How we use it</h2>
<ul>
<li>to run, secure and improve the site and fix problems;</li>
<li>to reply to your messages and complaints;</li>
<li>to publish job postings you submit;</li>
<li>to measure which pages are useful, in aggregate;</li>
<li>to show advertising that keeps the site free; and</li>
<li>to meet legal obligations and protect our rights.</li>
</ul>
<p>We process personal data with your consent (for example, when you email us) or for the legitimate uses the Digital Personal Data Protection Act, 2023 allows, such as responding to a request you made or complying with law. We do not sell personal data.</p>
<h2 id="sharing">Who we share it with</h2>
<ul>
<li><strong>Service providers</strong> who run parts of the site for us: hosting, security, email, analytics (such as Google Analytics) and advertising (Google AdSense). They may process data outside India, under their own safeguards.</li>
<li><strong>Authorities</strong> when the law requires it, for example a court order or a lawful request from a government agency.</li>
<li><strong>A successor</strong> if the site is sold or transferred, under the same protections.</li>
</ul>
{adsense_section()}
<h2 id="retention">How long we keep it</h2>
<p>Messages are kept for up to 24 months, then deleted. Technical logs are kept for up to 12 months. Anything else is kept only as long as needed for the purpose it was collected for, or as long as the law requires.</p>
<h2 id="security">Security</h2>
<p>We use HTTPS, access controls and reputable providers. No system is perfectly secure; if a personal data breach affects you, we will notify you and the Data Protection Board of India as the law requires.</p>
{rights_section()}
<h2 id="children">Children</h2>
<p>TechJobs360 is meant for adults looking for work. It is not directed at children under 18 and we do not knowingly collect their personal data. If you believe a child has sent us personal data, email us and we will delete it.</p>
<h2 id="changes">Changes to this policy</h2>
<p>We will post any change here and update the date at the top. Significant changes will be highlighted on this page.</p>
<h2 id="grievance">Grievance Officer and contact</h2>
{grievance_block()}""")


def tj_terms():
    return ("The rules for using TechJobs360. By using the site you agree to them; if you do not agree, please do not use it.", f"""
<h2 id="about">About TechJobs360</h2>
<p>{C['operator']}. TechJobs360 is a job discovery website. We collect openings from employers' career pages, applicant tracking systems, job boards and partners, and link you to the original posting. We also publish career articles and free tools.</p>
<p><strong>We are not an employer, recruitment agency or placement agency.</strong> We do not take part in hiring decisions and we cannot guarantee interviews, offers or employment.</p>
<h2 id="no-fees">We never charge job seekers</h2>
<div class="lp-box"><p>TechJobs360 never asks job seekers for money: no registration fee, training fee, security deposit or "processing charge". Genuine employers do not ask for one either. If anyone asks you to pay for a job, do not pay, and report it to us at {MAIL} and to the National Cyber Crime portal (<a href="https://cybercrime.gov.in" rel="nofollow noopener" target="_blank">cybercrime.gov.in</a>, helpline 1930).</p></div>
<h2 id="listings">Job listings</h2>
<ul>
<li>Listings describe openings published by third parties. We check sources, but we do not verify every employer, role, salary or detail, and openings can close or change without notice.</li>
<li>You are responsible for checking an employer and an offer before you share personal information, sign anything or resign from a job.</li>
<li>Company names, logos and trade marks belong to their owners. We show them only to identify the employer of a listing; this does not imply any endorsement or partnership.</li>
<li>We may edit, refuse or remove any listing at any time.</li>
</ul>
<h2 id="employers">Employers who post jobs</h2>
<p>If you submit a job, you confirm that you are authorised to do so, that the posting is accurate and lawful, does not discriminate unlawfully, and does not ask candidates for money; and you grant us a non-exclusive, royalty-free licence to publish, format and share it. You are responsible for your hiring process and for complying with employment law.</p>
<h2 id="acceptable-use">Acceptable use</h2>
<p>You agree not to:</p>
<ul>
<li>use the site for anything unlawful, fraudulent or misleading;</li>
<li>post or send spam, malware, or content that infringes anyone's rights;</li>
<li>scrape, copy or republish the site or its listings in bulk, or access it with automated tools that put load on it, except search engines following our robots.txt;</li>
<li>try to break, probe or bypass the site's security; or</li>
<li>impersonate anyone or misrepresent your connection with an employer.</li>
</ul>
<h2 id="ip">Our content</h2>
<p>The site's design, articles, tools and original text are owned by {OWNER} and protected by the Copyright Act, 1957. You may read, share links to and quote short extracts with a link back. Anything more needs our written permission. See our <a href="/copyright-policy/">Copyright and Takedown Policy</a>.</p>
<h2 id="third-parties">Links and third parties</h2>
<p>Links take you to websites we do not control. Their terms and privacy policies apply, and we are not responsible for them. Advertising is provided by third parties and is not an endorsement.</p>
<h2 id="tools">Articles and tools</h2>
<p>Career articles, salary calculators and the CV builder give general information and estimates. They are not legal, tax, financial or career advice for your situation. Some articles are drafted with the help of AI tools under our <a href="/editorial-policy/">editorial policy</a>.</p>
{liability_section("Job listings may be inaccurate, out of date, filled, or withdrawn by the employer.")}
<h2 id="takedown">Complaints and takedown</h2>
<p>If something on the site is unlawful, infringes your rights or concerns you, contact our Grievance Officer. We act on valid complaints as the Information Technology Act, 2000 and the IT Rules, 2021 require.</p>
{grievance_block()}
<h2 id="termination">Suspension</h2>
<p>We may suspend or block access to anyone who breaks these terms, and we may change or discontinue any part of the site at any time.</p>
{law_section()}
<h2 id="general">General</h2>
<p>If any part of these terms is found unenforceable, the rest remains in force. Our not enforcing a term is not a waiver. We may update these terms by posting a new version here; continuing to use the site means you accept the update.</p>""")


def tj_disclaimer():
    return ("TechJobs360 helps you find jobs and understand your career options. Please read what we can and cannot promise.", f"""
<h2 id="listings">Job listings are third-party information</h2>
<p>Jobs on TechJobs360 come from employers' websites, applicant tracking systems, job boards and partners. We are not the employer and we are not a recruitment agency. We do not guarantee that any listing is accurate, current, genuine or still open, and we are not responsible for any employer's hiring decision, conduct or offer.</p>
<h2 id="fees">No fees, ever</h2>
<p>We never charge job seekers. Any request for money in connection with a job is a warning sign of fraud. Do not pay; report it to {MAIL} and to <a href="https://cybercrime.gov.in" rel="nofollow noopener" target="_blank">cybercrime.gov.in</a> (helpline 1930).</p>
<h2 id="salary">Salaries and calculators</h2>
<p>Salary figures in listings come from employers or are shown as "not disclosed". Our calculators give estimates from the numbers you enter and general rules; they are not tax, financial or legal advice. Check important decisions with a qualified professional and the official source.</p>
<h2 id="articles">Career articles</h2>
<p>Our articles give general information and opinions to help you think through your options. They are not professional advice for your circumstances. Some are drafted with the help of AI tools under our <a href="/editorial-policy/">editorial policy</a>; if you spot an error, tell us and we will correct it.</p>
<h2 id="logos">Company names and logos</h2>
<p>Company names, logos and trade marks belong to their owners. We use them only to identify who is hiring. Their use does not mean the company endorses or works with TechJobs360. Owners can ask us to remove them at {MAIL}.</p>
<h2 id="links">External links</h2>
<p>We link to other websites for convenience. We do not control them and are not responsible for their content, availability or privacy practices.</p>
<h2 id="liability">Limitation of liability</h2>
<p>You use the site and its information at your own risk. To the fullest extent permitted by law, TechJobs360 and its owner are not liable for any loss or damage arising from your use of, or reliance on, anything on this site. The full terms are in our <a href="/terms-of-service/">Terms of Service</a>.</p>""")


def cookie_policy():
    return (f"How {N} uses cookies and similar technologies, and how to control them.", f"""
<h2 id="what">What cookies are</h2>
<p>Cookies are small text files a website stores in your browser. Similar technologies include local storage and pixels. They let a site remember settings, measure visits and show relevant ads.</p>
<h2 id="which">Cookies we use</h2>
<table><thead><tr><th>Type</th><th>Why</th><th>Who sets them</th></tr></thead><tbody>
<tr><td>Essential</td><td>Make the site work: security, page caching, remembering choices such as dismissed notices.</td><td>{N}, our hosting and security providers</td></tr>
<tr><td>Analytics</td><td>Count visits and see which pages are useful, in aggregate.</td><td>Google Analytics or similar</td></tr>
<tr><td>Advertising</td><td>Show ads, limit how often you see the same ad, measure ad performance, and personalise ads where allowed.</td><td>Google AdSense and its partners</td></tr>
<tr><td>Embedded content</td><td>Fonts, videos or other content loaded from another service.</td><td>Google Fonts, YouTube and similar</td></tr>
</tbody></table>
<h2 id="google">Google advertising cookies</h2>
<p>Google and other third-party vendors use cookies to serve ads based on your previous visits to this and other websites. You can opt out of personalised advertising at Google's <a href="https://adssettings.google.com/" rel="nofollow noopener" target="_blank">Ads Settings</a>, or opt out of some vendors' cookies at <a href="https://www.aboutads.info/choices/" rel="nofollow noopener" target="_blank">www.aboutads.info</a>.</p>
<h2 id="control">How to control cookies</h2>
<p>You can block or delete cookies in your browser settings (for example, in Chrome: Settings, then Privacy and security, then Third-party cookies). Blocking essential cookies may stop parts of the site from working. Blocking advertising cookies does not remove ads; they just become less relevant.</p>
<h2 id="more">More information</h2>
<p>See our <a href="/privacy-policy/">Privacy Policy</a> for how we handle personal data, or email {MAIL}.</p>""")


def copyright_policy(extra=""):
    return (f"Who owns what on {N}, how you may use it, and how to ask us to remove material you believe infringes your rights.", f"""
<h2 id="ours">What we own</h2>
<p>The site's original articles, tools, design and graphics are owned by {OWNER} and protected by the Copyright Act, 1957 and international treaties. You may read them, link to them and quote short extracts with a link back to the page. Republishing, copying in bulk or using our content to train or feed other services needs written permission from {MAIL}.</p>
<h2 id="theirs">What belongs to others</h2>
<ul>
{extra}
<li><strong>Photos and images</strong> come from free licensed sources such as Pexels, Pixabay, Wikimedia Commons and Openverse, used under their licences and credited where the licence asks; or are made by us; or are generated with AI tools.</li>
<li><strong>Trade marks</strong> and logos belong to their owners and are used only to identify them. No endorsement is implied.</li>
<li><strong>Standards</strong> and other publications we refer to belong to their publishers; we cite them, we do not reproduce them.</li>
</ul>
<h2 id="takedown">Asking us to remove something</h2>
<p>We respect the rights of others and remove material promptly when a valid complaint shows it should not be here. Email {MAIL} with the subject "Takedown request" and include:</p>
<ol>
<li>your name, contact details, and your relationship to the rights owner;</li>
<li>the work you believe is infringed (or the trade mark, logo or personal information concerned);</li>
<li>the exact URL(s) on {D} where the material appears;</li>
<li>a statement that you believe in good faith the use is not authorised by the owner, its agent or the law; and</li>
<li>a statement that the information in your request is accurate and that you are the owner or authorised to act for them.</li>
</ol>
<p>We acknowledge requests within 24 hours and act on valid ones within 15 days, usually much sooner. Where a court or an authorised government agency directs us, we act within the time the law sets.</p>
<h2 id="counter">If your material was removed</h2>
<p>If you believe material was removed by mistake, email {MAIL} with the URL, the reason, and your contact details. We will review it and may restore the material if appropriate.</p>
<h2 id="no-claims">Good-faith use</h2>
<p>We use third-party material in good faith, under licence, for identification, or as fair dealing for reporting, criticism or review. If any use concerns you, please contact us first: we will fix or remove it without the need for any claim.</p>""")


def grievance_page():
    return (f"How to raise a complaint or concern about {N}, and what happens next.", f"""
<h2 id="officer">Grievance Officer</h2>
{grievance_block()}
<h2 id="what">What you can complain about</h2>
<ul>
<li>content on the site that you believe is unlawful, false, harmful, or infringes your rights;</li>
<li>how we handle your personal data;</li>
<li>a job listing you believe is fraudulent; or</li>
<li>anything else about the site and how it works.</li>
</ul>
<h2 id="how">How to complain</h2>
<p>Email {MAIL} with the subject "Grievance", the page URL, what the problem is, and how we can reach you. Attach any evidence that helps.</p>
<h2 id="next">What happens next</h2>
<ol>
<li>We acknowledge your complaint within 24 hours.</li>
<li>We review it and may ask you for more information.</li>
<li>We resolve it within 15 days of receipt and tell you what we did and why.</li>
</ol>
<p>This follows Rule 3(2) of the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021 and the grievance requirements of the Digital Personal Data Protection Act, 2023.</p>""")


def contact_page():
    note = ("<li><strong>Job applications:</strong> please apply on the employer's own page using the Apply button. We cannot forward CVs or applications.</li>"
            if SITE == "techjobs360" else
            "<li><strong>Consulting enquiries:</strong> tell us about your project, timeline and location, and we will reply with how we can help.</li>")
    return (f"The best way to reach {N} is email. We read every message.", f"""
<h2 id="email">Email</h2>
<div class="lp-box"><p style="font-size:20px;margin:0"><strong>{MAIL}</strong></p></div>
<p>We usually reply within two working days.</p>
<h2 id="topics">What to write about</h2>
<ul>
{note}
<li><strong>Corrections:</strong> send the page URL and what is wrong.</li>
<li><strong>Complaints and takedown requests:</strong> see our <a href="/grievance-officer/">Grievance Officer</a> page.</li>
<li><strong>Privacy requests:</strong> see our <a href="/privacy-policy/">Privacy Policy</a>.</li>
</ul>
<h2 id="where">Where we are</h2>
<p>{C['operator']}.</p>""")


def tj_editorial():
    # Borrowed from Avoltium (Arun, 22 Nov 2026: bring each site's strengths to
    # the other). Says only what the pipelines really do.
    return ("How TechJobs360 finds jobs, writes career guides and fixes mistakes.", f"""
<h2 id="jobs">How jobs get on the site</h2>
<ul>
<li>Listings come from employers' own career pages, their applicant tracking systems, public job boards and a few remote-work platforms. Each listing links to the original, and the Apply button goes to the employer or platform.</li>
<li>We keep a short summary only. The full job description stays with the employer.</li>
<li>Old and duplicate listings are removed automatically. If a job is closed or wrong, tell us and we take it down.</li>
<li>Some remote-platform links are <strong>referral links</strong>. They are labelled as referral links where they appear. Using them costs you nothing and never changes which jobs we show.</li>
</ul>
<h2 id="guides">How career guides are written</h2>
<ul>
<li>Career guides are drafted with the help of AI tools from an outline we set: one practical topic per guide, written for job seekers in plain English.</li>
<li>Before a guide is published, automatic checks look at its length, structure and figures. A guide that fails stays unpublished.</li>
<li>Guides must not invent statistics, salary figures, quotes or company rankings. For pay, they explain what drives it and where to check current ranges (for example the employer's offer, AmbitionBox, Glassdoor or LinkedIn Salary).</li>
<li>Guides are general career information, not legal, immigration, tax or financial advice.</li>
</ul>
<h2 id="who">Who runs TechJobs360</h2>
<p>TechJobs360 is run by Arun Babu, a mechanical engineer with more than 15 years in industry, who also publishes <a href="https://www.avoltium.in/" target="_blank" rel="noopener">Avoltium</a>, a site of plain-English guides on pumps, valves, water treatment, hydrogen and AI for engineers.</p>
<h2 id="independence">Independence</h2>
<p>No employer pays to appear in our job listings or career guides. Advertising, if shown, is served by Google and is kept separate from what we write.</p>
<h2 id="corrections">Corrections</h2>
<p>If something on TechJobs360 is wrong, out of date or unfair, email {MAIL} with the page link and what needs fixing. We correct factual mistakes as soon as we can and say so on the page when a change matters. Complaints under India's IT Rules 2021 can also go to our <a href="/grievance-officer/">Grievance Officer</a>.</p>""")


def av_privacy():
    return ("This policy explains what personal data Avoltium collects, why, who we share it with, and how you can control it.", f"""
<h2 id="who-we-are">Who we are</h2>
<p>{C['operator']}. For this policy, Avoltium is the "data fiduciary" for the personal data described below. Contact: {MAIL}.</p>
<h2 id="what-we-collect">What we collect</h2>
<h3>Information you give us</h3>
<ul>
<li><strong>Enquiries:</strong> your name, email, company, and what you tell us when you email us or use a contact form.</li>
<li><strong>Client work:</strong> business contact details and project information shared during a consulting engagement, handled under that engagement's agreement and confidentiality terms.</li>
<li><strong>Calculators:</strong> values you enter into our engineering calculators are used only to produce the result on your screen.</li>
</ul>
<h3>Information collected automatically</h3>
<ul>
<li><strong>Technical data:</strong> IP address, browser and device type, pages viewed, referring page and time of visit, recorded by our hosting and security services.</li>
<li><strong>Cookies:</strong> see our <a href="/cookie-policy/">Cookie Policy</a>.</li>
</ul>
<h2 id="how-we-use">How we use it</h2>
<ul>
<li>to reply to enquiries and prepare proposals;</li>
<li>to deliver and invoice consulting work, and keep the records tax law requires;</li>
<li>to run, secure and improve the website;</li>
<li>to measure which articles are useful, in aggregate;</li>
<li>to show advertising that helps fund free articles and tools; and</li>
<li>to meet legal obligations and protect our rights.</li>
</ul>
<p>We process personal data with your consent or for the legitimate uses the Digital Personal Data Protection Act, 2023 allows. We do not sell personal data and we do not add you to marketing lists without asking.</p>
<h2 id="sharing">Who we share it with</h2>
<ul>
<li><strong>Service providers:</strong> hosting, security, email, analytics and advertising (Google AdSense). Some process data outside India, under their own safeguards.</li>
<li><strong>Partners on a project:</strong> only with your agreement, and only what the work needs.</li>
<li><strong>Authorities and advisers:</strong> where the law requires it, and our accountant for tax compliance.</li>
</ul>
{adsense_section()}
<h2 id="retention">How long we keep it</h2>
<p>Enquiries that do not become projects are deleted after 24 months. Project and invoice records are kept for as long as tax and company law require (currently up to 8 years). Technical logs are kept for up to 12 months.</p>
<h2 id="security">Security</h2>
<p>We use HTTPS, access controls and reputable providers, and we treat client information as confidential. If a personal data breach affects you, we will notify you and the Data Protection Board of India as the law requires.</p>
{rights_section()}
<h2 id="children">Children</h2>
<p>This site is for engineers and businesses. It is not directed at children under 18 and we do not knowingly collect their personal data.</p>
<h2 id="changes">Changes to this policy</h2>
<p>We will post any change here and update the date at the top.</p>
<h2 id="grievance">Grievance Officer and contact</h2>
{grievance_block()}""")


def av_terms():
    return ("The rules for using avoltium.in. By using the site you agree to them; if you do not agree, please do not use it.", f"""
<h2 id="about">About Avoltium</h2>
<p>{C['operator']}. Avoltium provides independent engineering and AI consulting, and publishes articles, guides and calculators about hydrogen, pumps, valves, water treatment and engineering practice.</p>
<h2 id="information">Information, not professional advice</h2>
<p>Articles, figures, guides and calculators on this site are general information for engineers. They are not professional engineering, legal, safety or financial advice for your project. Designs, purchases, safety decisions and compliance must be checked by a qualified engineer against the applicable codes, the current edition of each standard, the manufacturer's data and local law. See our <a href="/disclaimer/">Disclaimer</a>.</p>
<h2 id="consulting">Consulting services</h2>
<p>Consulting work is provided only under a written proposal or agreement that sets out the scope, deliverables, fees, payment terms, confidentiality and liability for that work. Those terms prevail over anything on this website. Nothing on the site is an offer to provide services on particular terms.</p>
<h2 id="acceptable-use">Acceptable use</h2>
<p>You agree not to use the site unlawfully, copy or republish its content in bulk, scrape it with automated tools that put load on it, attempt to break its security, or submit content that infringes anyone's rights.</p>
<h2 id="ip">Intellectual property</h2>
<p>The site's articles, figures, calculators, design and the Avoltium name and logo are owned by {OWNER} and protected by the Copyright Act, 1957 and trade mark law. You may read, link to and quote short extracts with a link back. Anything more needs written permission. Standards and publications we refer to belong to their publishers; buy official copies from them. See our <a href="/copyright-policy/">Copyright and Takedown Policy</a>.</p>
<h2 id="third-parties">Links and third parties</h2>
<p>Links take you to websites we do not control; their terms apply and we are not responsible for them. Advertising is provided by third parties and is not an endorsement.</p>
{liability_section("Calculations, figures and summaries may contain errors and may not reflect the latest edition of a standard or current market conditions.")}
{law_section()}
<h2 id="general">General</h2>
<p>If any part of these terms is found unenforceable, the rest remains in force. Our not enforcing a term is not a waiver. We may update these terms by posting a new version here; continuing to use the site means you accept the update.</p>
<h2 id="contact">Contact and grievances</h2>
{grievance_block()}""")


def av_disclaimer():
    return ("Avoltium publishes engineering information to help you think and ask better questions. Please read what it is, and what it is not.", f"""
<h2 id="general">General information only</h2>
<p>Content on avoltium.in is general engineering information. It is not professional advice for any specific project, plant, product or site, and reading it does not create a client relationship. Always have designs, selections and safety decisions checked by a qualified, independent engineer against the applicable codes and regulations.</p>
<h2 id="calculators">Calculators and figures</h2>
<p>Our calculators, charts and worked examples use simplified models and typical values. Results are estimates for screening and learning, not for final design, procurement, financing or safety decisions. You are responsible for checking inputs, assumptions and results.</p>
<h2 id="standards">Standards and codes</h2>
<p>We name and summarise standards (such as ISO, API, ASME, IEC and others) to help you find the right document. Summaries may be simplified and may not reflect the current edition. Always use the official, current edition from the publisher.</p>
<h2 id="safety">Hydrogen and process safety</h2>
<p>Hydrogen, pressurised systems, rotating equipment and electrical systems are hazardous. Nothing on this site replaces a hazard study (such as HAZOP), a qualified safety review, or the requirements of your local authority.</p>
<h2 id="ai">AI-assisted content</h2>
<p>Some articles and images are drafted with the help of AI tools and checked under our <a href="/editorial-standards/">editorial standards</a>. Despite these checks, errors can occur. Tell us at {MAIL} and we will correct them; see <a href="/corrections/">Corrections and complaints</a>.</p>
<h2 id="links">External links and brands</h2>
<p>Links to other websites, and mentions of companies, products and trade marks, are for information only. They do not imply endorsement, and the trade marks belong to their owners.</p>
<h2 id="liability">Limitation of liability</h2>
<p>You use this site at your own risk. To the fullest extent permitted by law, Avoltium and its owner are not liable for any loss, damage, injury or claim arising from use of, or reliance on, any content, figure or calculator on this site. Full terms are in our <a href="/terms-and-conditions/">Terms and Conditions</a>.</p>""")


PAGES = {
    "techjobs360": [
        ("privacy-policy", "Privacy Policy", "shield", tj_privacy),
        ("terms-of-service", "Terms of Service", "scale", tj_terms),
        ("disclaimer", "Disclaimer", "info", tj_disclaimer),
        ("cookie-policy", "Cookie Policy", "cookie", cookie_policy),
        ("copyright-policy", "Copyright and Takedown Policy", "copy",
         lambda: copyright_policy('<li><strong>Job listings</strong> are written by employers and job boards and remain theirs. We show a summary and link to the original. Employers can ask us to change or remove a listing at any time.</li>')),
        ("grievance-officer", "Grievance Officer", "flag", grievance_page),
        ("editorial-standards", "Editorial Standards", "info", tj_editorial),
        ("contact", "Contact TechJobs360", "mail", contact_page),
    ],
    "avoltium": [
        ("privacy-policy", "Privacy Policy", "shield", av_privacy),
        ("terms-and-conditions", "Terms and Conditions", "scale", av_terms),
        ("disclaimer", "Disclaimer", "info", av_disclaimer),
        ("cookie-policy", "Cookie Policy", "cookie", cookie_policy),
        ("copyright-policy", "Copyright and Takedown Policy", "copy", copyright_policy),
        ("grievance-officer", "Grievance Officer", "flag", grievance_page),
    ],
}
RELATED = [("privacy-policy", "Privacy"), (C["terms_slug"], "Terms"), ("disclaimer", "Disclaimer"),
           ("cookie-policy", "Cookies"), ("copyright-policy", "Copyright & takedown"),
           ("grievance-officer", "Grievances"), (C["contact_slug"], "Contact")]


def render(slug, title, icon, summary, body, logo_url):
    toc = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body)
    toc_html = ("<nav class=\"lp-toc\"><p>On this page</p><ol>" +
                "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in toc) + "</ol></nav>") if len(toc) > 3 else ""
    logo = (f'<img class="lp-logo" src="{html.escape(logo_url)}" alt="{N} logo" width="160" height="54">'
            if logo_url else f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg>')
    related = "<ul>" + "".join(f'<li><a href="/{s}/">{t}</a></li>' for s, t in RELATED if s != slug) + "</ul>"
    return (f'<style>{CSS.replace("ACCENT", C["accent"]).replace("SOFT", C["soft"])}</style>\n'
            f'<div class="lp google-anno-skip" data-google-anno-skip="true">'
            f'<header class="lp-hero">{logo}<div><p class="lp-kicker">{N} · Legal</p><h1>{html.escape(title)}</h1>'
            f'<p class="lp-meta">Last updated {UPDATED} · Questions: {MAIL}</p></div></header>'
            f'<div class="lp-summary"><p>{summary}</p></div>{toc_html}{body}'
            f'<nav class="lp-related" aria-label="Related policies"><p>Related policies</p>{related}</nav></div>')


# ── WordPress ────────────────────────────────────────────────────────────────

def wp(method, route, body=None, params=None):
    auth = "Basic " + base64.b64encode(f"{C['user']}:{C['pw']}".encode()).decode()
    url = f"{WP}/?rest_route=/wp/v2/{route}" + ("&" + urllib.parse.urlencode(params) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": auth, "User-Agent": "Mozilla/5.0", **({"Content-Type": "application/json"} if data else {})})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode())


def site_logo():
    try:
        req = urllib.request.Request(f"{WP}/wp-json/", headers={"User-Agent": "Mozilla/5.0"})
        idx = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        if idx.get("site_logo"):
            return wp("GET", f"media/{idx['site_logo']}", params={"_fields": "source_url"})["source_url"]
    except Exception as e:
        print(f"logo lookup: {e}")
    if SITE == "avoltium":
        return WP + "/wp-content/uploads/2026/03/cropped-logoseems_-removebg-preview-1.png"
    return ""


def email_fixes(execute, backup):
    """TechJobs360: every address on a page becomes hello@techjobs360.com."""
    if SITE != "techjobs360":
        return
    pages = wp("GET", "pages", params={"per_page": 100, "context": "edit", "_fields": "id,slug,content"})
    for p in pages:
        raw = p["content"]["raw"]
        new = re.sub(r"\b(?!hello@)[A-Za-z0-9._%+-]+@techjobs360\.com\b", E, raw)
        new = new.replace("rahul.sharma@gmail.com", "you@example.com")
        if new != raw:
            print(f"  email fix on /{p['slug']}/")
            if execute:
                backup.setdefault(str(p["id"]), raw)
                wp("POST", f"pages/{p['id']}", {"content": new})


def footer_links(execute):
    """Add the policy pages to any footer menu that lacks them."""
    try:
        menus = wp("GET", "menus", params={"per_page": 50})
    except Exception as e:
        print(f"menus: {e}")
        return
    want = [("privacy-policy", "Privacy Policy"), (C["terms_slug"], "Terms"), ("disclaimer", "Disclaimer"),
            ("cookie-policy", "Cookie Policy"), ("copyright-policy", "Copyright & Takedown"),
            ("grievance-officer", "Grievance Officer")]
    for m in menus:
        where = " ".join(m.get("locations") or []) + " " + (m.get("name") or "")
        name = (m.get("name") or "").lower()
        if "company" not in name or not m.get("locations"):
            continue   # policy links belong in the company footer only
        items = wp("GET", "menu-items", params={"menus": m["id"], "per_page": 100, "_fields": "id,url,title"})
        have = " ".join((i.get("url") or "") for i in items)
        for slug, label in want:
            if f"/{slug}" in have or (slug.startswith("terms") and "/terms-" in have):
                continue
            print(f"  footer menu '{m.get('name')}': add {label}")
            if execute:
                wp("POST", "menu-items", {"title": label, "url": f"{WP}/{slug}/", "type": "custom",
                                          "menus": m["id"], "status": "publish", "menu_order": 100})


def remove_footer_links(menu_names):
    """Undo: take our policy links out of the named menus."""
    ours = ("/privacy-policy/", "/terms-of-service/", "/terms-and-conditions/", "/disclaimer/",
            "/cookie-policy/", "/copyright-policy/", "/grievance-officer/")
    for m in wp("GET", "menus", params={"per_page": 50}):
        if (m.get("name") or "") not in menu_names:
            continue
        for i in wp("GET", "menu-items", params={"menus": m["id"], "per_page": 100, "_fields": "id,url,menu_order"}):
            if i.get("menu_order") == 100 and any((i.get("url") or "").endswith(o) for o in ours):
                wp("DELETE", f"menu-items/{i['id']}", params={"force": "true"})
                print(f"  removed {i['url']} from '{m['name']}'")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--remove-footer-links", default="", help="comma-separated menu names to undo")
    args = ap.parse_args()
    if args.remove_footer_links:
        remove_footer_links([x.strip() for x in args.remove_footer_links.split(",")])
        return 0
    logo = site_logo()
    print(f"{N}: logo {logo or '(none, using icons)'}")
    os.makedirs("legal_preview", exist_ok=True)
    backup = {}
    for slug, title, icon, fn in PAGES[SITE]:
        summary, body = fn()
        content = render(slug, title, icon, summary, body, logo)
        with open(f"legal_preview/{slug}.html", "w", encoding="utf-8") as fh:
            fh.write(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                     f"<title>{html.escape(title)}</title><body style='margin:0;padding:16px;background:#fff'>{content}</body>")
        existing = wp("GET", "pages", params={"slug": slug, "status": "publish,draft,private", "context": "edit",
                                              "_fields": "id,content"})
        print(f"  /{slug}/ {'update' if existing else 'create'} ({len(content)} chars)")
        if not args.execute:
            continue
        if existing:
            backup[str(existing[0]["id"])] = existing[0]["content"]["raw"]
            wp("POST", f"pages/{existing[0]['id']}", {"title": title, "content": content, "status": "publish"})
        else:
            wp("POST", "pages", {"title": title, "slug": slug, "content": content, "status": "publish"})
    email_fixes(args.execute, backup)
    footer_links(args.execute)
    if args.execute:
        with open("legal_backup.json", "w", encoding="utf-8") as fh:
            json.dump(backup, fh)
        print(f"Done; {len(backup)} old page bodies saved to legal_backup.json")
    else:
        print("Dry run: previews in legal_preview/; nothing changed.")


if __name__ == "__main__":
    sys.exit(main())
