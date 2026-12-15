# Sofyana — Facebook Launch Playbook: brand Page + paid ads (launch weekend Dec. 18–21, 2026)

> **Live URL:** https://www.sofyana.app/ (FR) · https://www.sofyana.app/?lang=en (EN)
> **Competitions:** https://www.sofyana.app/competitions/
> **Market:** Québec elementary parents, Grades 3–6 (French first, English Québec second)
> **Offer:** **100 % free until January 15, 2027 · No credit card · No strings attached**
> (Changed 2026-12-14 from "free all December" so families get a full month from launch day. There is no paywall in the code — `FREE_DAILY_QUESTIONS=0` — so the offer is honoured automatically.)

---

## 0. Launch checklist (in order)

Plan (owner decision 2026-12-14): a **Sofyana brand Page** + **paid Meta ads** aimed at Québec parents. No posting in groups from personal profiles.

| # | When | What | Who |
|---|---|---|---|
| 1 | Mon–Tue | Deploy this branch (Jan 15 copy + new OG banners) **and raise the nginx upload limit** (phone photos over 1 MB were rejected with 413; see §8) | Claude (see §9) |
| 2 | Tue | **Create the Page** (§3.1): logo, cover, "S'inscrire" button, About text, 3 starter posts. People who see an ad tap the Page name to check it's real, so an empty Page costs clicks. | Owner |
| 3 | Tue | **Meta Business Suite / Ads Manager:** create the ad account (currency CAD, time zone Montréal), add a payment method, and link it to the Page. | Owner |
| 4 | Wed | Meta Sharing Debugger: paste `https://www.sofyana.app/` and `https://www.sofyana.app/?lang=en`, then click **Scrape Again**. Check the card says "Gratuit jusqu'au 15 janvier 2027". | Owner |
| 5 | Wed | On your **phone**, open the link from inside the Facebook app (its in-app browser is what ad clickers use). Create a throwaway parent account, add a child, photograph a real worksheet, assign it, do 3 questions as the child, check the dashboard, then delete the account. | Owner |
| 6 | **Thu Dec. 17 at the latest** | **Submit the ads** (§7). A new ad account's first ads can sit in review for 24 h or more, so they need to be approved before Saturday. Set them to start Fri. Dec. 18 at 18:00. | Owner |
| 7 | Weekend | **Answer every comment on the ads** within a few hours, from the Page. Ads draw skeptics ("c'est quoi le piège ?"); a good public answer persuades everyone who reads it. Hide spam. | Owner |
| 8 | Mon. Dec. 21 | Review cost per click and signups per ad (§6). Turn off the losers and move the budget to the winner. | Owner + Claude |
| 9 | Jan. 3–6 | Second wave: "Défi de la rentrée" competition ad (§5). | Owner |
| 10 | ~Jan. 8, 2027 | Decide what happens on Jan. 16 (§8) and update the site **before** Jan. 15. | Owner |

---

## 1. Positioning (what parents stop scrolling for)

1. **Homework relief, tonight:** "Prenez le devoir en photo → les bons exercices, assignés en 1 clic."
2. **Visibility without hovering:** "Voyez ce qu'il a fait, combien de temps, ses forces et quoi travailler ensuite."
3. **Zero risk:** "Gratuit jusqu'au 15 janvier, aucune carte de crédit, aucune pub, tous vos enfants sur un seul compte."
4. **Seasonal hook (new):** launch weekend is the start of the **congé des Fêtes**. Parents worry about kids "losing it" over two weeks and about the 2nd report card (étape 2). Pitch: *15 minutes par jour pendant les Fêtes pour arriver prêt en janvier.* The old "bulletins et examens avant les Fêtes" angle is stale by Dec. 19.

### Messaging matrix

