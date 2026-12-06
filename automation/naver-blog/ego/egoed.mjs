// 에고라이트(ego-browser)로 네이버 스마트에디터 ONE 에 글을 쓰는 도구.
// nblog/editor.py 의 동작을 옮긴 것: 모바일 화면, 가운데 정렬, 인용구 소제목(라인&따옴표),
// 이용정보·메뉴(프레임 인용구, 굵게), 사진+키워드 캡션, 동영상+제목, 스티커, 태그, 지도, 임시저장.
// '발행'은 절대 누르지 않는다.
//
// 사용:  ego-browser nodejs 스크립트에서
//   const E = await import("/…/ego/egoed.mjs");
//   await E.writePost(page, JSON.parse(await fs.readFile(post.json)), console.log);

const QUOTE = { "따옴표": "default", "라인&따옴표": "quotation_underline", "포스트잇": "quotation_postit", "프레임": "quotation_corner" };
const HEAD_STYLE = "라인&따옴표", INFO_STYLE = "프레임", MENU_STYLE = "프레임";
const wait = (page, ms) => page.waitForTimeout(ms);

// 요소 가운데를 실제 마우스로 클릭 (nth: -1 이면 마지막)
export async function clickEl(page, sel, nth = 0, label = "click") {
  const r = await page.evaluate(([s, n]) => {
    const els = [...document.querySelectorAll(s)].filter((e) => e.offsetParent || e.getClientRects().length);
    const el = n < 0 ? els[els.length + n] : els[n];
    if (!el) return null;
    el.scrollIntoView({ block: "center" });
    const b = el.getBoundingClientRect();
    return [b.left + b.width / 2, b.top + b.height / 2];
  }, [sel, nth]);
  if (!r) throw new Error("못 찾음: " + sel);
  await wait(page, 150);
  // 스크롤 뒤 좌표를 다시 잰다
  const r2 = await page.evaluate(([s, n]) => {
    const els = [...document.querySelectorAll(s)].filter((e) => e.offsetParent || e.getClientRects().length);
    const el = n < 0 ? els[els.length + n] : els[n];
    const b = el.getBoundingClientRect();
    return [b.left + b.width / 2, b.top + b.height / 2];
  }, [sel, nth]);
  const txt = await page.evaluate(([s, n]) => {
    const els = [...document.querySelectorAll(s)].filter((e) => e.offsetParent || e.getClientRects().length);
    const el = n < 0 ? els[els.length + n] : els[n];
    return (el.innerText || "").trim();
  }, [sel, nth]);
  if (/발행|publish/i.test(txt) && !/저장/.test(txt)) throw new Error("발행 버튼은 누르지 않습니다");
  await page.mouse.click(r2[0], r2[1], { label });
}

export async function count(page, sel) {
  return page.evaluate((s) => document.querySelectorAll(s).length, sel);
}

async function isOn(page, sel) {
  return page.evaluate((s) => { const b = document.querySelector(s); return b ? b.classList.contains("se-is-selected") : null; }, sel);
}

async function setToggle(page, sel, on) {
  const s = await isOn(page, sel);
  if (s === null || s === on) return;
  await clickEl(page, sel, 0, "toggle format");
  await wait(page, 200);
}
const setBold = (p, on) => setToggle(p, "button.se-bold-toolbar-button", on);

export async function type(page, text) {
  await page.keyboard.type(text, { delay: 8 });
}
export async function enter(page, n = 1) {
  for (let i = 0; i < n; i++) { await page.keyboard.press("Enter"); await wait(page, 60); }
}

export async function setMobile(page, log) {
  for (let i = 0; i < 4; i++) {
    const cls = await page.evaluate(() => document.querySelector("button.__mode-button")?.className || "");
    if (cls.includes("se-util-button-device-mobile")) { log("· 에디터 화면: mobile"); return true; }
    await clickEl(page, "button.__mode-button", 0, "switch device mode");
    await wait(page, 1200);
  }
  return false;
}

