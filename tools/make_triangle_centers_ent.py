#!/usr/bin/env python3
"""엔트리(.ent) 작품 '삼각형의 외심과 내심' 생성기.

꼭짓점 A·B·C 를 마우스로 끌면 외심 O·외접원, 내심 I·내접원을 붓으로 다시 그리고
반지름 · 둘레(2πr) · 넓이(πr²) 를 오른쪽 판에 보여 준다.
"""
import json, os, sys, tarfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entlib as E
from entlib import (blk, num, txt, lit, var, setv, addv, add, sub, mul, calc, oper, cmp, AND, OR, NOT,
                    coord, join, IF, IFELSE, REPEAT, UNTIL, ev, thread, save_png, ctext, font, TEMP)
from PIL import Image, ImageDraw

OUT_ENT = sys.argv[1] if len(sys.argv) > 1 else 'triangle-centers.ent'
V, O, M = E.V, E.O, E.M

PANEL_X = 100           # 이 x 보다 오른쪽은 결과 판
START = {'A': (-160, -45), 'B': (25, -62), 'C': (-118, 72)}
VALID_MIN = 300         # |D| 가 이보다 작으면 세 점이 거의 한 줄

# ---------------------------------------------------------------- 그림
def P(x, y): return (x + 240, 135 - y)

