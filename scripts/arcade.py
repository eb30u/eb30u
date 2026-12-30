"""Add a monochrome arcade overlay to the daily Platane/snk SVG."""
import re
from pathlib import Path
from xml.etree import ElementTree as ET


def decorate(source):
    doc = ET.fromstring(source)
    styles = doc.find("{*}style").text
    duration = re.search(r"animation:[^;}]*?(\d+)ms", styles).group(1)
    # Use the generator's timestamps, even when the path visits cells out of order.
    meals = []
    for rect in doc.findall("{*}rect"):
        classes = rect.get("class", "").split()
        if len(classes) != 2 or classes[0] != "c":
            continue
        match = re.search(r"@keyframes " + re.escape(classes[1]) + r"\{([\d.]+)%", styles)
        if match:
            meals.append((float(match[1]), float(rect.get("x"))+6, float(rect.get("y"))+6))
    meals.sort()
    duration_ms = int(duration)
    css = [
        ".c{stroke:none}.s.s1{fill:#ddd}.s.s2{fill:#aaa}.s.s3{fill:#888}",
        ".u{opacity:.7}.burst,.score{opacity:0}",
        ".eyes{animation:blink 4s infinite;transform-origin:8px 8px}",
        "@keyframes blink{0%,47%,51%,100%{transform:scaleY(1)}49%{transform:scaleY(.12)}}",
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}.score.first{opacity:1}}",
    ]
    frame = ['<rect x="-22" y="-65" width="892" height="246" rx="12" fill="#000"/>',
             '<path fill="white" d="M2 -44h24v5H8v3h18v13H2v-5h18v-3H2z"/>',
             '<path stroke="#555" d="M286 -33H666" stroke-dasharray="2 6"/>',
             '<g font-family="Consolas,monospace" font-size="19" fill="#fff">',
             '<text x="40" y="-27" letter-spacing="2">CONTRIBUTION SNAKE</text>',
             '<text x="688" y="-27" fill="#bbb">SCORE</text>',
             f'<text x="848" y="-27" text-anchor="end" fill="#aaa">/ {len(meals):02}</text>']
    effects = []
    for i, (start, x, y) in enumerate([(0, 0, 0)] + meals):
        end = meals[i][0] if i < len(meals) else 100
        css.append(f"@keyframes score{i}{{{start}%{{opacity:1}}{end}%{{opacity:0}}}}")
        frame.append(f'<text x="787" y="-27" text-anchor="end" class="score{" first" if not i else ""}" '
                     f'style="animation:score{i} {duration}ms steps(1,end) infinite">{i:02}</text>')
        if not i:
            continue
        finish = min(100, start + 34000/duration_ms)
        peak = start + (finish-start)*.2
        css.append(f"@keyframes pop{i}{{{start}%{{opacity:0;transform:scale(.3)}}"
                   f"{peak:.4f}%{{opacity:1;transform:scale(.66)}}"
                   f"{finish:.4f}%{{opacity:0;transform:scale(1.32)}}}}")
        effects.append(f'<g transform="translate({x} {y})"><g class="burst" '
                       f'style="animation:pop{i} {duration}ms linear infinite">'
                       '<path d="M-19 0h5M19 0h-5M0 -19v5M0 19v-5M10 10l3 3M-10 -10l-3 -3M10 -10l3 -3M-10 10l-3 3" '
                       'stroke="#fff" stroke-width="2"/></g></g>')
    if meals:
        last = meals[-1][0]
        css.append(f"@keyframes cleared{{0%,{last}%{{opacity:0}}{min(100,last+1)}%,100%{{opacity:1}}}}")
        frame.append(f'<g opacity="0" style="animation:cleared {duration}ms linear infinite">'
                     '<rect x="397" y="-49" width="157" height="30" rx="5" fill="white"/>'
                     '<text x="475" y="-27" fill="black" text-anchor="middle" font-weight="bold">ALL CLEAR</text></g>')
    frame.append('</g><rect x="0" y="144" width="848" height="12" rx="4" fill="#171717"/>')
    head = ('<g class="s s0"><rect x=".4" y=".4" width="15.2" height="15.2" rx="5" fill="white"/>'
            '<g class="eyes" fill="black"><rect x="3.6" y="4" width="3.1" height="6" rx="1.5"/>'
            '<rect x="9.3" y="4" width="3.1" height="6" rx="1.5"/></g></g>')
    # Use the exact movement track of the head for the face and fading trail.
    trail = ''.join(f'<g class="s s0" style="animation-delay:{delay}ms" opacity="{opacity}">'
                    f'<circle cx="8" cy="8" r="{radius}"/></g>'
                    for delay, opacity, radius in [(420,.45,4),(520,.32,3),(620,.24,2)])
    source = re.sub(r'<svg [^>]+>', '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-22 -65 892 246" width="892" height="246">', source, count=1)
    source = source.replace('</style>', '\n'+'\n'.join(css)+'</style>\n'+''.join(frame))
    source, count = re.subn(r'<rect class="s s0" [^>]+/>', trail, source)
    if count != 1:
        raise ValueError("Unexpected snake head markup")
    result = source.replace('</svg>', head + ''.join(effects) + '</svg>')
    ET.fromstring(result)
    return result


if __name__ == "__main__":
    raw = Path("assets/snake.svg").read_text(encoding="utf-8")
    Path("assets/arcade.svg").write_text(decorate(raw), encoding="utf-8")
