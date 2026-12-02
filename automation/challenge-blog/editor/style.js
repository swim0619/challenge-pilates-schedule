// 문단 하나(글자가 정확히 같은 문단)를 세 번 클릭해 선택하고 굵게/기울임/밑줄/노란 형광펜을 원하는 상태로 맞춘다.
// 버튼이 본 툴바와 떠 있는 작은 툴바에 두 개씩 잡히므로 첫 번째(nth=0)를 쓴다.
const BTN = { b: "button.se-bold-toolbar-button", i: "button.se-italic-toolbar-button", u: "button.se-underline-toolbar-button" };
const TAG = { b: "b", i: "i", u: "u" };
export const HIGHLIGHT_RGB = "rgb(255, 248, 178)";  // 배경색 팔레트 노랑 열 맨 위(#FFF8B2)
async function select(page, text, nth) {
  const r = await page.evaluate(({ text, nth }) => {
    const ps = [...document.querySelectorAll(".se-component.se-text:not(.se-documentTitle) .se-text-paragraph")].filter(p => p.innerText.trim() === text);
    const p = ps[nth]; if (!p) return { err: ps.length };
    p.scrollIntoView({ block: "center" }); const b = p.getBoundingClientRect();
    return { x: b.left + 20, y: b.top + b.height / 2 };
  }, { text, nth });
  if (r.err !== undefined) throw new Error("line not found (" + r.err + "): " + text);
  await page.mouse.click(r.x, r.y, { label: "꾸밀 문단 클릭" });
  await page.mouse.click(r.x, r.y, { clickCount: 3, label: "문단 전체 선택" });
  await page.waitForTimeout(250);
}
export async function styleLine(page, text, want, nth = 0) {
  await select(page, text, nth);
  for (const k of ["b", "i", "u"].filter(k => k in want)) {
    const on = await page.evaluate((s) => document.querySelector(s).classList.contains("se-is-selected"), BTN[k]);
    if (on !== want[k]) { await page.click(BTN[k] + " >> nth=0", { label: "글씨 모양 버튼" }); await page.waitForTimeout(200); }
  }
  if (want.hl) {
    await page.click("button[data-name='background-color'] >> nth=0", { label: "글자 배경색" });
    await page.waitForTimeout(500);
    const idx = await page.evaluate((rgb) => [...document.querySelectorAll(".se-color-palette")].findIndex(e => getComputedStyle(e).backgroundColor === rgb), HIGHLIGHT_RGB);
    if (idx < 0) { await page.keyboard.press("Escape"); throw new Error("yellow swatch not found"); }
    await page.click(`.se-color-palette >> nth=${idx}`, { label: "연한 노랑 형광펜" });
    await page.waitForTimeout(300);
  }
  return await page.evaluate(({ text, nth, want, TAG, rgb }) => {
    const p = [...document.querySelectorAll(".se-text-paragraph")].filter(p => p.innerText.trim() === text)[nth];
    const ok = ["b", "i", "u"].filter(k => k in want).every(k => !!p.querySelector(TAG[k]) === want[k]);
    const hl = [...p.querySelectorAll("*")].some(e => getComputedStyle(e).backgroundColor === rgb);
    return ok && (!want.hl || hl);
  }, { text, nth, want, TAG, rgb: HIGHLIGHT_RGB });
}
