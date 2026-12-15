"""
Generate Sofyana December 2026 Facebook marketing visuals, Open Graph banners,
and animated explainer GIFs using Pillow + Nano Banana studio artwork.

Run from repo root:
    .venv/Scripts/python.exe docs/marketing/dec2026/build_assets.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent
OG_DIR = ROOT / 'quiz' / 'static' / 'quiz' / 'img'

# Source Nano Banana illustrations stored inside docs/marketing/dec2026/raw/
ART_DIR = OUT_DIR / 'raw'
RAW_HERO = ART_DIR / 'hero_family.jpg'
RAW_PHOTO = ART_DIR / 'photo_homework.jpg'
RAW_ADAPT = ART_DIR / 'adaptive_dashboard.jpg'

# Colors matching Sofyana brand theme
BRAND = (249, 115, 22)        # #F97316
BRAND_DARK = (234, 88, 12)    # #EA580C
BRAND_LIGHT = (255, 247, 237) # #FFF7ED
AMBER = (245, 158, 11)        # #F59E0B
TEAL = (14, 165, 233)         # #0EA5E9
TEAL_DARK = (2, 132, 199)     # #0284C7
TEAL_LIGHT = (224, 242, 254)  # #E0F2FE
LIME = (101, 163, 13)         # #65A30D
LIME_LIGHT = (247, 254, 231)  # #F7FEE7
INK = (28, 16, 24)            # #1C1018
SOFT = (59, 77, 138)          # #3B4D8A
WHITE = (255, 255, 255)
CREAM = (255, 248, 240)

FONT_BOLD = r'C:\Windows\Fonts\segoeuib.ttf'
FONT_REG = r'C:\Windows\Fonts\segoeui.ttf'


def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def rounded_rect(draw, xy, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_pill(draw, x, y, text, fnt, bg, fg, pad_x=22, pad_y=10, outline=None):
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w, h = tw + pad_x * 2, th + pad_y * 2
    rounded_rect(draw, (x, y, x + w, y + h), radius=h // 2, fill=bg, outline=outline, width=2 if outline else 0)
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=fnt, fill=fg)
    return w, h


def draw_star(draw, cx, cy, r_out, r_in, fill, outline=None):
    import math
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill, outline=outline)


def draw_check_badge(draw, x, y, size=26, bg=LIME_LIGHT, fg=LIME):
    draw.ellipse((x, y, x + size, y + size), fill=bg)
    draw.line([(x + size * 0.26, y + size * 0.54), (x + size * 0.44, y + size * 0.72), (x + size * 0.76, y + size * 0.30)],
              fill=fg, width=3, joint='curve')


def draw_brand_logo(draw, x, y, size=44):
    rounded_rect(draw, (x, y, x + size, y + size), radius=size // 3, fill=BRAND)
    draw_star(draw, x + size / 2, y + size / 2, size * 0.36, size * 0.16, (254, 240, 138))
    f = font(int(size * 0.72), bold=True)
    draw.text((x + size + 12, y + 2), 'Sofyana', font=f, fill=INK)


def wrap_text(draw, text, fnt, max_width):
    words = text.split()
    lines, cur = [], ''
    for w in words:
        test = f'{cur} {w}'.strip()
        if draw.textlength(test, font=fnt) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, x, y, text, fnt, max_width, fill, line_gap=8):
    lines = wrap_text(draw, text, fnt, max_width)
    cy = y
    for ln in lines:
        draw.text((x, cy), ln, font=fnt, fill=fill)
        bbox = draw.textbbox((0, 0), ln, font=fnt)
        cy += (bbox[3] - bbox[1]) + line_gap
    return cy


def cover_crop(img, target_w, target_h, align_x=0.5, align_y=0.5):
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    nw, nh = int(src_w * scale), int(src_h * scale)
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = int((nw - target_w) * align_x)
    top = int((nh - target_h) * align_y)
    return resized.crop((left, top, left + target_w, top + target_h))


# ─────────────────────────────────────────────────────────────────────────────
# 1. Open Graph Banners (1200 x 630) — FR & EN
# ─────────────────────────────────────────────────────────────────────────────
def build_og_banner(lang, out_path):
    W, H = 1200, 630
    bg = cover_crop(Image.open(RAW_HERO).convert('RGB'), W, H, align_x=0.85, align_y=0.5)

    # Soft left cream veil so text has ultra-crisp contrast
    overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(W):
        if x < 540:
            alpha = 238
        elif x < 760:
            alpha = int(238 * (1 - (x - 540) / 220))
        else:
            alpha = 0
        if alpha > 0:
            od.line([(x, 0), (x, H)], fill=(255, 250, 245, alpha))
    canvas = Image.alpha_composite(bg.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    # Top brand + promo badge
    draw_brand_logo(draw, 52, 42, size=48)
    badge = "GRATUIT JUSQU'AU 15 JANVIER 2027" if lang == 'fr' else 'FREE UNTIL JANUARY 15, 2027'
    draw_pill(draw, 52, 114, badge, font(20), BRAND, WHITE, pad_x=20, pad_y=9)

    # Headline
    if lang == 'fr':
        h1_a = 'Les maths du primaire,'
        h1_b = 'adaptées à chaque enfant.'
        sub = "Programme du Québec (PFEQ) · Photo d'un devoir · Suivi parent complet · Enfants illimités"
        cta = 'Aucune carte de crédit · sofyana.app'
    else:
        h1_a = 'Elementary math,'
        h1_b = 'adapted to every child.'
        sub = 'Quebec Curriculum (PFEQ) · Snap homework photo · Full parent dashboard · Unlimited kids'
        cta = 'No credit card · sofyana.app'

    draw.text((52, 178), h1_a, font=font(50), fill=INK)
    draw.text((52, 238), h1_b, font=font(48), fill=BRAND)
    draw_wrapped(draw, 52, 316, sub, font(25, bold=True), 560, SOFT, line_gap=10)

    # Bottom pill CTA
    draw_pill(draw, 52, 520, cta, font(23), INK, WHITE, pad_x=26, pad_y=13)

    # Crisp accent bar at top
    draw.rectangle((0, 0, W, 10), fill=BRAND)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format='PNG', optimize=True)
    print('Wrote', out_path)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Square Facebook Posts (1080 x 1080)
# ─────────────────────────────────────────────────────────────────────────────
def build_fb_hero(lang, out_path, H=1080):
    W = 1080
    canvas = Image.new('RGB', (W, H), CREAM)
    hero = cover_crop(Image.open(RAW_HERO).convert('RGB'), W, H - 460, align_x=0.88, align_y=0.45)
    canvas.paste(hero, (0, 460))

    # Smooth top-to-bottom fade over top of photo
    fade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for y in range(440, 620):
        a = int(255 * (1 - (y - 440) / 180))
        fd.line([(0, y), (W, y)], fill=(255, 248, 240, a))
    # Bottom dark scrim for footer strip
    for y in range(H - 140, H):
        a = int(220 * ((y - (H - 140)) / 140))
        fd.line([(0, y), (W, y)], fill=(28, 16, 24, a))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), fade).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    draw.rectangle((0, 0, W, 14), fill=BRAND)
    draw_brand_logo(draw, 56, 44, size=50)

    pill_txt = "GRATUIT JUSQU'AU 15 JANVIER 2027" if lang == 'fr' else 'FREE UNTIL JANUARY 15, 2027'
    pw, _ = draw_pill(draw, 56, 118, pill_txt, font(24), BRAND, WHITE, pad_x=24, pad_y=11)

    if lang == 'fr':
        draw.text((56, 192), 'Aidez votre enfant en maths', font=font(56), fill=INK)
        draw.text((56, 260), 'sans y passer vos soirées.', font=font(56), fill=BRAND)
        bullets = [
            'Programme du Québec (3e à 6e) · Exercices illimités & adaptatifs',
            "Photo d'un devoir → exercices trouvés + assignés en 1 clic",
            'Tableau de bord parent : temps, forces, défis & enfants illimités',
        ]
        footer = 'Aucune carte de crédit · Sans engagement · www.sofyana.app'
    else:
        draw.text((56, 192), 'Help your child master math', font=font(54), fill=INK)
        draw.text((56, 260), 'without homework battles.', font=font(54), fill=BRAND)
        bullets = [
            'Quebec curriculum (Grades 3–6) · Unlimited & adaptive tasks',
            'Snap a homework photo → instant matching practice & 1-click assign',
            'Parent dashboard: time, strengths, recommendations & unlimited kids',
        ]
        footer = 'No credit card · No strings attached · www.sofyana.app'

    by = 344
    for b in bullets:
        draw_check_badge(draw, 56, by + 5, size=28)
        draw.text((96, by), b, font=font(25, bold=True), fill=SOFT)
        by += 44

    # Footer bar
    rounded_rect(draw, (56, H - 108, W - 56, H - 36), radius=24, fill=INK)
    f_foot = font(26)
    fw = draw.textlength(footer, font=f_foot)
    draw.text(((W - fw) / 2, H - 89), footer, font=f_foot, fill=WHITE)

    canvas.save(out_path, format='PNG', optimize=True)
    print('Wrote', out_path)


def build_fb_square_art(art_path, badge_txt, title_a, title_b, subtitle, footer_txt, accent_color, out_path, H=1080):
    W = 1080
    art = cover_crop(Image.open(art_path).convert('RGB'), W, H)

    # Top light veil for razor-sharp headline readability
    veil = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    for y in range(0, 390):
        a = 235 if y < 270 else int(235 * (1 - (y - 270) / 120))
        vd.line([(0, y), (W, y)], fill=(255, 250, 245, a))
    canvas = Image.alpha_composite(art.convert('RGBA'), veil).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    draw.rectangle((0, 0, W, 14), fill=accent_color)
    draw_brand_logo(draw, 52, 38, size=46)
    f_badge = font(21)
    bw = draw.textlength(badge_txt, font=f_badge) + 44
    draw_pill(draw, W - 52 - bw, 42, badge_txt, f_badge, accent_color, WHITE, pad_x=22, pad_y=10)

    draw.text((52, 114), title_a, font=font(52), fill=INK)
    draw.text((52, 178), title_b, font=font(50), fill=accent_color)
    draw_wrapped(draw, 52, 248, subtitle, font(26, bold=True), W - 104, SOFT, line_gap=8)

    # Bottom crisp pill banner
    rounded_rect(draw, (48, H - 108, W - 48, H - 36), radius=24, fill=INK)
    f_foot = font(25)
    fw = draw.textlength(footer_txt, font=f_foot)
    draw.text(((W - fw) / 2, H - 88), footer_txt, font=f_foot, fill=WHITE)

    canvas.save(out_path, format='PNG', optimize=True)
    print('Wrote', out_path)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Animated Explainer GIFs (720 x 720, 6 scenes, smooth transitions)
# ─────────────────────────────────────────────────────────────────────────────
def _gif_header(draw, W, step_idx, total_steps, lang):
    draw.rectangle((0, 0, W, 10), fill=BRAND)
    draw_brand_logo(draw, 36, 28, size=34)
    pill = 'GRATUIT → 15 JANV. 2027' if lang == 'fr' else 'FREE → JAN. 15, 2027'
    f_p = font(15)
    pw = draw.textlength(pill, font=f_p) + 28
    draw_pill(draw, W - 36 - pw, 30, pill, f_p, BRAND_LIGHT, BRAND, pad_x=14, pad_y=6, outline=BRAND)
    # Progress dots at bottom
    bar_y = W - 26
    seg_w = (W - 72 - (total_steps - 1) * 8) / total_steps
    for i in range(total_steps):
        x0 = 36 + i * (seg_w + 8)
        col = BRAND if i <= step_idx else (226, 232, 240)
        rounded_rect(draw, (x0, bar_y, x0 + seg_w, bar_y + 7), radius=4, fill=col)


def build_explainer_gif(lang, out_path):
    S = 720
    hero_art = cover_crop(Image.open(RAW_HERO).convert('RGB'), S - 72, 340, align_x=0.88, align_y=0.45)
    photo_art = cover_crop(Image.open(RAW_PHOTO).convert('RGB'), S - 72, 370, align_x=0.5, align_y=0.72)
    adapt_art = cover_crop(Image.open(RAW_ADAPT).convert('RGB'), S - 72, 370, align_x=0.5, align_y=0.75)

    def paste_rounded(base, img, x, y, radius=28):
        mask = Image.new('L', img.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.size[0], img.size[1]), radius=radius, fill=255)
        base.paste(img, (x, y), mask)

    scenes = []

    # Scene 1: Hook + Hero
    im = Image.new('RGB', (S, S), CREAM)
    d = ImageDraw.Draw(im)
    _gif_header(d, S, 0, 6, lang)
    if lang == 'fr':
        d.text((36, 92), 'Les maths du primaire,', font=font(40), fill=INK)
        d.text((36, 140), 'adaptées à chaque enfant.', font=font(38), fill=BRAND)
        draw_wrapped(d, 36, 198, 'Basé sur le programme du Québec (PFEQ) · 3e à 6e année · 100 % sans pub', font(21), S - 72, SOFT, 6)
    else:
        d.text((36, 92), 'Elementary math,', font=font(42), fill=INK)
        d.text((36, 140), 'adapted to every child.', font=font(40), fill=BRAND)
        draw_wrapped(d, 36, 198, 'Built on the Quebec Curriculum (PFEQ) · Grades 3 to 6 · 100% ad-free', font(21), S - 72, SOFT, 6)
    paste_rounded(im, hero_art, 36, 290, radius=28)
    scenes.append(im)

    # Scene 2: Photo of Homework
    im = Image.new('RGB', (S, S), CREAM)
    d = ImageDraw.Draw(im)
    _gif_header(d, S, 1, 6, lang)
    if lang == 'fr':
        d.text((36, 92), 'Prenez un devoir en photo,', font=font(38), fill=INK)
        d.text((36, 138), 'Sofyana trouve les exercices !', font=font(36), fill=BRAND)
        draw_wrapped(d, 36, 194, 'Photo, PDF ou description : retrouvez la notion vue en classe et assignez-la en 1 clic.', font(20), S - 72, SOFT, 6)
    else:
        d.text((36, 92), 'Snap a photo of homework,', font=font(38), fill=INK)
        d.text((36, 138), 'get matching exercises!', font=font(38), fill=BRAND)
        draw_wrapped(d, 36, 194, 'Photo, PDF, or description: match what they studied in class and assign in 1 click.', font(20), S - 72, SOFT, 6)
    paste_rounded(im, photo_art, 36, 275, radius=28)
    scenes.append(im)

    # Scene 3: Adaptive & Unlimited
    im = Image.new('RGB', (S, S), CREAM)
    d = ImageDraw.Draw(im)
    _gif_header(d, S, 2, 6, lang)
    if lang == 'fr':
        d.text((36, 92), 'Plus votre enfant réussit,', font=font(38), fill=INK)
        d.text((36, 138), 'plus le défi grandit !', font=font(38), fill=TEAL_DARK)
        draw_wrapped(d, 36, 194, 'Exercices illimités avec de nouveaux nombres chaque fois — jamais répétitif.', font(20), S - 72, SOFT, 6)
    else:
        d.text((36, 92), 'The stronger they get,', font=font(40), fill=INK)
        d.text((36, 138), 'the harder it becomes!', font=font(38), fill=TEAL_DARK)
        draw_wrapped(d, 36, 194, 'Unlimited freshly generated exercises — kids truly master every concept.', font(20), S - 72, SOFT, 6)
    paste_rounded(im, adapt_art, 36, 275, radius=28)
    scenes.append(im)

    # Scene 4: Parent Dashboard (clean vector UI mockup)
    im = Image.new('RGB', (S, S), CREAM)
    d = ImageDraw.Draw(im)
    _gif_header(d, S, 3, 6, lang)
    if lang == 'fr':
        d.text((36, 92), 'Un tableau de bord clair', font=font(38), fill=INK)
        d.text((36, 138), 'pour chaque parent.', font=font(38), fill=BRAND)
        cards = [
            ('Temps de pratique & journal', 'Voyez chaque exercice fait et chaque réponse', TEAL_LIGHT, TEAL_DARK),
            ('Forces & points à travailler', 'Repérez en un clin d’œil les notions à consolider', LIME_LIGHT, LIME),
            ('Recommandations intelligentes', 'Sofyana propose exactement quoi pratiquer ensuite', BRAND_LIGHT, BRAND),
            ('Devoirs assignés en 1 clic', 'Envoyez des exercices directement à votre enfant', (254, 243, 199), (180, 83, 9)),
        ]
    else:
        d.text((36, 92), 'A crystal-clear dashboard', font=font(38), fill=INK)
        d.text((36, 138), 'built for parents.', font=font(38), fill=BRAND)
        cards = [
            ('Practice time & daily log', 'See every exercise completed and every answer', TEAL_LIGHT, TEAL_DARK),
            ('Strengths & weak areas', 'Spot mastered topics and gaps at a glance', LIME_LIGHT, LIME),
            ('Next-step recommendations', 'Sofyana tells you what to practise next', BRAND_LIGHT, BRAND),
            ('1-click exercise assignments', 'Send targeted practice straight to your child', (254, 243, 199), (180, 83, 9)),
        ]
    cy = 212
    for title, desc, bgc, fgc in cards:
        rounded_rect(d, (36, cy, S - 36, cy + 96), radius=22, fill=WHITE, outline=bgc, width=3)
        rounded_rect(d, (54, cy + 18, 114, cy + 78), radius=16, fill=bgc)
        draw_star(d, 84, cy + 48, 16, 7, fgc)
        d.text((132, cy + 18), title, font=font(24), fill=INK)
        d.text((132, cy + 54), desc, font=font(18, bold=False), fill=SOFT)
        cy += 112
    scenes.append(im)

    # Scene 5: Unlimited Kids
    im = Image.new('RGB', (S, S), CREAM)
    d = ImageDraw.Draw(im)
    _gif_header(d, S, 4, 6, lang)
    if lang == 'fr':
        d.text((36, 96), 'Un seul compte parent,', font=font(40), fill=INK)
        d.text((36, 146), "autant d'enfants que voulu !", font=font(38), fill=BRAND)
        kids = [
            ('Léo · 3e année', 'Fractions & calcul mental · 94 %', BRAND_LIGHT, BRAND),
            ('Maya · 5e année', 'Décimaux & géométrie · 88 %', TEAL_LIGHT, TEAL_DARK),
            ('Noah · 6e année', 'Pourcentages & problèmes · 91 %', LIME_LIGHT, LIME),
            ('+ Ajouter un autre enfant', 'Sans limite · chacun son niveau & son avatar', WHITE, SOFT),
        ]
    else:
        d.text((36, 96), 'One parent account,', font=font(40), fill=INK)
        d.text((36, 146), 'add as many kids as you want!', font=font(36), fill=BRAND)
        kids = [
            ('Leo · Grade 3', 'Fractions & mental math · 94%', BRAND_LIGHT, BRAND),
            ('Maya · Grade 5', 'Decimals & geometry · 88%', TEAL_LIGHT, TEAL_DARK),
            ('Noah · Grade 6', 'Percentages & word problems · 91%', LIME_LIGHT, LIME),
            ('+ Add another child', 'No limit · each with their own grade & avatar', WHITE, SOFT),
        ]
    cy = 226
    for name, meta, bgc, fgc in kids:
        rounded_rect(d, (36, cy, S - 36, cy + 92), radius=22, fill=bgc, outline=fgc, width=2)
        d.text((62, cy + 16), name, font=font(26), fill=fgc if bgc == WHITE else INK)
        d.text((62, cy + 52), meta, font=font(19, bold=True), fill=SOFT)
        cy += 108
    scenes.append(im)

    # Scene 6: Big CTA Offer — free until 2027-01-15
    im = Image.new('RGB', (S, S), BRAND)
    d = ImageDraw.Draw(im)
    # Warm diagonal decorative circles
    d.ellipse((-80, -80, 260, 260), fill=(251, 146, 60))
    d.ellipse((480, 480, 820, 820), fill=BRAND_DARK)
    # White center card
    rounded_rect(d, (44, 56, S - 44, S - 56), radius=36, fill=WHITE)
    draw_brand_logo(d, 250, 90, size=48)

    if lang == 'fr':
        offer = 'OFFRE DE LANCEMENT'
        t1, t2 = '100 % GRATUIT', "jusqu'au 15 janvier 2027"
        sub1 = 'Aucune carte de crédit · Sans engagement'
        sub2 = 'Exercices illimités · Enfants illimités · PFEQ'
        cta = 'www.sofyana.app'
    else:
        offer = 'LAUNCH OFFER'
        t1, t2 = '100% FREE', 'until January 15, 2027'
        sub1 = 'No credit card · No strings attached'
        sub2 = 'Unlimited exercises · Unlimited kids · PFEQ'
        cta = 'www.sofyana.app'

    ow = d.textlength(offer, font=font(22)) + 56
    draw_pill(d, (S - ow) / 2, 166, offer, font(22), BRAND_LIGHT, BRAND, pad_x=28, pad_y=10)

    for txt, fnt, y, col in [
        (t1, font(64), 232, BRAND),
        (t2, font(40), 312, INK),
        (sub1, font(25), 394, SOFT),
        (sub2, font(22), 438, LIME),
    ]:
        w = d.textlength(txt, font=fnt)
        d.text(((S - w) / 2, y), txt, font=fnt, fill=col)

    rounded_rect(d, (130, 514, S - 130, 594), radius=26, fill=INK)
    f_cta = font(34)
    cw = d.textlength(cta, font=f_cta)
    d.text(((S - cw) / 2, 532), cta, font=f_cta, fill=WHITE)
    scenes.append(im)

    # Assemble GIF with smooth 4-step crossfades between scenes
    frames = []
    durations = []
    for i, sc in enumerate(scenes):
        frames.append(sc)
        durations.append(2400 if i < len(scenes) - 1 else 3200)
        nxt = scenes[(i + 1) % len(scenes)]
        for step in (0.25, 0.5, 0.75):
            frames.append(Image.blend(sc, nxt, step))
            durations.append(75)

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print('Wrote', out_path, f'({out_path.stat().st_size // 1024} KB)')


def build_page_cover(out_path):
    """Facebook Page cover, 1640x924. Desktop shows only the middle 1640x624 band
    (y 150-774); phones show the whole 16:9 image. Keep text inside the band."""
    W, H = 1640, 924
    canvas = Image.new('RGB', (W, H), CREAM)
    art_w = 980
    art = cover_crop(Image.open(RAW_HERO).convert('RGB'), art_w, H, align_x=0.75, align_y=0.45)
    canvas.paste(art, (W - art_w, 0))
    veil = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    for x in range(W - art_w, W - art_w + 260):   # fade the art's left edge into the cream
        a = int(255 * (1 - (x - (W - art_w)) / 260))
        vd.line([(x, 0), (x, H)], fill=(255, 248, 240, a))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), veil).convert('RGB')
    d = ImageDraw.Draw(canvas)
    x0 = 100
    draw_pill(d, x0, 200, "GRATUIT JUSQU'AU 15 JANVIER 2027", font(26), BRAND, WHITE, pad_x=26, pad_y=12)
    d.text((x0, 280), 'Les maths du primaire,', font=font(60), fill=INK)
    d.text((x0, 354), 'adaptées à chaque enfant.', font=font(56), fill=BRAND)
    draw_wrapped(d, x0, 446, "Programme du Québec, 3e à 6e année · Photo d'un devoir → exercices en 1 clic · Suivi parent",
                 font(29, bold=True), 640, SOFT, line_gap=10)
    draw_pill(d, x0, 600, 'www.sofyana.app', font(30), INK, WHITE, pad_x=30, pad_y=14)
    canvas.save(out_path, format='PNG', optimize=True)
    print('Wrote', out_path)


def build_profile_picture(out_path):
    """Page profile picture, 720x720: the star logo (Facebook crops it to a circle)."""
    S = 720
    im = Image.new('RGB', (S, S), BRAND)
    d = ImageDraw.Draw(im)
    d.ellipse((-120, -120, 300, 300), fill=(251, 146, 60))
    d.ellipse((440, 440, 860, 860), fill=BRAND_DARK)
    draw_star(d, S / 2, S / 2 + 10, 250, 112, (254, 240, 138), outline=None)
    im.save(out_path, format='PNG', optimize=True)
    print('Wrote', out_path)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Open Graph banners for Facebook link sharing on https://www.sofyana.app/
    build_og_banner('fr', OG_DIR / 'og-sofyana-fr.png')
    build_og_banner('en', OG_DIR / 'og-sofyana-en.png')

    # 2. Feed images: 1:1 (1080x1080) and 4:5 (1080x1350, takes more room in the mobile feed)
    for H, suffix in ((1080, ''), (1350, '-4x5')):
        build_fb_hero('fr', OUT_DIR / f'fb-01-lancement-gratuit-fr{suffix}.png', H=H)
        build_fb_hero('en', OUT_DIR / f'fb-04-launch-free-en{suffix}.png', H=H)
        build_fb_square_art(
            RAW_PHOTO,
            badge_txt='NOUVEAU · PHOTO DEVOIR',
            title_a='Prenez le devoir en photo,',
            title_b='Sofyana trouve les exercices !',
            subtitle='Votre enfant bloque sur une notion vue en classe ? Prenez la feuille en photo ou décrivez-la, puis assignez-lui des exercices illimités en 1 clic.',
            footer_txt="Gratuit jusqu'au 15 janvier 2027 · Sans carte · www.sofyana.app",
            accent_color=BRAND,
            out_path=OUT_DIR / f'fb-02-photo-devoir-fr{suffix}.png', H=H,
        )
        build_fb_square_art(
            RAW_ADAPT,
            badge_txt='ADAPTATIF + SUIVI PARENT',
            title_a='Plus votre enfant progresse,',
            title_b='plus le défi grandit !',
            subtitle='Tableau de bord parent complet : temps de pratique, forces, points à améliorer, recommandations personnalisées et enfants illimités.',
            footer_txt="Programme du Québec · Gratuit jusqu'au 15 janv. 2027 · sofyana.app",
            accent_color=TEAL_DARK,
            out_path=OUT_DIR / f'fb-03-adaptatif-dashboard-fr{suffix}.png', H=H,
        )

    # 3. Facebook Page cover + profile picture
    build_page_cover(OUT_DIR / 'page-cover-1640x924.png')
    build_profile_picture(OUT_DIR / 'page-profile-720.png')

    # 4. Animated Explainer GIFs (FR + EN)
    build_explainer_gif('fr', OUT_DIR / 'sofyana-explainer-fr.gif')
    build_explainer_gif('en', OUT_DIR / 'sofyana-explainer-en.gif')


if __name__ == '__main__':
    main()
