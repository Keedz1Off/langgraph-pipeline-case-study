"""Render a compact English boundary graph; never execute the target project.

Source: docs/graph-scenarios.json. Pillow is needed only when exporting PNG.
Run with --check to verify deterministic SVG, Canvas, JSON and Markdown exports.
"""
import argparse
import hashlib
import html
import io
import json
import math
from pathlib import Path
import textwrap
import zipfile

ROOT = Path(__file__).resolve().parents[1]
COLORS = {'normal': '#53d9b0', 'negative': '#ef83ae'}
STATES = {'recorded': 'RECORDED', 'source_review': 'SOURCE REVIEW',
          'test_source': 'TEST SOURCE', 'planned': 'PLANNED'}
PALETTE = ['#62cdeb', '#ab96ee', '#75c6a1', '#e7b66b', '#e889b1', '#74a6e8']
BG, TEXT, MUTED, LINE = '#07111f', '#edf4ff', '#9eafc5', '#263b54'


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def uid(value):
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def short(value, length=56):
    value = ' '.join(str(value).split())
    return value if len(value) <= length else value[:length-1].rstrip() + '…'


def validate(data):
    ids = set()
    for group in data['groups']:
        for node in group['nodes']:
            assert node['id'] not in ids, node['id']
            ids.add(node['id'])
            assert node['rule'] and node['source_record']
            kinds = []
            for scenario in node['scenarios']:
                assert scenario['kind'] in COLORS
                assert scenario['state'] in STATES
                assert scenario['label'] and scenario['expected']
                kinds.append(scenario['kind'])
                if scenario['state'] == 'planned':
                    assert not scenario.get('evidence'), 'Planned scenario cannot claim evidence'
                    assert scenario.get('result', 'not_run') == 'not_run'
                else:
                    assert scenario.get('evidence'), (node['id'], 'Missing provenance')
            assert sorted(kinds) == sorted(COLORS), (node['id'], kinds)
    return len(ids)


def source_link(value):
    if isinstance(value, str):
        return value
    return value.get('url', value.get('file', '')) + (('#' + value['pointer']) if value.get('pointer') else '')


def layout(data):
    count = sum(len(g['nodes']) for g in data['groups'])
    cols = min(4 if count > 12 else 3, max(2, count))
    width = cols * 900 + 80
    rows = math.ceil(count / cols)
    height = 300 + rows * 420 + 100
    items = []
    for gi, group in enumerate(data['groups']):
        for node in group['nodes']:
            i = len(items)
            row, col = divmod(i, cols)
            x = 170 + col * 900 + (40 if row % 2 else 0)
            y = 410 + row * 420 + round(math.sin(i * 1.7) * 23)
            items.append((group, node, x, y, PALETTE[gi % len(PALETTE)]))
    return width, height, items


def make_canvas(data):
    """Use native, movable Canvas nodes; keep the readable picture circular."""
    nodes, edges = [], []
    _, _, items = layout(data)
    nodes.append(dict(id=uid('legend'), type='text', x=0, y=-230, width=1700, height=170,
        text='# ' + data['title'] + ' / Boundary graph\n\n'
             'Green: normal · Pink: negative · Color is not pass/fail.\n'
             'PLANNED: execution unconfirmed. Lines show catalog membership.\n'
             'Open GRAPH.md for the picture; select a scenario to read its source and result.'))
    previous = None
    for group, node, x, y, color in items:
        y = round(y * 1.6)
        rid = uid('rule:' + node['id'])
        nodes.append(dict(id=rid, type='text', x=x-35, y=y-45, width=390, height=150,
            text='## ' + node['id'] + '\n' + group['id'] + '\n\n' + node['rule'] +
                 '\n\n[Source](' + node['url'] + ')', color=color))
        if previous and previous[0] == group['id']:
            edges.append(dict(id=uid(previous[1]+rid), fromNode=previous[1], toNode=rid,
                              fromEnd='none', toEnd='none', color=LINE))
        previous = (group['id'], rid)
        for s in node['scenarios']:
            kind = s['kind']
            sy = y-220 if kind == 'normal' else y+180
            sid = uid('scenario:' + node['id'] + ':' + kind)
            txt = '**' + kind.upper() + ' · ' + STATES[s['state']] + '**\n\n' + s['label']
            txt += '\n\nExpected: ' + s['expected']
            txt += '\n\nResult: ' + s.get('result_note', 'Not run; proposed scenario.')
            txt += '\n\nRule outcome: ' + node['outcome']
            if node.get('limits'):
                txt += '\n\nLimits: ' + node['limits']
            for e in s.get('evidence', []):
                if source_link(e):
                    txt += '\n\n[Evidence](' + source_link(e) + ')'
            nodes.append(dict(id=sid, type='text', x=x+430, y=sy, width=390, height=170,
                              text=txt, color=COLORS[kind]))
            edges.append(dict(id=uid(rid+sid), fromNode=rid, fromSide='right', toNode=sid,
                              toSide='left', fromEnd='none', toEnd='none', color=COLORS[kind],
                              label='PLANNED' if s['state'] == 'planned' else STATES[s['state']]))
    return dict(nodes=nodes, edges=edges)