export async function alignCenter(page) {
  try {
    await clickEl(page, "button[data-name='align-drop-down-with-justify']", 0, "open align menu");
    await wait(page, 250);
    await clickEl(page, "button[data-log='prt.center']", 0, "center align");
    await wait(page, 200);
  } catch { await page.keyboard.press("Escape"); }
}

export async function newBody(page) {
  // 맨 끝이 빈 본문 문단이면 '본문 추가' 버튼이 숨는다 → 그 문단을 클릭
  const visible = await page.evaluate(() => !!document.querySelector("button.se-canvas-bottom-button")?.getClientRects().length);
  if (visible) {
    await clickEl(page, "button.se-canvas-bottom-button", 0, "add body paragraph");
  } else {
    const r = await page.evaluate(() => {
      const cs = document.querySelectorAll(".se-component");
      const last = cs[cs.length - 1];
      const p = last?.classList.contains("se-text") ? last.querySelector(".se-text-paragraph") : null;
      if (!p) return null;
      p.scrollIntoView({ block: "center" });
      const b = p.getBoundingClientRect();
      return [b.left + b.width / 2, b.top + b.height / 2];
    });
    if (!r) throw new Error("본문 추가 자리를 못 찾음");
    await page.mouse.click(r[0], r[1], { label: "last paragraph" });
    await page.keyboard.press("End");
  }
  await wait(page, 400);
  await alignCenter(page);
}

async function fontSize(page, size) {
  try {
    await clickEl(page, "button.se-font-size-code-toolbar-button", 0, "font size");
    await wait(page, 300);
    await clickEl(page, `button[data-value='fs${size}']`, 0, "pick size");
    await wait(page, 200);
  } catch { await page.keyboard.press("Escape"); }
}

export async function quote(page, lines, style, { bold = true, size = null } = {}) {
  await clickEl(page, "button.se-document-toolbar-select-option-button[data-name='quotation']", 0, "quote styles");
  await wait(page, 400);
  await clickEl(page, `button[data-value='${QUOTE[style]}']`, 0, "pick quote style");
  await wait(page, 600);
  // 인용구 안 첫 문단을 직접 클릭해야 커서가 들어간다
  const r = await page.evaluate(() => {
    const qs = document.querySelectorAll(".se-component.se-quotation");
    const p = qs[qs.length - 1]?.querySelector(".se-text-paragraph");
    if (!p) return null;
    p.scrollIntoView({ block: "center" });
    const b = p.getBoundingClientRect();
    return [b.left + b.width / 2, b.top + b.height / 2];
  });
  if (!r) throw new Error("인용구를 못 찾음");
  await page.mouse.click(r[0], r[1], { label: "into quote" });
  await wait(page, 250);
  if (size) await fontSize(page, size);
  if (bold) await setBold(page, true);
  for (let i = 0; i < lines.length; i++) {
    await type(page, lines[i]);
    if (i < lines.length - 1) await enter(page);
  }
  if (bold) await setBold(page, false);
  await newBody(page);
}

// "줄|줄||줄" → 줄마다 Enter, 덩어리 사이 빈 줄 2개
export async function text(page, t) {
  const groups = t.split("||");
  for (let g = 0; g < groups.length; g++) {
    if (g) await enter(page, 3);
    const lines = groups[g].split("|");
    for (let i = 0; i < lines.length; i++) {
      if (i) await enter(page);
      await type(page, lines[i]);
    }
  }
}

async function waitMore(page, sel, before, ms) {
  for (let t = 0; t < ms; t += 500) {
    if ((await count(page, sel)) > before) return true;
    await wait(page, 500);
  }
  return false;
}