| Feature | FR Québec | EN |
|---|---|---|
| Photo search | *Prenez un devoir en photo (ou décrivez ce qu'il a vu en classe) : Sofyana trouve les exercices correspondants.* | *Snap a photo of homework (or describe it): Sofyana finds matching exercises.* |
| Journal | *Le journal jour par jour : chaque exercice fait, chaque réponse, les explications.* | *A day-by-day journal: every exercise, every answer, step-by-step explanations.* |
| Assign | *Assignez des exercices en 1 clic : ils apparaissent dans ses « Devoirs ».* | *Assign exercises in 1 click; they show up in your child's "Homework" tab.* |
| Dashboard | *Temps de pratique, forces et points précis à travailler.* | *Practice time, strengths and the exact spots to work on.* |
| Recommendations | *Sofyana vous dit quoi pratiquer ensuite.* | *Sofyana tells you what to practise next.* |
| Family | *Un seul compte parent, autant d'enfants que vous voulez.* | *One parent account, as many kids as you like.* |
| Adaptive | *Plus votre enfant réussit, plus le défi monte. De nouveaux nombres à chaque fois.* | *The better your child does, the harder it gets. Fresh numbers every time.* |
| Curriculum | *Basé sur la progression des apprentissages du Québec, 3e à 6e année.* | *Built on the Québec progression of learning, Grades 3–6.* |
| Offer | *Gratuit jusqu'au 15 janvier 2027 · Aucune carte de crédit · Sans engagement.* | *Free until January 15, 2027 · No credit card · No strings attached.* |

**Wording rules**
- Say **"basé sur le programme du Québec"**, never "conforme au PFEQ" or "approuvé": "conforme" reads as an official Ministry certification. The site uses the same wording.
- Say **"sans engagement"** / **"no strings attached"**, not "sans condition" / "no questions asked" (the latter is refund language and sounds odd for a free product).
- Ads speak as the brand ("nous"). Never have friends post fake "parent testimonials": it breaks Meta's rules and parents can tell.

---

## 2. Assets

All in `docs/marketing/dec2026/`, regenerated by `.venv/Scripts/python.exe docs/marketing/dec2026/build_assets.py` (dates and wording live in that script).

| File | Size | Use |
|---|---|---|
| `fb-01-lancement-gratuit-fr.png` | 1080×1080 | Main FR post / ad |
| `fb-02-photo-devoir-fr.png` | 1080×1080 | Photo-homework hook (expected best performer) |
| `fb-03-adaptatif-dashboard-fr.png` | 1080×1080 | Adaptive + parent dashboard; carousel slide |
| `fb-04-launch-free-en.png` | 1080×1080 | English ads (Greater Montréal) |
| `fb-0X-…-4x5.png` (all four) | 1080×1350 | **Use these in the ads' feed placements**: 4:5 takes more of the phone screen than 1:1. Upload both sizes and Ads Manager picks the right one per placement. |
| `page-cover-1640x924.png` | 1640×924 | Page cover. Desktop shows the middle band, phones the whole image; the text is in the safe zone. |
| `page-profile-720.png` | 720×720 | Page profile picture (star logo, cropped to a circle by Facebook) |
| `sofyana-explainer-fr.gif` / `-en.gif` | 720×720, 6 scenes | Page starter post, comments, Messenger. Facebook converts GIFs to video in posts; upload the file, don't paste a link. |
| `explainer_deck.html` | browser | Play (36 s) and screen-record in 1:1 or 9:16 → a real **video/Reel**. Facebook favours native video over images; record one FR Reel before the weekend if you can. |
| `quiz/static/quiz/img/og-sofyana-{fr,en}.png` | 1200×630 | Link-preview card (served by the site) |

**Best performer, usually: a 20–30 s phone video** (hands only is fine) showing the photo search on a real worksheet. A real, slightly unpolished demo tends to beat designed graphics in feed ads. The script is in §4.

---

## 3. Facebook Page + ad copy

### 3.1 Page setup
- **Name:** Sofyana · **Category:** Education website (or Educational service) · **Username:** `@sofyana.app` if available.
- **Profile picture:** `page-profile-720.png`.
- **Cover:** `page-cover-1640x924.png` (offer date is on it; swap it after Jan. 15).
- **Action button:** "S'inscrire" → `https://www.sofyana.app/parent/register/?lang=fr`.
- **About text (FR):** *Exercices de maths illimités et adaptatifs pour la 3e à la 6e année, basés sur le programme du Québec. Photo d'un devoir → exercices assignés en 1 clic. Tableau de bord parent. Aucune pub. Gratuit jusqu'au 15 janvier 2027.*
- **Bilingual:** keep the Page in French and run the English audience with English ads (§7). A second EN Page isn't worth it now.
- **3 starter posts before the ads run:** (1) the GIF with a welcome line; (2) `fb-02` photo-homework; (3) a short Reel recorded from `explainer_deck.html` in 9:16, or the phone video from §4.

### 3.2 Ad copy (brand voice: "nous", not "je")
Facebook shows about **125 characters** of the primary text before "Voir plus", so the hook and the offer go first.

**Ad A — FR · Photo-homework** (image `fb-02`, or the phone video)
> 📷 Le devoir de maths bloque ? Prenez-le en photo : Sofyana trouve la notion et des exercices à son niveau, assignés en 1 clic. Gratuit jusqu'au 15 janvier, sans carte de crédit.
>
> ✓ Basé sur le programme du Québec, 3e à 6e année
> ✓ Tableau de bord parent : temps, forces, points à travailler
> ✓ Tous vos enfants sur un seul compte, aucune pub

Headline: `Photo du devoir → exercices` · Description: `Gratuit jusqu'au 15 janvier`

**Ad B — FR · Holiday break** (image `fb-01`)
> 🎄 15 minutes de maths par jour pendant les Fêtes, et votre enfant arrive prêt en janvier. Exercices illimités qui s'adaptent à son niveau. Gratuit jusqu'au 15 janvier, sans carte.
>
> ✓ 3e à 6e année, programme du Québec
> ✓ Vous voyez tout ce qu'il a fait
> ✓ Autant d'enfants que vous voulez

Headline: `Gratuit jusqu'au 15 janvier · Maths` · Description: `Aucune carte de crédit`

**Ad C — FR · Parent dashboard** (image `fb-03`)
> 📊 Savoir enfin où votre enfant en est en maths : temps de pratique, forces, notions à retravailler et quoi faire ensuite. Le niveau monte quand il réussit. Gratuit jusqu'au 15 janvier.

Headline: `Suivez ses progrès en maths` · Description: `Sans carte · Sans engagement`

**Ad D — EN · Greater Montréal** (image `fb-04`)
> 📷 Stuck on math homework? Snap a photo: Sofyana finds the skill and practice at your child's level, assigned in 1 click. Free until January 15, no credit card.
>
> ✓ Québec curriculum, Grades 3–6, in English or French
> ✓ Parent dashboard: time, strengths, what to work on
> ✓ All your kids on one account, no ads

Headline: `Free until Jan. 15 · Québec math` · Description: `No credit card` · Link: `https://www.sofyana.app/?lang=en`

**Comment replies to keep ready**
- *C'est quoi le piège ?* → « Aucun : c'est notre lancement. Pas de carte de crédit demandée, donc rien ne peut être facturé. On vous avertira avant le 15 janvier de la suite. »
- *Mon enfant est en 2e année* → « Le contenu cible la 3e à la 6e année pour l'instant. »
- *Données / vie privée ?* → « Aucune pub, aucun traceur publicitaire sur le site, et les enfants n'apparaissent que sous un pseudonyme dans les compétitions. »

---

## 4. 30-second phone video script (Reel / post video)

Film vertical, natural light, real worksheet, your hands. Subtitles on (most people watch muted): use Facebook's auto-captions or the deck's text.

| Time | Shot | Voice (FR) |
|---|---|---|
| 0–3 s | Worksheet on the kitchen table | « Le devoir de maths qui bloque le soir ? » |
| 3–10 s | Phone takes the photo in Sofyana | « Je le prends en photo… et Sofyana trouve la notion. » |
| 10–16 s | Tap "Assigner" → child's screen | « Un clic, c'est dans ses devoirs. Des exercices illimités, à son niveau. » |
| 16–24 s | Parent dashboard | « Et moi, je vois ce qu'il a fait, son temps, ce qu'il reste à travailler. » |
| 24–30 s | Logo / URL card (deck slide 7) | « Gratuit jusqu'au 15 janvier, sans carte de crédit. sofyana.app » |

The animated alternative is `explainer_deck.html` (36 s, 7 slides); its narration is in the deck itself.

---

## 5. Competition

No competition is scheduled on prod (checked 2026-12-14). Recommendation: **one** "Défi de la rentrée" on **Saturday, January 9, 2027**, announced with a small ad + Page post on Jan. 3–6. It gives families a reason to come back after the holidays and lands before the offer ends. A competition over the holidays (Dec. 26 – Jan. 3) would compete with travel and family time.

---

## 6. Measuring what works

- **Per-ad links:** `?ref=ad-a` … `?ref=ad-d` (§7). Ads Manager gives clicks and cost per ad; the server gives visits and signups.
- **Counting (no tracking scripts, privacy rule kept):** visits per ref are in the nginx access log:
  `ssh root@167.99.191.223 "grep -o 'ref=ad-[a-z]*' /var/log/nginx/access.log | sort | uniq -c"`
  Signups: `ParentProfile` count before/after each wave (read-only shell, no lock needed).
- Ad links keep their URL parameters, so per-ad counts are reliable.
- **Baseline (2026-12-14):** 6 parents, 15 students on prod.

---

## 7. Ads setup (Ads Manager)

**About "parents who belong to groups":** Meta does not let advertisers target people by group membership. The closest settings:
- **Location:** Québec (province). EN ad set: Montréal + 25 km (West Island, Laval, South Shore).
- **Language:** French (Canada) / English. **Age:** 28–50.
- **Detailed targeting:** *Parents → Parents with early school-age children (6–8)* **or** *Parents with preteens (8–12)*. You can narrow with interests (Alloprof, Homework, Elementary school, Education) if the audience is big enough. Start broad: Meta's delivery learns fast, and narrow audiences cost more.
- **Lookalike audiences are not available** to us: they need the Meta Pixel or an uploaded customer list, and Sofyana loads neither, on purpose (`test_no_third_party`, privacy promise). Don't add the Pixel for the launch.

**Structure**
- 1 campaign, objective **Traffic → Link clicks**. "Leads/Conversions" and "Landing page views" need the Pixel.
- Ad set FR: Ads A, B, C. Ad set EN: Ad D (+ a translated B if budget allows).
- Placements: **Advantage+ placements**. Give each ad its 4:5 image (feed) and 1:1 image; for Stories/Reels, add a 9:16 video recorded from `explainer_deck.html` (9:16 mode).
- **Budget:** CA$20/day FR + CA$8/day EN, Fri. Dec. 18 → Mon. Dec. 21 (about CA$110). Then keep only what works.
- **Website URL per ad** (to tell ads apart in the logs): `https://www.sofyana.app/?ref=ad-a`, `?ref=ad-b`, `?ref=ad-c`, `https://www.sofyana.app/?lang=en&ref=ad-d`.
- **Special ad category:** none needed. The ads target adults; never target under-18s.

**Benchmarks for Monday's review:** cost per link click under CA$1 is good for Québec parents; more than CA$2 after 500 impressions per ad means the image or hook isn't working. What counts is **signups**, not likes (§6).

---

## 8. Final recommendations & open decisions (Claude, 2026-12-14)

**Fixed in this session (see §9):**
1. Offer extended to **January 15, 2027** everywhere: site ribbon, hero, offer card, stats bar, signup page, OG/Twitter tags, all images, GIFs, deck, this playbook.
2. Added a **"Et après le 15 janvier ?"** answer on the offer card: nothing can be charged without a card, and kids keep their progress. "What's the catch?" is the #1 objection in parent groups.
3. **Photo upload bug:** nginx had no `client_max_body_size`, so it used its 1 MB default. A 2.5 MB upload to `/search/run/` returned **413**, i.e. most real phone photos failed silently. That is the headline feature of the campaign.
4. Plan switched to a brand Page + paid ads (owner decision): Page setup, 4 ads with comment replies, Ads Manager targeting (group-membership targeting doesn't exist; parent demographics instead), budget and review benchmarks.
5. Ad copy uses the holiday angle (the break starts Dec. 19), "basé sur le programme du Québec" and "sans engagement". The objective is Link clicks, because the Pixel is deliberately absent.

**Decisions only the owner can make:**
1. **What happens on Jan. 16?** Today nothing changes (no paywall exists). Options: (a) extend free through the school year and keep growing; (b) announce pricing; (c) a free tier with the daily limit (`SOFYANA_FREE_DAILY_QUESTIONS`) plus a paid plan. Whatever it is, parents should hear it **before** Jan. 15, so the offer stays trustworthy. Also: the ribbon and offer copy still read "jusqu'au 15 janvier 2027" after that date, so they must be changed by then.
2. **Competition prize.** "Top 5 = 1 mois gratuit" is meaningless while everything is free. Consider a printable certificate + a special avatar, or "3 mois gratuits après l'offre de lancement" once pricing exists.
3. ~~"Conforme au PFEQ" on the site~~ **Done 2026-12-14:** the site, deck and GIFs now say "basé(s) sur le programme du Québec" / "based on / built on the Quebec curriculum".
4. **Server size.** Prod is 1 vCPU / 1 GB RAM with 2 gunicorn workers. Fine for a few hundred visitors, tight for a viral post. Resizing the droplet to 2 GB for the launch weeks is cheap insurance (DigitalOcean → Resize, ~1 min downtime).
5. **French.** Don't turn French on during the launch weekend. Changing the product while first parents form an opinion multiplies support questions. Do the owner-only preview first (see upgrades.md §6.10), then consider French as the "news" for the January wave.

---
## 9. Session Minutes (2026-12-14) — Changes, Verification & Deployment

### What was changed in code
1. **Landing Page & Parent Positioning** (`quiz/templates/quiz/index_landing.html`, `quiz/templates/quiz/base_landing.html`, `quiz/templates/quiz/parent_register.html`, `quiz/views.py`):
   - Added December 2026 free offer top ribbon + dedicated **Gratuit tout décembre 2026 · Aucune carte de crédit · Sans condition** offer showcase (replacing stale 60-day trial / $10 / $5.99 pricing cards).
   - Rewrote hero copy & visual parent showcase card around all core parent benefits: snap-a-photo homework search, see every completed exercise, 1-click assignments, practice time / strengths / weak areas dashboard, smart next-step recommendations, unlimited kids, adaptive difficulty, unlimited exercises, and Québec PFEQ alignment.
   - Replaced stale hardcoded `87 skills` / `Grades 1→6` copy with dynamic live skill counts (`skill_count`, `landing_grades`) computed directly in `quiz/views.py:index()`.
   - Added self-hosted Open Graph (`og:title`, `og:description`, `og:image`, `og:locale`, `og:url`) & Twitter Card meta tags to `base_landing.html` (and competition-specific overrides) pointing to `quiz/static/quiz/img/og-sofyana-fr.png` and `og-sofyana-en.png` (1200×630) so Facebook link previews render richly without violating `test_no_third_party.py`.
   - Updated `parent_register.html` copy to highlight December 2026 free access, unlimited kids, practice time & progress, photo homework search, and 1-click assignments.
2. **Beautified Competitions Pages** (`quiz/templates/quiz/competitions.html`, `quiz/templates/quiz/competition.html`, `quiz/templates/partials/competition_card.html`, `quiz/templates/partials/competition_boards.html`, `quiz/templates/partials/competition_banner.html`):
   - Added festive Trophy Hero Banner with custom inline SVG trophy artwork, clear badges (`Gratuit & ouvert à tous`, `1 heure chrono`, `Pseudos seulement`, `Top 5 = 1 mois gratuit`).
   - Replaced bare empty state with an inviting Coming-Soon showcase featuring a visual Grade Podium, 4-card visual "How it works" breakdown, scoring legend (`1 / 2 / 3 / 4 pts`), and direct practice/signup CTAs.
   - Upgraded `competition_card.html` (glassmorphic countdown tiles, medal-accented reward card, clean icon-list rules), `competition_boards.html` (celebratory Top-3 Podium cards above the ranked leaderboard), and `competition_banner.html`.
   - Fixed outdated gift-card wording in the "For parents" section (`competitions.html`) to match the real free-month reward policy and presented parent trust rules in a clean 2×2 card grid.
3. **Rebuilt Tailwind CSS:** Recompiled `quiz/static/quiz/css/tw-app.css`, `tw-landing.css`, and `tw-studio.css` with Tailwind CSS v3.4.17.
4. **Marketing Assets Suite** (`docs/marketing/dec2026/`):
   - Created 3 studio Nano Banana illustrations (`raw/hero_family.jpg`, `raw/photo_homework.jpg`, `raw/adaptive_dashboard.jpg`).
   - Created reproducible Pillow generator `build_assets.py` producing 2 Open Graph PNGs (`og-sofyana-fr.png`, `og-sofyana-en.png`), 4 Facebook square PNGs (`fb-01` through `fb-04`), and 2 animated 6-scene explainer GIFs (`sofyana-explainer-fr.gif`, `sofyana-explainer-en.gif`).
   - Created self-contained interactive HTML5 video/presentation deck `explainer_deck.html` (FR/EN toggle, 16:9 / 1:1 / 9:16 recording modes, 36s auto-play).

### Deployment & Verification Record
- **Branch:** `marketing-dec2026` (fast-forward from `2e98825`)
- **Checks & Tests:** `manage.py check` (0 issues), `makemigrations --check --dry-run` (clean), **68/68 tests passed** (`test_competitions`, `test_no_third_party`, `test_home_catalog`, `test_language`, `test_privacy`, `test_accounts`, `test_parent_link`, `test_marketing_pages`).
- **Deployment Target:** `root@167.99.191.223` (`/opt/sofyana-v2`, `sofyana-work deploy`) + fast-forward sync to `github/master` (see `/var/lib/sofyana-work/SERVER_WORK.md` and `git log` for exact deploy hash & DB backup path).

### Recommended Next Steps for Future Sessions
1. **Schedule a Weekend Competition in Django Admin** (`/admin/quiz/competition/`) before the first Facebook wave so visitors clicking "🏆 Compétitions" see a live countdown and can immediately click **"Je m'inscris"**!
2. **Refresh Meta Sharing Debugger** on `https://www.sofyana.app/` and `https://www.sofyana.app/?lang=en` so Facebook picks up `og-sofyana-fr.png` / `og-sofyana-en.png`.
3. **Track Campaign Signups (Optional UTM / Referral Param):** Consider logging `?ref=fb` or UTM tags on parent registrations (privacy-safe aggregate counts only) to see which Facebook group post converts best.
4. **Turn on French Subject (`SOFYANA_FRENCH=on`)** when ready — all 83 French skills are already AI-certified on prod (`2e98825`), and the new landing page automatically switches its hero copy from "Maths" to "Maths et Français" the moment `SOFYANA_FRENCH=on` is enabled!
5. **Post-December Transition (Jan 2027):** Remember to update the December 2026 promo ribbon and offer card in `base_landing.html` and `index_landing.html` once January 2027 arrives.

### Addendum (Claude, 2026-12-14): offer extended to Jan. 15, 2027
- Copy changed in `base_landing.html` (ribbon, meta, OG/Twitter), `index_landing.html` (hero pill, trust line, stats bar, offer card + new "Et après le 15 janvier ?" note, skills CTA), `parent_register.html`, `test_marketing_pages.py`.
- `build_assets.py` updated and rerun: OG banners, 4 squares, 2 GIFs. Renamed `fb-01-decembre-gratuit-fr.png` → `fb-01-lancement-gratuit-fr.png`, `fb-04-free-december-en.png` → `fb-04-launch-free-en.png`. GIF offer pill is now centred by measured width. fb-03 headline: "Plus votre enfant progresse".
- `explainer_deck.html`: offer slide and chip.
- Server: nginx `client_max_body_size` raised (was the 1 MB default → 413 on phone photos).
- Follow-up: 4:5 (1080×1350) versions of all four feed images, Page cover (1640×924) and profile picture (720×720) added to `build_assets.py`; "conforme(s) au programme du Québec" / "aligned with" replaced by "basé(s) sur" / "based on / built on" on the site, deck and GIFs.