def make_background():
    im = Image.new('RGBA', (480, 270), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    x1, _ = P(PANEL_X, 0)
    for gx in range(0, x1, 10):
        d.line([gx, 0, gx, 270], fill=(222, 234, 246) if (gx - 240) % 50 else (190, 212, 236))
    for gy in range(0, 270, 10):
        d.line([0, gy, x1, gy], fill=(222, 234, 246) if (gy - 135) % 50 else (190, 212, 236))
    d.rectangle([x1, 0, 480, 270], fill=(29, 45, 64))
    d.line([x1, 0, x1, 270], fill=(15, 25, 38), width=2)
    return im

def make_vertex(letter):
    im = Image.new('RGBA', (22, 22), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([1, 1, 20, 20], fill=(40, 40, 40), outline=(255, 255, 255), width=2)
    ctext(d, 11, 10, letter, 12)
    return im

def make_center(letter, rgb):
    im = Image.new('RGBA', (30, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 4, 8, 12], fill=rgb)
    f = font(12); d.text((11, 1), letter, font=f, fill=rgb)
    return im

def make_pen():
    im = Image.new('RGBA', (4, 4), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse([0, 0, 3, 3], fill=(0, 0, 0, 40))
    return im

# ---------------------------------------------------------------- 데이터
SCENE = E.hid()
NAMES = ['ax', 'ay', 'bx', 'by', 'cx', 'cy', 'D', 'Ox', 'Oy', 'R', '변a', '변b', '변c', '둘레합',
         'Ix', 'Iy', 'r', '삼각형넓이', '각도', '유효', 'π']
for n in NAMES: V[n] = E.hid()
for n in ['A', 'B', 'C', '펜', '외심', '내심', '배경', '제목', '안내'] + [f'줄{i}' for i in range(1, 10)]:
    O[n] = E.hid()
M['다시그리기'] = E.hid(); M['점이동'] = E.hid()

def sq(v): return oper(v, 'square')
def root(v): return oper(v, 'root')
def div(a, b): return calc(a, 'DIVIDE', b)
def r1(v): return div(oper(mul(v, 10), 'round'), 10)          # 소수 첫째 자리까지
def cos(v): return oper(v, 'cos')                               # 엔트리 sin·cos 는 도(°) 단위
def sin(v): return oper(v, 'sin')
def cast(m): return blk('message_cast', [M[m], None])
def on(m, *body, x=40, y=50): return thread(ev('when_message_cast', M[m], x=x, y=y), *body)
def goto(x, y): return blk('locate_xy', [lit(x), lit(y), None])
def color(c): return blk('set_color', [{'id': E.hid(), 'type': 'color', 'params': [c]}, None])
def thick(t): return blk('set_thickness', [num(t), None])
PEN_DOWN = lambda: blk('start_drawing', [None])
PEN_UP = lambda: blk('stop_drawing', [None])
def write(v): return blk('text_write', [lit(v), None])
def mouse(a): return blk('coordinate_mouse', [None, a, None])
CLICKED = lambda: blk('is_clicked', [None])

def compute():
    ax, ay, bx, by, cx, cy = (var(n) for n in ['ax', 'ay', 'bx', 'by', 'cx', 'cy'])
    A2 = lambda: add(sq(var('ax')), sq(var('ay')))
    B2 = lambda: add(sq(var('bx')), sq(var('by')))
    C2 = lambda: add(sq(var('cx')), sq(var('cy')))
    g = var
    return [
        setv('ax', coord(O['A'], 'x')), setv('ay', coord(O['A'], 'y')),
        setv('bx', coord(O['B'], 'x')), setv('by', coord(O['B'], 'y')),
        setv('cx', coord(O['C'], 'x')), setv('cy', coord(O['C'], 'y')),
        # D = 2 × (ax(by−cy) + bx(cy−ay) + cx(ay−by))
        setv('D', mul(2, add(add(mul(g('ax'), sub(g('by'), g('cy'))), mul(g('bx'), sub(g('cy'), g('ay')))),
                            mul(g('cx'), sub(g('ay'), g('by')))))),
        IFELSE(cmp(oper(g('D'), 'abs'), 'LESS', VALID_MIN), [setv('유효', 0)], [setv('유효', 1)]),
        IF(cmp(g('유효'), 'EQUAL', 1),
            # 외심: 세 변의 수직이등분선이 만나는 점
            setv('Ox', div(add(add(mul(A2(), sub(g('by'), g('cy'))), mul(B2(), sub(g('cy'), g('ay')))),
                               mul(C2(), sub(g('ay'), g('by')))), g('D'))),
            setv('Oy', div(add(add(mul(A2(), sub(g('cx'), g('bx'))), mul(B2(), sub(g('ax'), g('cx')))),
                               mul(C2(), sub(g('bx'), g('ax')))), g('D'))),
            setv('R', root(add(sq(sub(g('ax'), g('Ox'))), sq(sub(g('ay'), g('Oy')))))),
            # 내심: 세 내각의 이등분선이 만나는 점 = (a·A + b·B + c·C) ÷ (a+b+c)
            setv('변a', root(add(sq(sub(g('bx'), g('cx'))), sq(sub(g('by'), g('cy')))))),
            setv('변b', root(add(sq(sub(g('cx'), g('ax'))), sq(sub(g('cy'), g('ay')))))),
            setv('변c', root(add(sq(sub(g('ax'), g('bx'))), sq(sub(g('ay'), g('by')))))),
            setv('둘레합', add(add(g('변a'), g('변b')), g('변c'))),
            setv('Ix', div(add(add(mul(g('변a'), g('ax')), mul(g('변b'), g('bx'))), mul(g('변c'), g('cx'))), g('둘레합'))),
            setv('Iy', div(add(add(mul(g('변a'), g('ay')), mul(g('변b'), g('by'))), mul(g('변c'), g('cy'))), g('둘레합'))),
            setv('삼각형넓이', div(oper(g('D'), 'abs'), 4)),
            setv('r', div(mul(2, g('삼각형넓이')), g('둘레합'))),
        ),
    ]

def circle(cxn, cyn, rn, col):
    px = lambda: add(var(cxn), mul(var(rn), cos(var('각도'))))
    py = lambda: add(var(cyn), mul(var(rn), sin(var('각도'))))
    return [color(col), thick(2), setv('각도', 0), PEN_UP(), goto(px(), py()), PEN_DOWN(),
            REPEAT(36, addv('각도', 10), goto(px(), py())), PEN_UP()]

def segment(x1, y1, x2, y2):
    return [PEN_UP(), goto(var(x1), var(y1)), PEN_DOWN(), goto(var(x2), var(y2)), PEN_UP()]

scripts = {}
scripts['펜'] = [
    thread(ev('when_run_button_click'), setv('π', 3.14159265), cast('다시그리기')),
    on('다시그리기', *compute(), cast('점이동'),
        blk('brush_erase_all', [None]),
        # 외심에서 세 꼭짓점까지 (모두 같은 길이 R)
        IF(cmp(var('유효'), 'EQUAL', 1),
            color('#f4a6a6'), thick(1),
            *segment('Ox', 'Oy', 'ax', 'ay'), *segment('Ox', 'Oy', 'bx', 'by'), *segment('Ox', 'Oy', 'cx', 'cy')),
        # 삼각형
        color('#222222'), thick(3),
        PEN_UP(), goto(var('ax'), var('ay')), PEN_DOWN(), goto(var('bx'), var('by')),
        goto(var('cx'), var('cy')), goto(var('ax'), var('ay')), PEN_UP(),
        IF(cmp(var('유효'), 'EQUAL', 1),
            *circle('Ox', 'Oy', 'R', '#e03131'),
            *circle('Ix', 'Iy', 'r', '#1c7ed6')),
        x=40, y=200),
]

for L_ in 'ABC':
    scripts[L_] = [thread(ev('when_object_click'),
        UNTIL(NOT(CLICKED()),
            goto(mouse('x'), mouse('y')),
            IF(cmp(coord('self', 'x'), 'GREATER', PANEL_X - 12), blk('locate_x', [num(PANEL_X - 12), None])),
            IF(cmp(coord('self', 'x'), 'LESS', -228), blk('locate_x', [num(-228), None])),
            IF(cmp(coord('self', 'y'), 'GREATER', 128), blk('locate_y', [num(128), None])),
            IF(cmp(coord('self', 'y'), 'LESS', -112), blk('locate_y', [num(-112), None]))),
        cast('다시그리기'))]

for nm, xn, yn in [('외심', 'Ox', 'Oy'), ('내심', 'Ix', 'Iy')]:
    scripts[nm] = [on('점이동', IFELSE(cmp(var('유효'), 'EQUAL', 1),
        [goto(add(var(xn), 11), var(yn)), blk('show', [None])], [blk('hide', [None])]))]

# 결과 판 (줄1~줄9)
LINES = [
    ('외접원 (빨강) · 중심 외심 O', None),
    ('반지름 R = ', lambda: r1(var('R'))),
    ('둘레 2πR = ', lambda: r1(mul(mul(2, var('π')), var('R')))),
    ('넓이 πR² = ', lambda: r1(mul(var('π'), sq(var('R'))))),
    ('내접원 (파랑) · 중심 내심 I', None),
    ('반지름 r = ', lambda: r1(var('r'))),
    ('둘레 2πr = ', lambda: r1(mul(mul(2, var('π')), var('r')))),
    ('넓이 πr² = ', lambda: r1(mul(var('π'), sq(var('r'))))),
    ('삼각형 넓이 = ', lambda: r1(var('삼각형넓이'))),
]
for i, (label, val) in enumerate(LINES, 1):
    if val is None: continue
    scripts[f'줄{i}'] = [on('점이동', IFELSE(cmp(var('유효'), 'EQUAL', 1),
        [write(join(label, val()))], [write(join(label, '-'))]))]
scripts['안내'] = [on('점이동', IFELSE(cmp(var('유효'), 'EQUAL', 1),
    [write('꼭짓점 A·B·C 를 마우스로 끌어 보세요')],
    [write('세 점이 거의 한 줄이라 삼각형이 아니에요!')]))]

# ---------------------------------------------------------------- 오브젝트
def sprite(name, pic, x, y, visible=True):
    w, h = pic['dimension']['width'], pic['dimension']['height']
    return {'id': O[name], 'name': name, 'script': json.dumps(scripts.get(name, []), ensure_ascii=False),
            'objectType': 'sprite', 'rotateMethod': 'free', 'scene': SCENE,
            'sprite': {'pictures': [pic], 'sounds': []}, 'selectedPictureId': pic['id'],
            'entity': {'x': x, 'y': y, 'regX': w / 2, 'regY': h / 2, 'scaleX': 1, 'scaleY': 1, 'rotation': 0,
                       'direction': 90, 'width': w, 'height': h, 'visible': visible},
            'lock': False, 'active': True}

def textbox(name, text, x, y, size, colour, bg, w, h, bold=True):
    return {'id': O[name], 'name': name, 'script': json.dumps(scripts.get(name, []), ensure_ascii=False),
            'objectType': 'textBox', 'rotateMethod': 'none', 'scene': SCENE,
            'sprite': {'pictures': [], 'sounds': []}, 'text': text,
            'entity': {'x': x, 'y': y, 'regX': w / 2, 'regY': h / 2, 'scaleX': 1, 'scaleY': 1, 'rotation': 0,
                       'direction': 90, 'width': w, 'height': h,
                       'font': f'{"bold " if bold else ""}{size}px Nanum Gothic', 'visible': True,
                       'colour': colour, 'text': text, 'textAlign': 0, 'lineBreak': False, 'bgColor': bg,
                       'underLine': False, 'strike': False, 'fontSize': size},
            'lock': False, 'active': True}

PANEL_CX = (PANEL_X + 240) / 2
objects = [
    sprite('A', save_png(make_vertex('A'), '꼭짓점 A'), *START['A']),
    sprite('B', save_png(make_vertex('B'), '꼭짓점 B'), *START['B']),
    sprite('C', save_png(make_vertex('C'), '꼭짓점 C'), *START['C']),
    sprite('외심', save_png(make_center('O', (224, 49, 49)), '외심 O'), 0, 0, visible=False),
    sprite('내심', save_png(make_center('I', (28, 126, 214)), '내심 I'), 0, 0, visible=False),
    sprite('펜', save_png(make_pen(), '펜'), 0, 0),
    textbox('제목', '삼각형의 외심과 내심', PANEL_CX, 120, 13, '#ffd43b', 'transparent', 130, 18),
    textbox('안내', '꼭짓점 A·B·C 를 마우스로 끌어 보세요', -70, -124, 11, '#ffffff', '#1d2d40', 220, 16),
]
COLORS = {1: '#ff8787', 5: '#74c0fc'}
for i, (label, val) in enumerate(LINES, 1):
    y = 98 - (i - 1) * 20 - (6 if i >= 5 else 0) - (6 if i >= 9 else 0)
    objects.append(textbox(f'줄{i}', label + ('' if val is None else '-'), PANEL_CX, y,
                           11 if i not in COLORS else 11, COLORS.get(i, '#ffffff'), 'transparent', 130, 14,
                           bold=i in COLORS))
objects.append(sprite('배경', save_png(make_background(), '모눈종이'), 0, 0))

variables = []
for n, i in V.items():
    variables.append({'name': n, 'id': i, 'visible': False, 'value': '0', 'variableType': 'variable',
                      'isCloud': False, 'isRealTime': False, 'cloudDate': False, 'object': None, 'x': 0, 'y': 0})
for vt, nm, x, y in [('timer', '초시계', 134, -70), ('answer', '대답', 150, -100)]:
    variables.append({'name': nm, 'id': E.hid(), 'visible': False, 'value': '0', 'variableType': vt,
                      'isCloud': False, 'isRealTime': False, 'cloudDate': False, 'object': None, 'x': x, 'y': y})

project = {
    'name': '삼각형의 외심과 내심', 'speed': 60, 'objects': objects,
    'scenes': [{'id': SCENE, 'name': '장면 1'}], 'variables': variables,
    'messages': [{'id': M[k], 'name': k} for k in M], 'functions': [], 'tables': [],
    'expansionBlocks': [], 'aiUtilizeBlocks': [], 'hardwareLiteBlocks': [],
    'externalModules': [], 'externalModulesLite': [],
    'interface': {'menuWidth': 280, 'canvasWidth': 640, 'object': O['펜']},
}
with open(os.path.join(TEMP, 'project.json'), 'w', encoding='utf8') as f:
    json.dump(project, f, ensure_ascii=False)
with tarfile.open(OUT_ENT, 'w:gz') as tf:
    tf.add(TEMP, arcname='temp')
print('wrote', OUT_ENT)
