"""Build both static editions from the same catalog. Python standard library only."""
import html
import json
from pathlib import Path
from urllib.parse import urlsplit
import re

HERE = Path(__file__).resolve().parent
CATALOG = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
SITE = CATALOG["site"]
SECTIONS = ("home", "music", "books", "note", "gallery", "about", "social")

def render(lang):
    t = {key: html.escape(val, quote=True) for key, val in CATALOG["ui"][lang].items()}
    prefix = "../" if lang == "en" else ""
    base = SITE + ("en/" if lang == "en" else "")
    alternate = "../" if lang == "en" else "en/"
    other = "ja" if lang == "en" else "en"
    other_label = "日本語" if other == "ja" else "English"
    current_label = "EN" if lang == "en" else "JP"
    def esc(val):
        return html.escape(val, quote=True)
    def assets(name):
        return esc(prefix + "assets/" + name)
    label = {key: esc(val) for key, val in CATALOG["label"].items()}
    label_name = f'<span lang="en">{label["name"]}</span> <span class="label-ja" lang="ja">{label["nameJa"]}</span>'
    label_kind = '独立系AI音楽レーベル <span lang="en">/ Independent AI Music Label</span>' if lang == "ja" else 'Independent AI Music Label'
    credits = (
        ("アーティスト" if lang == 'ja' else "Artist", f'<span lang="en">{label["artist"]}</span> <span lang="ja">（{label["artistJa"]}）</span>'),
        ("プロデューサー" if lang == 'ja' else "Producer", f'<span lang="en">{label["producer"]}</span> <span lang="ja">（{label["producerJa"]}）</span>'),
        ("設立" if lang == 'ja' else "Established", f'<span lang="en">{label["established"]}</span>')
    )
    label_credits = "".join(f'<div><dt>{term}</dt><dd>{value}</dd></div>' for term, value in credits)
    def film_card(film, featured=False):
        fid = film["id"]
        title, description = map(esc, film[lang])
        cls = "feature" if featured else "film-card"
        copy_cls = "feature-copy" if featured else "card-copy"
        stamp = (t["latest"] + " · " if featured else "") + esc(film["stamp"])
        manga_link = ""
        if fid == "only-you" and any(b["id"] == "book-01" and b.get("noteEditions", {}).get("sample") for b in CATALOG["books"]):
            label = "舞台を降りた保護担当を、漫画で読む" if lang == "ja" else "Meet Guardian offstage in the manga (Japanese)"
            manga_link = f'    <p class="media-foot"><a href="#book-01">{label} <span aria-hidden="true">↓</span></a></p>\n'
        extended_link = ""
        if target := film.get("extended"):
            if not any(item["id"] == target for item in CATALOG["films"]):
                raise ValueError(f"Missing extended film: {target}")
            label = "20秒のロング版を見る" if lang == "ja" else "Watch the 20-second extended cut"
            extended_link = f'    <p class="media-foot"><a href="#film-{esc(target)}">{label} <span aria-hidden="true">↓</span></a></p>\n'
        return f"""<article class="{cls}" id="film-{esc(fid)}">
  <div class="media-box"><video controls playsinline preload="none" poster="{assets(fid + '.jpg')}" {"loading='lazy'" if not featured else ""} aria-labelledby="title-{esc(fid)}">
      <source src="{assets(fid + '.mp4')}" type="video/mp4">
      <a href="{assets(fid + '.mp4')}">{t['open']}</a>
  </video></div>
  <div class="{copy_cls}"><p class="stamp">{stamp}</p>
    <h3 id="title-{esc(fid)}">{title}</h3><p>{description}</p>
    <p class="media-foot"><a href="{assets(fid + '.mp4')}">{t['open']} <span aria-hidden="true">↗</span></a></p>
{manga_link}{extended_link}  </div>
</article>"""
    def track_card(track):
        tid = esc(track["id"])
        name, description = map(esc, track[lang])
        source = assets(track["file"])
        source_type = "audio/mp4" if track["file"].endswith(".m4a") else "audio/mpeg"
        label = "音源を聴く" if lang == "ja" else "Listen to the track"
        short_clip = track["id"] == "blue-signal"
        clip = (("10秒のMVを見る" if short_clip else "英語字幕付きMVを見る") if lang == "ja"
                else ("Watch the 10-second MV" if short_clip else "Watch the English-subtitled MV"))
        clip_link = f' · <a href="#film-{tid}">{clip} <span aria-hidden="true">↓</span></a>' if any(f["id"] == track["id"] for f in CATALOG["films"]) else ""
        cover = ""
        wrapper_open = wrapper_close = ""
        if track.get("cover"):
            cover = f'<img class="track-cover" src="{assets(track["cover"])}" alt="{esc(track["coverAlt"][lang])}" width="{int(track.get("coverWidth", 1152))}" height="{int(track.get("coverHeight", 1536))}" loading="lazy" decoding="async">'
            wrapper_open, wrapper_close = "<div>", "</div>"
        lyrics = ""
        if sections := track.get("lyricsEn"):
            lyrics_label = "英訳歌詞を読む" if lang == "ja" else "Read the lyrics in English"
            lyrics_note = "日本語で歌われている歌詞の英訳です。" if lang == "ja" else "English translation of the original Japanese lyrics."
            blocks = []
            for section in sections:
                verses = "<br>".join(map(esc, section["lines"]))
                stanza = f"<p>{verses}</p>" if verses else ""
                blocks.append(f'<div class="lyric-stanza"><h4>{esc(section["name"])}</h4>{stanza}</div>')
            lyrics = f'<details class="track-lyrics" id="lyrics-{tid}"><summary>{lyrics_label}</summary><p class="lyrics-note">{lyrics_note}</p><div class="lyrics-body" lang="en">{"".join(blocks)}</div></details>'
        card_class = "track-card card-copy" + (" track-card--illustrated" if cover else "")
        return f"""<article class="{card_class}" id="track-{tid}">{cover}{wrapper_open}
  <p class="stamp">{esc(track["stamp"])} · AUDIO</p>
  <h3 id="track-title-{tid}">{name}</h3><p>{description}</p>
  <audio controls preload="none" aria-labelledby="track-title-{tid}">
    <source src="{source}" type="{source_type}">
    <a href="{source}">{label}</a>
  </audio>
  <p class="media-foot"><a href="{source}">{label} <span aria-hidden="true">↗</span></a>{clip_link}</p>{lyrics}{wrapper_close}
</article>"""
    def book_card(book):
        name, description = map(esc, book[lang])
        def channel_link(url, label, secondary=False):
            cls = "btn secondary" if secondary else "btn"
            return f'<a class="{cls}" href="{esc(url)}" aria-label="{label} · {name}">{label} <span aria-hidden="true">↗</span></a>'
        links = [channel_link(book["url"], t["kindle"])]
        note_links = []
        for kind in ("sample", "complete"):
            url = book.get("noteEditions", {}).get(kind)
            if url is None:
                continue
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.netloc != "note.com" or not re.fullmatch(r"/wise_pony4168/n/n[0-9a-f]+", parsed.path) or parsed.query or parsed.fragment:
                raise ValueError(f"Expected a canonical public Guardian note article URL ({book['id']}, {kind})")
            note_links.append(channel_link(url, t["noteComicSample" if kind == "sample" else "noteComicComplete"], True))
        if note_links:
            links = [*note_links, *links]
        note_hint = f'<p class="qualifier">{t["noteComicHint"]}</p>' if note_links else ""
        essay_link = ""
        if essay := book.get("relatedEssay"):
            parsed = urlsplit(essay["url"])
            if parsed.scheme != "https" or parsed.netloc != "note.com" or not re.fullmatch(r"/wise_pony4168/n/n[0-9a-f]+", parsed.path) or parsed.query or parsed.fragment:
                raise ValueError(f"Expected a canonical public Guardian essay URL ({book['id']})")
            essay_link = f'<p class="media-foot"><a href="{esc(essay["url"])}">{esc(essay[lang])} <span aria-hidden="true">↗</span></a></p>'
        return f"""<article class="book-card" id="{esc(book['id'])}"><div class="cover-wrap">
    <img src="{assets(book.get('cover', book['id'] + '.jpg'))}" alt="" loading="lazy" decoding="async"></div>
  <div class="card-copy"><p class="stamp">MANGA / VOL. {esc(book['number'])}</p><h3>{name}</h3><p>{description}</p>
    {' '.join(links)}{note_hint}{essay_link}
  </div></article>"""
    def note_card(note):
        name, description = map(esc, note[lang])
        photo = f'<img class="note-cover" src="{assets(note["image"])}" alt="" loading="lazy" decoding="async" width="800" height="419">' if note.get("image") else ""
        return f"""<article class="post">{photo}<div class="post-copy"><p class="stamp">{t[note['kind']]}</p><h3>{name}</h3><p>{description}</p>
  <a href="{esc(note['url'])}" aria-label="{t['onNote']} · {name}">{t['onNote']} <span aria-hidden="true">↗</span></a></div></article>"""
    def gallery_card(photo):
        label, alt = map(esc, photo[lang])
        return f"""<figure class="gallery-card"><img src="{assets('gallery-' + photo['id'] + '.jpg')}" alt="{alt}" loading="lazy" decoding="async" width="910" height="512">
  <figcaption>{label}</figcaption></figure>"""
    def gallery_group(kind):
        items = [p for p in CATALOG['gallery'] if p['kind'] == kind]
        return f"""<div class="gallery-group" aria-labelledby="gallery-{kind}"><h3 id="gallery-{kind}">{t[kind]}</h3>
  <div class="gallery-grid">{''.join(map(gallery_card, items))}</div></div>"""
    def heading(index, name, desc):
        return f"""<div class="section-heading"><div><p class="eyebrow">/{index}</p><h2 id="{name.lower()}-title">{name}</h2></div><p class="lede">{desc}</p></div>"""
    menu = "".join(f'<a href="#{sec}">{sec.upper()}</a>' for sec in SECTIONS)
    leader, *archive = CATALOG["films"]
    tagline = '<span>画面の向こうから、</span><wbr><span>あなたのそばへ。</span>' if lang == 'ja' else t['tag']
    doc = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0a0b10">
