# はじめの案内を最初から最後までたどる、通しの動作確認
# 使い方: pip install playwright && playwright install chromium && python tests/smoke_tutorial.py
import asyncio, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / 'index.html').as_uri() + '#debug'
OUT = ROOT / 'tests' / 'shots'; OUT.mkdir(exist_ok=True)
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await (await b.new_context(viewport={'width':390,'height':780}, device_scale_factor=2)).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: m.type=='error' and errs.append(m.text))
        await pg.goto(URL)
        await pg.wait_for_timeout(800); await pg.mouse.click(195,400); await pg.wait_for_timeout(1500)
        shot = lambda n: pg.screenshot(path=str(OUT / f't{n}.png'))
        async def step(): return await pg.inner_text('#chStep')
        await shot(0); print(await step())
        x,y = await pg.evaluate("__kiseki.gpos(0)"); await pg.mouse.click(x,y); await pg.wait_for_timeout(600)
        await shot(1); print(await step())
        await pg.click('#giGo'); await pg.wait_for_timeout(900)
        await shot(2); print(await step())
        await pg.click('#btnSearch'); await pg.wait_for_timeout(600)
        print(await step())
        # 案内のカードや下のバーに隠れていない信号を選んでタップする
        s=await pg.evaluate("__kiseki.sigs().find(([x,y]) => document.elementFromPoint(x,y)?.tagName === 'CANVAS')")
        assert s, '画面に見えている信号がない'
        await pg.mouse.click(*s); await pg.wait_for_timeout(700)
        await shot(3); print(await step())
        await pg.click('#sbEnd'); await pg.wait_for_timeout(700)
        await shot(4); print(await step())
        await pg.click('#rocks [data-ap]'); await pg.wait_for_timeout(800)
        await shot(5); print(await step())
        await pg.click('#apPlace'); await pg.wait_for_timeout(700)
        await shot(6); print(await step())
        cx,cy = await pg.evaluate("[__kiseki.ap()[4], __kiseki.ap()[5]]"); RS = await pg.evaluate("Math.min(innerWidth*0.46,(innerHeight-78*0.6)*0.3)")
        await pg.mouse.click(cx+RS*0.5, cy+3); await pg.wait_for_timeout(500)
        # 場所を選んでから「ここに置く」で決める
        await pg.click('#plOk'); await pg.wait_for_timeout(800)
        print(await step())
        # パネルに合わせて星系の図がなめらかに動くので、止まってからタップする
        prev = None
        for _ in range(40):
            cur = await pg.evaluate("__kiseki.pos(0).map(v => Math.round(v))")
            if cur == prev: break
            prev = cur; await pg.wait_for_timeout(100)
        x,y = await pg.evaluate("__kiseki.pos(0)"); await pg.mouse.click(x,y); await pg.wait_for_timeout(900)
        await shot(7); print(await step())
        await pg.click('#btnStart'); await pg.wait_for_timeout(800)
        await shot(8); print(await step())
        await pg.click('#chOk'); await pg.wait_for_timeout(500)
        print('coach', await pg.evaluate("getComputedStyle(document.getElementById('coach')).display"))
        print('ERRORS', errs)
        assert not errs, errs
        await b.close()
asyncio.run(main())