export async function image(page, file, caption, log, { tail = true } = {}) {
  const sel = ".se-component.se-image";
  const ids = () => page.evaluate((s) => [...document.querySelectorAll(s)].map((c) => c.id), sel);
  const before = await ids();
  const chooser = page.waitForFileChooser({ timeout: 15000 });
  await clickEl(page, "button.se-image-toolbar-button", 0, "add photo");
  await (await chooser).setFiles(file);
  if (!(await waitMore(page, sel, before.length, 60000))) throw new Error("사진이 안 들어감: " + file);
  await wait(page, 800);
  if (caption) {
    // 새로 들어온 사진(문서 순서상 위치)을 찾아 그 사진의 캡션에만 쓴다
    const all = await ids();
    const n = all.findIndex((id) => !before.includes(id));
    await setCaption(page, "image", n, caption);
  }
  log("  · 사진: " + file.split("/").pop() + (caption ? " / " + caption : ""));
  if (tail) await newBody(page);
}

export async function video(page, file, title, log, { tail = true } = {}) {
  const sel = ".se-component.se-video";
  const before = await count(page, sel);
  await clickEl(page, "button.se-video-toolbar-button", 0, "add video");
  await page.waitForSelector(".se-popup-video-upload", { state: "visible", timeout: 10000 });
  await page.waitForSelector("button.nvu_btn_append >> nth=0", { state: "visible", timeout: 20000 });
  await wait(page, 500);
  const chooser = page.waitForFileChooser({ timeout: 15000 });
  await page.click("button.nvu_btn_append >> nth=0", { label: "pick video file" });
  await (await chooser).setFiles(file);
  // 업로드·대표 이미지 추출이 끝나야 제목을 넣고 완료할 수 있다
  for (let t = 0; t < 180000; t += 1000) {
    const busy = await page.evaluate(() => /로딩중|추출중|업로드중|변환중/.test(document.querySelector(".se-popup-video-upload")?.innerText || ""));
    if (!busy) break;
    await wait(page, 1000);
  }
  await wait(page, 3000);   // 대표 이미지 추출 여유
  await page.fill("input.nvu_inp", title);
  await wait(page, 300);
  await page.click("button.nvu_btn_submit", { label: "finish video" });
  if (!(await waitMore(page, sel, before, 60000))) throw new Error("동영상이 안 들어감: " + file);
  await wait(page, 1000);
  log("  · 동영상: " + file.split("/").pop() + " / " + title);
  if (tail) await newBody(page);
}

export async function sticker(page, pack, index, log) {
  const sel = ".se-component.se-sticker";
  const before = await count(page, sel);
  const on = await isOn(page, "button.se-sticker-toolbar-button");
  if (!on) { await clickEl(page, "button.se-sticker-toolbar-button", 0, "open stickers"); await wait(page, 1200); }
  await page.evaluate((n) => [...document.querySelectorAll("button.se-tab-button")].find((b) => b.innerText.trim() === n)?.click(), pack);
  await wait(page, 1000);
  await clickEl(page, `button.se-sidebar-element-sticker[data-index='${index}']`, 0, "pick sticker");
  await waitMore(page, sel, before, 8000);
  log("  · 스티커: " + pack + "-" + index);
  await newBody(page);
}