def make_markdown(data):
    sources = '[Matrices](MATRICES.md)' if (ROOT/'MATRICES.md').exists() else '[Source catalog](docs/graph-scenarios.json)'
    lines = ['# ' + data['title'] + ' / Boundary graph', '',
             '![Boundary graph](docs/assets/boundary-matrix-graph.png)', '',
             'A map of rules and their scenarios. Thin links group related entries; they do not show execution order.', '',
             '- **Large node:** rule ID; the small label names its section.',
             '- **Green dot:** normal scenario. **Pink dot:** negative scenario.',
             '- **Dashed / hollow branch:** planned; execution is unconfirmed.',
             '- **Color is not pass/fail.** Read the recorded outcome and evidence separately.', '',
             '[Download ZIP](docs/assets/boundary-matrix-graph.zip?raw=true) · [SVG](docs/assets/boundary-matrix-graph.svg) · [Canvas](docs/assets/boundary-matrix-graph.canvas?raw=true)', '',
             'Obsidian: unzip, open the folder as a vault, then open `boundary-matrix-graph.canvas`. Nodes are movable.', '',
             sources + ' · [Source data](docs/graph-scenarios.json) · [README](README.md)', '']
    return '\n'.join(lines)


class Scene:
    def __init__(self, width, height, raster):
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>Boundary graph: rules and scenarios</title>',
                    f'<rect width="{width}" height="{height}" fill="{BG}"/>']
        self.image = self.draw = None
        self.fonts = {}
        if raster:
            from PIL import Image, ImageDraw
            self.image = Image.new('RGB', (width, height), BG)
            self.draw = ImageDraw.Draw(self.image)

    def line(self, x, y, xx, yy, color, dashed=False, width=2):
        self.svg.append(f'<path d="M{x} {y} L{xx} {yy}" fill="none" stroke="{color}" stroke-width="{width}"' + (' stroke-dasharray="8 8"' if dashed else '') + '/>')
        if self.draw:
            if dashed:
                length = max(1, math.hypot(xx-x, yy-y))
                for a in range(0, math.ceil(length), 16):
                    t, u = a/length, min(a+8, length)/length
                    self.draw.line((x+(xx-x)*t, y+(yy-y)*t, x+(xx-x)*u, y+(yy-y)*u), fill=color, width=width)
            else:
                self.draw.line((x, y, xx, yy), fill=color, width=width)

    def circle(self, x, y, r, color, fill=BG, width=2):
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="{width}"/>')
        if self.draw:
            self.draw.ellipse((x-r, y-r, x+r, y+r), fill=fill, outline=color, width=width)

    def text(self, x, y, text, size=22, color=TEXT, bold=False):
        self.svg.append(f'<text x="{x}" y="{y+size}" font-family="Segoe UI,DejaVu Sans,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{html.escape(text)}</text>')
        if self.draw:
            from PIL import ImageFont
            key = (size, bold)
            if key not in self.fonts:
                paths = [Path('C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
                self.fonts[key] = next((ImageFont.truetype(str(p), size) for p in paths if p.exists()), ImageFont.load_default())
            self.draw.text((x, y), text, font=self.fonts[key], fill=color)


def make_picture(data, raster=True):
    w, h, items = layout(data)
    scene = Scene(w, h, raster)
    for x in range(40, w, 120):
        for y in range(230, h-90, 120):
            scene.circle(x, y, 1, '#0f1c2b', '#0f1c2b', 1)
    scene.text(65, 38, data['title'].upper() + ' / BOUNDARY GRAPH', 42, bold=True)
    scene.text(65, 100, f'{len(data["groups"])} sections · {len(items)} rule entries · {len(items)*2} scenario branches', 25, MUTED)
    legend_x = w-720
    for kind, dx in [('normal', 0), ('negative', 290)]:
        c = COLORS[kind]
        scene.circle(legend_x+dx, 177, 7, c, c)
        scene.text(legend_x+dx+22, 158, kind.capitalize()+' scenario', 24, MUTED)
    previous = None
    for group, node, x, y, color in items:
        if previous and previous[0] == group['id']:
            scene.line(previous[1], previous[2], x, y, '#101f32', width=7)
            scene.line(previous[1], previous[2], x, y, LINE, width=2)
        previous = (group['id'], x, y)
    for group, node, x, y, color in items:
        for s in node['scenarios']:
            normal = s['kind'] == 'normal'
            xx, yy = (x+95, y-135) if normal else (x+135, y+145)
            c, planned = COLORS[s['kind']], s['state']=='planned'
            scene.svg.append('<g><title>'+html.escape(s['kind'].upper()+' / '+STATES[s['state']]+': '+s['label'])+'</title>')
            scene.line(x, y, xx, yy, c, planned)
            scene.circle(xx, yy, 15, '#142434', '#142434')
            scene.circle(xx, yy, 6, c, BG if planned else c)
            if planned:
                scene.text(xx+18, yy-9, 'PLANNED', 15, MUTED)
            scene.svg.append('</g>')
        scene.svg.append('<a href="'+html.escape(node['url'], quote=True)+'"><title>'+html.escape(node['rule']+' | '+node['outcome'])+'</title>')
        scene.circle(x, y, 36, '#17283a', '#17283a')
        scene.circle(x, y, 27, color, '#0e2031', 3)
        scene.circle(x, y, 5, '#35566f', '#35566f')
        scene.text(x+45, y-32, short(node['id'], 32), 29, bold=True)
        scene.text(x+45, y+10, short(group['id']+' · '+node['rule'], 56), 19, MUTED)
        scene.svg.append('</a>')
    scene.text(65, h-87, 'Colors describe scenario kind, not pass/fail. Dashed branches are planned, not confirmed executions.', 23, MUTED)
    scene.text(65, h-48, 'Recorded outcomes and sources: matrix catalog · Editable layout: Obsidian Canvas.', 21, MUTED)
    scene.svg.append('</svg>')
    png = None
    if raster:
        buffer = io.BytesIO()
        scene.image.save(buffer, format='PNG')
        png = buffer.getvalue()
    return '\n'.join(scene.svg)+'\n', png


def main():
    global ROOT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--root', type=Path, default=ROOT)
    args = ap.parse_args()
    ROOT = args.root.resolve()
    data = json.loads((ROOT/'docs/graph-scenarios.json').read_text(encoding='utf-8'))
    count = validate(data)
    svg, png = make_picture(data, not args.check)
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    exported = {**data, 'catalog_sha256': hashlib.sha256(canonical).hexdigest(),
                'rule_count': count, 'scenario_view_count': count*2}
    outputs = {'docs/assets/boundary-matrix-graph.svg': svg,
               'docs/assets/boundary-matrix-graph.canvas': dump(make_canvas(data)),
               'docs/assets/boundary-matrix-graph.json': dump(exported), 'GRAPH.md': make_markdown(data)}
    if args.check:
        for name, value in outputs.items():
            assert (ROOT/name).read_text(encoding='utf-8') == value, 'Stale '+name
        assert (ROOT/'docs/assets/boundary-matrix-graph.png').is_file()
        with zipfile.ZipFile(ROOT/'docs/assets/boundary-matrix-graph.zip') as archive:
            for suffix in ['svg', 'canvas', 'json']:
                name = 'boundary-matrix-graph.'+suffix
                assert archive.read(name).decode() == outputs['docs/assets/'+name], 'Stale ZIP '+name
        print(f'Graph verified: {count} rules; source and outcome states preserved.')
        return
    for name, value in outputs.items():
        (ROOT/name).parent.mkdir(parents=True, exist_ok=True)
        (ROOT/name).write_text(value, encoding='utf-8', newline='\n')
    (ROOT/'docs/assets/boundary-matrix-graph.png').write_bytes(png)
    with zipfile.ZipFile(ROOT/'docs/assets/boundary-matrix-graph.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for suffix in ['png', 'svg', 'canvas', 'json']:
            name = 'boundary-matrix-graph.'+suffix
            archive.write(ROOT/'docs/assets'/name, name)
        archive.writestr('README.md', '# '+data['title']+' / Boundary graph\n\nOpen this folder as an Obsidian vault, then open boundary-matrix-graph.canvas. Nodes are movable.\n\nGreen: normal. Pink: negative. Color is not pass/fail. PLANNED: execution unconfirmed.\n\nSources: '+data.get('repository_url', '')+'/blob/main/docs/graph-scenarios.json\n')
    print(f'Rendered {count} rules / {count*2} scenario branches.')


if __name__ == '__main__':
    main()
