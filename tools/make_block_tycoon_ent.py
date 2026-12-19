#!/usr/bin/env python3
"""엔트리(.ent) 작품 '블록 공장 타이쿤' 생성기.

.ent = gzip tar, 안에 temp/project.json 과 temp/ab/cd/image|thumb/<fileId>.png
(entry-offline 의 saveProject / loadProject 와 같은 구조)
"""
import json, os, random, string, tarfile, io, shutil, sys
from PIL import Image, ImageDraw, ImageFont

OUT_ENT = sys.argv[1] if len(sys.argv) > 1 else 'block-tycoon.ent'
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

# ---------------------------------------------------------------- 데이터
SCENE = hid()
for n in ['돈', '금고', '환생', '단계', '드로퍼수', '가공기', '번호', '검사', '저장코드',
          '코드입력', '새돈', '새단계', '새환생', '읽은검사']:
    V[n] = hid()
LISTS = {
    '드로퍼수표': [0, 1, 2, 3, 3, 4, 5],
    '가공기표': [0, 0, 0, 0, 1, 1, 1],
    '가격표': [0, 40, 200, 450, 900, 2000, 30000],
    '상품이름표': ['첫 드로퍼', '드로퍼 2', '드로퍼 3', '가공기 x2', '드로퍼 4', '드로퍼 5', '환생 (수입 영구 +50%)'],
    '블록값': [d[1] for d in DROPPERS],
    '가공대상': [1 if d[0] < UPGRADER_X else 0 for d in DROPPERS],
    '드로퍼X': [d[0] for d in DROPPERS],
}
for n in LISTS: L[n] = hid()
for n in ['캐릭터', '블록', '가공기', '수금발판', '구매버튼', '저장버튼', '불러오기버튼', '안내', '배경'] + [f'드로퍼{i+1}' for i in range(5)]:
    O[n] = hid()

PLAYER_START = (-60, -50)
COLLECT = (190, -40)
BUY = (-20, -90)

# ---------------------------------------------------------------- 스크립트
scripts = {}

# 캐릭터: 방향키 / WASD
scripts['캐릭터'] = [thread(
    ev('when_run_button_click'),
    blk('locate_xy', [num(PLAYER_START[0]), num(PLAYER_START[1]), None]),
    FOREVER(
        IF(OR(key(39), key(68)), blk('move_x', [num(3), None])),
        IF(OR(key(37), key(65)), blk('move_x', [num(-3), None])),
        IF(OR(key(38), key(87)), blk('move_y', [num(3), None])),
        IF(OR(key(40), key(83)), blk('move_y', [num(-3), None])),
        IF(cmp(coord('self', 'x'), 'GREATER', 222), blk('locate_x', [num(222), None])),
        IF(cmp(coord('self', 'x'), 'LESS', -222), blk('locate_x', [num(-222), None])),
        IF(cmp(coord('self', 'y'), 'GREATER', 2), blk('locate_y', [num(2), None])),
        IF(cmp(coord('self', 'y'), 'LESS', -110), blk('locate_y', [num(-110), None])),
    ))]

# 블록: 원본이 드로퍼 위치마다 복제본을 만들고, 복제본은 떨어져서 컨베이어를 탄다
scripts['블록'] = [
    thread(ev('when_run_button_click'),
        blk('hide', [None]),
        FOREVER(
            WAIT(1.5),
            setv('번호', 1),
            REPEAT(var('드로퍼수'),
                blk('change_to_some_shape', [var('번호'), None]),
                blk('locate_xy', [item('드로퍼X', var('번호')), num(DROP_Y - 20), None]),
                blk('create_clone', ['self', None]),
                addv('번호', 1),
            ),
        )),
    thread(ev('when_clone_start', x=40, y=330),
        blk('show', [None]),
        UNTIL(cmp(coord('self', 'y'), 'LESS', BELT_Y + 6), blk('move_y', [num(-4), None])),
        blk('locate_y', [num(BELT_Y + 5), None]),
        UNTIL(cmp(coord('self', 'x'), 'GREATER', 172), blk('move_x', [num(2), None])),
        # 판매: 값 × (1 + 가공기×가공대상) × (1 + 환생×0.5), 반올림
        addv('금고', oper(
            mul(mul(item('블록값', coord('self', 'picture_index')),
                    add(1, mul(var('가공기'), item('가공대상', coord('self', 'picture_index'))))),
                add(1, mul(var('환생'), 0.5))),
            'round')),
        blk('delete_clone', [None]),
    ),
]

