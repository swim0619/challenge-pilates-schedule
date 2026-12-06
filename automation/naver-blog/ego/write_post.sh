#!/bin/sh
# 에고라이트로 post.json 을 새 글로 쓰고 임시저장한다.  사용: ego/write_post.sh <post.json 절대경로> <taskSpace id 또는 new>
POST="$1"; SPACE="${2:-new}"
ego-browser nodejs <<JS
const fs = await import("node:fs/promises");
const E = await import("$(cd "$(dirname "$0")" && pwd)/egoed.mjs?t=" + Date.now());
let task;
if ("$SPACE" === "new") task = await taskSpace("네이버 블로그 글쓰기");
else {
  const e = (await listTaskSpaces()).find((s) => s.id === Number("$SPACE"));
  task = !e ? await taskSpace("네이버 블로그 글쓰기") : e.ownership === "user" ? await claimTaskSpace(e.id)
       : e.ownership === "agentDelegatedToUser" ? await takeOverTaskSpace(e.id) : await taskSpace(e.id);
}
const page = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
const log = (m) => console.log(m);
const post = JSON.parse(await fs.readFile("$POST", "utf8"));
await E.openWriter(page, "finno1", log);
await E.writePost(page, post, log);
await E.save(page, log);
console.log("space", task.spaceId);
JS