export async function place(page, query, log, key = null) {
  await clickEl(page, "button.se-map-toolbar-button", 0, "add place");
  await page.waitForSelector(".se-popup-placesMap", { state: "visible", timeout: 10000 });
  await clickEl(page, ".se-popup-placesMap input.react-autosuggest__input", 0, "place search box");
  await page.keyboard.press("ControlOrMeta+a"); await page.keyboard.press("Backspace");   // 전에 쓴 검색어가 남아 있을 수 있다
  await type(page, query);
  await wait(page, 1500);              // 바로 Enter 를 치면 자동완성이 먹어서 검색이 안 된다
  await page.keyboard.press("Enter");   // 검색 버튼 클릭이 무시될 때가 있어 Enter 로 검색한다
  await wait(page, 1500);
  await page.waitForSelector(".se-place-map-search-result-item", { state: "visible", timeout: 10000 });
  // 첫 결과가 다른 가게일 수 있어 상호 첫 낱말(예: 9237)이 들어간 결과를 고른다
  key = key || query.split(" ")[0];
  for (let t = 0; t < 12; t++) {   // 결과가 늦게 바뀌는 경우가 있어 맞는 항목이 뜰 때까지 기다린다
    const seen = await page.evaluate((key) => [...document.querySelectorAll(".se-place-map-search-result-item .se-place-map-search-result-title")].some((e) => e.innerText.includes(key)), key);
    if (seen) break;
    if (t === 5) await page.keyboard.press("Enter");   // 한 번 더
    await wait(page, 500);
  }
  const hit = await page.evaluate((key) => {
    const items = [...document.querySelectorAll(".se-place-map-search-result-item")];
    const k = items.findIndex((it) => (it.querySelector(".se-place-map-search-result-title")?.innerText || "").includes(key));
    if (k < 0) return null;
    items[k].scrollIntoView({ block: "center" });
    const b = items[k].getBoundingClientRect();
    return { k, title: items[k].querySelector(".se-place-map-search-result-title").innerText.trim(), x: b.left + b.width / 2, y: b.top + b.height / 2 };
  }, key);
  if (!hit) throw new Error("검색 결과에 " + key + " 없음");
  const found = hit.title;
  await page.mouse.move(hit.x, hit.y, { label: "hover place result" });
  await wait(page, 400);
  await clickEl(page, ".se-place-map-search-result-item button.se-place-add-button", 0, "add place").catch(async () => {
    await page.evaluate((k) => document.querySelectorAll(".se-place-map-search-result-item")[k].querySelector("button.se-place-add-button")?.click(), hit.k);
  });
  await wait(page, 700);
  await clickEl(page, ".se-popup-placesMap button.se-popup-button-confirm", 0, "confirm place");
  await wait(page, 1500);
  log("  · 지도: " + found);
}

export async function save(page, log) {
  await clickEl(page, "button[class*='save_btn']", 0, "save draft");
  await wait(page, 2500);
  log("· 임시저장 완료");
}

export async function openWriter(page, blogId, log) {
  await page.goto(`https://blog.naver.com/${blogId}/postwrite`, { timeout: 45000 });
  await page.waitForSelector(".se-container, .se-canvas", { timeout: 20000 });
  await wait(page, 2000);
  for (const s of [".se-popup-button-cancel", ".se-help-panel-close-button"]) {
    const vis = await page.evaluate((x) => !!([...document.querySelectorAll(x)].find((e) => e.offsetParent)), s);
    if (vis) { await clickEl(page, s, 0, "close popup"); await wait(page, 700); }
  }
  log("· 에디터 준비");
}

export async function closePopups(page) {
  await page.click("button.nvu_btn_close", { label: "close video uploader" }).catch(() => {});
  for (const sel of [".se-popup-close-button", ".se-popup-button-cancel"]) {
    const vis = await page.evaluate((x) => !!([...document.querySelectorAll(x)].find((e) => e.getClientRects().length)), sel);
    if (vis) { await clickEl(page, sel, 0, "close popup").catch(() => {}); await wait(page, 600); }
  }
  await page.keyboard.press("Escape").catch(() => {});
}

export async function writePost(page, post, log = console.log) {
  await setMobile(page, log);
  await clickEl(page, ".se-documentTitle .se-text-paragraph", 0, "title");
  await type(page, post.title);
  await clickEl(page, ".se-component.se-text:not(.se-documentTitle) .se-text-paragraph", 0, "body");
  await alignCenter(page);
  await writeBlocks(page, post.blocks, post.src || "", log, null);
}

