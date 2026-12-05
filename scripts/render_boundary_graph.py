"""Render scenario kinds independently of evidence/outcome. No target execution.

Input: docs/graph-scenarios.json. Output: PNG/SVG/Canvas/JSON/ZIP and GRAPH.md.
Pillow is needed only for PNG generation. --check validates the semantic catalog
and deterministic text exports without pretending to repeat any experiment.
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
STATES = {'recorded': 'ЗАПИСАНО', 'source_review': 'АНАЛИЗ', 'test_source': 'ТЕСТ В КОДЕ', 'planned': 'ПЛАН · НЕ ПРОВЕРЕНО'}
BG, PANEL, TEXT, MUTED, LINE = '#081321', '#0d1d2e', '#edf4ff', '#a8bbce', '#456079'


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def uid(value):
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def validate(data):
    ids = set()
    for group in data['groups']:
        for node in group['nodes']:
            assert node['id'] not in ids, node['id']
            ids.add(node['id'])
            assert node['rule'] and node['source_record']
            kinds = set()
            for scenario in node['scenarios']:
                assert scenario['kind'] in COLORS
                assert scenario['state'] in STATES
                assert scenario['label'] and scenario['expected']
                kinds.add(scenario['kind'])
                if scenario['state'] == 'planned':
                    assert not scenario.get('evidence'), 'Planned scenario cannot claim evidence'
                    assert scenario.get('result', 'not_run') == 'not_run'
                else:
                    assert scenario.get('evidence'), (node['id'], 'Missing provenance')
            assert kinds == set(COLORS), (node['id'], kinds)
    return len(ids)


def source_link(value):
    if isinstance(value, str):
        return value
    return value.get('url', value.get('file', '')) + (('#' + value['pointer']) if value.get('pointer') else '')


def make_canvas(data):
    nodes, edges = [], []
    def text_node(key, x, y, w, h, text, color=None):
        item = dict(id=uid(key), type='text', x=x, y=y, width=w, height=h, text=text)
        if color:
            item['color'] = color
        nodes.append(item)
        return item['id']
    text_node('legend', 0, -390, 1680, 320,
              '# ' + data['title'] + '\n\nРаздел → правило → сценарии.\n\n'
              '🟢 Обычный сценарий: допустимое действие или штатная работа.\n'
              '🩷 Отрицательный: запрещённый ввод, конфликт, отказ или прерывание.\n'
              'Цвет — ТИП сценария. Результат и вид подтверждения указаны текстом.\n'
              'ПЛАН — сценарий предложен, но запуск не подтверждён. ТЕСТ В КОДЕ — наличие теста, не новый запуск.\n'
              'Карточки можно двигать; линии показывают принадлежность, а не порядок исполнения.')
    y = 0
    for group in data['groups']:
        gy = y
        for index, node in enumerate(group['nodes']):
            x = (index % 2) * 1720
            cy = y + (index // 2) * 740
            rule = text_node('rule:' + node['id'], x + 20, cy + 180, 510, 420,
                             '## ' + node['id'] + '\n\n' + node['rule'] + '\n\n**Результат / запись:**\n' + node['outcome'] +
                             '\n\n[Исходная строка](' + node['url'] + ')')
            for j, scenario in enumerate(node['scenarios']):
                kind = scenario['kind']
                label = 'ОБЫЧНЫЙ' if kind == 'normal' else 'ОТРИЦАТЕЛЬНЫЙ'
                txt = '## ' + label + '\n**' + STATES[scenario['state']] + '**\n\n' + scenario['label']
                txt += '\n\n**Ожидаем:** ' + scenario['expected']
                txt += '\n\n**Результат:** ' + scenario.get('result_note', 'Не запускался; это план проверки.')
                for evidence in scenario.get('evidence', []):
                    ref = source_link(evidence)
                    if ref:
                        txt += '\n\n[Подтверждающая запись](' + ref + ')'
                sid = text_node('scenario:' + node['id'] + ':' + kind, x + 650, cy + 70 + j * 340, 900, 310, txt, COLORS[kind])
                edges.append(dict(id=uid(rule + sid), fromNode=rule, fromSide='right', toNode=sid, toSide='left', toEnd='none', color=COLORS[kind]))
        rows = math.ceil(len(group['nodes']) / 2)
        y += rows * 740 + 100
        nodes.append(dict(id=uid('group:' + group['id']), type='group', x=-30, y=gy-15,
                          width=3370, height=rows*740+30, label=group['id']))
    return dict(nodes=nodes, edges=edges)


def make_markdown(data):
    lines = ['# Граф: правила и сценарии', '', '[README](README.md) · [Матрицы](MATRICES.md)' if (ROOT/'MATRICES.md').exists() else '[README](README.md)', '',
             '🟢 **Обычный** — допустимое действие или штатное поведение. 🩷 **Отрицательный** — попытка нарушить правило, неверный ввод или отказ/прерывание.', '',
             '**Цвет не показывает успех или баг.** Результат указан отдельно. ПЛАН означает, что выполнение не подтверждено; АНАЛИЗ КОДА — статическую запись; ТЕСТ В КОДЕ — наличие assertions без заявления о свежем запуске.', '',
             '**Normal (green) / negative (pink) describe scenario kind, not pass/fail.** Planned branches are not executed coverage. Original evidence and CI scope remain unchanged.', '',
             '[PNG](docs/assets/boundary-matrix-graph.png) · [SVG](docs/assets/boundary-matrix-graph.svg) · [Obsidian Canvas](docs/assets/boundary-matrix-graph.canvas?raw=true) · [ZIP](docs/assets/boundary-matrix-graph.zip?raw=true)', '',
             '## Obsidian', '', 'Скачай ZIP и распакуй. В Obsidian выбери **Open folder as vault / Открыть папку как хранилище**, затем открой `boundary-matrix-graph.canvas`. Ветки и карточки можно двигать. Изменение расположения не меняет результаты. В Canvas использованы обычные текстовые карточки и связи; плагины не требуются.', '',
             '## Правила и сценарии', '', '| Раздел / правило | 🟢 Обычный | 🩷 Отрицательный | Записанный результат правила |', '| --- | --- | --- | --- |']
    clean = lambda s: str(s).replace('|', '&#124;').replace('\n', ' ')
    for group in data['groups']:
        for node in group['nodes']:
            by_kind = {s['kind']: s for s in node['scenarios']}
            cells = []
            for kind in COLORS:
                s = by_kind[kind]
                cells.append(clean(s['label']) + '<br>**' + STATES[s['state']] + '**')
            lines.append('| ' + group['id'] + ' / [' + node['id'] + '](#' + node['id'].lower() + ') | ' + ' | '.join(cells) + ' | ' + clean(node['outcome']) + ' |')
    for group in data['groups']:
        for node in group['nodes']:
            lines += ['', '## ' + node['id'], '', '**Правило:** ' + node['rule'], '', '**Записанный результат / статус:** ' + node['outcome'], '', '[Исходная строка](' + node['url'] + ')', '']
            for s in node['scenarios']:
                lines += ['### ' + ('🟢 Обычный' if s['kind']=='normal' else '🩷 Отрицательный'), '', s['label'], '', '**Ожидаем:** ' + s['expected'], '', '**Основание:** ' + STATES[s['state']], '', '**Результат:** ' + s.get('result_note','Не запускался; предложенный сценарий.'), '']
                for e in s.get('evidence', []):
                    if source_link(e):
                        lines.append('- [Подтверждающая запись](' + source_link(e) + ')')
            if node.get('limits'):
                lines += ['', '**Ограничения:** ' + node['limits']]
    lines += ['', '## Обновление', '', 'Источником представления служит `docs/graph-scenarios.json`. Исходные матрицы и исторические измерения при перерисовке не меняются.', '', '```sh', 'python scripts/render_boundary_graph.py', 'python scripts/render_boundary_graph.py --check', '```', '']
    return '\n'.join(lines)


class Scene:
    def __init__(self, width, height, raster):
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>Boundary rules and normal/negative scenarios</title>']
        self.image = self.draw = None
        if raster:
            from PIL import Image, ImageDraw
            self.image = Image.new('RGB', (width,height), BG)
            self.draw = ImageDraw.Draw(self.image)
        self.rect(0,0,width,height,BG)

    def rect(self,x,y,w,h,color,stroke=None):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{color}"' + (f' stroke="{stroke}"' if stroke else '') + '/>')
        if self.draw:
            self.draw.rounded_rectangle((x,y,x+w,y+h),radius=18,fill=color,outline=stroke)

    def line(self,x,y,xx,yy,color,dashed=False):
        self.svg.append(f'<path d="M{x} {y} L{xx} {yy}" fill="none" stroke="{color}" stroke-width="2"' + (' stroke-dasharray="7 6"' if dashed else '') + '/>')
        if self.draw:
            if dashed:
                for a in range(0,100,6):
                    t,u=a/100,min(a+3,100)/100
                    self.draw.line((x+(xx-x)*t,y+(yy-y)*t,x+(xx-x)*u,y+(yy-y)*u),fill=color,width=2)
            else:self.draw.line((x,y,xx,yy),fill=color,width=2)

    def circle(self,x,y,r,color,fill=BG):
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="3"/>')
        if self.draw:self.draw.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=color,width=3)

    def text(self,x,y,text,size=22,color=TEXT,bold=False):
        self.svg.append(f'<text x="{x}" y="{y+size}" font-family="Segoe UI,DejaVu Sans,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{html.escape(text)}</text>')
        if self.draw:
            from PIL import ImageFont
            candidates = [Path('C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
            font=next((ImageFont.truetype(str(p),size) for p in candidates if p.exists()),ImageFont.load_default())
            self.draw.text((x,y),text,font=font,fill=color)

    def wrapped(self,x,y,text,chars,size=21,color=MUTED,max_lines=3):
        ls=textwrap.wrap(' '.join(str(text).split()),width=chars) or ['']
        if len(ls)>max_lines:ls=ls[:max_lines];ls[-1]=ls[-1][:-1]+'…'
        for i,line in enumerate(ls):self.text(x,y+i*(size+7),line,size,color)


def make_picture(data,raster=True):
    count=sum(len(g['nodes']) for g in data['groups'])
    cols=2 if count<=6 else 3
    w,card_w,card_h,gap=cols*1000+80,970,410,30
    h=250+math.ceil(count/cols)*(card_h+gap)+120
    scene=Scene(w,h,raster)
    scene.text(45,28,data['title']+' / Правила и сценарии',38,bold=True)
    scene.text(45,85,f'{len(data["groups"])} раздела · {count} правил · {count*2} веток представления (не число выполненных тестов)',24)
    scene.circle(58,149,7,COLORS['normal'],COLORS['normal']);scene.text(80,130,'Обычный сценарий',23)
    scene.circle(430,149,7,COLORS['negative'],COLORS['negative']);scene.text(450,130,'Отрицательный сценарий',23)
    scene.text(950,130,'Пунктир = ПЛАН. Результат — отдельная подпись.',23,MUTED)
    i=0
    for group in data['groups']:
        for node in group['nodes']:
            x=40+(i%cols)*1000;y=220+(i//cols)*(card_h+gap);i+=1
            scene.rect(x,y,card_w,card_h,PANEL,LINE)
            scene.text(x+24,y+16,group['id'],19,MUTED)
            scene.wrapped(x+24,y+52,node['rule'],76,21,TEXT,2)
            scene.circle(x+56,y+220,22,'#bbccdf')
            scene.wrapped(x+26,y+259,node['id'],27,20,TEXT,2)
            scene.wrapped(x+26,y+317,node['outcome'],30,16,MUTED,3)
            for j,s in enumerate(node['scenarios']):
                yy=y+165+j*133;c=COLORS[s['kind']]
                scene.line(x+80,y+220,x+350,yy+12,c,s['state']=='planned')
                scene.circle(x+350,yy+12,8,c,c if s['state']!='planned' else PANEL)
                scene.text(x+375,yy-7,STATES[s['state']],17,c,True)
                scene.wrapped(x+375,yy+23,s['label'],43,21,TEXT,2)
                scene.wrapped(x+375,yy+78,'Ожидаем: '+s['expected'],53,17,MUTED,1)
    scene.text(45,h-90,'Зелёный / розовый = тип сценария. Цвет не означает PASS / FAIL. Исторические результаты не запускались заново.',23)
    scene.text(45,h-52,'Полный текст, источники и ограничения: GRAPH.md · Перемещаемые узлы: Obsidian Canvas.',21,MUTED)
    scene.svg.append('</svg>')
    png=None
    if raster:
        buffer=io.BytesIO();scene.image.save(buffer,format='PNG');png=buffer.getvalue()
    return '\n'.join(scene.svg)+'\n',png


def main():
    global ROOT
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');parser.add_argument('--root',type=Path,default=ROOT,help='Case repository containing docs/graph-scenarios.json');args=parser.parse_args()
    ROOT=args.root.resolve()
    if not (ROOT/'docs/graph-scenarios.json').exists():
        parser.error('Choose a case with --root PATH; no docs/graph-scenarios.json in '+str(ROOT))
    raw=(ROOT/'docs/graph-scenarios.json').read_bytes()
    data=json.loads(raw);count=validate(data)
    canvas=make_canvas(data);svg,png=make_picture(data,not args.check)
    canonical=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    exported={**data,'catalog_sha256':hashlib.sha256(canonical).hexdigest(),'rule_count':count,'scenario_view_count':count*2}
    outputs={'docs/assets/boundary-matrix-graph.svg':svg,'docs/assets/boundary-matrix-graph.canvas':dump(canvas),'docs/assets/boundary-matrix-graph.json':dump(exported),'GRAPH.md':make_markdown(data)}
    if args.check:
        for name,value in outputs.items():
            assert (ROOT/name).read_text(encoding='utf-8')==value,'Stale '+name
        assert (ROOT/'docs/assets/boundary-matrix-graph.png').is_file()
        with zipfile.ZipFile(ROOT/'docs/assets/boundary-matrix-graph.zip') as archive:
            assert archive.read('boundary-matrix-graph.canvas').decode()==outputs['docs/assets/boundary-matrix-graph.canvas']
        print(f'Graph verified: {count} rules; scenario kinds and evidence states separate.')
        return
    for name,value in outputs.items():
        path=ROOT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(value,encoding='utf-8',newline='\n')
    (ROOT/'docs/assets/boundary-matrix-graph.png').write_bytes(png)
    with zipfile.ZipFile(ROOT/'docs/assets/boundary-matrix-graph.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for suffix in ['png','svg','canvas','json']:
            name='boundary-matrix-graph.'+suffix;archive.write(ROOT/'docs/assets'/name,name)
        archive.writestr('Открыть первым.md','# Граф проверок\n\nОткрой эту папку как vault в Obsidian, затем файл boundary-matrix-graph.canvas. Карточки можно двигать.\n\n🟢 обычный сценарий; 🩷 отрицательный. Цвет не означает результат. ПЛАН = выполнение не подтверждено.\n\nПодробности: '+data.get('repository_url','')+'/blob/main/GRAPH.md\n')
    print(f'Rendered {count} rules with {count*2} scenario branches.')


if __name__=='__main__':main()
