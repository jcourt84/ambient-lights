from pathlib import Path
import re
import html
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
page = root / 'gallery.html'
text = page.read_text(encoding='utf-8')
# Locate the grid by its opening tag and the next section boundary.
start_tag = '<div class="project-grid video-grid" id="video-projects">'
start = text.index(start_tag) + len(start_tag)
end_match = re.search(r'</div>\s*</div>\s*</section>', text[start:])
if not end_match:
    raise ValueError('Video grid closing tags not found')
end = start + end_match.start()
old = {}
for card in re.findall(r'<article\b.*?</article>', text[start:end], re.S):
    match = re.search(r'<source\s+src="videos/([^\"]+)"', card)
    if match:
        old[__import__("urllib.parse", fromlist=["unquote"]).unquote(html.unescape(match.group(1)))] = card
folder = root / 'videos'
if not folder.is_dir():
    raise FileNotFoundError(folder)
files = {p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() == '.mp4'}
from urllib.parse import quote
cards = []
for name in sorted(files - old.keys(), key=str.casefold):
    title = html.escape(re.sub(r'[-_]+', ' ', Path(name).stem).strip().title())
    url = html.escape('videos/' + quote(name), quote=True)
    cards.append(f'''<article class="project-card video-card">
    <video controls playsinline preload="metadata">
        <source src="{url}" type="video/mp4">
    </video>
    <div class="project-info">
        <h3>{title}</h3>
        <p>Ambient Lights Project</p>
    </div>
</article>''')
cards.extend(card for name, card in old.items() if name in files)
if not cards:
    cards.append('<div class="gallery-placeholder"><h3>Project videos coming soon</h3></div>')
page.write_text(text[:start] + '\n\n' + '\n\n'.join(cards) + '\n' + text[end:], encoding='utf-8')
print(f'Generated gallery for {len(files)} MP4 videos')

# Generate category photo grids, retaining existing cards and captions.
from urllib.parse import unquote
categories = {
    'starlight': 'Starlight Headliner',
    'ambient': 'Ambient Lighting',
    'upholstery': 'Upholstery',
    'exterior': 'Exterior Lighting',
}
text = page.read_text(encoding='utf-8')
for category, label in categories.items():
    tag = f'<div class="project-grid" id="{category}-projects">'
    start = text.index(tag) + len(tag)
    boundary = re.search(r'</div>\s*</div>\s*</section>', text[start:])
    if not boundary:
        raise ValueError(f'Missing grid boundary: {category}')
    end = start + boundary.start()
    existing = {}
    for card in re.findall(r'<button\b.*?</button>', text[start:end], re.S):
        match = re.search(r'<img\s+src="([^"]+)"', card)
        if match:
            path = unquote(html.unescape(match.group(1)))
            existing[path] = card
    folder = root / 'images' / category
    photos = {p.relative_to(root).as_posix() for p in folder.iterdir()
              if p.is_file() and p.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp'}} if folder.is_dir() else set()
    cards = []
    for path in sorted(photos - existing.keys(), key=str.casefold):
        title = html.escape(re.sub(r'[-_]+', ' ', Path(path).stem).strip().title())
        url = html.escape(quote(path), quote=True)
        cards.append(f'''<button type="button" class="project-card photo-card">
    <img src="{url}" alt="{title}" loading="lazy">
    <div class="project-info">
        <h3>{title}</h3>
        <p>View Full Image ↗</p>
    </div>
</button>''')
    cards.extend(card for path, card in existing.items() if (root / path).is_file())
    if not cards:
        cards.append(f'<div class="gallery-placeholder"><span>◇</span><h3>{label} Projects</h3><p>Project photos coming soon</p></div>')
    text = text[:start] + '\n\n' + '\n\n'.join(cards) + '\n' + text[end:]
    print(f'Generated {category} gallery: {len(photos)} uploaded photos')
page.write_text(text, encoding='utf-8')
