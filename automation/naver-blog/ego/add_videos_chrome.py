"""임시저장 글에 동영상을 끼워 넣는다 — 블로그용 자동화 크롬(9222, Playwright) 사용.

에고라이트에서 네이버 동영상 업로드가 막혀 있을 때만 쓴다(2026-12-06부터 막힘).
사용:  .venv/bin/python ego/add_videos_chrome.py jobs.json [save]
jobs.json:
{
  "key": "글 제목 앞부분(임시저장 목록에서 찾을 글자)",
  "dir": "/영상/폴더/",
  "jobs": [["이 문장 아래에", 아래로_칸수, "파일.mp4", "영상 제목"], ...]   # 아래쪽부터 적는다
}
아래로 칸수: 문장 뒤에 빈 줄이 2개(다음이 소제목·문장 덩어리)면 2, 1개(다음이 사진·스티커)면 1.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playwright.sync_api import sync_playwright  # noqa: E402
from nblog import editor as E  # noqa: E402

END_OF_LINE = """(t) => {
  const p = [...document.querySelectorAll('.se-component.se-text .se-text-paragraph')]
    .find(p => p.innerText.replace(/\\u200b/g, '').trim() === t);
  if (!p) return null;
  p.scrollIntoView({block: 'center'});
  const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT, {acceptNode: n => n.data.replace(/\\u200b/g, '').length ? 1 : 3});
  const ns = []; while (w.nextNode()) ns.push(w.currentNode);
  const n = ns[ns.length - 1]; const r = document.createRange(); r.setStart(n, n.data.length - 1); r.setEnd(n, n.data.length);
  const b = r.getBoundingClientRect(); return [b.right - 1, b.top + b.height / 2];
}"""


class _Chrome:
    pass


def main(cfg_path, save=False):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://localhost:9222")
        pg = [x for c in b.contexts for x in c.pages][0]
        c = _Chrome(); c.page = pg
        ed = E.open_writer(c, "finno1")
        ctx = ed.ctx
        ctx.locator("button[class*='save_count_btn']").first.click(); pg.wait_for_timeout(2000)
        items = ctx.locator("[class*=layer_popup] [class*=article_button], [class*=layer_popup] li button")
        titles = [items.nth(i).inner_text() for i in range(items.count())]
        idx = next(i for i, t in enumerate(titles) if cfg["key"] in t)   # 목록 맨 위(최신)부터
        items.nth(idx).click(); pg.wait_for_timeout(4000)
        if ctx.locator(".se-popup-button-confirm").count() and ctx.locator(".se-popup-button-confirm").first.is_visible():
            ctx.locator(".se-popup-button-confirm").first.click(); pg.wait_for_timeout(2500)
        print("글:", ctx.evaluate("document.querySelector('.se-documentTitle')?.innerText"),
              "/ 영상", ctx.locator(".se-component.se-video").count())
        E._set_device_mode(ed, "mobile")
        for anchor, down, f, title in cfg["jobs"]:
            r = ctx.evaluate(END_OF_LINE, anchor); pg.wait_for_timeout(400); r = ctx.evaluate(END_OF_LINE, anchor)
            if not r:
                print("문장 못 찾음:", anchor); continue
            pg.mouse.click(r[0], r[1]); pg.wait_for_timeout(200)
            pg.keyboard.press("End")
            for _ in range(down):
                pg.keyboard.press("ArrowDown")
            pg.wait_for_timeout(200)
            before = ctx.locator(".se-component.se-video").count()
            ctx.locator("button.se-video-toolbar-button").first.click()
            ctx.locator(".se-popup-video-upload button.nvu_btn_append").first.wait_for(state="visible", timeout=20000)
            with pg.expect_file_chooser(timeout=15000) as fc:
                ctx.locator(".se-popup-video-upload button.nvu_btn_append").first.click()
            fc.value.set_files(cfg["dir"] + f)
            for _ in range(180):
                t = ctx.evaluate("document.querySelector('.se-popup-video-upload')?.innerText || ''")
                if not any(k in t for k in ("로딩중", "추출중", "업로드중", "변환중")):
                    break
                pg.wait_for_timeout(1000)
            pg.wait_for_timeout(3000)
            ctx.locator(".se-popup-video-upload input.nvu_inp").first.fill(title)
            ctx.locator(".se-popup-video-upload button.nvu_btn_submit").first.click()
            for _ in range(60):
                if ctx.locator(".se-component.se-video").count() > before:
                    break
                pg.wait_for_timeout(1000)
            print("OK" if ctx.locator(".se-component.se-video").count() > before else "FAIL", f)
            pg.wait_for_timeout(1000)
        print(ctx.evaluate("""() => { const c = [...document.querySelectorAll('.se-component')];
          return c.map((x, k) => x.classList.contains('se-video') ?
            (c[k-1].innerText.trim().split('\\n').filter(Boolean).slice(-1)[0] + ' | [영상 ' + (x.querySelector('.se-video-title-text')?.innerText || '') + '] | '
             + (c[k+1].innerText.trim().split('\\n').filter(Boolean)[0] || '')) : null).filter(Boolean) }"""))
        if save:
            E.save_draft(ed)


if __name__ == "__main__":
    main(sys.argv[1], "save" in sys.argv[2:])