# 드로퍼 1~5: 산 만큼 보이기
for i in range(5):
    scripts[f'드로퍼{i+1}'] = [thread(ev('when_run_button_click'),
        FOREVER(IFELSE(cmp(var('드로퍼수'), 'GREATER_OR_EQUAL', i + 1),
                       [blk('show', [None])], [blk('hide', [None])])))]

scripts['가공기'] = [thread(ev('when_run_button_click'),
    FOREVER(IFELSE(cmp(var('가공기'), 'EQUAL', 1), [blk('show', [None])], [blk('hide', [None])])))]

# 수금 발판
scripts['수금발판'] = [thread(ev('when_run_button_click'),
    FOREVER(IF(near(O['캐릭터'], COLLECT[0], COLLECT[1], 30, 22),
        IF(cmp(var('금고'), 'GREATER', 0),
            addv('돈', var('금고')),
            setv('금고', 0)))))]

# 구매 버튼 (글상자): 다음 물건 이름·가격을 쓰고, 밟으면 산다
STEP1 = lambda: add(var('단계'), 1)
scripts['구매버튼'] = [thread(ev('when_run_button_click'),
    FOREVER(
        setv('드로퍼수', item('드로퍼수표', STEP1())),
        setv('가공기', item('가공기표', STEP1())),
        blk('text_write', [join(item('상품이름표', STEP1()), '  :  $', item('가격표', STEP1())), None]),
        IF(near(O['캐릭터'], BUY[0], BUY[1], 48, 20),
            IFELSE(cmp(var('돈'), 'GREATER_OR_EQUAL', item('가격표', STEP1())),
                [
                    addv('돈', mul(item('가격표', STEP1()), -1)),
                    addv('단계', 1),
                    IF(cmp(var('단계'), 'EQUAL', 7),
                        addv('환생', 1), setv('단계', 0), setv('돈', 0), setv('금고', 0),
                        blk('message_cast', [None, None]),   # 자리표시 → 아래에서 채움
                    ),
                ],
                [blk('text_write', [join('돈이 부족해요! $', item('가격표', STEP1()), ' 필요'), None])]),
            WAITUNTIL(NOT(near(O['캐릭터'], BUY[0], BUY[1], 48, 20))),
        ),
    ))]
M['환생'] = hid()
# 환생 신호 채우기
def fill_msg(b):
    if isinstance(b, dict):
        if b['type'] == 'message_cast': b['params'] = [M['환생'], None]
        for p in b['params']: fill_msg(p)
        for s in b.get('statements', []):
            for x in s: fill_msg(x)
    elif isinstance(b, list):
        for x in b: fill_msg(x)
fill_msg(scripts['구매버튼'])

scripts['안내'] = [thread(ev('when_message_cast', M['환생'], x=40, y=50),
    blk('text_write', [join('환생 완료! 이제 수입이 x', add(1, mul(var('환생'), 0.5)), ' 입니다'), None]),
    WAIT(3),
    blk('text_write', [txt('방향키로 이동 · 초록 버튼 밟기 = 구매 · 노란 발판 = 수금'), None]),
)]

# 저장 버튼: 저장 코드 = "S" + (돈+1000000000) + (단계+10) + (환생+10) + (검사+10)  → 17글자
CHECK = lambda m, s, r: mod(add(add(m, mul(s, 7)), mul(r, 31)), 89)
scripts['저장버튼'] = [thread(ev('when_object_click'),
    setv('돈', oper(var('돈'), 'floor')),
    setv('검사', CHECK(var('돈'), var('단계'), var('환생'))),
    setv('저장코드', join('S', add(var('돈'), 1000000000), add(var('단계'), 10),
                         add(var('환생'), 10), add(var('검사'), 10))),
    showv('저장코드'),
    SAY(join('저장 코드: ', var('저장코드'), ' (적어 두세요!)'), 5),
)]