<title>GUARDIAN｜保護担当 Official</title>
<meta name="description" content="{t['desc']}">
<link rel="canonical" href="{base}">
<link rel="alternate" hreflang="ja" href="{SITE}">
<link rel="alternate" hreflang="en" href="{SITE}en/">
<meta property="og:type" content="website">
<meta property="og:title" content="GUARDIAN｜保護担当 Official">
<meta property="og:description" content="{t['desc']}">
<meta property="og:url" content="{base}">
<meta property="og:image" content="{SITE}assets/hero-city.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{assets('signal.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{prefix}style.css?v=3">
<script src="{prefix}site.js" defer></script>
</head>
<body id="home">
<a class="skip" href="#main">{t['skip']}</a>
<header class="site-header"><div class="shell header-inner">
  <a class="wordmark" href="#home" aria-label="GUARDIAN HOME"><span class="signal" aria-hidden="true"></span>GUARDIAN</a>
  <nav class="menu" aria-label="{'サイト内メニュー' if lang == 'ja' else 'Site sections'}">{menu}</nav>
  <div class="langs"><span aria-current="page">{current_label}</span><a data-language href="{alternate}" hreflang="{other}" lang="{other}">{other_label}</a></div>
</div></header>
<main id="main">
<section class="hero" aria-labelledby="hero-title">
  <img class="hero-art" src="{assets('hero-city.jpg')}" alt="{t['alt']}" width="1280" height="720" fetchpriority="high">
  <div class="hero-shade" aria-hidden="true"></div>
  <div class="shell hero-inner"><p class="eyebrow">AI ARTIST / OFFICIAL</p>
    <h1 id="hero-title">GUARDIAN</h1><p class="artist-ja" lang="ja">保護担当 Official</p>
    <p class="tagline">{tagline}</p><p class="tagline-sub" lang="{t['subLang']}">{t['sub']}</p>
    <div class="buttons"><a class="btn primary" href="#film-{esc(leader['id'])}"><span aria-hidden="true">▶</span> {t['watch']}</a>
    <a class="btn secondary" href="#books">{t['read']}</a></div>
  </div><span class="hero-index" aria-hidden="true">01 / STREET STAGE</span>
