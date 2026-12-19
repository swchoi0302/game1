#!/usr/bin/env python3
"""엔트리(.ent) 작품 '블록 공장 타이쿤' 생성기.

.ent = gzip tar, 안에 temp/project.json 과 temp/ab/cd/image|thumb/<fileId>.png
(entry-offline 의 saveProject / loadProject 와 같은 구조)
"""
import json, os, random, string, tarfile, io, shutil, sys
from PIL import Image, ImageDraw, ImageFont

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build')
shutil.rmtree(WORK, ignore_errors=True)
TEMP = os.path.join(WORK, 'temp')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
random.seed(20261219)

used = set()
def hid(n=4):
    while True:
        s = ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(n))
        if s not in used and not s[0].isdigit():
            used.add(s); return s
def fileid():
    return ''.join(random.choice('0123456789abcdef') for _ in range(32))

def font(sz): return ImageFont.truetype(FONT, sz)

# ---------------------------------------------------------------- 그림
def save_png(img, name):
    fid = fileid()
    a, b = fid[:2], fid[2:4]
    for sub in ('image', 'thumb'):
        d = os.path.join(TEMP, a, b, sub); os.makedirs(d, exist_ok=True)
        im = img if sub == 'image' else img.copy()
        if sub == 'thumb': im.thumbnail((96, 96))
        im.save(os.path.join(d, fid + '.png'))
    return {
        'id': hid(), 'name': name, 'filename': fid,
        'fileurl': f'temp/{a}/{b}/image/{fid}.png',
        'thumbUrl': f'temp/{a}/{b}/thumb/{fid}.png',
        'imageType': 'png',
        'dimension': {'width': img.width, 'height': img.height},
    }

def shade(rgb, k):
    return tuple(max(0, min(255, int(c * (1 + k)))) if k < 0 else int(c + (255 - c) * k) for c in rgb)
def hexrgb(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))

def block_rect(d, x0, y0, x1, y1, color, depth=4):
    """윗면 + 아래 옆면이 보이는 블록 느낌 사각형"""
    d.rectangle([x0, y1 - depth, x1, y1], fill=shade(color, -0.35))
    d.rectangle([x0, y0, x1, y1 - depth], fill=color)
    d.rectangle([x0, y0, x1, y1], outline=(0, 0, 0, 70))

def ctext(d, cx, cy, s, sz, fill=(255, 255, 255)):
    f = font(sz); w = d.textlength(s, font=f)
    d.text((cx - w / 2 + 1, cy - sz / 2 + 1), s, font=f, fill=(0, 0, 0, 120))
    d.text((cx - w / 2, cy - sz / 2), s, font=f, fill=fill)

# 무대 좌표(x 오른쪽+, y 위+) → 배경 그림 픽셀
def P(x, y): return (x + 240, 135 - y)

