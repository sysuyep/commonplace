#!/usr/bin/env node
import fs from 'node:fs/promises';
import path from 'node:path';
import vm from 'node:vm';

const ROOT = import.meta.dirname;
const WEB_CSS_PATH = path.resolve(ROOT, '..', 'web', 'src', 'styles.css');
const CLIENT_SRC_PATH = path.join(ROOT, 'client-src', 'plugin-client.js');
const ICONS_DIR = path.resolve(ROOT, '..', 'src', 'commonplace', 'assets', 'icons');

/**
 * 将主工程 web/src/styles.css 严格作用域化至 .rs-dsh-root，
 * 避免 DeepSeek Harness 宿主样式污染阅读馆排版，同时不向侧栏泄漏任何全局样式。
 */
function scopeCss(rawCss, scopeSelector = '.rs-dsh-root') {
  const noComments = rawCss.replace(/\/\*[\s\S]*?\*\//g, '');
  let i = 0;
  const n = noComments.length;

  function parseBlock() {
    let out = '';
    while (i < n) {
      while (i < n && /\s/.test(noComments[i])) i++;
      if (i >= n || noComments[i] === '}') break;

      if (noComments[i] === '@') {
        const start = i;
        while (i < n && noComments[i] !== '{' && noComments[i] !== ';') i++;
        if (noComments[i] === ';') {
          out += noComments.slice(start, i + 1) + '\n';
          i++;
          continue;
        }
        let atHeader = noComments.slice(start, i).trim();
        i++; // skip '{'
        if (/^@((-webkit-)?keyframes|font-face)\b/i.test(atHeader)) {
          let depth = 1;
          const bodyStart = i;
          while (i < n && depth > 0) {
            if (noComments[i] === '{') depth++;
            else if (noComments[i] === '}') depth--;
            i++;
          }
          const body = noComments.slice(bodyStart, i - 1);
          out += `${atHeader} {${body}}\n`;
        } else {
          // 在 DSH 嵌入式工作区内，将媒体宽度断点转为容器宽度断点，确保侧栏展开时正确适配
          if (atHeader.startsWith('@media (')) {
            atHeader = atHeader.replace('@media (', '@container rs-gallery (');
          }
          const inner = parseBlock();
          if (noComments[i] === '}') i++;
          out += `${atHeader} {\n${inner}}\n`;
        }
        continue;
      }

      const selStart = i;
      while (i < n && noComments[i] !== '{' && noComments[i] !== '}') i++;
      if (i >= n || noComments[i] === '}') break;
      const selectorText = noComments.slice(selStart, i).trim();
      i++; // skip '{'
      const bodyStart = i;
      let depth = 1;
      while (i < n && depth > 0) {
        if (noComments[i] === '{') depth++;
        else if (noComments[i] === '}') depth--;
        i++;
      }
      let body = noComments.slice(bodyStart, i - 1).trim();

      const scopedSelectors = selectorText
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
        .map((sel) => {
          if (sel === ':root' || sel === 'html' || sel === 'body' || sel === 'html, body') {
            return scopeSelector;
          }
          if (sel === '*' || sel === '*::before' || sel === '*::after') {
            return `${scopeSelector} ${sel}`;
          }
          return `${scopeSelector} ${sel}`;
        });

      // 弹窗遮罩、抽屉、全图灯箱、浮层引文与轻提示条限定在插件主面板容器内，避免遮挡 DSH 左侧栏
      if (
        selectorText === '.modal-backdrop' ||
        selectorText === '.toast-bar' ||
        selectorText === '.drawer-backdrop' ||
        selectorText === '.lightbox-backdrop' ||
        selectorText === '.cite-popover'
      ) {
        body = body.replace(/position:\s*fixed/g, 'position: absolute');
      }

      out += `${scopedSelectors.join(', ')} { ${body} }\n`;
    }
    return out;
  }

  const scoped = parseBlock();
  const containerShell = `
${scopeSelector} {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
  container: rs-gallery / inline-size;
  text-align: left;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}
${scopeSelector} .rs-dsh-scroll {
  width: 100%;
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
}
${scopeSelector} .topbar-inner {
  padding-left: max(32px, var(--dsh-frame-leading-clearance, 0px));
}
${scopeSelector} .topbar button,
${scopeSelector} .topbar a {
  -webkit-app-region: no-drag;
}
${scopeSelector} svg {
  display: inline-block;
  vertical-align: middle;
}
${scopeSelector} .lightbox-dialog {
  max-width: 100%;
  max-height: 100%;
}
${scopeSelector} .modal-sheet {
  max-height: min(640px, 100%);
}
${scopeSelector} .cite-popover {
  max-width: calc(100% - 24px);
}
@container rs-gallery (max-width: 960px) {
  ${scopeSelector} .topbar-inner {
    padding-left: max(20px, var(--dsh-frame-leading-clearance, 0px));
  }
}
@container rs-gallery (max-width: 640px) {
  ${scopeSelector} .topbar-inner {
    padding-left: max(12px, var(--dsh-frame-leading-clearance, 0px));
  }
}
`;

  return `${scoped}\n${containerShell}`;
}

function transformExport(source) {
  return source.replace(
    /export\s+function\s+createDshReadingGalleryPlugin\b/,
    'exports.createDshReadingGalleryPlugin = function createDshReadingGalleryPlugin'
  );
}

async function build() {
  const rawCss = await fs.readFile(WEB_CSS_PATH, 'utf8');
  const cssText = scopeCss(rawCss, '.rs-dsh-root');
  const zhLocale = JSON.parse(await fs.readFile(path.join(ROOT, 'locale', 'zh.json'), 'utf8'));
  const enLocale = JSON.parse(await fs.readFile(path.join(ROOT, 'locale', 'en.json'), 'utf8'));
  const doubanB64 = (await fs.readFile(path.join(ICONS_DIR, 'douban.png'))).toString('base64');
  const wereadB64 = (await fs.readFile(path.join(ICONS_DIR, 'weread.png'))).toString('base64');
  const icons = {
    douban: `data:image/png;base64,${doubanB64}`,
    weread: `data:image/png;base64,${wereadB64}`,
  };
  const clientSrc = transformExport(await fs.readFile(CLIENT_SRC_PATH, 'utf8'));

  const bundle = `/* Built by dsh-reading-gallery/build-client.mjs — 书斋 · 个人阅读馆 DSH 客户端插件 */
window.__ModuleLoader__.load({
  id: 'dsh-reading-gallery',
  factory(hostRequire) {
    'use strict';
    const __CSS__ = ${JSON.stringify(cssText)};
    const __LOCALES__ = ${JSON.stringify({ zh: zhLocale, en: enLocale })};
    const __ICONS__ = ${JSON.stringify(icons)};
    const module = { exports: {} };
    const exports = module.exports;
    const require = (spec) => hostRequire(spec);
${clientSrc}
    return exports.createDshReadingGalleryPlugin({ cssText: __CSS__, locales: __LOCALES__, icons: __ICONS__ });
  }
});
`;

  // 严格语法校验，防止打包后运行时报 SyntaxError
  new vm.Script(bundle, { filename: 'client.js' });
  await fs.writeFile(path.join(ROOT, 'client.js'), bundle, 'utf8');
  console.log(
    `Built dsh-reading-gallery client.js (${(Buffer.byteLength(bundle) / 1024).toFixed(1)} KB, scoped CSS ${(Buffer.byteLength(cssText) / 1024).toFixed(1)} KB).`
  );
}

await build();
