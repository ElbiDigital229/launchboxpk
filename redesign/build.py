#!/usr/bin/env python3
"""Build the Dec 2026 redesign into ../site from the Claude Design canvas.

Source of the look: design/*.dc.html (copied from
https://claude.ai/code/artifact/3c4b8848-3467-4160-95ba-7ed82e7ad835).
Source of the words for the blog, FAQ and legal pages: data/*.json (the same
files the Drive builders use). SEO heads (title, description, canonical,
schema, GA4 + Meta pixel) are kept from the live page at each URL.

    python3 redesign/build.py            # writes the 16 designed pages + 25 posts

Fact fixes (hours, cabin minimum, amenities we don't have) live in FIXES and
PAGE_FIXES. Every fix must match, so a changed design fails loudly here
instead of shipping a wrong claim.
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent / "site"
DESIGN = HERE / "design"
DATA = HERE / "data"
BASE = "https://www.launchboxpk.com"
ACCENT = "#D8B24C"
EMAIL = "contact@launchboxpk.com"

# design artboard -> live path ("" = homepage)
PAGES = {
    "Main": "", "About": "about", "Careers": "careers", "Blog": "blog",
    "Contact": "contact", "FAQ": "faq", "Privacy": "privacy", "Terms": "terms",
    "Gallery": "gallery", "Flexible": "flexible-desk", "Dedicated": "dedicated-desk",
    "Private": "private-cabins", "MeetingRoom": "meeting-room", "Events": "events",
    "Custom": "custom-plans", "Pricing": "pricing", "OurCommunity": "our-community",
    "DhaPhase5": "dha-phase-5", "CoworkingDhaLahore": "coworking-dha-lahore",
    "CoworkingSpaceLahore": "coworking-space-lahore",
}

# Pages that don't exist on the live site yet: head is generated.
NEW_HEADS = {
    "gallery": ("Gallery: Inside Launchbox Coworking, DHA Phase 5 Lahore",
                "Photos of Launchbox coworking in DHA Phase 5, Lahore: open desks, private cabins, the lounge and the people who work here."),
    "meeting-room": ("Meeting Room in DHA Phase 5, Lahore | Launchbox",
                     "Book a private meeting room at Launchbox, DHA Phase 5 Lahore, by the hour, half day or full day. Screen, fast internet, backup power, tea and coffee."),
    "events": ("Event Space in DHA Phase 5, Lahore | Launchbox",
               "Host a workshop, meetup, launch or training day at Launchbox, DHA Phase 5 Lahore. Fast internet, backup power, tea and coffee for your guests."),
    "custom-plans": ("Custom Office Plans in DHA Phase 5, Lahore | Launchbox",
                     "Need a bigger team space, a night shift or a project room for a few months? Tell Launchbox what you need and we'll put a plan and a price on it."),
}

IMAGES = {f"/_blob/{k}": f"/{v}.webp" for k, v in json.loads((HERE / "images.json").read_text()).items()}

# Empty picture slots in the design, filled with real photos already on the site.
SLOTS = {
    "The floor at night, lights on": "/cabin-1-hero-through-glass.webp",
    "The entrance, from the street": "/dha-hero.webp",
    "The terrace": "/community-hero.webp",
    "Phone booth": "/img-home-hero.webp",
    "Meeting room wide shot": "/about-cta.webp",
    "Screen and whiteboard": "/contact-hero.webp",
    "Speaker presenting": "/community-event.webp",
    "Guests on the terrace": "/community-cake.webp",
    "The terrace in the evening": "/img-home-faq.webp",
    "Tea tray on the table": "/img-home-faq.webp",
    "Cabin door with a name on it": "/cabin-5-corridor.webp",
    "Cabin set up for a project team": "/cabin-4-6-person-yellow.webp",
    "Team at work inside": "/cabin-10-yellow-team-lively.webp",
    "Desk close-up": "/img-home-why.webp",
    "Desk details: lamp, notebook, mug": "/lahore-shift.webp",
    "Locker": "/desk-room.webp",
}
SLOT_ALT = {  # the slot labels describe what the designer wanted; say what the photo shows
    "The floor at night, lights on": "A private cabin seen through the glass",
    "The entrance, from the street": "The Launchbox sign on the building",
    "The terrace": "The lounge with long tables",
    "Guests on the terrace": "Members gathered round a cake in the lounge",
    "The terrace in the evening": "Members talking over tea in the lounge",
    "Tea tray on the table": "Members talking over tea in the lounge",
    "Locker": "A desk room with storage",
}
MAP = ('<iframe title="Launchbox on the map" loading="lazy" referrerpolicy="no-referrer-when-downgrade" '
       'src="https://www.google.com/maps/embed?origin=mfe&amp;pb=!1m3!2m1!1sLaunchbox+Coworking+DHA+Phase+5+Lahore!6i16" '
       'style="position: absolute; inset: 0; width: 100%; height: 100%; border: 0"></iframe>')

HOURS_SHORT = "Mon&ndash;Sat, 9 AM to 9 PM"
LOGO = '<img src="/logo-mark.svg" alt="" width="30" height="30" style="display: block; border-radius: 7px">'

# (old, new) on every page. Count is not checked: not every page has every line.
FIXES = [
    ("Open to members 24 hours, every day", "Open Mon&ndash;Sat, 9 AM to 9 PM &middot; private cabins 24/7"),
    ("Members: 24 hours, every day<br>Visits: [YOUR VISITING HOURS]",
     "Mon&ndash;Sat: 9 AM to 9 PM<br>Sunday: closed<br>Private cabins: 24/7"),
    ("24-hour member access", "Open Mon&ndash;Sat, 9 AM to 9 PM"),
    ("Lounge, terrace and phone booth", "Lounge, kitchen and phone booths"),
    ("Free parking", "Parking nearby"),
    ("A lockable room for teams of five or more.", "A lockable room for teams of four or more."),
    ("The lounge and terrace, for your event.", "The lounge, for your event."),
    ("for teams of five or more", "for teams of four or more"),
    ("Five people minimum.", "Four people minimum."),
    ("Five or more", "Four or more"),
    ("five or more", "four or more"),
    ("Five people or more", "Four people or more"),
    ("Open desks, private cabins, a lounge, a cafe and a terrace.", "Open desks, glass cabins, meeting rooms and a lounge."),
    ("Yes. Members have access 24 hours a day, every day.",
     "We're open Monday to Saturday, 9 AM to 9 PM. Private cabin teams can arrange 24/7 access."),
    ("Launchbox members have access 24 hours a day, every day.",
     "Launchbox is open Monday to Saturday, 9 AM to 9 PM, and private cabin teams can arrange 24/7 access."),
    ("Members have access 24 hours a day.", "Monday to Saturday, 9 AM to 9 PM. Private cabin teams can arrange 24/7 access."),
    ("Parking is free, so the day", "Parking is close by, so the day"),
    ("Parking is free.", "Parking is available near the building."),
    ("There is a phone booth, plus a lounge and a terrace.", "There are phone booths and a lounge."),
    ("free parking, and use of the lounge, terrace and phone booth.", "parking nearby, and use of the lounge, kitchen and phone booths."),
    ("and free parking.", "and parking nearby."),
    ("Two floors in Phase 5, with", "One building in Phase 5, with"),
    ("[YOUR DAY PASS HOURS]", "Mon&ndash;Sat, 9&ndash;9"),
    ("[YOUR DEPOSIT AND NOTICE TERMS]",
     "No. We don't take a security deposit on any plan. You pay for the month you're using, due at the start of each billing month."),
    ("[YOUR PAYMENT METHODS]", "Bank transfer, JazzCash, EasyPaisa or cash."),
    ("[YOUR EMAIL]", EMAIL),
    ("[YOUR VISITING HOURS]", HOURS_SHORT),
    # amenities we can't show: the space has no terrace or foosball table
    (">Terrace<", ">Kitchen<"),
    (">Foosball<", ">Meeting rooms<"),
]

# the dark stat strips: (label regex, replacement number + label)
STAT_FIXES = [
    (r'>24(</div><div style="color: #D5E2D6">)hours of member access, every day<', r'>24/7\1access for private cabin teams<'),
    (r'>2(</div><div style="color: #D5E2D6">)floors in DHA (?:Phase 5|Lahore)<', r'>4.9\1stars on Google, from 35 reviews<'),
    (r'>0(</div><div style="color: #D5E2D6">)rupees to park<', r'>0\1rupees security deposit, on any plan<'),
]

# (old, new) for one page; each must match at least once.
PAGE_FIXES = {
    "Main": [
        (">Open all night<", ">Private cabins<"),
        ('<a href="#pricing" style="background: #FFFFFF; padding: 22px 24px', '<a href="/day-pass" style="background: #FFFFFF; padding: 22px 24px'),
        ("The door opens at <span", "Cabin teams get in at <span"),
        ("Members get in around the clock,", "Private cabin teams get in around the clock,"),
        (">24-hour access<", ">24/7 for cabins<"),
        ("Two floors in DHA. A desk", "One building in DHA Phase 5. A desk"),
    ],
    "About": [
        ("We opened Launchbox in [YEAR OPENED] to give", "We opened Launchbox in DHA Phase 5 to give"),
        ("We run two floors in DHA: open desks with room between them, private cabins for teams, a lounge and a terrace.",
         "We run one building in DHA Phase 5: open desks with room between them, private glass cabins for teams, meeting rooms and a lounge."),
    ],
    "Pricing": [
        (">24-hour access<", ">Mon&ndash;Sat, 9 AM to 9 PM<"),
    ],
    "OurCommunity": [
        ("Or the lounge, or the terrace.", "Or the lounge."),
        (">Night owls welcome<", ">Late finishers<"),
        ("Members can come in at any hour. Keep it calm for whoever else is working late.",
         "Cabin teams can stay late. Keep it calm for whoever else is still working."),
        (">Air on the terrace<", ">Tea in the lounge<"),
        (">Ping pong and foosball<", ">Ping pong<"),
    ],
    "DhaPhase5": [
        ("[NEAREST LANDMARK], [X] minutes away", "Penta Square mall, a few minutes&rsquo; drive"),
        ('<div style="font-size: 19px">Free</div>', '<div style="font-size: 19px">Available near the building</div>'),
        ("Two floors on the <span", "One building on the <span"),
    ],
    "CoworkingDhaLahore": [
        ("open around the clock.</h1>", "built for real work.</h1>"),
    ],
    "Gallery": [
        ("Two floors, a lounge, a cafe and the people who work here.",
         "Open desks, glass cabins, the lounge and the people who work here."),
    ],
    "Dedicated": [
        (">Night-shift workers<", ">Heavy setups<"),
        ("Your clients are abroad. Your desk is ready at whatever hour they wake up.",
         "Two screens, a dock and a keyboard you like. Set it up once and leave it."),
    ],
    "Private": [
        ("Cabin sizes: [CABIN SIZES AVAILABLE]", "Cabins for teams of 4 to 6"),
    ],
    "Custom": [
        ("Team size, from five people up", "Team size, from four people up"),
    ],
    "Events": [
        ("in the lounge and out on the terrace.", "in the lounge."),
        ("Lounge and terrace", "The lounge"),
        ("Good events need good rooms. A terrace helps.", "Good events need good rooms, and power that stays on."),
        ("The lounge and the terrace", "The lounge"),
        ("Room for up to [CAPACITY] guests", "Room for your guests: tell us how many"),
        ("[PRICE]", "On request"),
    ],
    "MeetingRoom": [
        ("[PRICE]", "On request"),
        ("Seats for [NUMBER] people", "A table for the whole team"),
    ],
}

ROLES = [  # live /careers
    ("Sales Executive", "Sales &middot; Full-time &middot; DHA Phase 5, Lahore", "/careers/sales"),
    ("HR Manager: Culture &amp; Hiring", "People &middot; Full-time &middot; DHA Phase 5, Lahore", "/careers/hr-manager"),
    ("Content Creators", "Marketing &middot; Freelance &middot; DHA Phase 5, Lahore", "/careers/content-creator"),
]

EXTRA_CSS = """
html{-webkit-text-size-adjust:100%}
.prose{max-width:700px;margin:0 auto;font-size:19px;color:#2A342E;line-height:1.6}
.prose>*{margin:0 0 22px}
.prose h2{font-family:'Instrument Serif','Iowan Old Style',Georgia,serif;font-weight:400;letter-spacing:-0.02em;line-height:1.08;font-size:32px;padding-top:16px;color:#14201A;scroll-margin-top:24px}
.prose h3{font-size:21px;font-weight:600;color:#14201A}
.prose ul,.prose ol{padding-left:1.2em}.prose li{margin-bottom:8px}
.prose a{color:#2A6B4A;text-underline-offset:3px}
.prose blockquote{border-left:2px solid #D8B24C;padding-left:20px;font-style:italic;color:#55615A}
.prose img{max-width:100%;height:auto;border-radius:3px}
.prose table{border-collapse:collapse;width:100%;font-size:16px;display:block;overflow-x:auto}
.prose th,.prose td{border-bottom:1px solid #DDD7C8;padding:10px 12px;text-align:left}
.lb-note{margin:0;font-size:15px;color:#55615A}.lb-note a{color:#2A6B4A}
.lb-sent[hidden]{display:none!important}
.wa-float{position:fixed;right:24px;bottom:24px;z-index:50;width:60px;height:60px;border-radius:50%;background:#25d366;display:grid;place-items:center;box-shadow:0 4px 12px rgba(0,0,0,.18),0 10px 28px rgba(37,211,102,.35);transition:transform .2s ease}
.wa-float:hover{transform:scale(1.06)}
@media (max-width:720px){.wa-float{right:16px;bottom:16px;width:54px;height:54px}}
@media print{.wa-float{display:none}}
"""

# Same floating WhatsApp button as the live site (the click tracker counts it as whatsapp_click).
WA_FLOAT = """<a class="wa-float" href="https://wa.me/923070555515" target="_blank" rel="noopener" aria-label="Chat with Launchbox on WhatsApp">
<svg viewBox="0 0 32 32" width="30" height="30" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 27l1.8-5.4A11.5 11.5 0 1 1 11 25.6z"/><path d="M12.2 10.6c.4-.4 1-.4 1.3.1l1.1 2c.2.4.1.9-.2 1.2l-.6.6c.6 1.5 1.8 2.7 3.3 3.3l.6-.6c.3-.3.8-.4 1.2-.2l2 1.1c.5.3.5.9.1 1.3l-.8.8c-.7.7-1.8.9-2.7.5a11 11 0 0 1-5.9-5.9c-.4-.9-.2-2 .5-2.7z" fill="#fff" stroke="none"/></svg>
</a>"""

ENQUIRY_JS = """<script>
document.querySelectorAll('form.lb-enquiry').forEach(function (form) {
  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    var btn = form.querySelector('button[type=submit]'), note = form.querySelector('.lb-note');
    var f = new FormData(form), name = f.get('name') || '', phone = f.get('phone') || '';
    var plan = f.get('plan') || form.dataset.plan || 'Not sure yet';
    var extra = [];
    form.querySelectorAll('input,select,textarea').forEach(function (el) {
      if (['name', 'phone', 'email', 'plan', 'message', 'website'].indexOf(el.name) < 0 && el.value) {
        var l = form.querySelector('label[for="' + el.id + '"]'); extra.push((l ? l.textContent : el.name) + ': ' + el.value);
      }
    });
    var message = extra.concat(f.get('message') ? [f.get('message')] : []).join('\\n');
    var wa = 'https://wa.me/923070555515?text=' + encodeURIComponent('Hi Launchbox, I would like to book a tour.\\n\\nName: ' + name + '\\nPhone: ' + phone + '\\nInterested in: ' + plan + (message ? '\\n' + message : ''));
    var label = btn.textContent; btn.disabled = true; btn.textContent = 'Sending\\u2026'; note.hidden = true;
    try {
      var r = await fetch('/api/enquiry', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name, phone: phone, email: f.get('email') || '', plan: plan, message: message, website: f.get('website') || '', page: location.pathname }) });
      var d = await r.json();
      if (!r.ok || !d.ok) throw new Error(d.error || r.status);
      if (typeof window.lbTrack === 'function') window.lbTrack('book_visit_click', { link_url: 'enquiry_form', link_text: 'Enquiry form', page_path: location.pathname });
      form.reset(); form.hidden = true;
      var sent = form.parentNode.parentNode.querySelector('.lb-sent'); if (sent) sent.hidden = false;
    } catch (err) {
      btn.disabled = false; btn.textContent = label;
      if (typeof window.lbTrack === 'function') window.lbTrack('whatsapp_click', { link_url: 'enquiry_form_fallback', link_text: 'Enquiry form', page_path: location.pathname });
      window.open(wa, '_blank', 'noopener');
      note.innerHTML = 'That didn\\u2019t go through, so we opened WhatsApp with your details. <a href="' + wa + '" target="_blank" rel="noopener">Open WhatsApp</a>.';
      note.hidden = false;
    }
  });
});
</script>"""

HONEYPOT = ('<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" '
            'style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">')


def url_of(path):
    return f"/{path}" if path else "/"


def link_map():
    m = {f"{k}.dc.html": url_of(v) for k, v in PAGES.items()}
    m["BlogPost.dc.html"] = "/blog"
    return m


def read_design(name):
    s = (DESIGN / f"{name}.dc.html").read_text()
    helmet = re.search(r"<helmet>(.*?)</helmet>", s, re.S).group(1)
    fonts = re.search(r'<link href="https://fonts.googleapis.com[^>]*>', helmet).group(0)
    css = re.search(r"<style>(.*?)</style>", helmet, re.S).group(1)
    body = s[s.find("</helmet>") + len("</helmet>"):s.find("</x-dc>")].strip()
    return fonts, css, body


def must_replace(s, old, new, where):
    if old not in s:
        raise SystemExit(f"[{where}] design text not found: {old[:80]!r}")
    return s.replace(old, new)


def fill_slot(m):
    style, label = m.group(1), m.group(2).strip()
    if label == "Map of the location":
        return f'<div style="{style}; position: relative; overflow: hidden">{MAP}</div>'
    if label == "Team photo":  # About's team section is dropped (no names on record)
        return m.group(0)
    src = SLOTS.get(label)
    if not src:
        raise SystemExit(f"no photo for picture slot {label!r}")
    alt = html.escape(SLOT_ALT.get(label, label))
    return (f'<div class="ph" style="{style}; position: relative; overflow: hidden">'
            f'<img src="{src}" alt="{alt}" loading="lazy" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block"></div>')


def common(name, body):
    body = body.replace("{{accent}}", ACCENT)
    for old, new in IMAGES.items():
        body = body.replace(old, new)
    body = re.sub(r'<div data-picture-slot(?:="contain")? style="([^"]*)">([^<]*)</div>', fill_slot, body)
    for old, new in link_map().items():
        body = body.replace(f'href="{old}"', f'href="{new}"')
    body = body.replace('href="#top"', 'href="/"')
    # nav Spaces / Pricing point at the homepage sections from every page
    body = re.sub(r'href="/"( style="text-decoration: none; padding: 12px 0[^"]*">Spaces<)', r'href="/#spaces"\1', body)
    body = re.sub(r'href="/"( style="text-decoration: none; padding: 12px 0[^"]*">Pricing<)', r'href="/#pricing"\1', body)
    body = body.replace('href="#visit" style="background: #0C2118; color: #FFFFFF; min-height: 44px',
                        'href="/contact" style="background: #0C2118; color: #FFFFFF; min-height: 44px')
    # logo: the live lime squircle instead of the design's gold square
    body = re.sub(r'<span aria-hidden="true" style="width: 10px; height: 10px; background: var\(--a, #D8B24C\); display: block"></span>',
                  LOGO, body, count=1)
    for old, new in FIXES:
        body = body.replace(old, new)
    for pat, new in STAT_FIXES:
        body = re.sub(pat, new, body)
    for old, new in PAGE_FIXES.get(name, []):
        body = must_replace(body, old, new, name)
    # footer: add the email; the canvas links the area pages in the bottom strip
    body = must_replace(body, '>Instagram @launchboxpk</a></div>',
                        f'>Instagram @launchboxpk</a><a href="mailto:{EMAIL}" style="padding: 9px 0; color: #FFFFFF">{EMAIL}</a></div>', name)
    # live nav/footer pages the canvas has no slot for: keep them linked from every page
    body = must_replace(body, '<div class="m" style="color: #9DC7A6; padding-bottom: 8px">Spaces</div>',
                        '<div class="m" style="color: #9DC7A6; padding-bottom: 8px">Spaces</div><a href="/day-pass" style="padding: 9px 0; color: #FFFFFF">Day pass</a>', name)
    body = must_replace(body, '<a href="/careers" style="padding: 9px 0; color: #FFFFFF">Careers</a>',
                        '<a href="/careers" style="padding: 9px 0; color: #FFFFFF">Careers</a><a href="/services" style="padding: 9px 0; color: #FFFFFF">Services</a>', name)
    body = tighten(body)
    return body


# The canvas is airy: most sections fill a laptop screen on their own. Scale the
# vertical rhythm down so two or three sections share a viewport.
TIGHT = {"padding": 0.55, "margin-top": 0.6, "gap": 0.65, "font-size": 0.82, "height": 0.8}


def _scale_px(val, f, floor):
    def one(m):
        n = float(m.group(1))
        if abs(n) < floor:
            return m.group(0)
        return f"{round(n * f)}px"
    return re.sub(r"(-?\d+(?:\.\d+)?)px", one, val)


def _scale_vw(val, f):
    return re.sub(r"(-?\d+(?:\.\d+)?)vw", lambda m: f"{round(float(m.group(1)) * f, 2)}vw", val)


def tighten(body):
    def decl(m):
        prop, val = m.group(1), m.group(2)
        key = "padding" if prop.startswith("padding") else prop
        f = TIGHT.get(key)
        if not f:
            return m.group(0)
        if key == "font-size":
            big = re.search(r"clamp\([^)]*,\s*(\d+)px\)", val)
            if not big or int(big.group(1)) < 60:  # only display headings
                return m.group(0)
            return f"{prop}: {_scale_vw(_scale_px(val, f, 0), f)}"
        if key == "height" and "clamp(" not in val:
            return m.group(0)
        # side padding uses max(20px, calc(50% - 620px)): leave the horizontal gutter alone
        val = re.sub(r"max\(20px, calc\(50% - 620px\)\)", "§GUTTER§", val)
        val = _scale_vw(_scale_px(val, f, 40), f)
        return f"{prop}: {val.replace('§GUTTER§', 'max(20px, calc(50% - 620px))')}"
    return re.sub(r'style="([^"]*)"',
                  lambda s: 'style="' + re.sub(r"(padding(?:-top|-bottom)?|margin-top|gap|font-size|height):\s*([^;]+)", decl, s.group(1)) + '"',
                  body)


def forms(name, body, plan):
    """sc-if sent/not-sent pair -> a real form posting to /api/enquiry."""
    body = re.sub(r'<sc-if value="\{\{ notSent \}\}"[^>]*>', '<div class="lb-form">', body)
    body = re.sub(r'<sc-if value="\{\{ sent \}\}"[^>]*>', '<div class="lb-sent" hidden>', body)
    body = body.replace("</sc-if>", "</div>")
    body = must_replace(body, '<form onSubmit="{{ send }}" style="',
                        f'<form class="lb-enquiry" data-plan="{plan}" style="position: relative; ', name)
    body = must_replace(body, "</form>", f'{HONEYPOT}<p class="lb-note" role="status" hidden></p></form>', name)
    return body


def section_around(s, needle):
    i = s.index(needle)
    a = s.rindex("<section", 0, i)
    b = s.index("</section>", i) + len("</section>")
    return a, b


# ---------- page bodies that come from data ----------

def blog_posts():
    posts = json.loads((DATA / "blog-data.json").read_text())
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def card_from(template, post):
    img = "/" + post["img"].rsplit(".", 1)[0] + ".webp"
    t = re.sub(r'<img src="[^"]*" alt="[^"]*"', f'<img src="{img}" alt="" loading="lazy"', template, count=1)
    t = re.sub(r'(<div class="m"[^>]*>)[^<]*(</div>)', lambda m: m.group(1) + html.escape(post["category"]) + m.group(2), t, count=1)
    t = re.sub(r'(<a href=")/blog("[^>]*>)[^<]*(</a>)',
               lambda m: f'{m.group(1)}/blog/{post["slug"]}{m.group(2)}{html.escape(post["title"])}{m.group(3)}', t, count=1)
    t = re.sub(r'(<p[^>]*>)[^<]*(</p>)', lambda m: m.group(1) + html.escape(post["excerpt"]) + m.group(2), t, count=1)
    return t


def build_blog(body):
    posts = blog_posts()
    feat = next((p for p in posts if p.get("featured")), posts[0])
    rest = [p for p in posts if p is not feat]
    a, b = section_around(body, "Flexible desk or dedicated desk: which one")
    sec = body[a:b]
    sec = re.sub(r'<img src="[^"]*" alt="[^"]*"', f'<img src="/{feat["img"].rsplit(".", 1)[0]}.webp" alt=""', sec, count=1)
    sec = re.sub(r'(<div class="m"[^>]*>)[^<]*(</div>)', lambda m: m.group(1) + html.escape(feat["category"]) + m.group(2), sec, count=1)
    sec = sec.replace("Flexible desk or dedicated desk: which one do you need?", html.escape(feat["title"]))
    sec = sec.replace("It comes down to how often you come in and how much you carry. Here is the maths, in rupees.", html.escape(feat["excerpt"]))
    sec = sec.replace('href="/blog"', f'href="/blog/{feat["slug"]}"')
    body = body[:a] + sec + body[b:]
    first = body.index("<article")
    a = body.rindex("<section", 0, first)
    b = body.index("</section>", first)
    tmpl = body[first:body.index("</article>", first) + len("</article>")]
    grid_open = body[a:first]
    cards = "\n".join(card_from(tmpl, p) for p in rest)
    return body[:a] + grid_open + cards + "\n" + body[b:]


def build_post(body, post, prose):
    a, b = section_around(body, "All posts</a>")
    sec = body[a:b]
    sec = re.sub(r'(<div class="m"[^>]*>)[^<]*(</div>)', lambda m: m.group(1) + html.escape(post["category"]) + m.group(2), sec, count=1)
    sec = sec.replace("Flexible desk or dedicated desk: which one do you need?", html.escape(post["title"]))
    sec = sec.replace("It comes down to how often you come in and how much you carry. Here is the maths, in rupees.", html.escape(post["excerpt"]))
    when = f'{_date(post["date"])} &middot; {post.get("mins") or 5} min read'
    sec = sec.replace("</section>", f'<p style="margin: 0; font-size: 15px; color: #55615A">{when}</p>\n</section>')
    body = body[:a] + sec + body[b:]
    body = re.sub(r'(aspect-ratio: 16 / 7[^>]*><img src=")[^"]*" alt="[^"]*"',
                  lambda m: f'{m.group(1)}/{post["img"].rsplit(".", 1)[0]}.webp" alt=""', body, count=1)
    a, b = section_around(body, "Most people who walk into Launchbox")
    sec = '<section style="padding: clamp(64px, 8.5vw, 136px) max(20px, calc(50% - 620px))">\n<div class="prose">\n' + prose + "\n</div>\n</section>"
    return body[:a] + sec + body[b:]


def _date(iso):
    import datetime
    d = datetime.date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%B %Y')}"


def build_faq(body):
    groups = json.loads((DATA / "faq-data.json").read_text())
    out = []
    for gi, g in enumerate(groups):
        items = []
        for qi, q in enumerate(g["items"]):
            opened = " open" if gi == 0 and qi == 0 else ""
            items.append(f'<details style="border-bottom: 1px solid #DDD7C8"{opened}>\n<summary>{html.escape(q["title"])}</summary>\n'
                         f'<p style="margin: 0 0 24px; color: #55615A; max-width: 620px">{q["description"]}</p>\n</details>')
        out.append('<div style="display: flex; flex-wrap: wrap; gap: 20px 64px">\n'
                   f'<h2 class="d" style="font-size: 32px; flex: 1 1 260px">{html.escape(g["title"])}</h2>\n'
                   '<div style="flex: 2 1 480px; border-top: 1px solid #0C2118">\n' + "\n".join(items) + "\n</div>\n</div>")
    a, b = section_around(body, ">Plans and pricing</h2>")
    sec = ('<section style="padding: clamp(64px, 8.5vw, 136px) max(20px, calc(50% - 620px)); display: flex; flex-direction: column; gap: 64px">\n'
           + "\n".join(out) + "\n</section>")
    return body[:a] + sec + body[b:]


def build_legal(body, key):
    text = json.loads((DATA / "legal-bodies.json").read_text())[key]
    updated = re.search(r"<p><em>Last updated</em>:\s*([^<]+)</p>", text)
    text = re.sub(r"<p><em>Last updated</em>:[^<]*</p>\s*", "", text, count=1)
    toc = []

    def anchor(m):
        n = len(toc) + 1
        toc.append(re.sub(r"^\d+\.\s*", "", m.group(1)))
        return f'<h2 id="s{n}">{m.group(1)}</h2>'
    text = re.sub(r"<h2>(.*?)</h2>", anchor, text)
    body = must_replace(body, "Last updated: [DATE]", f"Last updated: {updated.group(1).strip() if updated else ''}", key)
    nav = "\n".join(f'<a href="#s{i}" style="text-decoration: none; padding: 10px 0">{i}. {t}</a>' for i, t in enumerate(toc, 1))
    body = re.sub(r'(<nav aria-label="On this page"[^>]*>).*?(</nav>)', lambda m: m.group(1) + "\n" + nav + "\n" + m.group(2), body, count=1, flags=re.S)
    i = body.index('<nav aria-label="On this page"')
    j = body.index("</nav>", i) + len("</nav>")
    k = body.index("<div", j)
    end = body.index("</section>", k)
    col = body[k:body.index(">", k) + 1]
    return body[:k] + col + '\n<div class="prose" style="margin: 0">\n' + text + "\n</div>\n</div>\n" + body[end:]


def build_careers(body):
    row = re.compile(r'<div style="[^"]*">\n<div style="[^"]*"><h3 class="d"[^>]*>\[ROLE TITLE\]</h3><div style="[^"]*">[^<]*</div></div>\n<a class="btn" href="#apply".*?</a>\n</div>', re.S)
    spans = [m.span() for m in row.finditer(body)]
    rows = [body[a:b] for a, b in spans]
    if not rows:
        raise SystemExit("[Careers] role rows not found")
    tmpl = rows[0]
    out = []
    for title, kind, href in ROLES:
        r = tmpl.replace("[ROLE TITLE]", title)
        r = re.sub(r'(<h3[^>]*>[^<]*</h3><div style="[^"]*">)[^<]*', lambda m: m.group(1) + kind, r)
        r = r.replace('href="#apply"', f'href="{href}"')
        out.append(r)
    start, end = spans[0][0], spans[-1][1]
    body = body[:start] + "\n".join(out) + body[end:]
    # perks we have no policy text for
    body = re.sub(r'<div style="border-top[^"]*">(?:<svg[^>]*>(?:(?!</svg>).)*</svg>)?<h3 class="d"[^>]*>\[(?:YOUR LEAVE POLICY|OTHER BENEFITS)\]</h3><p[^>]*>[^<]*</p></div>\n?', "", body, flags=re.S)
    return body


def drop_quotes(body):
    a, b = section_around(body, "What members <span")
    return body[:a] + body[b:]


def drop_team(body):
    a, b = section_around(body, "The people you'll meet")
    return body[:a] + body[b:]


# ---------- heads ----------

def live_head(path):
    f = SITE / path / "index.html" if path else SITE / "index.html"
    s = f.read_text()
    h = s[s.index("<head>") + 6:s.index("</head>")]
    h = re.sub(r"<style>.*?</style>", "", h, flags=re.S)
    h = re.sub(r'<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\s*', "", h)
    tail = s[s.index("<body"):]
    analytics = re.search(r"<script>\s*\(function \(\) \{\s*if \(window\.__lbAnalyticsBound\).*?</script>", tail, re.S)
    return h.strip(), analytics.group(0) if analytics else None


def new_head(path, title, desc):
    h, _ = live_head("about")
    h = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", h, flags=re.S)
    h = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", h)
    h = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', lambda m: m.group(1) + html.escape(desc), h)
    h = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + html.escape(title), h)
    h = h.replace(f"{BASE}/about", f"{BASE}/{path}")
    return h


def sync_faq_schema(head, body):
    """FAQPage markup must describe the questions the page shows: rebuild it from the
    visible <details>, or drop it when the new layout has no FAQ."""
    qa = [(html.unescape(re.sub(r"<[^>]+>", "", q)).strip(), html.unescape(re.sub(r"<[^>]+>", "", a)).strip())
          for q, a in re.findall(r"<summary>(.*?)</summary>\s*<p[^>]*>(.*?)</p>", body, re.S)]

    def swap(m):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not (isinstance(d, dict) and d.get("@type") == "FAQPage"):
            return m.group(0)
        if not qa:
            return ""
        d["mainEntity"] = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', swap, head, flags=re.S)


def page(head, fonts, css, body, scripts):
    head = sync_faq_schema(head, body)
    head = re.sub(r'<meta name="viewport"[^>]*>\s*', "", head)
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n" + head + "\n"
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            + fonts + "\n<style>" + css.strip() + EXTRA_CSS + "</style>\n</head>\n<body>\n"
            + body + "\n" + WA_FLOAT + "\n" + "\n".join(x for x in scripts if x) + "\n</body>\n</html>\n")


def write(path, text):
    out = SITE / path / "index.html" if path else SITE / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    left = sorted(set(re.findall(r"\[[A-Z][A-Z ,/-]{2,}\]", text)))
    print(f"  /{path:<22} {len(text):>7,} bytes" + (f"  PLACEHOLDERS LEFT: {left}" if left else ""))


def main():
    _, home_analytics = live_head("")
    print("Building redesign into", SITE)
    for name, path in PAGES.items():
        fonts, css, body = read_design(name)
        body = common(name, body)
        scripts = []
        if name == "Contact":
            body = forms(name, body, "Not sure yet")
            scripts.append(ENQUIRY_JS)
        elif name == "Custom":
            body = forms(name, body, "Custom plan")
            scripts.append(ENQUIRY_JS)
        elif name == "Blog":
            body = build_blog(body)
        elif name == "FAQ":
            body = build_faq(body)
        elif name in ("Privacy", "Terms"):
            body = build_legal(body, path)
        elif name == "Careers":
            body = build_careers(body)
            # /api/enquiry takes no files: drop the CV upload (the copy above the form
            # already says to send the CV on WhatsApp or by email)
            body, n = re.subn(r'<div style="[^"]*"><label for="a-cv"[^>]*>[^<]*</label><input[^>]*type="file"[^>]*></div>\n?', "", body)
            if n != 1:
                raise SystemExit("[Careers] CV upload field not found")
            body = forms(name, body, "Job application")
            scripts.append(ENQUIRY_JS)
        elif name == "OurCommunity":
            body = drop_quotes(body)
        elif name == "About":
            body = drop_team(body)
        if path in NEW_HEADS:
            head, analytics = new_head(path, *NEW_HEADS[path]), home_analytics
        else:
            head, analytics = live_head(path)
        write(path, page(head, fonts, css, body, [analytics or home_analytics] + scripts))

    fonts, css, tmpl = read_design("BlogPost")
    tmpl = common("BlogPost", tmpl)
    bodies = json.loads((DATA / "blog-bodies.json").read_text())
    for post in blog_posts():
        head, analytics = live_head(f"blog/{post['slug']}")
        body = build_post(tmpl, post, bodies[post["slug"]])
        write(f"blog/{post['slug']}", page(head, fonts, css, body, [analytics or home_analytics]))


if __name__ == "__main__":
    main()