// n번째 사진/영상 컴포넌트의 캡션을 text 로 바꾼다 (kind: "image" | "video")
export async function setCaption(page, kind, n, text) {
  const sel = kind === "video" ? ".se-component.se-video" : ".se-component.se-image";
  const pos = async (what) => page.evaluate(([s, n, what]) => {
    const c = document.querySelectorAll(s)[n];
    if (!c) return null;
    const el = what === "comp" ? (c.querySelector(".se-image-resource, .se-video-container, video, img") || c) : c.querySelector(".se-caption .se-text-paragraph");
    if (!el) return null;
    el.scrollIntoView({ block: "center" });
    const b = el.getBoundingClientRect();
    return [b.left + b.width / 2, b.top + b.height / 2, (c.querySelector(".se-caption .se-text-paragraph")?.innerText || "").replace(/​/g, "")];
  }, [sel, n, what]);
  let r = await pos("comp"); if (!r) throw new Error("컴포넌트 없음 " + kind + n);
  await page.mouse.click(r[0], r[1], { label: "select media" });
  await wait(page, 500);
  for (let attempt = 0; attempt < 3; attempt++) {
    r = await pos("cap"); if (!r) throw new Error("캡션칸 없음 " + kind + n);
    const cur = r[2].trim();
    if (cur === text) return true;
    await page.mouse.click(r[0], r[1], { label: "caption" });
    await wait(page, 200);
    const isPlaceholder = /설명을 입력하세요/.test(cur);
    if (!isPlaceholder && cur) {
      for (let k = 0; k < cur.length + 3; k++) await page.keyboard.press("Delete");
      for (let k = 0; k < cur.length + 3; k++) await page.keyboard.press("Backspace");
    }
    const left = (await pos("cap"))[2].trim();
    if (left && !/설명을 입력하세요/.test(left)) continue;
    await type(page, text);
    await wait(page, 300);
  }
  return ((await pos("cap"))[2].trim() === text);
}

// 본문 중간, text 줄 아래 n번째 빈 줄에 커서를 둔다 (사진·영상 끼워 넣기용)
export async function cursorAfterLine(page, text, down = 2) {
  const r = await page.evaluate((t) => {
    const p = [...document.querySelectorAll(".se-component.se-text .se-text-paragraph")].find((p) => p.innerText.replace(/\u200b/g, "").trim() === t);
    if (!p) return null;
    p.scrollIntoView({ block: "center" });
    const rg = document.createRange(); rg.selectNodeContents(p); const rs = [...rg.getClientRects()]; const b = rs[rs.length - 1];
    return [b.right - 2, b.top + b.height / 2];
  }, text);
  if (!r) throw new Error("줄을 못 찾음: " + text);
  await page.mouse.click(r[0], r[1], { label: "anchor line" });
  await page.keyboard.press("End");
  for (let i = 0; i < down; i++) await page.keyboard.press("ArrowDown");
  await wait(page, 200);
}

export async function writeBlocks(page, blocks, src, log = console.log, prev = null, { skip = [] } = {}) {
  for (const [i, b] of blocks.entries()) {
    if (skip.includes(b.type)) { log(`· ${i + 1}/${blocks.length} ${b.type} 건너뜀`); continue; }
    try {
      if (prev === "text") {
        if (b.type === "text" || b.type === "tags") await enter(page, 3);
        else if (["image", "video", "sticker"].includes(b.type)) await enter(page, 2);
        else if (b.type === "heading") await enter(page, 3);
      }
      const f = b.file ? (b.file.startsWith("/") ? b.file : src + b.file) : null;
      if (b.type === "heading") await quote(page, [b.text], HEAD_STYLE, { bold: true });
      else if (b.type === "info") await quote(page, b.items, INFO_STYLE, { bold: true, size: 15 });
      else if (b.type === "menu") await quote(page, b.items, MENU_STYLE, { bold: true, size: 16 });
      else if (b.type === "text" || b.type === "tags") await text(page, b.text);
      else if (b.type === "image") await image(page, f, b.caption, log);
      else if (b.type === "video") await video(page, f, b.caption, log);
      else if (b.type === "sticker") await sticker(page, b.pack, b.index, log);
      else if (b.type === "place") await place(page, b.query, log, b.key);
      log(`· ${i + 1}/${blocks.length} ${b.type} 완료`);
    } catch (e) {
      log(`  ! ${i + 1}번째 블록(${b.type}) 오류: ${String(e.message || e).slice(0, 120)}`);
      await closePopups(page);
    }
    prev = b.type;
  }
}
