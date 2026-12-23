"""Seçim səhifələri (guides.json): mətn + məhsul kartları. build.py çağırır."""
import os
import html, json, re
def block(b):
    k = b[0]
    if k == 'p': return f'<p>{b[1]}</p>'
    if k == 'h': return f'<h3>{b[1]}</h3>'
    if k == 'ul': return '<ul>' + ''.join(f'<li>{x}</li>' for x in b[1]) + '</ul>'
    if k == 'table':
        h, *rows = b[1]
        return ('<div class="gtbl"><table><thead><tr>' + ''.join(f'<th scope="col">{x}</th>' for x in h) + '</tr></thead><tbody>'
                + ''.join('<tr>' + f'<th scope="row">{r[0]}</th>' + ''.join(f'<td>{x}</td>' for x in r[1:]) + '</tr>' for r in rows) + '</tbody></table></div>')
    raise ValueError(k)
def split(blocks):
    """(giriş + cədvəl, məsləhətlər, suallar)"""
    i = next(n for n, b in enumerate(blocks) if b[0] == 'table') + 1
    return blocks[:i], [b for b in blocks[i:] if b[0] != 'faq'], [b for b in blocks if b[0] == 'faq']
def faq_html(f): return '<div class="faq">' + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for _, q, a in f) + '</div>'
def faq_ld(f):
    U = html.unescape
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": U(q), "acceptedAnswer": {"@type": "Answer", "text": U(a)}} for _, q, a in f]}, ensure_ascii=False) + '</script>'
FAQ_H = {'az': 'Tez-tez verilən suallar', 'ru': 'Частые вопросы'}
def head(s, title, desc):
    a = lambda x: html.escape(x, quote=True)
    s = re.sub(r'<title>.*?</title>', lambda m: f'<title>{html.escape(title, quote=False)}</title>', s, count=1)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + a(title), s, count=1)
    for n in ('name="description"', 'property="og:description"'):
        s = re.sub(rf'(<meta {n} content=")[^"]*', lambda m: m.group(1) + a(desc), s, count=1)
    return s
def set_faq_ld(s, f):
    s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "FAQPage".*?</script>', '', s, flags=re.S)
    return s.replace('</head>', faq_ld(f) + '</head>', 1)
HOME_H = {'az': 'Vəziyyətə görə seçin', 'ru': 'Подбор по ситуации'}
HOME = {'az': 'Ana səhifə', 'ru': 'Главная'}
def icon(idx, sec): return re.search(r'<a class="tile" href="(?:\.\./ru/)?%s\.html">(<svg.*?</svg>)' % sec, idx, re.S).group(1)
def tiles(S, G, lang, idx, active=None):
    pre = '' if lang == 'az' else '../ru/'
    return '<div class="tiles gt">' + ''.join(f'<a class="tile" href="{pre}{s}.html"' + (' aria-current="page"' if s == active else '') + f'>{icon(idx, g["icon"])}<span><b>{g["h1"][lang]}</b><small>{g["sub"][lang]}</small></span></a>' for s, g in G.items()) + '</div>'
def run(S, G, root, dom):
    rd = lambda p: open(os.path.join(root, p), encoding='utf-8').read()
    def wr(p, t): open(os.path.join(root, p), 'w', encoding='utf-8').write(t)
    for lang in ('az', 'ru'):
        d = '' if lang == 'az' else 'ru/'; pre = '' if lang == 'az' else '../ru/'
        idx = re.sub(r'<!--g-->.*?<!--/g-->', '', rd(d + 'index.html'), flags=re.S)
        # ana səhifə
        blk = f'<!--g--><section class="block"><div class="bh"><h2>{HOME_H[lang]}</h2></div>{tiles(S, G, lang, idx)}</section><!--/g-->'
        m = re.search(r'<section class="block" id="bolmeler">.*?</section>', idx, re.S)
        wr(d + 'index.html', idx[:m.end()] + blk + idx[m.end():])
        # bölmələrdən keçid
        for sec in S.S:
            s = re.sub(r'<!--g-->.*?<!--/g-->', '', rd(S.path(sec, lang)), flags=re.S)
            hs = [(k, g) for k, g in G.items() if sec in g['hint']]
            if hs:
                m = re.search(r'<p class="intro">.*?</p>', s, re.S)
                s = s[:m.end()] + '<!--g--><p class="ghint">' + ' · '.join(f'<a href="{pre}{k}.html">{g["h1"][lang]} →</a>' for k, g in hs) + '</p><!--/g-->' + s[m.end():]
            wr(S.path(sec, lang), s)
        # səhifələrin özü — şablon: ilk-yardim
        base = re.sub(r'<!--g-->.*?<!--/g-->', '', rd(S.path('ilk-yardim', lang)), flags=re.S)
        for k, g in G.items():
            L = g[lang + '_']; top, tips, faq = split(L['blocks']); h1 = g['h1'][lang]
            m0 = base.index('<main id="main">'); m1 = base.index('<section class="block" id="bolmeler">')
            crumbs = f'<nav aria-label="breadcrumb"><ol class="crumbs"><li><a href="{"./" if lang == "az" else "../ru/"}">{HOME[lang]}</a></li><li aria-current="page">{h1}</li></ol></nav>'
            groups = ''.join(f'<section class="group"><h2>{x[0] if lang == "az" else x[1]}<span>{len([i for i in x[2] if i in S.P])}</span></h2><div class="grid">'
                             + ''.join(S.card(S.P[i], lang, S.tag_for(S.P[i], lang)) for i in x[2] if i in S.P) + '</div></section>' for x in g['groups'])
            body = ('<main id="main">' + crumbs + f'<h1 class="ph1">{h1}</h1><div class="guide">' + ''.join(map(block, top)) + '</div>' + groups
                    + '<div class="guide gb">' + ''.join(map(block, tips)) + f'<h2>{FAQ_H[lang]}</h2>' + faq_html(faq) + '</div>'
                    + f'<section class="block"><div class="bh"><h2>{HOME_H[lang]}</h2></div>{tiles(S, G, lang, idx, k)}</section>')
            s = base[:m0] + body + base[m1:].replace(' aria-current="page"', '')
            s = s.replace('ilk-yardim.html', '@@').replace('@@', 'ilk-yardim.html')
            hd, bd = s.split('</head>', 1)
            hd = hd.replace('ilk-yardim.html', k + '.html')
            bd = re.sub(r'(<span class="lang"[^>]*>.*?)ilk-yardim\.html', lambda m: m.group(1) + k + '.html', bd, count=1, flags=re.S)
            s = head(hd + '</head>' + bd, f"{L['title']} | {dom}", L['desc'])
            bc = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": HOME[lang], "item": f'https://{dom}/{d}'}, {"@type": "ListItem", "position": 2, "name": h1, "item": f'https://{dom}/{d}{k}.html'}]}, ensure_ascii=False)
            s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "BreadcrumbList".*?</script>', lambda m: '<script type="application/ld+json">' + bc + '</script>', s, count=1, flags=re.S)
            s = re.sub(r'(<meta property="og:image" content="https://[^"]*/img/)\d+', lambda m: m.group(1) + str(g['groups'][0][2][0]), s, count=1)
            wr(d + k + '.html', set_faq_ld(s, faq))