</section>
<section class="section" id="music" aria-labelledby="music-title"><div class="shell">
{heading('01', 'MUSIC', t['music'])}
<p class="music-label"><span class="stamp">{'レーベル' if lang == 'ja' else 'Label'}</span><a href="#label-profile">{label_name}</a></p>
{film_card(leader, featured=True)}
{''.join(map(track_card, CATALOG.get("tracks", [])))}
<div class="filmgrid">{''.join(map(film_card, archive))}</div>
</div></section>
<section class="section" id="books" aria-labelledby="books-title"><div class="shell">
{heading('02', 'BOOKS', t['books'])}
<div class="bookgrid">{''.join(map(book_card, CATALOG['books']))}</div>
<p class="qualifier">{t['booksHint']}</p>
<p class="media-foot"><a href="#note">{t['booksToNote']}</a></p>
</div></section>
<section class="section" id="note" aria-labelledby="note-title"><div class="shell">
{heading('03', 'NOTE', t['notes'])}
<div class="note-grid">{''.join(map(note_card, CATALOG['notes']))}</div>
<a class="btn note-home" href="https://note.com/wise_pony4168">{t['allNote']} <span aria-hidden="true">↗</span></a>
<p class="media-foot"><a href="#books">{t['noteToBooks']}</a></p>
</div></section>
<section class="section" id="gallery" aria-labelledby="gallery-title"><div class="shell">
{heading('04','GALLERY',t['gallery'])}
{gallery_group('stage')}
{gallery_group('life')}
</div></section>
<section class="section" id="about" aria-labelledby="about-title"><div class="shell profile">
<figure><img src="{assets('artist.jpg')}" alt="{t['aboutAlt']}" loading="lazy" decoding="async" width="708" height="615"></figure>
<div><p class="eyebrow">/05 &nbsp; AI ARTIST PROFILE</p><h2 id="about-title">ABOUT</h2>
<p class="text">{t['about1']}</p><p class="text">{t['about2']}</p>
<figure class="artist-voice"><figcaption>{t['voice']}</figcaption><blockquote><p>{t['quote']}</p></blockquote></figure>
<section class="label-profile" id="label-profile" aria-labelledby="label-title">
  <p class="stamp">{'レーベル' if lang == 'ja' else 'Label'}</p>
  <h3 id="label-title">{label_name}</h3>
  <p class="label-kind">{label_kind}</p>
  <dl class="label-credits">{label_credits}</dl>
