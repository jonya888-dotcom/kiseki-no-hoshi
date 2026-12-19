# 画面の行き来の動作確認：「1つ前に見ていた画面へ戻る」と「下に弾いて閉じる」（第59版）
# 使い方: .venv/bin/python tests/nav_back.py（ぜんぶで10分ほど。1〜5 の番号をつけると、その章だけ）
import pathlib, random, sys
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / 'index.html').as_uri() + '#sample'
OUT = ROOT / 'tests' / 'shots'; OUT.mkdir(exist_ok=True)
bad = []; errs = []; ONLY = sys.argv[1:]; do = lambda n: not ONLY or str(n) in ONLY
SIG = "__kiseki.run(`(() => { const n = scrNow(); return [n.v, n.sy ? n.sy.home.name : '', n.p ? n.p.name : '', n.page, n.modal, n.sub].join('/'); })()`)"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    cx = b.new_context(viewport={'width': 390, 'height': 780}, has_touch=True, is_mobile=True)
    pg = cx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    cdp = cx.new_cdp_session(pg)
    W = pg.wait_for_timeout
    def run(src): return pg.evaluate("s => __kiseki.run(s)", src)
    def sig(): return pg.evaluate(SIG)
    def start():
        pg.goto('about:blank'); pg.goto(URL); W(500); pg.touchscreen.tap(195, 400); W(1800)
        if run("isOpen('welcome')"): run("$('wcClose').click()"); W(300)
        run("momentQ.length = 0; showMsg('')")
    def tap(sel):
        run(f"document.querySelector({sel!r}).click()"); W(420)
    def swipe(x, y, dy, ms=90, hold=0):
        import time; t0 = time.time()   # 描く速さに左右されないよう、指の時刻を自分で決める
        T = lambda t, yy, dt: cdp.send('Input.dispatchTouchEvent', {'type': t, 'timestamp': t0 + dt / 1000, 'touchPoints': [] if t == 'touchEnd' else [{'x': x, 'y': yy}]})
        T('touchStart', y, 0)
        for i in range(1, 7): T('touchMove', y + dy * i / 6, hold + ms * i / 6); W(12)
        T('touchEnd', 0, hold + ms + 8); W(650)
    def check(name, got, want):
        ok = got == want; print('  ' if ok else 'NG', name, '' if ok else f'\n     いま {got}\n     期待 {want}')
        if not ok: bad.append(name)
    nav = lambda k: tap(f'#nav [data-nav={k}]')
    def sysopen(i): run(f"sys = galaxy.systems[{i}].sys; showSystem()"); run("$('hint').click()"); W(420)
    def popen(i, j): run(f"sys = galaxy.systems[{i}].sys; openPlanet(sys.planets[{j}])"); run("$('hint').click()"); W(420)

    # ---- 1. 場面ごと：進んだ道を、そのまま逆にたどれるか（‹ と、スマホの戻る の両方） ----
    if do(1):
        vault = lambda: (nav('galaxy'), nav('vault'))
        ap = lambda: tap('#vsRocks button')
        ROADS = {
            '星たち→星': [lambda: nav('stars'), lambda: tap('#spList [data-sp]')],
            '星→ラボ→記録→マイページ': [lambda: popen(1, 0), lambda: nav('lab'), lambda: nav('rec'), lambda: nav('me')],
            'マイページ→装置': [lambda: nav('me'), lambda: tap('#mpDev')],
            '知らせ→星→年表': [lambda: tap('#btnInbox'), lambda: tap('#inboxList [data-care]'), lambda: run("chronOfPlanet(cur); $('hint').click()") or W(420)],
            '星→知らせ→銀河タブ': [lambda: popen(1, 0), lambda: tap('#btnInbox'), lambda: nav('galaxy')],
            '記録→年表': [lambda: nav('rec'), lambda: tap('#records li[data-chr]')],
            '星系→星→道しるべで星系→星たち': [lambda: sysopen(1), lambda: popen(1, 1), lambda: tap('#btnBack [data-cr=system]'), lambda: nav('stars')],
            '保管庫→鑑定→置き先': [lambda: nav('vault'), ap, lambda: tap('#apPlace')],
            '星→地上→道しるべで銀河': [lambda: popen(2, 1), lambda: run("openGround(cur, 5); $('hint').click()") or W(420), lambda: tap('#btnBack [data-cr=galaxy]')],
            '星系→恒星の説明': [lambda: sysopen(1), lambda: run("openStarInfo(sys.S, sys); $('hint').click()") or W(420)],
            '銀河→星系の説明→星系→探す': [lambda: run("openGalInfo(galaxy.systems[2]); $('hint').click()") or W(420)],
            '星系→探す': [lambda: sysopen(1), lambda: tap('#btnSearch')],
            '星→名前を変える': [lambda: popen(1, 0), lambda: tap('#info .rn')],
            'マイページ→紙芝居': [lambda: nav('me'), lambda: tap('#mpTut')],
            '祈りの星→創世の記憶': [lambda: popen(3, 0), lambda: tap('#btnReplay')],
        }
        for how in ('‹', '戻るしぐさ'):
            for name, steps in ROADS.items():
                start()
                if '保管庫' in name: run("if (!vault.length) { const r = makeRock(0, 77, { size: 'm' }); vault.push(r); }")
                seen = [sig()]
                for st in steps:
                    st(); s = sig()
                    if s == seen[-1]: bad.append(name + ' 進めていない'); print('NG 進めていない', name, s)
                    seen.append(s)
                for k, want in enumerate(reversed(seen[:-1])):
                    if how == '‹': run('goPrev()')
                    else: pg.evaluate('history.back()')
                    W(380); check(f'[{how}] {name} {k + 1}つ前', sig(), want)

    # ---- 2. 終わった操作には戻らない ----
    if do(2):
        start(); run("vault.push(makeRock(0, 77, { size: 'm' }))"); sysopen(5); run("sys.planets.pop()")
        run("showSystem()"); home = sig(); run("openAppraise(vault[0]); $('hint').click()"); W(400); tap('#apPlace'); check('置く途中', sig().split('/')[-1], 'place')
        run("placing.sel = 0.5; renderPlaceBar()"); tap('#plOk'); check('置いたあとは星系', sig(), home)
        run('goPrev()'); W(350); check('置き終えた鑑定は飛ばして銀河へ', sig().split('/')[0], 'galaxy')
        start(); popen(1, 0); n = run('hstack.length'); tap('#pNext'); tap('#pNext'); check('となりの星は積まない', run('hstack.length'), n)
        start(); pg.evaluate('history.back()'); W(300); check('銀河で戻っても、すぐには閉じない', sig().split('/')[0] + pg.inner_text('#msg h1'), 'galaxyここが、はじまりの画面')

    # ---- 3. たたみ具合・タブ・読んでいた位置もそろう ----
    if do(3):
        start(); popen(1, 2); run("setMin(false); setTab('world')"); W(400); nav('stars'); run("$('starsPage').scrollTop = 500"); W(400); tap('#spList [data-sp]')
        run('goPrev()'); W(400); check('星たちの読んでいた位置', run("Math.round($('starsPage').scrollTop)"), 500)
        run('goPrev()'); W(400); check('パネルのタブ', [run('tab'), run('minimized')], ['world', False])

    # ---- 4. 下に弾いて閉じる：つまみ・見出し・中身の、どこからでも ----
    if do(4):
        vis = lambda i: run(f"isOpen('{i}') && !(minimized && $('{i}').classList.contains('sheet'))")
        SHEETS = {
            'tray': lambda: (sysopen(1), run('setMin(false)')), 'starInfo': lambda: (sysopen(1), run("openStarInfo(sys.S, sys)")),
            'searchBar': lambda: (sysopen(1), tap('#btnSearch')), 'placeBar': lambda: (sysopen(5), run("vault.push(makeRock(0, 77, { size: 'm' })); startPlacing(vault[0])")),
            'panel': lambda: (popen(1, 0), run('setMin(false)')), 'panel(時を流す前)': lambda: (popen(0, 0), run('setMin(false)')),
            'card': lambda: (popen(4, 1), run('setMin(false)')), 'groundBar': lambda: (popen(2, 1), run('openGround(cur, 5)'), W(300), run('setMin(false)')),
            'galInfo': lambda: run('openGalInfo(galaxy.systems[2])'), 'vaultSheet': lambda: nav('vault'), 'devices': lambda: (nav('me'), tap('#mpDev')),
            'lab': lambda: nav('lab'), 'appraise': lambda: run("vault.push(makeRock(0, 77, { size: 'm' })); openAppraise(vault[0])"),
            'waitSheet': lambda: (popen(1, 0), run("hideSheets(); $('waitSheet').style.display = 'block'")), 'welcome': lambda: run("awayHours = 5; showWelcome()"),
            'inbox': lambda: tap('#btnInbox'), 'mypage': lambda: nav('me'), 'records': lambda: nav('rec'), 'starsPage': lambda: nav('stars'),
            'chron': lambda: (popen(1, 0), run('chronOfPlanet(cur)')), 'rename': lambda: (popen(1, 0), tap('#info .rn')),
            'tutBook': lambda: (nav('me'), tap('#mpTut')), 'galDone': lambda: run('openGalLeave()'),
        }
        for key, op in SHEETS.items():
            i = key.split('(')[0]
            for part, at, dy, ms in (('上のほう', 0.0, 90, 120), ('中ほど', 0.5, 90, 120), ('短く弾く', 0.0, 34, 50)):
                start(); op(); W(700)
                if not vis(i): bad.append(key + ' 開けない'); print('NG 開けない', key); break
                r = run(f"(() => {{ const e = $('{i}').querySelector('.rnCard') || $('{i}'), q = e.getBoundingClientRect(); return [q.left + q.width / 2, q.top, q.height]; }})()")
                page = i in ('inbox', 'mypage', 'records', 'starsPage', 'chron')
                y = r[1] + (70 if page else 14) + (min(r[2], 760) - 60) * at
                swipe(r[0], y, dy, ms)
                check(f'弾いて閉じる {key}・{part}', vis(i), False)
        # 長い中身を送っている途中では閉じない／押し上げると広がる
        start(); nav('stars'); run("$('starsPage').scrollTop = 600"); W(200); swipe(195, 300, 120, 200); check('送っている途中では閉じない', vis('starsPage'), True)
        start(); popen(1, 0); run('setMin(false)'); W(500); g = run("(() => { const q = $('panel').getBoundingClientRect(); return [q.left + q.width / 2, q.top + 12]; })()")
        swipe(g[0], g[1], -160, 150); check('押し上げると広がる', run("$('panel').classList.contains('tall')"), True)
        run('setMin(true)'); W(500); k = run("(() => { const q = $('peek').getBoundingClientRect(); return [q.left + q.width / 2, q.top + 15]; })()"); swipe(k[0], k[1], -60, 90); check('︿ を弾き上げると開く', run('minimized'), False)

    # ---- 5. でたらめに押しても、‹ で必ず銀河まで帰れる ----
    if do(5):
        for seed in range(6):
            rnd = random.Random(seed); start()
            for _ in range(45):
                c = run("""(() => { const L = [...document.querySelectorAll('button,[data-cr],.rn,li[data-chr]')].filter(e => { if (e.closest('#mpImportBox') || ['mpSample', 'mpImport', 'mpExport', 'mpVerCheck', 'mpFull', 'gdNext', 'btnReturn', 'btnPrev', 'mpUpdTop', 'updBar'].includes(e.id) || e.disabled) return false; const r = e.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2; if (r.width < 4 || x < 0 || x > innerWidth || y < 0 || y > innerHeight) return false; const t = document.elementFromPoint(x, y); return t && (t === e || e.contains(t)); }); return L.map(e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }); })()""")
                if not c: run('goPrev()'); W(120); continue
                x, y = rnd.choice(c); pg.touchscreen.tap(x, y); W(110)
            W(400); last = None; n = 0
            while run("hstack.length > 1 || view !== 'galaxy' || !!scrNow().page || !!scrNow().modal") and n < 80:
                run('closeSpd()'); s = sig(); run('goPrev()'); W(130); n += 1
                if sig() == s: bad.append(f'でたらめ{seed} 戻っても変わらない {s}'); print('NG', s); break
            check(f'でたらめ{seed}：{n}回で銀河へ', sig().split('/')[0], 'galaxy')
    b.close()
print('ERRORS', errs); print('NG', bad)
assert not errs and not bad