# 불러오기 버튼
scripts['불러오기버튼'] = [thread(ev('when_object_click'),
    ASK('저장 코드를 입력하세요 (S로 시작하는 17글자)'),
    setv('코드입력', replace(ANSWER(), ' ', '')),
    IFELSE(AND(cmp(strlen(var('코드입력')), 'EQUAL', 17),
               OR(cmp(charat(var('코드입력'), 1), 'EQUAL', 'S'), cmp(charat(var('코드입력'), 1), 'EQUAL', 's'))),
        [
            setv('새돈', sub(substr(var('코드입력'), 2, 11), 1000000000)),
            setv('새단계', sub(substr(var('코드입력'), 12, 13), 10)),
            setv('새환생', sub(substr(var('코드입력'), 14, 15), 10)),
            setv('읽은검사', sub(substr(var('코드입력'), 16, 17), 10)),
            IFELSE(AND(cmp(var('읽은검사'), 'EQUAL', CHECK(var('새돈'), var('새단계'), var('새환생'))),
                       AND(cmp(var('새단계'), 'LESS_OR_EQUAL', 6), cmp(var('새단계'), 'GREATER_OR_EQUAL', 0))),
                [
                    setv('돈', var('새돈')), setv('단계', var('새단계')), setv('환생', var('새환생')),
                    setv('금고', 0),
                    SAY('불러오기 성공!', 2),
                ],
                [SAY('코드가 틀렸어요. 다시 확인해 주세요', 2)]),
        ],
        [SAY(join(strlen(var('코드입력')), '글자를 입력했어요. S로 시작하는 17글자여야 해요'), 3)]),
)]

# 배경: 시작할 때 변수 초기화 (가장 먼저 실행되도록 배경에 둠)
scripts['배경'] = [thread(ev('when_run_button_click'),
    setv('돈', 0), setv('금고', 0), setv('단계', 0), setv('환생', 0),
    blk('hide_variable', [V['저장코드'], None]),
)]

# ---------------------------------------------------------------- 오브젝트
def sprite(name, pics, x, y, scale=1.0, visible=True):
    p0 = pics[0]
    w, h = p0['dimension']['width'], p0['dimension']['height']
    return {
        'id': O[name], 'name': name, 'script': json.dumps(scripts.get(name, []), ensure_ascii=False),
        'objectType': 'sprite', 'rotateMethod': 'free', 'scene': SCENE,
        'sprite': {'pictures': pics, 'sounds': []}, 'selectedPictureId': p0['id'],
        'entity': {'x': x, 'y': y, 'regX': w / 2, 'regY': h / 2, 'scaleX': scale, 'scaleY': scale,
                   'rotation': 0, 'direction': 90, 'width': w, 'height': h, 'visible': visible},
        'lock': False, 'active': True,
    }

def textbox(name, text, x, y, size, colour, bg, w, h):
    return {
        'id': O[name], 'name': name, 'script': json.dumps(scripts.get(name, []), ensure_ascii=False),
        'objectType': 'textBox', 'rotateMethod': 'none', 'scene': SCENE,
        'sprite': {'pictures': [], 'sounds': []}, 'text': text,
        'entity': {'x': x, 'y': y, 'regX': w / 2, 'regY': h / 2, 'scaleX': 1, 'scaleY': 1,
                   'rotation': 0, 'direction': 90, 'width': w, 'height': h,
                   'font': f'bold {size}px Nanum Gothic', 'visible': True,
                   'colour': colour, 'text': text, 'textAlign': 0, 'lineBreak': False,
                   'bgColor': bg, 'underLine': False, 'strike': False, 'fontSize': size},
        'lock': False, 'active': True,
    }

