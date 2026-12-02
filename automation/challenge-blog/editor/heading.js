// 본문의 소제목 문단을 원장님 글과 같은 '라인&따옴표' 인용구(굵게) 소제목으로 바꾼다.
// 같은 글자가 목차에도 있으므로 마지막(본문 쪽) 문단을 고른다.
export async function toQuoteHeading(page, oldText, newText, style = "quotation_underline") {
  const r = await page.evaluate((t) => {
    const ps = [...document.querySelectorAll(".se-component.se-text:not(.se-documentTitle) .se-text-paragraph")].filter(p => p.innerText.trim() === t);
    if (!ps.length) return null;
    const p = ps[ps.length - 1]; p.scrollIntoView({ block: "center" }); const b = p.getBoundingClientRect();
    return { x: b.left + 20, y: b.top + b.height / 2, n: ps.length };
  }, oldText);
  if (!r) throw new Error("heading not found: " + oldText);
  const before = await page.evaluate(() => document.querySelectorAll(".se-component.se-quotation").length);
  await page.mouse.click(r.x, r.y, { label: "소제목 문단 클릭" });
  await page.mouse.click(r.x, r.y, { clickCount: 3, label: "소제목 문단 선택" });
  await page.click("button.se-document-toolbar-select-option-button[data-name='quotation']", { label: "인용구 종류 열기" });
  await page.waitForTimeout(500);
  await page.click("loc=role:button[name='인용구 4']", { label: "라인&따옴표 인용구(인용구 4)" });
  await page.waitForTimeout(1200);
  const q = await page.evaluate((b) => {
    const qs = [...document.querySelectorAll(".se-component.se-quotation")];
    if (qs.length !== b + 1) return { err: "quote count " + qs.length };
    const e = qs.find(x => { const p = x.querySelector(".se-text-paragraph"); return p && !p.innerText.replace("내용을 입력하세요.", "").trim(); });
    if (!e) return { err: "empty quote not found" };
    const p = e.querySelector(".se-text-paragraph"); p.scrollIntoView({ block: "center" }); const bb = p.getBoundingClientRect();
    return { x: bb.left + 10, y: bb.top + bb.height / 2 };
  }, before);
  if (q.err) throw new Error(oldText + ": " + q.err);
  await page.mouse.click(q.x, q.y, { label: "인용구 안 클릭" });
  const bold = await page.evaluate(() => document.querySelector("button.se-bold-toolbar-button").classList.contains("se-is-selected"));
  if (!bold) await page.click("button.se-bold-toolbar-button", { label: "굵게 켜기" });
  const ital = await page.evaluate(() => document.querySelector("button.se-italic-toolbar-button").classList.contains("se-is-selected"));
  if (ital) await page.click("button.se-italic-toolbar-button", { label: "기울임 끄기" });
  await page.mouse.click(q.x, q.y, { label: "인용구 안 다시 클릭" });
  await page.keyboard.type(newText);  // insertText 는 인용구 안에 들어가지 않는다
  await page.waitForTimeout(500);
  return await page.evaluate((t) => [...document.querySelectorAll(".se-component.se-quotation .se-text-paragraph")].some(p => p.innerText.trim() === t && p.querySelector("b")), newText);
}