BELT_Y = 30
def make_background():
    im = Image.new('RGBA', (480, 270), (76, 154, 74, 255)); d = ImageDraw.Draw(im)
    for gx in range(0, 480, 20):
        for gy in range(0, 270, 20):
            if (gx // 20 + gy // 20) % 2: d.rectangle([gx, gy, gx + 19, gy + 19], fill=(68, 143, 67))
    # 바닥판
    x0, y0 = P(-232, 104); x1, y1 = P(232, -130)
    block_rect(d, x0, y0, x1, y1, (185, 194, 204), 5)
    for gx in range(x0, x1, 20): d.line([gx, y0, gx, y1 - 5], fill=(170, 179, 189))
    for gy in range(y0, y1 - 5, 20): d.line([x0, gy, x1, gy], fill=(170, 179, 189))
    # 컨베이어
    bx0, by0 = P(-215, BELT_Y + 9); bx1, by1 = P(170, BELT_Y - 9)
    block_rect(d, bx0, by0, bx1, by1, (47, 54, 64), 5)
    for gx in range(bx0 + 4, bx1 - 4, 12): d.rectangle([gx, by0 + 3, gx + 5, by1 - 8], fill=(74, 85, 98))
    # 판매 화로
    fx0, fy0 = P(162, 58); fx1, fy1 = P(212, 2)
    block_rect(d, fx0, fy0, fx1, fy1, (91, 59, 42), 6)
    d.rectangle([fx0 + 8, fy0 + 18, fx1 - 8, fy1 - 14], fill=(255, 150, 40))
    d.rectangle([fx0 + 12, fy0 + 24, fx1 - 12, fy1 - 20], fill=(255, 210, 80))
    ctext(d, (fx0 + fx1) / 2, fy0 + 9, '판매', 10, (255, 220, 170))
    # 울타리
    for gx in range(x0, x1, 16):
        block_rect(d, gx, y0 - 6, gx + 13, y0, (138, 90, 50), 2)
        block_rect(d, gx, y1 - 2, gx + 13, y1 + 4, (138, 90, 50), 2)
    return im

def make_character():
    im = Image.new('RGBA', (28, 42), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([3, 36, 25, 41], fill=(0, 0, 0, 60))
    block_rect(d, 5, 26, 12, 39, (46, 125, 50), 2); block_rect(d, 15, 26, 22, 39, (46, 125, 50), 2)
    block_rect(d, 3, 13, 24, 28, (31, 111, 209), 3)
    block_rect(d, 6, 0, 21, 14, (245, 205, 58), 3)
    d.rectangle([9, 4, 10, 5], fill=(30, 30, 30)); d.rectangle([16, 4, 17, 5], fill=(30, 30, 30))
    d.rectangle([10, 8, 16, 8], fill=(30, 30, 30))
    return im

DROPPERS = [  # (x, 값, 색)
    (-190, 5, '#9aa6b2'), (-140, 10, '#c58a4a'), (-90, 20, '#5a9bd8'),
    (0, 45, '#8fd16a'), (60, 90, '#e26ad0'),
]
DROP_Y = 72
UPGRADER_X = -45

def make_dropper(i, val, col):
    im = Image.new('RGBA', (36, 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    block_rect(d, 1, 6, 34, 34, hexrgb(col), 6)
    d.rectangle([12, 34, 23, 39], fill=(32, 38, 45))
    ctext(d, 18, 17, f'${val}', 10)
    return im

def make_block(col):
    im = Image.new('RGBA', (10, 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    block_rect(d, 0, 0, 9, 9, hexrgb(col), 3)
    return im

def make_upgrader():
    im = Image.new('RGBA', (34, 46), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    block_rect(d, 1, 10, 7, 45, (89, 103, 117), 2); block_rect(d, 27, 10, 33, 45, (89, 103, 117), 2)
    block_rect(d, 0, 2, 33, 12, (79, 209, 197), 3)
    d.rectangle([8, 13, 26, 44], fill=(79, 209, 197, 80))
    ctext(d, 17, 6, 'x2', 9)
    return im

def make_pad(w, h, col, label, sz=12, txt=(255, 255, 255)):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    block_rect(d, 0, 0, w - 1, h - 1, hexrgb(col), 4)
    ctext(d, w / 2, (h - 4) / 2, label, sz, txt)
    return im

# ---------------------------------------------------------------- 블록 헬퍼
def num(v): return {'id': hid(), 'type': 'number', 'params': [str(v)]}
def txt(v): return {'id': hid(), 'type': 'text', 'params': [str(v)]}
def lit(v): return num(v) if isinstance(v, (int, float)) else (txt(v) if isinstance(v, str) else v)

def blk(t, params=None, stmts=None, **kw):
    b = {'id': hid(), 'type': t, 'params': params or [], 'statements': stmts or []}
    b.update(kw); return b

V = {}   # 변수 이름 → id
L = {}   # 리스트 이름 → id
O = {}   # 오브젝트 이름 → id
M = {}   # 신호

def var(n): return blk('get_variable', [V[n], None])
def setv(n, v): return blk('set_variable', [V[n], lit(v), None])
def addv(n, v): return blk('change_variable', [V[n], lit(v), None])
def showv(n): return blk('show_variable', [V[n], None])
def item(lname, idx): return blk('value_of_index_from_list', [None, L[lname], None, lit(idx), None])
def calc(a, op, b): return blk('calc_basic', [lit(a), op, lit(b)])
def add(a, b): return calc(a, 'PLUS', b)
def sub(a, b): return calc(a, 'MINUS', b)
def mul(a, b): return calc(a, 'MULTI', b)
def mod(a, b): return blk('quotient_and_mod', [None, lit(a), None, lit(b), None, 'MOD'])
def oper(v, op): return blk('calc_operation', [None, lit(v), None, op])
def cmp(a, op, b): return blk('boolean_basic_operator', [lit(a), op, lit(b)])
def AND(a, b): return blk('boolean_and_or', [a, 'AND', b])
def OR(a, b): return blk('boolean_and_or', [a, 'OR', b])
def NOT(a): return blk('boolean_not', [None, a, None])
def key(code): return blk('is_press_some_key', [str(code), None])
def coord(obj, what): return blk('coordinate_object', [None, obj, None, what])
def join(*parts):
    parts = [lit(p) for p in parts]
    acc = parts[-1]
    for p in reversed(parts[:-1]):
        acc = blk('combine_something', [None, p, None, acc, None])
    return acc
def substr(s, a, b): return blk('substring', [None, lit(s), None, lit(a), None, lit(b), None])
def strlen(s): return blk('length_of_string', [None, lit(s), None])
def charat(s, i): return blk('char_at', [None, lit(s), None, lit(i), None])
def replace(s, a, b): return blk('replace_string', [None, lit(s), None, lit(a), None, lit(b), None])

def IF(cond, *body): return blk('_if', [cond, None], [list(body)])
def IFELSE(cond, yes, no): return blk('if_else', [cond, None], [list(yes), list(no)])
def FOREVER(*body): return blk('repeat_inf', [None], [list(body)])
def REPEAT(n, *body): return blk('repeat_basic', [lit(n), None], [list(body)])
def UNTIL(cond, *body): return blk('repeat_while_true', [cond, 'until', None], [list(body)])
def WAIT(s): return blk('wait_second', [lit(s), None])
def WAITUNTIL(c): return blk('wait_until_true', [c, None])
def SAY(v, s): return blk('dialog_time', [lit(v), lit(s), 'speak', None])
def ASK(v): return blk('ask_and_wait', [lit(v), None])
ANSWER = lambda: blk('get_canvas_input_value', [None])
def ev(t, *rest, x=40, y=50):
    first = blk(t, [None] + list(rest))
    first['x'] = x; first['y'] = y
    return first
def thread(evblk, *body): return [evblk] + list(body)

def near(obj, cx, cy, hw, hh):
    px, py = coord(obj, 'x'), coord(obj, 'y')
    return AND(AND(cmp(coord(obj, 'x'), 'GREATER', cx - hw), cmp(coord(obj, 'x'), 'LESS', cx + hw)),
               AND(cmp(coord(obj, 'y'), 'GREATER', cy - hh), cmp(coord(obj, 'y'), 'LESS', cy + hh)))