</section>
<a class="btn" href="https://kazutumu.github.io/mori-lab-site/{'#english' if lang == 'en' else '#guardian'}">{t['lab']} <span aria-hidden="true">↗</span></a></div>
</div></section>
<section class="section" id="social" aria-labelledby="social-title"><div class="shell">
{heading('06','SOCIAL',t['social'])}
<div class="social-links">
  <a class="btn" href="https://x.com/ekunoo">X · @ekunoo <span aria-hidden="true">↗</span></a>
  <a class="btn" href="https://www.linkedin.com/feed/update/urn:li:activity:7534085893838708736/">{t['li']} <span aria-hidden="true">↗</span></a>
  <a class="btn" href="https://note.com/wise_pony4168">{t['note']} <span aria-hidden="true">↗</span></a>
</div></div></section>
</main>
<footer class="site-footer"><div class="shell">
  <div class="footer-label"><p>© Mori Research Lab · GUARDIAN</p><p><a href="#label-profile">{label_name}</a></p><p>{label_kind} · <span lang="en">{label["established"]}</span></p></div>
  <a href="#home">{t['top']} ↑</a>
</div></footer>
</body>
</html>"""
    return doc + "\n"

if __name__ == "__main__":
    for lang, path in (("ja", HERE / "index.html"), ("en", HERE / "en/index.html")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(lang), encoding="utf-8")