pics = {
    '배경': [save_png(make_background(), '공장 바닥')],
    '캐릭터': [save_png(make_character(), '블록 인형')],
    '블록': [save_png(make_block(c), f'블록{i+1}') for i, (_, _, c) in enumerate(DROPPERS)],
    '가공기': [save_png(make_upgrader(), '세척기')],
    '수금발판': [save_png(make_pad(56, 30, '#e0b43a', '수금', 12, (59, 42, 0)), '수금 발판')],
    '저장버튼': [save_png(make_pad(52, 22, '#2c6fd1', '저장', 11), '저장 버튼')],
    '불러오기버튼': [save_png(make_pad(64, 22, '#7a4fd1', '불러오기', 11), '불러오기 버튼')],
}
for i, (x, val, c) in enumerate(DROPPERS):
    pics[f'드로퍼{i+1}'] = [save_png(make_dropper(i, val, c), f'드로퍼{i+1}')]

objects = [
    textbox('안내', '방향키로 이동 · 초록 버튼 밟기 = 구매 · 노란 발판 = 수금', 0, -124, 11, '#ffffff', '#1d2d40', 330, 16),
    textbox('구매버튼', '첫 드로퍼  :  $0', BUY[0], BUY[1], 14, '#ffffff', '#3fbf5a', 150, 22),
    sprite('저장버튼', pics['저장버튼'], 144, 118),
    sprite('불러오기버튼', pics['불러오기버튼'], 206, 118),
    sprite('캐릭터', pics['캐릭터'], *PLAYER_START),
    sprite('블록', pics['블록'], 0, DROP_Y, visible=False),
    sprite('가공기', pics['가공기'], UPGRADER_X, BELT_Y + 10, visible=False),
] + [sprite(f'드로퍼{i+1}', pics[f'드로퍼{i+1}'], x, DROP_Y, visible=False) for i, (x, _, _) in enumerate(DROPPERS)] + [
    sprite('수금발판', pics['수금발판'], *COLLECT),
    sprite('배경', pics['배경'], 0, 0),
]

# ---------------------------------------------------------------- 변수·리스트
MON = {'돈': (-232, -130), '금고': (-150, -130), '환생': (-70, -130), '저장코드': (-232, -106)}
variables = []
for n, i in V.items():
    x, y = MON.get(n, (0, 0))
    variables.append({'name': n, 'id': i, 'visible': n in ('돈', '금고', '환생'), 'value': '' if n in ('저장코드', '코드입력') else '0',
                      'variableType': 'variable', 'isCloud': False, 'isRealTime': False, 'cloudDate': False,
                      'object': None, 'x': x, 'y': y})
for n, arr in LISTS.items():
    variables.append({'name': n, 'id': L[n], 'visible': False, 'value': '0', 'variableType': 'list',
                      'isCloud': False, 'isRealTime': False, 'cloudDate': False, 'object': None,
                      'x': 0, 'y': 0, 'width': 100, 'height': 120, 'array': [{'data': str(v)} for v in arr]})
variables.append({'name': '초시계', 'id': hid(), 'visible': False, 'value': '0', 'variableType': 'timer',
                  'isCloud': False, 'isRealTime': False, 'cloudDate': False, 'object': None, 'x': 134, 'y': -70})
variables.append({'name': '대답', 'id': hid(), 'visible': False, 'value': '0', 'variableType': 'answer',
                  'isCloud': False, 'isRealTime': False, 'cloudDate': False, 'object': None, 'x': 150, 'y': -100})

project = {
    'name': '블록 공장 타이쿤',
    'speed': 60,
    'objects': objects,
    'scenes': [{'id': SCENE, 'name': '장면 1'}],
    'variables': variables,
    'messages': [{'id': M['환생'], 'name': '환생'}],
    'functions': [],
    'tables': [],
    'expansionBlocks': [],
    'aiUtilizeBlocks': [],
    'hardwareLiteBlocks': [],
    'externalModules': [],
    'externalModulesLite': [],
    'interface': {'menuWidth': 280, 'canvasWidth': 640, 'object': O['캐릭터']},
}
with open(os.path.join(TEMP, 'project.json'), 'w', encoding='utf8') as f:
    json.dump(project, f, ensure_ascii=False)

with tarfile.open(OUT_ENT, 'w:gz', format=tarfile.USTAR_FORMAT if False else tarfile.PAX_FORMAT) as tf:
    tf.add(TEMP, arcname='temp')
print('wrote', OUT_ENT)
