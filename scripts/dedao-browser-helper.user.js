// ==UserScript==
// @name         Reading Synthesis - 得到网页笔记本地导出助手
// @namespace    https://github.com/sysuyep/reading-synthesis
// @version      0.1.0
// @description  在用户自行登录的得到网页笔记页，将当前页面已加载的划线与想法整理为标准 JSON 文件供本地导入，不采集账号凭证。
// @match        https://www.dedao.cn/*
// @grant        none
// ==/UserScript==

(function () {
  "use strict";

  function extractNotesFromPage() {
    const titleEl =
      document.querySelector("h1") ||
      document.querySelector('[class*="book-title"]') ||
      document.querySelector('[class*="title"]');
    const title = (titleEl ? titleEl.textContent : document.title || "得到电子书").trim();

    const cards = Array.from(
      document.querySelectorAll('[class*="note-item"], [class*="highlight"], article, li')
    );
    const notes = [];
    const seen = new Set();

    for (const card of cards) {
      const quoteEl = card.querySelector('[class*="quote"], [class*="origin"], blockquote');
      const thoughtEl = card.querySelector('[class*="thought"], [class*="comment"], [class*="note-content"]');
      const chapterEl = card.querySelector('[class*="chapter"]');
      const quote = (quoteEl ? quoteEl.textContent : "").trim();
      const note = (thoughtEl ? thoughtEl.textContent : "").trim();
      if (!quote && !note) continue;
      const key = quote.slice(0, 64) + "|" + note.slice(0, 64);
      if (seen.has(key)) continue;
      seen.add(key);
      notes.push({
        chapter: (chapterEl ? chapterEl.textContent : "未分章节").trim(),
        quote,
        note,
      });
    }

    return {
      source: "dedao_web_dom",
      exported_at: new Date().toISOString(),
      title,
      author: "",
      notes,
    };
  }

  function downloadJson(payload) {
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = (payload.title || "dedao-notes").replace(/[\\/:*?"<>|]/g, "_") + ".json";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  function mountButton() {
    if (document.getElementById("rs-dedao-export-btn")) return;
    const btn = document.createElement("button");
    btn.id = "rs-dedao-export-btn";
    btn.textContent = "导出笔记 JSON（Reading Synthesis）";
    Object.assign(btn.style, {
      position: "fixed",
      right: "20px",
      bottom: "20px",
      zIndex: "99999",
      padding: "10px 14px",
      borderRadius: "8px",
      border: "1px solid #d6cfc4",
      background: "#faf8f4",
      color: "#1e1c1a",
      fontSize: "13px",
      cursor: "pointer",
      boxShadow: "0 4px 14px rgba(0, 0, 0, 0.08)",
    });
    btn.addEventListener("click", () => {
      const payload = extractNotesFromPage();
      if (!payload.notes.length) {
        window.alert("当前页面未检测到已展开的笔记条目，请先打开书籍笔记列表并滚动加载后再点击。");
        return;
      }
      downloadJson(payload);
    });
    document.body.appendChild(btn);
  }

  window.addEventListener("load", () => setTimeout(mountButton, 1200));
})();
