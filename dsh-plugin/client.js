/* Built by dsh-reading-gallery/build-client.mjs — 书斋 · 个人阅读馆 DSH 客户端插件 */
window.__ModuleLoader__.load({
  id: 'dsh-reading-gallery',
  factory(hostRequire) {
    'use strict';
    const __CSS__ = "@font-face {\n  font-family: \"Newsreader\";\n  font-style: italic;\n  font-weight: 500;\n  font-display: swap;\n  src: url(data:font/woff2;base64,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) format(\"woff2\");\n}\n.rs-dsh-root { --bg: #eceff3;\n  --bg-subtle: #e1e6ee;\n  --paper: #ffffff;\n  --paper-soft: #f6f8fb;\n  --paper-wash: #f4f6f9;\n  --ink: #171b22;\n  --ink-body: #252c37;\n  --ink-2: #4a5260;\n  --ink-3: #768091;\n  --line: rgba(23, 27, 34, 0.085);\n  --line-strong: rgba(23, 27, 34, 0.15);\n  --accent: #1e4b7a;\n  --accent-soft: rgba(30, 75, 122, 0.085);\n\n  --rel-origin: #525d6d;\n  --rel-origin-soft: rgba(82, 93, 109, 0.11);\n  --rel-extend: #1e4b7a;\n  --rel-extend-soft: rgba(30, 75, 122, 0.1);\n  --rel-revise: #945b1e;\n  --rel-revise-soft: rgba(148, 91, 30, 0.11);\n  --rel-parallel: #1d6952;\n  --rel-parallel-soft: rgba(29, 105, 82, 0.1);\n  --rel-counter: #983636;\n  --rel-counter-soft: rgba(152, 54, 54, 0.1);\n\n  --m-ink: #1e4b7a;\n  --m-shade: #1e4b7a;\n  --m-page: #ffffff;\n  --m-glow: #e4a138;\n\n  --serif: \"Noto Serif SC\", \"Source Han Serif SC\", \"Songti SC\", \"STSong\", Georgia, serif;\n  --en-serif: Georgia, \"Times New Roman\", \"Noto Serif SC\", serif;\n  --sans: \"Noto Sans SC\", \"PingFang SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif;\n  --shadow-card: 0 1px 2px rgba(23, 27, 34, 0.04), 0 8px 22px -10px rgba(23, 27, 34, 0.08);\n  --shadow-sheet: 0 1px 2px rgba(20, 25, 32, 0.04), 0 8px 24px -12px rgba(20, 25, 32, 0.08);\n  --shadow-lift: 0 4px 12px -2px rgba(30, 75, 122, 0.12), 0 14px 28px -10px rgba(23, 27, 34, 0.13);\n  --shadow-book: 0 14px 28px rgba(15, 20, 30, 0.28), 0 4px 10px rgba(15, 20, 30, 0.16);\n  --ease: cubic-bezier(0.22, 1, 0.36, 1); }\n.rs-dsh-root *, .rs-dsh-root *::before, .rs-dsh-root *::after { box-sizing: border-box; }\n.rs-dsh-root, .rs-dsh-root { margin: 0;\n  padding: 0;\n  background: var(--bg);\n  color: var(--ink);\n  font-family: var(--sans);\n  line-height: 1.65;\n  -webkit-font-smoothing: antialiased;\n  overflow-x: hidden; }\n.rs-dsh-root a { color: inherit;\n  text-decoration: none; }\n.rs-dsh-root button { font-family: inherit;\n  color: inherit; }\n.rs-dsh-root .tabular { font-variant-numeric: tabular-nums; }\n.rs-dsh-root .topbar { position: sticky;\n  top: 0;\n  z-index: 40;\n  background: rgba(236, 239, 243, 0.88);\n  backdrop-filter: blur(18px);\n  -webkit-backdrop-filter: blur(18px);\n  border-bottom: 1px solid var(--line); }\n.rs-dsh-root .topbar-inner { max-width: 1180px;\n  margin: 0 auto;\n  height: 62px;\n  padding: 0 32px;\n  display: grid;\n  grid-template-columns: 1fr auto 1fr;\n  align-items: center;\n  gap: 16px; }\n.rs-dsh-root .brand-group { display: inline-flex;\n  align-items: center;\n  gap: 10px;\n  min-width: 0; }\n.rs-dsh-root .brand { display: inline-flex;\n  align-items: center;\n  gap: 9px;\n  cursor: pointer;\n  background: none;\n  border: none;\n  padding: 4px 2px;\n  text-align: left;\n  flex-shrink: 0; }\n.rs-dsh-root .brand-title { font-family: var(--serif);\n  font-size: 18.5px;\n  font-weight: 700;\n  letter-spacing: 0.09em;\n  color: var(--ink); }\n.rs-dsh-root .brand-divider { color: var(--ink-3);\n  font-size: 14px;\n  opacity: 0.65;\n  line-height: 1; }\n.rs-dsh-root .brand-wordmark { font-family: \"Newsreader\", Georgia, serif;\n  font-style: italic;\n  font-weight: 500;\n  font-size: 17px;\n  letter-spacing: 0.01em;\n  color: var(--accent);\n  line-height: 1;\n  padding-top: 1px; }\n@container rs-gallery (max-width: 780px) {\n.rs-dsh-root .brand-divider, .rs-dsh-root .brand-wordmark { display: none; }\n}\n.rs-dsh-root .source-trigger, .rs-dsh-root .icon-btn { appearance: none;\n  width: 32px;\n  height: 32px;\n  padding: 0;\n  border-radius: 8px;\n  border: 1px solid transparent;\n  background: transparent;\n  color: var(--ink-2);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  flex-shrink: 0;\n  transition: background 180ms var(--ease), color 180ms var(--ease), border-color 180ms var(--ease); }\n.rs-dsh-root .source-trigger:hover, .rs-dsh-root .icon-btn:hover { background: rgba(255, 255, 255, 0.86);\n  border-color: var(--line-strong);\n  color: var(--ink); }\n.rs-dsh-root .source-trigger:focus-visible, .rs-dsh-root .icon-btn:focus-visible { outline: 2px solid var(--accent);\n  outline-offset: 2px; }\n.rs-dsh-root .source-trigger-icon { width: 15px;\n  height: 15px;\n  flex-shrink: 0;\n  color: currentColor; }\n.rs-dsh-root .nav { display: flex;\n  align-items: center;\n  gap: 34px;\n  height: 100%; }\n.rs-dsh-root .nav-tab { position: relative;\n  height: 62px;\n  padding: 0 4px;\n  background: none;\n  border: none;\n  cursor: pointer;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  font-weight: 500;\n  letter-spacing: 0.06em;\n  color: var(--ink-3);\n  display: inline-flex;\n  align-items: center;\n  white-space: nowrap;\n  transition: color 200ms var(--ease); }\n.rs-dsh-root .nav-tab:hover { color: var(--ink); }\n.rs-dsh-root .nav-tab.active { color: var(--ink);\n  font-weight: 600; }\n.rs-dsh-root .nav-tab.active::after { content: \"\";\n  position: absolute;\n  left: 0;\n  right: 0;\n  bottom: 0;\n  height: 2px;\n  background: var(--accent);\n  border-radius: 2px 2px 0 0; }\n.rs-dsh-root .topbar-meta { justify-self: end;\n  font-size: 12.5px;\n  color: var(--ink-3);\n  display: inline-flex;\n  align-items: center;\n  gap: 6px;\n  white-space: nowrap; }\n.rs-dsh-root .topbar-mode-tag { display: inline-flex;\n  align-items: center;\n  height: 24px;\n  padding: 0 9px;\n  margin-right: 2px;\n  border-radius: 999px;\n  border: 1px solid var(--line);\n  background: rgba(255, 255, 255, 0.56);\n  color: var(--ink-3);\n  font-size: 11.5px;\n  font-weight: 500;\n  line-height: 1;\n  letter-spacing: 0.02em;\n  white-space: nowrap;\n  cursor: default;\n  user-select: none; }\n.rs-dsh-root .icon-btn:disabled { opacity: 0.5;\n  cursor: default; }\n.rs-dsh-root .spin { animation: spin 900ms linear infinite; }\n@keyframes spin {\n  from {\n    transform: rotate(0deg);\n  }\n  to {\n    transform: rotate(360deg);\n  }\n}\n.rs-dsh-root .stage { max-width: 1180px;\n  margin: 0 auto;\n  padding: 28px 32px 84px; }\n.rs-dsh-root .page-header { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap;\n  margin-bottom: 24px; }\n.rs-dsh-root .page-heading-group { display: flex;\n  align-items: baseline;\n  gap: 14px; }\n.rs-dsh-root .page-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 28px;\n  font-weight: 700;\n  letter-spacing: 0.04em;\n  line-height: 1.25;\n  color: var(--ink); }\n.rs-dsh-root .page-count { font-size: 13.5px;\n  color: var(--ink-3); }\n.rs-dsh-root .book-cover-frame { position: relative;\n  border-radius: 3px 6px 6px 3px;\n  overflow: hidden;\n  background: #d8dde4;\n  box-shadow: var(--shadow-book);\n  flex-shrink: 0;\n  transition: transform 380ms var(--ease), box-shadow 380ms var(--ease); }\n.rs-dsh-root .book-cover-frame::after { content: \"\";\n  position: absolute;\n  inset: 0;\n  pointer-events: none;\n  background: linear-gradient(\n    90deg,\n    rgba(255, 255, 255, 0.28) 0%,\n    rgba(0, 0, 0, 0.16) 3.5%,\n    rgba(255, 255, 255, 0.14) 6%,\n    transparent 14%,\n    transparent 94%,\n    rgba(0, 0, 0, 0.09) 100%\n  );\n  border-radius: inherit; }\n.rs-dsh-root .book-cover-frame img { width: 100%;\n  height: 100%;\n  object-fit: cover;\n  display: block;\n  pointer-events: none;\n  user-select: none; }\n.rs-dsh-root .shelf-wrap { max-width: 920px;\n  margin: 0 auto; }\n.rs-dsh-root .filter-panel { display: flex;\n  flex-direction: column;\n  gap: 10px;\n  margin-bottom: 22px; }\n.rs-dsh-root .filter-row { display: grid;\n  grid-template-columns: 44px minmax(0, 1fr) auto;\n  align-items: center;\n  gap: 10px; }\n.rs-dsh-root .filter-axis-label { font-size: 12px;\n  font-weight: 600;\n  color: var(--ink-3);\n  letter-spacing: 0.04em;\n  white-space: nowrap; }\n.rs-dsh-root .filter-chips { display: flex;\n  align-items: center;\n  gap: 7px;\n  flex-wrap: wrap; }\n.rs-dsh-root .filter-row > .filter-chips:last-child { grid-column: 2 / -1; }\n.rs-dsh-root .f-chip { appearance: none;\n  border: 1px solid var(--line);\n  background: var(--paper);\n  color: var(--ink-2);\n  border-radius: 999px;\n  padding: 4px 13px;\n  font-size: 12.5px;\n  font-weight: 500;\n  cursor: pointer;\n  display: inline-flex;\n  align-items: center;\n  gap: 5px;\n  white-space: nowrap;\n  box-shadow: 0 1px 2px rgba(23, 27, 34, 0.03);\n  transition: all 160ms var(--ease); }\n.rs-dsh-root .f-chip:hover { border-color: rgba(30, 75, 122, 0.45);\n  color: var(--accent); }\n.rs-dsh-root .f-chip.is-active { background: var(--accent);\n  border-color: var(--accent);\n  color: #ffffff;\n  box-shadow: 0 2px 8px rgba(30, 75, 122, 0.22); }\n.rs-dsh-root .f-chip-num { font-size: 11px;\n  opacity: 0.68; }\n.rs-dsh-root .f-chip.is-active .f-chip-num { opacity: 0.9; }\n.rs-dsh-root .month-substrip { margin-left: 54px;\n  display: flex;\n  align-items: center;\n  gap: 6px;\n  flex-wrap: wrap; }\n.rs-dsh-root .m-chip { appearance: none;\n  border: 1px solid var(--line);\n  background: rgba(255, 255, 255, 0.58);\n  color: var(--ink-2);\n  border-radius: 999px;\n  padding: 3px 11px;\n  font-size: 12px;\n  font-weight: 500;\n  display: inline-flex;\n  align-items: center;\n  gap: 5px;\n  white-space: nowrap;\n  cursor: pointer;\n  transition: all 150ms var(--ease); }\n.rs-dsh-root .m-chip:hover { background: var(--paper);\n  border-color: rgba(30, 75, 122, 0.35);\n  color: var(--ink); }\n.rs-dsh-root .m-chip.is-active { background: var(--accent-soft);\n  border-color: rgba(30, 75, 122, 0.28);\n  color: var(--accent);\n  font-weight: 600; }\n.rs-dsh-root .m-chip-num { font-size: 11px;\n  font-weight: 400;\n  color: var(--ink-3);\n  opacity: 0.85; }\n.rs-dsh-root .m-chip.is-active .m-chip-num { color: var(--accent);\n  opacity: 0.92; }\n.rs-dsh-root .filter-row-right { display: inline-flex;\n  align-items: center;\n  gap: 10px; }\n.rs-dsh-root .layout-mini-toggle { display: inline-flex;\n  align-items: center;\n  padding: 2px;\n  border-radius: 999px;\n  background: rgba(255, 255, 255, 0.72);\n  border: 1px solid var(--line);\n  gap: 2px; }\n.rs-dsh-root .layout-mini-btn { appearance: none;\n  border: none;\n  background: transparent;\n  color: var(--ink-3);\n  font-size: 11.5px;\n  font-weight: 500;\n  padding: 3px 10px;\n  border-radius: 999px;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: all 160ms var(--ease); }\n.rs-dsh-root .layout-mini-btn.is-active { background: var(--paper);\n  color: var(--ink);\n  font-weight: 600;\n  box-shadow: 0 1px 2px rgba(23, 27, 34, 0.08); }\n.rs-dsh-root .ribbon-list { position: relative;\n  display: flex;\n  flex-direction: column;\n  gap: 18px; }\n.rs-dsh-root .ribbon-list.is-stacked { display: block;\n  perspective: 1400px;\n  user-select: none; }\n.rs-dsh-root .ribbon-card { position: relative;\n  display: grid;\n  grid-template-columns: minmax(0, 1fr) 124px;\n  align-items: center;\n  gap: 36px;\n  padding: 24px 40px 24px 36px;\n  border-radius: 18px;\n  border: none;\n  background:\n    radial-gradient(\n      ellipse 88% 56% at 50% 8%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.24) 0%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.08) 42%,\n      transparent 72%\n    ),\n    radial-gradient(\n      ellipse 74% 38% at 50% 106%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.26) 0%,\n      transparent 64%\n    ),\n    radial-gradient(\n      ellipse 52% 84% at 18% 44%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.09) 0%,\n      transparent 72%\n    ),\n    linear-gradient(\n      172deg,\n      rgb(var(--ribbon-mid)) 0%,\n      rgb(var(--ribbon-mid)) 16%,\n      rgb(var(--ribbon-deep)) 100%\n    );\n  overflow: hidden;\n  cursor: pointer;\n  text-align: left;\n  width: 100%;\n  color: #ffffff;\n  box-shadow:\n    inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.3),\n    inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.16),\n    inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.14),\n    0 -4px 12px rgba(var(--ribbon-deep), 0.14),\n    0 12px 24px -8px rgba(var(--ribbon-mid), 0.38);\n  transform-origin: center top; }\n.rs-dsh-root .ribbon-list:not(.is-stacked) .ribbon-card { transition: transform 240ms var(--ease), box-shadow 240ms var(--ease); }\n.rs-dsh-root .ribbon-list:not(.is-stacked) .ribbon-card:hover { transform: translateY(-3px);\n  box-shadow:\n    inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.36),\n    inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.22),\n    inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.18),\n    0 20px 38px -10px rgba(var(--ribbon-mid), 0.44),\n    0 6px 14px rgba(var(--ribbon-deep), 0.16); }\n.rs-dsh-root .ribbon-list:not(.is-stacked) .ribbon-card:hover .book-cover-frame { transform: translateY(-4px) scale(1.03); }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-card { position: absolute;\n  top: 0;\n  left: 0;\n  right: 0;\n  min-height: 204px;\n  align-items: start;\n  padding: 18px 40px 22px 36px;\n  box-shadow:\n    inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.34),\n    inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.16),\n    inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.15),\n    0 -8px 20px rgba(15, 22, 34, 0.22),\n    0 14px 28px -6px rgba(var(--ribbon-mid), 0.38); }\n.rs-dsh-root .ribbon-list.is-stacked.is-animating .ribbon-card { will-change: transform; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-eyebrow { margin-bottom: 6px;\n  line-height: 1.35; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-title-row { margin-bottom: 8px;\n  gap: 6px 14px; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-title { font-size: 24px;\n  line-height: 1.28; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-card.is-active-card { box-shadow:\n    inset 0 1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.38),\n    inset 0 -1px 0 rgba(var(--ribbon-tint, 215, 228, 248), 0.22),\n    inset 0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.2),\n    0 22px 40px -10px rgba(var(--ribbon-mid), 0.46),\n    0 6px 14px rgba(var(--ribbon-deep), 0.16); }\n.rs-dsh-root .ribbon-remove-btn { position: absolute;\n  top: 11px;\n  right: 11px;\n  z-index: 6;\n  width: 28px;\n  height: 28px;\n  border-radius: 50%;\n  border: 1px solid rgba(255, 255, 255, 0.26);\n  background: rgba(15, 20, 30, 0.44);\n  color: rgba(255, 255, 255, 0.92);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  opacity: 0;\n  pointer-events: none;\n  transition: opacity 160ms var(--ease), background 160ms var(--ease), border-color 160ms var(--ease), transform 160ms var(--ease); }\n.rs-dsh-root .ribbon-card:hover .ribbon-remove-btn, .rs-dsh-root .ribbon-card.is-active-card .ribbon-remove-btn, .rs-dsh-root .ribbon-remove-btn:focus-visible { opacity: 1;\n  pointer-events: auto; }\n.rs-dsh-root .ribbon-remove-btn:hover { background: rgba(34, 68, 105, 0.88);\n  border-color: rgba(255, 255, 255, 0.45);\n  transform: scale(1.06); }\n.rs-dsh-root .ribbon-theme-pill { padding: 1px 9px;\n  border-radius: 999px;\n  font-size: 11px;\n  background: rgba(255, 255, 255, 0.16);\n  border: 1px solid rgba(255, 255, 255, 0.24);\n  color: rgba(255, 255, 255, 0.96); }\n.rs-dsh-root .ribbon-wm { position: absolute;\n  inset: 0;\n  z-index: 1;\n  pointer-events: none;\n  overflow: hidden; }\n.rs-dsh-root .ribbon-wm::before { content: \"\";\n  position: absolute;\n  inset: -6% -2%;\n  background-image: var(--wm-img);\n  background-size: cover;\n  background-position: 70% 34%;\n  opacity: 0.16; }\n.rs-dsh-root .ribbon-wm::after { content: \"\";\n  position: absolute;\n  inset: 0;\n  background:\n    radial-gradient(\n      ellipse 88% 56% at 50% 8%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.2) 0%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.06) 42%,\n      transparent 72%\n    ),\n    radial-gradient(\n      ellipse 74% 38% at 50% 106%,\n      rgba(var(--ribbon-tint, 215, 228, 248), 0.22) 0%,\n      transparent 64%\n    ),\n    linear-gradient(\n      102deg,\n      rgba(var(--ribbon-mid), 0.9) 0%,\n      rgba(var(--ribbon-mid), 0.64) 40%,\n      rgba(var(--ribbon-deep), 0.1) 76%,\n      rgba(var(--ribbon-deep), 0.18) 100%\n    ); }\n.rs-dsh-root .ribbon-glare { display: none;\n  position: absolute;\n  inset: 0;\n  pointer-events: none;\n  z-index: 2;\n  background: radial-gradient(\n    320px circle at var(--mx, 44%) var(--my, 28%),\n    rgba(var(--ribbon-tint, 215, 228, 248), 0.22) 0%,\n    rgba(var(--ribbon-tint, 215, 228, 248), 0.06) 44%,\n    transparent 70%\n  ); }\n.rs-dsh-root .ribbon-card:hover .ribbon-glare, .rs-dsh-root .ribbon-card.is-active-card .ribbon-glare { display: block; }\n.rs-dsh-root .ribbon-content { position: relative;\n  z-index: 4;\n  min-width: 0;\n  color: #ffffff; }\n.rs-dsh-root .ribbon-eyebrow { display: flex;\n  align-items: center;\n  gap: 9px;\n  font-size: 12.5px;\n  color: rgba(255, 255, 255, 0.84);\n  margin-bottom: 10px;\n  flex-wrap: wrap;\n  letter-spacing: 0.02em; }\n.rs-dsh-root .ribbon-title-row { display: flex;\n  align-items: baseline;\n  gap: 14px;\n  flex-wrap: wrap;\n  margin-bottom: 10px; }\n.rs-dsh-root .ribbon-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 26px;\n  font-weight: 700;\n  line-height: 1.28;\n  color: #ffffff;\n  letter-spacing: 0.03em;\n  text-shadow: 0 1px 8px rgba(10, 15, 24, 0.18); }\n.rs-dsh-root .ribbon-author { font-family: var(--serif);\n  font-size: 14.5px;\n  color: rgba(255, 255, 255, 0.86); }\n.rs-dsh-root .ribbon-liner { margin: 0;\n  font-family: var(--serif);\n  font-size: 15px;\n  line-height: 1.78;\n  color: rgba(255, 255, 255, 0.92);\n  max-width: 640px;\n  display: -webkit-box;\n  -webkit-line-clamp: 2;\n  -webkit-box-orient: vertical;\n  overflow: hidden; }\n.rs-dsh-root .ribbon-cover-wrap { position: relative;\n  z-index: 4;\n  display: flex;\n  justify-content: flex-end; }\n.rs-dsh-root .ribbon-cover { width: 104px;\n  height: 150px;\n  margin-top: 2px;\n  box-shadow:\n    0 6px 14px rgba(10, 18, 30, 0.16),\n    0 1px 4px rgba(10, 18, 30, 0.1),\n    0 0 0 1px rgba(var(--ribbon-tint, 215, 228, 248), 0.3); }\n.rs-dsh-root .reader-wrap { max-width: 820px;\n  margin: 0 auto; }\n.rs-dsh-root .reader-nav-bar { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap;\n  margin-bottom: 20px; }\n.rs-dsh-root .back-link { appearance: none;\n  border: none;\n  background: transparent;\n  padding: 6px 2px;\n  font-size: 14px;\n  color: var(--ink-2);\n  cursor: pointer;\n  display: inline-flex;\n  align-items: center;\n  gap: 6px;\n  transition: color 180ms var(--ease); }\n.rs-dsh-root .back-link:hover { color: var(--ink); }\n.rs-dsh-root .reader-source-links { display: flex;\n  align-items: center;\n  gap: 10px;\n  font-size: 12.5px;\n  color: var(--ink-3);\n  flex-wrap: wrap; }\n.rs-dsh-root .platform-btn.is-compact { padding: 5px 11px 5px 7px;\n  font-size: 12px;\n  gap: 6px; }\n.rs-dsh-root .platform-btn.is-compact .platform-icon-img { width: 17px;\n  height: 17px;\n  border-radius: 4px; }\n.rs-dsh-root .reading-sheet { background: var(--paper);\n  border: 1px solid var(--line);\n  border-radius: 18px;\n  overflow: hidden;\n  box-shadow: var(--shadow-card); }\n.rs-dsh-root .book-masthead { position: relative;\n  display: grid;\n  grid-template-columns: 126px minmax(0, 1fr);\n  gap: 30px;\n  align-items: center;\n  padding: 38px 54px 34px;\n  overflow: hidden;\n  border-bottom: 1px solid var(--line);\n  background: var(--card-tint); }\n.rs-dsh-root .masthead-bg { position: absolute;\n  inset: -24px;\n  background-size: cover;\n  background-position: 20% 45%;\n  filter: blur(26px) saturate(1.3);\n  opacity: 0.42;\n  pointer-events: none; }\n.rs-dsh-root .masthead-veil { position: absolute;\n  inset: 0;\n  background: linear-gradient(\n    108deg,\n    rgba(var(--card-rgb), 0.72) 0%,\n    rgba(255, 255, 255, 0.86) 52%,\n    rgba(255, 255, 255, 0.94) 100%\n  );\n  pointer-events: none; }\n.rs-dsh-root .masthead-cover { position: relative;\n  z-index: 2;\n  width: 126px;\n  height: 182px; }\n.rs-dsh-root .masthead-info { position: relative;\n  z-index: 2;\n  min-width: 0; }\n.rs-dsh-root .masthead-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 32px;\n  font-weight: 700;\n  line-height: 1.24;\n  color: var(--ink); }\n.rs-dsh-root .masthead-sub { margin: 6px 0 0;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  color: var(--ink-2); }\n.rs-dsh-root .masthead-meta { margin-top: 14px;\n  font-size: 13px;\n  color: var(--ink-3);\n  display: flex;\n  flex-wrap: wrap;\n  gap: 6px 16px; }\n.rs-dsh-root .masthead-bridge { margin-top: 16px;\n  display: flex;\n  align-items: center;\n  gap: 12px;\n  flex-wrap: wrap; }\n.rs-dsh-root .subtle-chip { appearance: none;\n  border: 1px solid var(--line-strong);\n  background: rgba(255, 255, 255, 0.88);\n  border-radius: 999px;\n  padding: 6px 15px;\n  font-size: 12.5px;\n  font-weight: 500;\n  color: var(--accent);\n  cursor: pointer;\n  display: inline-flex;\n  align-items: center;\n  gap: 6px;\n  transition: background 180ms var(--ease), border-color 180ms var(--ease); }\n.rs-dsh-root .subtle-chip:hover { background: var(--accent-soft);\n  border-color: rgba(30, 75, 122, 0.35); }\n.rs-dsh-root .sheet-body { padding: 6px 54px 56px; }\n.rs-dsh-root .sheet-tabs { display: flex;\n  align-items: center;\n  gap: 28px;\n  border-bottom: 1px solid var(--line);\n  margin: 14px 0 34px; }\n.rs-dsh-root .sheet-tab { position: relative;\n  appearance: none;\n  border: none;\n  background: none;\n  padding: 12px 2px;\n  font-family: var(--serif);\n  font-size: 15px;\n  font-weight: 500;\n  color: var(--ink-3);\n  cursor: pointer;\n  transition: color 180ms var(--ease); }\n.rs-dsh-root .sheet-tab:hover { color: var(--ink); }\n.rs-dsh-root .sheet-tab.active { color: var(--ink);\n  font-weight: 600; }\n.rs-dsh-root .sheet-tab.active::after { content: \"\";\n  position: absolute;\n  left: 0;\n  right: 0;\n  bottom: -1px;\n  height: 2px;\n  background: var(--accent); }\n.rs-dsh-root .essay-lead { margin-bottom: 36px;\n  padding-bottom: 30px;\n  border-bottom: 1px solid var(--line); }\n.rs-dsh-root .section-kicker { font-size: 12px;\n  letter-spacing: 0.12em;\n  color: var(--ink-3);\n  margin-bottom: 12px; }\n.rs-dsh-root .essay-p { margin: 0 0 18px;\n  font-family: var(--serif);\n  font-size: 16.5px;\n  line-height: 1.96;\n  color: var(--ink);\n  text-align: justify; }\n.rs-dsh-root .essay-p:last-child { margin-bottom: 0; }\n.rs-dsh-root .essay-section { margin-bottom: 42px; }\n.rs-dsh-root .essay-section:last-child { margin-bottom: 0; }\n.rs-dsh-root .research-section { margin-top: 40px;\n  padding-top: 32px;\n  border-top: 1px solid var(--line); }\n.rs-dsh-root .research-head { display: flex;\n  align-items: baseline;\n  padding-bottom: 10px;\n  margin-bottom: 20px;\n  border-bottom: 1px solid var(--line-strong); }\n.rs-dsh-root .research-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 21px;\n  font-weight: 700;\n  line-height: 1.38;\n  color: var(--ink);\n  letter-spacing: 0.02em; }\n.rs-dsh-root .research-body { display: flex;\n  flex-direction: column;\n  gap: 14px; }\n.rs-dsh-root .research-h3 { margin: 10px 0 2px;\n  font-family: var(--serif);\n  font-size: 17px;\n  font-weight: 700;\n  line-height: 1.45;\n  color: var(--ink); }\n.rs-dsh-root .research-h4 { margin: 6px 0 0;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  font-weight: 600;\n  line-height: 1.5;\n  color: var(--ink-2); }\n.rs-dsh-root .research-body .essay-p { margin: 0;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  line-height: 1.92;\n  color: var(--ink-body); }\n.rs-dsh-root .research-list { margin: 0;\n  padding-left: 22px;\n  display: flex;\n  flex-direction: column;\n  gap: 8px;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  line-height: 1.86;\n  color: var(--ink-body); }\n.rs-dsh-root .research-quote { margin: 2px 0;\n  padding: 14px 18px;\n  background: var(--paper-wash);\n  border: 1px solid var(--line);\n  border-radius: 10px;\n  font-family: var(--serif);\n  font-size: 15px;\n  line-height: 1.84;\n  color: var(--ink-2); }\n.rs-dsh-root .research-quote p { margin: 0; }\n.rs-dsh-root .research-quote p + p { margin-top: 8px; }\n.rs-dsh-root .research-code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;\n  font-size: 13px;\n  padding: 1px 6px;\n  border-radius: 4px;\n  background: var(--paper-wash);\n  border: 1px solid var(--line);\n  color: var(--ink); }\n.rs-dsh-root .research-link { color: var(--accent);\n  text-decoration: underline;\n  text-underline-offset: 3px; }\n.rs-dsh-root .research-hr { border: none;\n  border-top: 1px solid var(--line);\n  margin: 6px 0; }\n.rs-dsh-root .essay-h2 { margin: 0 0 18px;\n  font-family: var(--serif);\n  font-size: 21px;\n  font-weight: 700;\n  line-height: 1.4;\n  color: var(--ink);\n  display: flex;\n  align-items: baseline;\n  gap: 12px; }\n.rs-dsh-root .essay-num { font-family: var(--serif);\n  font-size: 14px;\n  font-weight: 600;\n  color: var(--accent);\n  letter-spacing: 0.06em;\n  flex-shrink: 0; }\n.rs-dsh-root .quote-card { margin: 0 0 22px;\n  padding: 20px 26px;\n  background: var(--paper-wash);\n  border-radius: 10px; }\n.rs-dsh-root .quote-mark { font-family: Georgia, serif;\n  font-size: 28px;\n  line-height: 0.7;\n  color: var(--accent);\n  opacity: 0.45;\n  display: block;\n  margin-bottom: 6px; }\n.rs-dsh-root .quote-text { margin: 0;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  line-height: 1.88;\n  color: var(--ink); }\n.rs-dsh-root .quote-src { margin-top: 10px;\n  font-size: 12.5px;\n  color: var(--ink-3); }\n.rs-dsh-root .hl-list { display: flex;\n  flex-direction: column;\n  gap: 24px; }\n.rs-dsh-root .hl-item { padding-bottom: 24px;\n  border-bottom: 1px solid var(--line); }\n.rs-dsh-root .hl-item:last-child { padding-bottom: 0;\n  border-bottom: none; }\n.rs-dsh-root .hl-ch { font-size: 12px;\n  color: var(--ink-3);\n  margin-bottom: 8px; }\n.rs-dsh-root .hl-quote { margin: 0;\n  font-family: var(--serif);\n  font-size: 16px;\n  line-height: 1.88;\n  color: var(--ink); }\n.rs-dsh-root .hl-thought { margin: 10px 0 0;\n  font-size: 14px;\n  line-height: 1.75;\n  color: var(--ink-2); }\n.rs-dsh-root .hl-empty { padding: 28px 0;\n  font-family: var(--serif);\n  font-size: 14.5px;\n  color: var(--ink-3);\n  text-align: center; }\n.rs-dsh-root .thematic-layout { display: grid;\n  grid-template-columns: 248px minmax(0, 1fr);\n  gap: 26px;\n  align-items: start;\n  transition: grid-template-columns 220ms var(--ease); }\n.rs-dsh-root .thematic-layout.is-rail-collapsed { grid-template-columns: minmax(0, 1fr); }\n.rs-dsh-root .thematic-layout.is-rail-collapsed .topic-sidebar { display: none; }\n.rs-dsh-root .thematic-layout.is-rail-collapsed .reading-column { max-width: 900px;\n  width: 100%;\n  margin: 0 auto; }\n.rs-dsh-root .topic-sidebar { position: sticky;\n  top: 78px;\n  max-height: calc(100vh - 96px);\n  display: flex;\n  flex-direction: column;\n  gap: 10px; }\n.rs-dsh-root .sidebar-head { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 8px;\n  padding: 2px 4px; }\n.rs-dsh-root .sidebar-title-wrap { display: inline-flex;\n  align-items: baseline;\n  gap: 8px; }\n.rs-dsh-root .sidebar-title { margin: 0;\n  font-family: var(--sans);\n  font-size: 16px;\n  font-weight: 600;\n  color: var(--ink);\n  letter-spacing: 0.02em; }\n.rs-dsh-root .rail-toggle-btn { appearance: none;\n  border: 1px solid transparent;\n  background: transparent;\n  color: var(--ink-3);\n  width: 28px;\n  height: 28px;\n  border-radius: 7px;\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  transition: background 150ms var(--ease), color 150ms var(--ease), border-color 150ms var(--ease); }\n.rs-dsh-root .rail-toggle-btn:hover { background: rgba(255, 255, 255, 0.8);\n  border-color: var(--line);\n  color: var(--ink); }\n.rs-dsh-root .sidebar-search-wrap { position: relative;\n  padding: 0 2px; }\n.rs-dsh-root .sidebar-search-icon { position: absolute;\n  left: 11px;\n  top: 50%;\n  transform: translateY(-50%);\n  color: var(--ink-3);\n  pointer-events: none; }\n.rs-dsh-root .sidebar-search { width: 100%;\n  border: 1px solid var(--line);\n  background: rgba(255, 255, 255, 0.76);\n  border-radius: 9px;\n  padding: 7px 10px 7px 31px;\n  font-size: 12.5px;\n  color: var(--ink);\n  outline: none;\n  transition: background 160ms var(--ease), border-color 160ms var(--ease); }\n.rs-dsh-root .sidebar-search::placeholder { color: var(--ink-3); }\n.rs-dsh-root .sidebar-search:focus { background: var(--paper);\n  border-color: rgba(30, 75, 122, 0.45); }\n.rs-dsh-root .sidebar-list { overflow-y: auto;\n  padding: 2px 4px 16px 2px;\n  display: flex;\n  flex-direction: column;\n  gap: 4px;\n  scrollbar-width: thin;\n  scrollbar-color: rgba(20, 25, 32, 0.16) transparent; }\n.rs-dsh-root .sidebar-list::-webkit-scrollbar { width: 5px; }\n.rs-dsh-root .sidebar-list::-webkit-scrollbar-thumb { background: rgba(20, 25, 32, 0.15);\n  border-radius: 99px; }\n.rs-dsh-root .sidebar-group { display: flex;\n  flex-direction: column; }\n.rs-dsh-root .sidebar-group-toggle { appearance: none;\n  border: none;\n  background: transparent;\n  width: 100%;\n  padding: 7px 8px;\n  border-radius: 8px;\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 8px;\n  cursor: pointer;\n  color: var(--ink-2);\n  transition: background 140ms var(--ease), color 140ms var(--ease); }\n.rs-dsh-root .sidebar-group-toggle:hover { background: rgba(255, 255, 255, 0.55);\n  color: var(--ink); }\n.rs-dsh-root .sidebar-group-left { display: inline-flex;\n  align-items: center;\n  gap: 6px;\n  min-width: 0; }\n.rs-dsh-root .group-chevron { width: 14px;\n  height: 14px;\n  color: var(--ink-3);\n  flex-shrink: 0;\n  transition: transform 180ms var(--ease); }\n.rs-dsh-root .sidebar-group.is-open .group-chevron { transform: rotate(90deg); }\n.rs-dsh-root .sidebar-group-label { font-size: 12.5px;\n  font-weight: 600;\n  letter-spacing: 0.03em;\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .sidebar-group-cnt { font-size: 11.5px;\n  color: var(--ink-3);\n  flex-shrink: 0; }\n.rs-dsh-root .sidebar-group-items { display: flex;\n  flex-direction: column;\n  gap: 2px;\n  padding: 2px 0 6px 14px; }\n.rs-dsh-root .sidebar-item { appearance: none;\n  border: none;\n  background: transparent;\n  border-radius: 8px;\n  padding: 6.5px 10px;\n  text-align: left;\n  cursor: pointer;\n  display: flex;\n  align-items: center;\n  color: var(--ink-2);\n  transition: background 140ms var(--ease), color 140ms var(--ease); }\n.rs-dsh-root .sidebar-item:hover { background: rgba(255, 255, 255, 0.65);\n  color: var(--ink); }\n.rs-dsh-root .sidebar-item.is-active { background: var(--paper);\n  color: var(--accent);\n  box-shadow: 0 1px 2px rgba(20, 25, 32, 0.06); }\n.rs-dsh-root .sidebar-item-name { font-size: 13px;\n  font-weight: 500;\n  line-height: 1.4;\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .sidebar-item.is-active .sidebar-item-name { font-weight: 600; }\n.rs-dsh-root .sidebar-empty { padding: 18px 8px;\n  font-size: 12.5px;\n  color: var(--ink-3);\n  text-align: center; }\n.rs-dsh-root .reading-column { min-width: 0; }\n.rs-dsh-root .reading-rail-bar { display: none;\n  align-items: center;\n  justify-content: space-between;\n  margin-bottom: 10px; }\n.rs-dsh-root .thematic-layout.is-rail-collapsed .reading-rail-bar { display: flex; }\n.rs-dsh-root .open-rail-btn { appearance: none;\n  border: 1px solid var(--line-strong);\n  background: var(--paper);\n  color: var(--ink-2);\n  border-radius: 9px;\n  padding: 5px 12px;\n  font-size: 12.5px;\n  font-weight: 500;\n  display: inline-flex;\n  align-items: center;\n  gap: 7px;\n  cursor: pointer;\n  transition: border-color 150ms var(--ease), color 150ms var(--ease); }\n.rs-dsh-root .open-rail-btn:hover { border-color: var(--accent);\n  color: var(--accent); }\n.rs-dsh-root .drawer-backdrop { position: absolute;\n  inset: 0;\n  z-index: 80;\n  background: rgba(16, 21, 29, 0.36);\n  backdrop-filter: blur(4px);\n  -webkit-backdrop-filter: blur(4px);\n  display: flex; }\n.rs-dsh-root .drawer-panel { width: min(300px, 84vw);\n  height: 100%;\n  background: var(--bg);\n  border-right: 1px solid var(--line-strong);\n  padding: 18px 14px;\n  display: flex;\n  flex-direction: column;\n  gap: 10px;\n  box-shadow: 16px 0 40px rgba(15, 20, 30, 0.16); }\n.rs-dsh-root .topic-hero { position: relative;\n  text-align: center;\n  padding: 18px 44px 18px;\n  border-bottom: 1px solid var(--line);\n  background: linear-gradient(180deg, #f5f7fa 0%, #ffffff 100%); }\n.rs-dsh-root .covers-static-row { display: inline-flex;\n  align-items: flex-end;\n  justify-content: center;\n  gap: 22px;\n  padding: 4px 0 2px;\n  flex-wrap: wrap; }\n.rs-dsh-root .cover-static-btn { appearance: none;\n  border: none;\n  background: none;\n  padding: 0;\n  cursor: pointer;\n  display: flex;\n  flex-direction: column;\n  align-items: center;\n  gap: 6px;\n  transition: transform 200ms var(--ease); }\n.rs-dsh-root .cover-static-btn:hover { transform: translateY(-3px); }\n.rs-dsh-root .cover-static-box { width: 64px;\n  height: 90px; }\n.rs-dsh-root .cover-static-title { font-family: var(--serif);\n  font-size: 12px;\n  color: var(--ink-2);\n  max-width: 104px;\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .carousel-shell { position: relative;\n  max-width: 660px;\n  margin: 0 auto 2px;\n  padding: 0 36px; }\n.rs-dsh-root .carousel-stage { position: relative;\n  height: 108px;\n  overflow: hidden;\n  cursor: grab;\n  touch-action: pan-y;\n  perspective: 960px; }\n.rs-dsh-root .carousel-stage.is-dragging { cursor: grabbing; }\n.rs-dsh-root .carousel-stage::before, .rs-dsh-root .carousel-stage::after { content: \"\";\n  position: absolute;\n  top: 0;\n  bottom: 0;\n  width: 54px;\n  z-index: 25;\n  pointer-events: none; }\n.rs-dsh-root .carousel-stage::before { left: 0;\n  background: linear-gradient(90deg, rgba(247, 249, 252, 0.96) 0%, rgba(247, 249, 252, 0) 100%); }\n.rs-dsh-root .carousel-stage::after { right: 0;\n  background: linear-gradient(270deg, rgba(247, 249, 252, 0.96) 0%, rgba(247, 249, 252, 0) 100%); }\n.rs-dsh-root .carousel-card { position: absolute;\n  left: 50%;\n  top: 10px;\n  width: 60px;\n  height: 86px;\n  margin-left: -30px;\n  padding: 0;\n  border: none;\n  background: none;\n  cursor: pointer;\n  transform-origin: center center;\n  will-change: transform, opacity; }\n.rs-dsh-root .carousel-card .book-cover-frame { width: 100%;\n  height: 100%;\n  transition: box-shadow 200ms var(--ease); }\n.rs-dsh-root .carousel-card.is-center .book-cover-frame { box-shadow: 0 14px 28px rgba(15, 22, 34, 0.28), 0 4px 10px rgba(15, 22, 34, 0.14); }\n.rs-dsh-root .carousel-arrow { position: absolute;\n  top: 38px;\n  z-index: 30;\n  width: 30px;\n  height: 30px;\n  border-radius: 50%;\n  border: 1px solid var(--line-strong);\n  background: rgba(255, 255, 255, 0.94);\n  color: var(--ink-2);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  box-shadow: 0 2px 6px rgba(20, 25, 32, 0.06);\n  transition: border-color 150ms var(--ease), color 150ms var(--ease), opacity 150ms var(--ease); }\n.rs-dsh-root .carousel-arrow:hover:not(:disabled) { border-color: var(--accent);\n  color: var(--accent); }\n.rs-dsh-root .carousel-arrow:disabled { opacity: 0.3;\n  cursor: default; }\n.rs-dsh-root .carousel-arrow.is-prev { left: 0; }\n.rs-dsh-root .carousel-arrow.is-next { right: 0; }\n.rs-dsh-root .topic-headline { margin: 12px auto 2px;\n  max-width: 720px;\n  font-family: var(--serif);\n  font-size: 25px;\n  font-weight: 700;\n  line-height: 1.36;\n  color: var(--ink);\n  letter-spacing: 0.01em; }\n.rs-dsh-root .reading-body { padding: 24px 52px 52px;\n  display: flex;\n  flex-direction: column;\n  gap: 40px; }\n.rs-dsh-root .chapter-head { display: flex;\n  align-items: baseline;\n  gap: 4px;\n  padding-bottom: 10px;\n  margin-bottom: 18px;\n  border-bottom: 1px solid var(--line-strong); }\n.rs-dsh-root .chapter-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 21px;\n  font-weight: 700;\n  line-height: 1.35;\n  color: var(--ink);\n  letter-spacing: 0.02em; }\n.rs-dsh-root .tree-viewport { position: relative;\n  width: 100%;\n  height: 266px;\n  overflow: hidden;\n  border: 1px solid var(--line);\n  border-radius: 12px;\n  background: var(--paper-soft);\n  cursor: zoom-in;\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  transition: border-color 180ms var(--ease); }\n.rs-dsh-root .tree-viewport:hover { border-color: rgba(30, 75, 122, 0.38); }\n.rs-dsh-root .tree-fit-layer { position: relative;\n  flex-shrink: 0;\n  transform-origin: center center; }\n.rs-dsh-root .tree-links-svg { position: absolute;\n  left: 0;\n  top: 0;\n  z-index: 1;\n  pointer-events: none;\n  overflow: visible;\n  display: block; }\n.rs-dsh-root .tree-edge { fill: none;\n  stroke-width: 2.3;\n  stroke-linecap: round;\n  transition: opacity 180ms var(--ease), stroke-width 180ms var(--ease); }\n.rs-dsh-root .tree-edge.is-dim { opacity: 0.16; }\n.rs-dsh-root .tree-edge.is-hi { stroke-width: 3; }\n.rs-dsh-root .tree-node { position: absolute;\n  z-index: 2;\n  background: var(--paper);\n  border: 1px solid var(--line-strong);\n  border-radius: 12px;\n  padding: 12px 14px 11px;\n  display: flex;\n  flex-direction: column;\n  gap: 4px;\n  box-shadow: 0 2px 6px rgba(20, 25, 32, 0.05);\n  transition: border-color 160ms var(--ease), opacity 180ms var(--ease), box-shadow 160ms var(--ease); }\n.rs-dsh-root .tree-node.is-interactive { cursor: pointer; }\n.rs-dsh-root .tree-node.is-interactive:hover { border-color: rgba(30, 75, 122, 0.48);\n  box-shadow: var(--shadow-lift); }\n.rs-dsh-root .tree-node.is-focused { border-color: var(--accent);\n  box-shadow: 0 0 0 3px rgba(30, 75, 122, 0.14), 0 8px 20px rgba(20, 25, 32, 0.1); }\n.rs-dsh-root .tree-node.is-dim { opacity: 0.28; }\n.rs-dsh-root .tn-top { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 6px; }\n.rs-dsh-root .tn-era { font-size: 11px;\n  color: var(--ink-3);\n  white-space: nowrap; }\n.rs-dsh-root .rel-badge { display: inline-flex;\n  align-items: center;\n  padding: 1px 8px;\n  border-radius: 999px;\n  font-size: 10.5px;\n  font-weight: 600;\n  white-space: nowrap; }\n.rs-dsh-root .rel-badge.is-origin { background: var(--rel-origin-soft);\n  color: var(--rel-origin); }\n.rs-dsh-root .rel-badge.is-extend { background: var(--rel-extend-soft);\n  color: var(--rel-extend); }\n.rs-dsh-root .rel-badge.is-revise { background: var(--rel-revise-soft);\n  color: var(--rel-revise); }\n.rs-dsh-root .rel-badge.is-parallel { background: var(--rel-parallel-soft);\n  color: var(--rel-parallel); }\n.rs-dsh-root .rel-badge.is-counter { background: var(--rel-counter-soft);\n  color: var(--rel-counter); }\n.rs-dsh-root .tn-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 14px;\n  font-weight: 700;\n  color: var(--ink);\n  line-height: 1.35; }\n.rs-dsh-root .tn-author { font-size: 11.5px;\n  color: var(--ink-3);\n  margin-top: -1px; }\n.rs-dsh-root .tn-summary { margin: 3px 0 0;\n  font-size: 12px;\n  line-height: 1.56;\n  color: var(--ink-body); }\n.rs-dsh-root .tn-status { margin-top: auto;\n  padding-top: 4px;\n  font-size: 11.5px;\n  font-weight: 600;\n  color: var(--accent);\n  display: inline-flex;\n  align-items: center;\n  gap: 5px; }\n.rs-dsh-root .tn-status.is-extended { color: var(--rel-parallel); }\n.rs-dsh-root .status-dot { width: 6px;\n  height: 6px;\n  border-radius: 50%;\n  background: currentColor;\n  display: inline-block; }\n.rs-dsh-root .tn-read-link { margin-top: auto;\n  padding: 4px 0 0;\n  appearance: none;\n  border: none;\n  background: none;\n  text-align: left;\n  font-size: 11.5px;\n  font-weight: 600;\n  color: var(--accent);\n  display: inline-flex;\n  align-items: center;\n  gap: 5px;\n  cursor: pointer; }\n.rs-dsh-root .tn-read-link:hover { text-decoration: underline; }\n.rs-dsh-root .tn-read-link.is-extended { color: var(--rel-parallel); }\n.rs-dsh-root .viewport-expand-icon { position: absolute;\n  right: 12px;\n  bottom: 12px;\n  z-index: 6;\n  width: 30px;\n  height: 30px;\n  border-radius: 8px;\n  border: 1px solid var(--line-strong);\n  background: rgba(255, 255, 255, 0.92);\n  color: var(--ink-2);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  opacity: 0.72;\n  pointer-events: none;\n  box-shadow: 0 2px 8px rgba(20, 25, 32, 0.06);\n  transition: opacity 160ms var(--ease), color 160ms var(--ease), border-color 160ms var(--ease); }\n.rs-dsh-root .tree-viewport:hover .viewport-expand-icon { opacity: 1;\n  color: var(--accent);\n  border-color: rgba(30, 75, 122, 0.4); }\n.rs-dsh-root .essay-blocks { display: flex;\n  flex-direction: column;\n  gap: 28px; }\n.rs-dsh-root .essay-subblock { display: flex;\n  flex-direction: column;\n  gap: 11px; }\n.rs-dsh-root .essay-subblock + .chapter-head, .rs-dsh-root .essay-blocks + .chapter-head { margin-top: 36px; }\n.rs-dsh-root .essay-subblock + .footnotes-drawer { margin-top: 24px; }\n.rs-dsh-root .essay-subhead { margin: 0;\n  font-family: var(--serif);\n  font-size: 16.5px;\n  font-weight: 600;\n  line-height: 1.48;\n  color: #1c2531;\n  letter-spacing: 0.01em; }\n.rs-dsh-root .reading-body .essay-p { margin: 0;\n  font-family: var(--serif);\n  font-size: 15.5px;\n  line-height: 1.94;\n  color: var(--ink-body);\n  text-align: left; }\n.rs-dsh-root .cite-ref { appearance: none;\n  border: none;\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  vertical-align: super;\n  font-family: var(--sans);\n  font-variant-numeric: tabular-nums;\n  font-size: 10.5px;\n  font-weight: 600;\n  line-height: 1;\n  min-width: 17px;\n  height: 16px;\n  padding: 0 4px;\n  margin: 0 2px;\n  border-radius: 4px;\n  background: var(--accent-soft);\n  color: var(--accent);\n  cursor: pointer;\n  transition: background 140ms var(--ease), color 140ms var(--ease), transform 140ms var(--ease); }\n.rs-dsh-root .cite-ref:hover, .rs-dsh-root .cite-ref.is-open { background: var(--accent);\n  color: #ffffff; }\n.rs-dsh-root .cite-popover { position: absolute;\n  z-index: 120;\n  width: min(400px, calc(100vw - 24px));\n  max-height: min(300px, calc(100vh - 36px));\n  overflow-y: auto;\n  background: var(--paper);\n  border: 1px solid var(--line-strong);\n  border-radius: 12px;\n  padding: 14px 16px 15px;\n  box-shadow: 0 16px 40px rgba(15, 22, 34, 0.16), 0 3px 10px rgba(15, 22, 34, 0.07);\n  pointer-events: auto; }\n.rs-dsh-root .cite-pop-head { padding-bottom: 8px;\n  margin-bottom: 9px;\n  border-bottom: 1px solid var(--line); }\n.rs-dsh-root .cite-pop-source { display: block;\n  font-size: 12px;\n  font-weight: 600;\n  color: var(--accent);\n  overflow: hidden;\n  text-overflow: ellipsis;\n  white-space: nowrap; }\n.rs-dsh-root .cite-pop-text { margin: 0;\n  font-family: var(--serif);\n  font-size: 14px;\n  line-height: 1.78;\n  color: var(--ink-body); }\n.rs-dsh-root .footnotes-drawer { margin-top: 6px;\n  padding-top: 18px;\n  border-top: 1px solid var(--line); }\n.rs-dsh-root .footnotes-toggle { appearance: none;\n  border: none;\n  background: transparent;\n  padding: 4px 0;\n  display: inline-flex;\n  align-items: center;\n  gap: 8px;\n  font-size: 13px;\n  font-weight: 500;\n  color: var(--ink-2);\n  cursor: pointer;\n  transition: color 150ms var(--ease); }\n.rs-dsh-root .footnotes-toggle:hover { color: var(--accent); }\n.rs-dsh-root .footnotes-chevron { width: 14px;\n  height: 14px;\n  transition: transform 180ms var(--ease); }\n.rs-dsh-root .footnotes-toggle[aria-expanded=\"true\"] .footnotes-chevron { transform: rotate(90deg); }\n.rs-dsh-root .footnotes-list { margin: 14px 0 0;\n  padding: 0;\n  list-style: none;\n  display: flex;\n  flex-direction: column;\n  gap: 12px; }\n.rs-dsh-root .footnote-row { display: grid;\n  grid-template-columns: 26px minmax(0, 1fr);\n  gap: 10px;\n  align-items: baseline;\n  padding-bottom: 12px;\n  border-bottom: 1px solid var(--line); }\n.rs-dsh-root .footnote-row:last-child { padding-bottom: 0;\n  border-bottom: none; }\n.rs-dsh-root .footnote-num { font-size: 12px;\n  font-weight: 600;\n  color: var(--accent); }\n.rs-dsh-root .footnote-quote { margin: 0;\n  font-family: var(--serif);\n  font-size: 14px;\n  line-height: 1.78;\n  color: var(--ink-body); }\n.rs-dsh-root .footnote-meta { margin-top: 4px;\n  font-size: 12px;\n  color: var(--ink-3); }\n.rs-dsh-root .lightbox-backdrop { position: absolute;\n  inset: 0;\n  z-index: 100;\n  background: rgba(16, 21, 29, 0.5);\n  backdrop-filter: blur(8px);\n  -webkit-backdrop-filter: blur(8px);\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  padding: 24px; }\n.rs-dsh-root .lightbox-dialog { width: min(1240px, 94vw);\n  height: min(820px, 88vh);\n  background: var(--paper);\n  border: 1px solid var(--line-strong);\n  border-radius: 16px;\n  box-shadow: 0 28px 72px rgba(10, 15, 24, 0.28);\n  display: flex;\n  flex-direction: column;\n  overflow: hidden; }\n.rs-dsh-root .lightbox-header { padding: 14px 22px;\n  border-bottom: 1px solid var(--line);\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap; }\n.rs-dsh-root .lightbox-title-group { display: flex;\n  align-items: baseline;\n  gap: 12px; }\n.rs-dsh-root .lightbox-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 17.5px;\n  font-weight: 700;\n  color: var(--ink); }\n.rs-dsh-root .lightbox-controls { display: inline-flex;\n  align-items: center;\n  gap: 6px; }\n.rs-dsh-root .lb-btn { appearance: none;\n  border: 1px solid var(--line-strong);\n  background: var(--paper);\n  color: var(--ink-2);\n  border-radius: 8px;\n  height: 30px;\n  padding: 0 10px;\n  font-size: 12.5px;\n  cursor: pointer;\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  transition: border-color 150ms var(--ease), color 150ms var(--ease); }\n.rs-dsh-root .lb-btn:hover { border-color: var(--accent);\n  color: var(--accent); }\n.rs-dsh-root .lightbox-canvas { position: relative;\n  flex: 1;\n  overflow: hidden;\n  cursor: grab;\n  background: var(--paper-soft); }\n.rs-dsh-root .lightbox-canvas.is-panning { cursor: grabbing; }\n.rs-dsh-root .lightbox-world { position: absolute;\n  left: 0;\n  top: 0;\n  transform-origin: 0 0; }\n.rs-dsh-root .lightbox-footer { padding: 10px 22px;\n  border-top: 1px solid var(--line);\n  background: var(--paper);\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  gap: 14px;\n  flex-wrap: wrap;\n  font-size: 12px;\n  color: var(--ink-2); }\n.rs-dsh-root .lb-legend { display: inline-flex;\n  align-items: center;\n  gap: 14px;\n  flex-wrap: wrap; }\n.rs-dsh-root .lb-legend-item { display: inline-flex;\n  align-items: center;\n  gap: 6px;\n  white-space: nowrap; }\n.rs-dsh-root .lb-line { width: 15px;\n  height: 0;\n  border-top: 2px solid var(--rel-extend);\n  display: inline-block; }\n.rs-dsh-root .lb-line.is-revise { border-top-color: var(--rel-revise); }\n.rs-dsh-root .lb-line.is-parallel { border-top-color: var(--rel-parallel); }\n.rs-dsh-root .lb-line.is-counter { border-top: 2px dashed var(--rel-counter); }\n.rs-dsh-root .toast-bar { position: absolute;\n  right: 24px;\n  bottom: 24px;\n  z-index: 90;\n  padding: 10px 16px;\n  border-radius: 11px;\n  background: var(--ink);\n  color: #ffffff;\n  font-size: 13px;\n  display: inline-flex;\n  align-items: center;\n  gap: 12px;\n  box-shadow: 0 12px 30px rgba(23, 27, 34, 0.24);\n  opacity: 0;\n  transform: translateY(10px);\n  pointer-events: none;\n  transition: opacity 200ms var(--ease), transform 200ms var(--ease); }\n.rs-dsh-root .toast-bar.is-show { opacity: 1;\n  transform: translateY(0);\n  pointer-events: auto; }\n.rs-dsh-root .toast-undo-btn { appearance: none;\n  border: 1px solid rgba(255, 255, 255, 0.3);\n  background: rgba(255, 255, 255, 0.12);\n  color: #ffffff;\n  border-radius: 999px;\n  padding: 3px 11px;\n  font-size: 12px;\n  font-weight: 600;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: background 150ms var(--ease); }\n.rs-dsh-root .toast-undo-btn:hover { background: rgba(255, 255, 255, 0.24); }\n.rs-dsh-root .subview-narrow { max-width: 1020px;\n  margin: 0 auto; }\n.rs-dsh-root .page-head-row { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap;\n  margin-bottom: 12px; }\n.rs-dsh-root .page-title-group { display: inline-flex;\n  align-items: baseline;\n  gap: 10px; }\n.rs-dsh-root .subview-lead { margin: 0 0 22px;\n  font-size: 14px;\n  color: var(--ink-2);\n  line-height: 1.75; }\n.rs-dsh-root .counter-stack { display: flex;\n  flex-direction: column;\n  gap: 20px; }\n.rs-dsh-root .counter-card { position: relative;\n  display: grid;\n  grid-template-columns: 186px minmax(0, 1fr);\n  border-radius: 16px;\n  border: 1px solid rgba(var(--c-deep), 0.16);\n  background: var(--paper);\n  overflow: hidden;\n  box-shadow: var(--shadow-sheet);\n  transition: transform 220ms var(--ease), box-shadow 220ms var(--ease); }\n.rs-dsh-root .counter-card:hover { transform: translateY(-2px);\n  box-shadow: var(--shadow-lift); }\n.rs-dsh-root .counter-bg { position: absolute;\n  inset: -24px;\n  background-size: cover;\n  background-position: 16% 45%;\n  filter: blur(28px) saturate(1.32);\n  opacity: 0.24;\n  pointer-events: none; }\n.rs-dsh-root .counter-veil { position: absolute;\n  inset: 0;\n  pointer-events: none;\n  background: linear-gradient(\n    102deg,\n    rgba(var(--c-tint), 0.86) 0%,\n    rgba(var(--c-tint), 0.56) 24%,\n    rgba(255, 255, 255, 0.92) 44%,\n    rgba(255, 255, 255, 0.97) 100%\n  ); }\n.rs-dsh-root .counter-left { position: relative;\n  z-index: 2;\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  padding: 26px 20px; }\n.rs-dsh-root .counter-cover { width: 110px;\n  height: 158px; }\n.rs-dsh-root .counter-right { position: relative;\n  z-index: 2;\n  padding: 24px 34px 22px 12px;\n  display: flex;\n  flex-direction: column;\n  justify-content: space-between;\n  gap: 14px;\n  min-width: 0; }\n.rs-dsh-root .counter-top-row { display: flex;\n  align-items: flex-start;\n  justify-content: space-between;\n  gap: 16px;\n  flex-wrap: wrap; }\n.rs-dsh-root .counter-clean-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 22px;\n  font-weight: 700;\n  line-height: 1.3;\n  color: var(--ink); }\n.rs-dsh-root .counter-en-title { margin-top: 3px;\n  font-family: var(--en-serif);\n  font-style: italic;\n  font-size: 13.5px;\n  color: var(--ink-2); }\n.rs-dsh-root .counter-sub-zh { margin-top: 3px;\n  font-family: var(--serif);\n  font-size: 13.5px;\n  color: var(--ink-2); }\n.rs-dsh-root .counter-meta-line { margin-top: 4px;\n  font-size: 12.5px;\n  color: var(--ink-3); }\n.rs-dsh-root .against-pill { display: inline-flex;\n  align-items: center;\n  padding: 4px 12px;\n  border-radius: 999px;\n  background: rgba(var(--c-deep), 0.08);\n  border: 1px solid rgba(var(--c-deep), 0.18);\n  color: rgb(var(--c-deep));\n  font-size: 12px;\n  font-weight: 600;\n  white-space: nowrap; }\n.rs-dsh-root .counter-contrast-prose { margin: 0;\n  padding-top: 14px;\n  border-top: 1px solid var(--line);\n  font-family: var(--serif);\n  font-size: 15.5px;\n  line-height: 1.88;\n  color: var(--ink-body); }\n.rs-dsh-root .counter-foot-actions { padding-top: 12px;\n  border-top: 1px solid var(--line);\n  display: flex;\n  align-items: center;\n  gap: 10px;\n  flex-wrap: wrap; }\n.rs-dsh-root .platform-btn { display: inline-flex;\n  align-items: center;\n  gap: 7px;\n  padding: 6px 12px 6px 8px;\n  border-radius: 999px;\n  border: 1px solid var(--line-strong);\n  background: rgba(255, 255, 255, 0.88);\n  font-size: 12.5px;\n  font-weight: 500;\n  color: var(--ink);\n  transition: background 160ms var(--ease), border-color 160ms var(--ease), transform 160ms var(--ease), box-shadow 160ms var(--ease); }\n.rs-dsh-root .platform-btn:hover { transform: translateY(-1px);\n  box-shadow: 0 4px 12px rgba(20, 25, 32, 0.08); }\n.rs-dsh-root .platform-btn.is-douban:hover { background: #eef8f1;\n  border-color: rgba(0, 119, 34, 0.34);\n  color: #0b6623; }\n.rs-dsh-root .platform-btn.is-weread:hover { background: #eef6ff;\n  border-color: rgba(27, 136, 238, 0.34);\n  color: #1268be; }\n.rs-dsh-root .platform-icon-img { width: 20px;\n  height: 20px;\n  border-radius: 5px;\n  object-fit: cover;\n  display: block;\n  flex-shrink: 0;\n  box-shadow: 0 1px 2px rgba(15, 20, 30, 0.14); }\n.rs-dsh-root .platform-chevron { width: 12px;\n  height: 12px;\n  opacity: 0.45;\n  transition: transform 160ms var(--ease), opacity 160ms var(--ease); }\n.rs-dsh-root .platform-btn:hover .platform-chevron { opacity: 0.85;\n  transform: translateX(2px); }\n.rs-dsh-root .empty-card { background: var(--paper);\n  border: 1px solid var(--line);\n  border-radius: 16px;\n  padding: 64px 28px;\n  text-align: center;\n  box-shadow: var(--shadow-card);\n  max-width: 920px;\n  margin: 0 auto; }\n.rs-dsh-root .empty-card h2 { margin: 0 0 10px;\n  font-family: var(--serif);\n  font-size: 21px;\n  font-weight: 600; }\n.rs-dsh-root .empty-card p { margin: 0;\n  font-family: var(--serif);\n  font-size: 14.5px;\n  color: var(--ink-2); }\n.rs-dsh-root .empty-actions { margin-top: 22px;\n  display: flex;\n  justify-content: center;\n  gap: 12px; }\n.rs-dsh-root .btn-primary { appearance: none;\n  border: 1px solid var(--accent);\n  background: var(--accent);\n  color: #ffffff;\n  border-radius: 10px;\n  padding: 8px 18px;\n  font-size: 13.5px;\n  font-weight: 500;\n  cursor: pointer;\n  transition: opacity 180ms var(--ease); }\n.rs-dsh-root .btn-primary:hover:not(:disabled) { opacity: 0.92; }\n.rs-dsh-root .btn-primary:disabled { opacity: 0.55;\n  cursor: default; }\n.rs-dsh-root .btn-secondary { appearance: none;\n  border: 1px solid var(--line-strong);\n  background: var(--paper);\n  color: var(--ink-2);\n  border-radius: 10px;\n  padding: 8px 14px;\n  font-size: 13px;\n  cursor: pointer;\n  transition: background 180ms var(--ease), color 180ms var(--ease); }\n.rs-dsh-root .btn-secondary:hover:not(:disabled) { background: var(--paper-wash);\n  color: var(--ink); }\n.rs-dsh-root .btn-secondary:disabled { opacity: 0.45;\n  cursor: default; }\n.rs-dsh-root .btn-ghost { appearance: none;\n  border: 1px solid transparent;\n  background: transparent;\n  color: var(--ink-2);\n  border-radius: 10px;\n  padding: 8px 14px;\n  font-size: 13.5px;\n  cursor: pointer;\n  transition: background 180ms var(--ease), color 180ms var(--ease); }\n.rs-dsh-root .btn-ghost:hover:not(:disabled) { background: var(--paper-wash);\n  color: var(--ink); }\n.rs-dsh-root .delete-book-link { padding: 6px;\n  border: none;\n  background: transparent;\n  color: #a33737;\n  font-size: 13px;\n  cursor: pointer;\n  text-decoration: underline;\n  text-underline-offset: 3px; }\n.rs-dsh-root .book-action-dialog { margin: auto;\n  width: min(440px, calc(100% - 32px));\n  max-height: calc(100% - 32px);\n  padding: 0;\n  border: none;\n  background: transparent;\n  color: var(--ink);\n  overflow: visible; }\n.rs-dsh-root .book-action-dialog::backdrop { background: rgba(23, 27, 34, 0.36);\n  backdrop-filter: blur(6px);\n  -webkit-backdrop-filter: blur(6px); }\n.rs-dsh-root .book-action-card { width: 100%;\n  max-height: calc(100vh - 32px);\n  overflow: auto;\n  overflow-wrap: anywhere;\n  padding: 24px;\n  border: 1px solid var(--line);\n  border-radius: 16px;\n  background: var(--paper);\n  color: var(--ink);\n  box-shadow: 0 24px 60px rgba(15, 20, 30, 0.18); }\n.rs-dsh-root .book-action-buttons { display: flex;\n  flex-wrap: wrap;\n  justify-content: flex-end;\n  gap: 12px;\n  margin-top: 22px; }\n.rs-dsh-root .btn-primary.is-danger, .rs-dsh-root .btn-primary.is-danger:hover:not(:disabled) { background: #a33737;\n  border-color: #a33737;\n  color: white; }\n.rs-dsh-root .modal-backdrop { position: absolute;\n  inset: 0;\n  z-index: 80;\n  background: rgba(15, 23, 42, 0.34);\n  backdrop-filter: blur(3px);\n  -webkit-backdrop-filter: blur(3px);\n  display: flex;\n  align-items: center;\n  justify-content: center;\n  padding: 20px 16px; }\n.rs-dsh-root .modal-sheet { width: 100%;\n  max-width: 488px;\n  max-height: min(640px, calc(100vh - 96px));\n  display: flex;\n  flex-direction: column;\n  background: var(--paper);\n  border: 1px solid rgba(23, 32, 46, 0.08);\n  border-radius: 16px;\n  box-shadow: 0 20px 48px rgba(18, 28, 45, 0.14), 0 2px 8px rgba(18, 28, 45, 0.06);\n  overflow: hidden;\n  color: var(--ink); }\n.rs-dsh-root .modal-form { display: flex;\n  flex-direction: column;\n  flex: 1 1 auto;\n  min-height: 0;\n  overflow: hidden; }\n.rs-dsh-root .modal-header { flex-shrink: 0;\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 12px;\n  padding: 18px 22px 14px;\n  border-bottom: 1px solid transparent;\n  transition: border-color 0.16s ease; }\n.rs-dsh-root .modal-header.is-scrolled { border-bottom-color: #e2e7ef; }\n.rs-dsh-root .modal-title { margin: 0;\n  font-family: var(--serif);\n  font-size: 20px;\n  font-weight: 700;\n  color: var(--ink); }\n.rs-dsh-root .modal-sheet .modal-title { font-family: var(--sans);\n  font-size: 16px;\n  font-weight: 600;\n  letter-spacing: -0.01em; }\n.rs-dsh-root .modal-desc { margin: 6px 0 0;\n  font-size: 13.5px;\n  line-height: 1.65;\n  color: var(--ink-2); }\n.rs-dsh-root .modal-close { appearance: none;\n  border: 0;\n  background: transparent;\n  width: 30px;\n  height: 30px;\n  border-radius: 8px;\n  color: var(--ink-3);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  flex-shrink: 0;\n  transition: background 0.14s ease, color 0.14s ease; }\n.rs-dsh-root .modal-close:hover:not(:disabled) { background: #f0f3f7;\n  color: var(--ink); }\n.rs-dsh-root .modal-close:disabled { opacity: 0.45;\n  cursor: not-allowed; }\n.rs-dsh-root .modal-scroll { flex: 1 1 auto;\n  min-height: 0;\n  overflow-y: auto;\n  padding: 4px 22px 20px; }\n.rs-dsh-root .modal-section { padding: 14px 0; }\n.rs-dsh-root .modal-section + .modal-section { border-top: 1px solid #e2e7ef; }\n.rs-dsh-root .modal-section:first-child { padding-top: 4px; }\n.rs-dsh-root .field-head { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 12px;\n  margin-bottom: 8px; }\n.rs-dsh-root .field-label { display: block;\n  font-size: 13px;\n  font-weight: 600;\n  color: var(--ink); }\n.rs-dsh-root .folder-input-wrap { position: relative;\n  display: flex;\n  align-items: center; }\n.rs-dsh-root .folder-path-input { width: 100%;\n  height: 40px;\n  padding: 0 34px 0 12px;\n  border-radius: 9px;\n  border: 1px solid #cdd6e3;\n  background: var(--paper);\n  color: var(--ink);\n  font-family: ui-monospace, \"SFMono-Regular\", Menlo, Monaco, Consolas, monospace;\n  font-size: 13px;\n  line-height: 40px;\n  outline: none;\n  transition: border-color 0.15s ease, box-shadow 0.15s ease; }\n.rs-dsh-root .folder-path-input::placeholder { color: var(--ink-3);\n  font-family: var(--sans);\n  font-size: 12.5px; }\n.rs-dsh-root .folder-path-input:hover:not(:disabled) { border-color: #aebbd0; }\n.rs-dsh-root .folder-path-input:focus { border-color: #1d4375;\n  box-shadow: 0 0 0 3px rgba(29, 67, 117, 0.12); }\n.rs-dsh-root .folder-path-input:disabled { opacity: 0.65;\n  cursor: not-allowed;\n  background: var(--paper-wash); }\n.rs-dsh-root .folder-input-clear { position: absolute;\n  right: 6px;\n  width: 24px;\n  height: 24px;\n  border-radius: 6px;\n  border: 0;\n  background: transparent;\n  color: var(--ink-3);\n  display: inline-flex;\n  align-items: center;\n  justify-content: center;\n  cursor: pointer;\n  transition: background 0.14s ease, color 0.14s ease; }\n.rs-dsh-root .folder-input-clear:hover { background: #f0f3f7;\n  color: var(--ink); }\n.rs-dsh-root .field-hint { margin: 7px 0 0;\n  font-size: 12px;\n  color: var(--ink-3);\n  line-height: 1.5; }\n.rs-dsh-root .dir-notice { margin-top: 12px;\n  border: 1px solid #e8dcc4;\n  background: #fbf8f1;\n  border-radius: 9px;\n  padding: 9px 12px;\n  font-size: 12.5px;\n  color: var(--ink); }\n.rs-dsh-root .dir-notice-summary { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 8px;\n  cursor: pointer;\n  list-style: none; }\n.rs-dsh-root .dir-notice-summary::-webkit-details-marker { display: none; }\n.rs-dsh-root .dir-notice-summary-left { display: flex;\n  align-items: center;\n  gap: 8px;\n  min-width: 0;\n  flex: 1 1 auto; }\n.rs-dsh-root .dir-notice-dot { width: 6px;\n  height: 6px;\n  border-radius: 50%;\n  background: #8a561e;\n  flex-shrink: 0; }\n.rs-dsh-root .dir-notice-title { color: #8a561e;\n  font-weight: 500;\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .dir-notice-expand { color: #8a561e;\n  font-size: 12px;\n  flex-shrink: 0;\n  white-space: nowrap; }\n.rs-dsh-root .dir-notice-expand-less { display: none; }\n.rs-dsh-root .dir-notice[open] .dir-notice-expand-more { display: none; }\n.rs-dsh-root .dir-notice[open] .dir-notice-expand-less { display: inline; }\n.rs-dsh-root .dir-notice-detail { margin-top: 8px;\n  padding-top: 8px;\n  border-top: 1px solid #e8dcc4;\n  font-size: 12px;\n  line-height: 1.55;\n  color: var(--ink-2); }\n.rs-dsh-root .dir-notice-block + .dir-notice-block { margin-top: 8px;\n  padding-top: 8px;\n  border-top: 1px solid rgba(232, 220, 196, 0.75); }\n.rs-dsh-root .dir-notice-meta-label { display: block;\n  font-size: 11.5px;\n  color: var(--ink-3); }\n.rs-dsh-root .dir-notice-row-head { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 8px; }\n.rs-dsh-root .dir-notice-kind { font-weight: 600;\n  color: #8a561e; }\n.rs-dsh-root .dir-notice-count { font-size: 11.5px;\n  color: var(--ink-2); }\n.rs-dsh-root .dir-notice-path { display: block;\n  margin: 4px 0 0;\n  font-family: ui-monospace, \"SFMono-Regular\", Menlo, Monaco, Consolas, monospace;\n  font-size: 11.5px;\n  color: var(--ink);\n  word-break: break-all;\n  overflow-wrap: anywhere; }\n.rs-dsh-root .dir-notice-files { margin-top: 4px;\n  font-size: 11.5px;\n  color: var(--ink-2);\n  overflow-wrap: anywhere; }\n.rs-dsh-root .dir-notice-warn-text { margin: 0;\n  color: var(--ink-body); }\n.rs-dsh-root .dir-notice-foot { margin: 8px 0 0;\n  padding-top: 8px;\n  border-top: 1px solid rgba(232, 220, 196, 0.75);\n  font-size: 11.5px;\n  color: var(--ink-3); }\n.rs-dsh-root .modal-error { margin-top: 10px;\n  padding: 9px 12px;\n  border-radius: 9px;\n  background: #fdf2f2;\n  border: 1px solid rgba(180, 45, 45, 0.22);\n  color: #9b2226;\n  font-size: 12.5px;\n  line-height: 1.5; }\n.rs-dsh-root .modal-text-action { appearance: none;\n  border: 0;\n  background: transparent;\n  color: #1d4375;\n  font: inherit;\n  font-size: 12px;\n  font-weight: 500;\n  padding: 2px 4px;\n  cursor: pointer;\n  white-space: nowrap; }\n.rs-dsh-root .modal-text-action:hover:not(:disabled) { text-decoration: underline; }\n.rs-dsh-root .modal-text-action:disabled { opacity: 0.5;\n  cursor: not-allowed; }\n.rs-dsh-root .modal-ignored-list { list-style: none;\n  margin: 0;\n  padding: 0;\n  display: flex;\n  flex-direction: column; }\n.rs-dsh-root .modal-ignored-item { display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 12px;\n  padding: 9px 0; }\n.rs-dsh-root .modal-ignored-item + .modal-ignored-item { border-top: 1px solid #eef1f5; }\n.rs-dsh-root .modal-ignored-meta { min-width: 0;\n  flex: 1 1 auto;\n  display: flex;\n  flex-direction: column; }\n.rs-dsh-root .modal-ignored-book { font-size: 13.5px;\n  font-weight: 500;\n  color: var(--ink);\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .modal-ignored-author { font-size: 12px;\n  color: var(--ink-3);\n  margin-top: 2px;\n  white-space: nowrap;\n  overflow: hidden;\n  text-overflow: ellipsis; }\n.rs-dsh-root .modal-ignored-restore { appearance: none;\n  flex-shrink: 0;\n  border: 1px solid #cdd6e3;\n  background: var(--paper);\n  color: var(--ink);\n  font: inherit;\n  font-size: 12px;\n  font-weight: 500;\n  padding: 5px 11px;\n  border-radius: 7px;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: background 0.14s ease, border-color 0.14s ease; }\n.rs-dsh-root .modal-ignored-restore:hover:not(:disabled) { background: #f6f8fa;\n  border-color: #aebbd0; }\n.rs-dsh-root .modal-ignored-restore:disabled { opacity: 0.5;\n  cursor: not-allowed; }\n.rs-dsh-root .modal-footer { flex-shrink: 0;\n  display: flex;\n  align-items: center;\n  justify-content: space-between;\n  gap: 12px;\n  padding: 13px 22px;\n  border-top: 1px solid #e2e7ef;\n  background: #f6f8fa; }\n.rs-dsh-root .modal-footer-right { display: flex;\n  align-items: center;\n  gap: 8px;\n  margin-left: auto; }\n.rs-dsh-root .modal-btn-ghost { appearance: none;\n  border: 0;\n  background: transparent;\n  color: var(--ink-2);\n  font: inherit;\n  font-size: 13px;\n  font-weight: 500;\n  height: 36px;\n  padding: 0 12px;\n  border-radius: 8px;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: background 0.14s ease, color 0.14s ease; }\n.rs-dsh-root .modal-btn-ghost:hover:not(:disabled) { background: #f0f3f7;\n  color: var(--ink); }\n.rs-dsh-root .modal-btn-ghost:disabled { opacity: 0.42;\n  cursor: not-allowed; }\n.rs-dsh-root .modal-btn-secondary { appearance: none;\n  border: 1px solid #cdd6e3;\n  background: var(--paper);\n  color: var(--ink-2);\n  font: inherit;\n  font-size: 13px;\n  font-weight: 500;\n  height: 36px;\n  padding: 0 14px;\n  border-radius: 8px;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: background 0.14s ease, color 0.14s ease; }\n.rs-dsh-root .modal-btn-secondary:hover:not(:disabled) { background: #f0f3f7;\n  color: var(--ink); }\n.rs-dsh-root .modal-btn-secondary:disabled { opacity: 0.45;\n  cursor: not-allowed; }\n.rs-dsh-root .modal-btn-primary { appearance: none;\n  border: 0;\n  background: #1d4375;\n  color: #ffffff;\n  font: inherit;\n  font-size: 13px;\n  font-weight: 500;\n  height: 36px;\n  padding: 0 16px;\n  border-radius: 8px;\n  cursor: pointer;\n  white-space: nowrap;\n  transition: background 0.14s ease; }\n.rs-dsh-root .modal-btn-primary:hover:not(:disabled) { background: #163661; }\n.rs-dsh-root .modal-btn-primary:disabled { opacity: 0.55;\n  cursor: not-allowed; }\n@container rs-gallery (max-width: 960px) {\n.rs-dsh-root .topbar-inner { padding: 0 20px;\n    grid-template-columns: auto 1fr auto;\n    gap: 12px; }\n.rs-dsh-root .nav { justify-content: center;\n    gap: 20px; }\n.rs-dsh-root .stage { padding: 22px 20px 68px; }\n.rs-dsh-root .thematic-layout { grid-template-columns: minmax(0, 1fr); }\n.rs-dsh-root .topic-sidebar { display: none; }\n.rs-dsh-root .reading-rail-bar { display: flex; }\n.rs-dsh-root .topic-hero { padding: 18px 24px 16px; }\n.rs-dsh-root .reading-body { padding: 20px 26px 40px; }\n.rs-dsh-root .book-masthead, .rs-dsh-root .sheet-body { padding-left: 28px;\n    padding-right: 28px; }\n.rs-dsh-root .filter-row { grid-template-columns: 44px minmax(0, 1fr); }\n.rs-dsh-root .filter-row-right { grid-column: 1 / -1;\n    margin-left: 54px; }\n.rs-dsh-root .counter-card { grid-template-columns: 1fr; }\n.rs-dsh-root .counter-right { padding: 20px 22px 22px; }\n.rs-dsh-root .modal-backdrop { padding: 20px 16px 76px; }\n.rs-dsh-root .modal-sheet { max-height: min(640px, 100%); }\n}\n@container rs-gallery (max-width: 640px) {\n.rs-dsh-root .topbar-inner { padding: 0 12px;\n    height: 56px;\n    grid-template-columns: auto minmax(0, 1fr) auto;\n    gap: 6px; }\n.rs-dsh-root .brand { gap: 5px;\n    padding: 4px 0; }\n.rs-dsh-root .brand svg { width: 22px;\n    height: 22px; }\n.rs-dsh-root .brand-title { font-size: 15.5px;\n    letter-spacing: 0.04em; }\n.rs-dsh-root .nav { min-width: 0;\n    justify-content: center;\n    gap: 10px; }\n.rs-dsh-root .nav-tab { height: 56px;\n    padding: 0 2px;\n    font-size: 13.5px;\n    letter-spacing: 0.02em; }\n.rs-dsh-root .topbar-meta { gap: 4px; }\n.rs-dsh-root .topbar-mode-tag { display: none; }\n.rs-dsh-root .source-trigger, .rs-dsh-root .icon-btn { width: 30px;\n    height: 30px; }\n.rs-dsh-root .stage { padding: 18px 14px 56px; }\n.rs-dsh-root .page-title { font-size: 24px; }\n.rs-dsh-root .filter-row { grid-template-columns: 1fr;\n    gap: 6px; }\n.rs-dsh-root .month-substrip, .rs-dsh-root .filter-row-right { margin-left: 0; }\n.rs-dsh-root .ribbon-card { grid-template-columns: minmax(0, 1fr) 76px;\n    gap: 14px;\n    padding: 16px;\n    border-radius: 15px; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-card { min-height: 158px;\n    padding: 14px 16px 16px; }\n.rs-dsh-root .ribbon-eyebrow { font-size: 11.5px;\n    margin-bottom: 4px; }\n.rs-dsh-root .ribbon-title-row { gap: 4px 10px;\n    margin-bottom: 4px; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-title { font-size: 18px;\n    line-height: 1.26; }\n.rs-dsh-root .ribbon-remove-btn { opacity: 0.82;\n    pointer-events: auto; }\n.rs-dsh-root .ribbon-title { font-size: 19px; }\n.rs-dsh-root .ribbon-author { font-size: 12.5px; }\n.rs-dsh-root .ribbon-liner { font-size: 13.5px;\n    line-height: 1.72; }\n.rs-dsh-root .ribbon-list.is-stacked .ribbon-liner { display: none; }\n.rs-dsh-root .ribbon-cover { width: 72px;\n    height: 104px; }\n.rs-dsh-root .topic-hero { padding: 16px 14px 14px; }\n.rs-dsh-root .carousel-shell { padding: 0 32px; }\n.rs-dsh-root .topic-headline { font-size: 20px; }\n.rs-dsh-root .chapter-title { font-size: 19px; }\n.rs-dsh-root .reading-body { padding: 18px 16px 36px;\n    gap: 30px; }\n.rs-dsh-root .essay-subblock + .chapter-head, .rs-dsh-root .essay-blocks + .chapter-head { margin-top: 28px; }\n.rs-dsh-root .tree-viewport { height: 224px; }\n.rs-dsh-root .counter-left { padding: 22px 16px; }\n.rs-dsh-root .counter-right { padding: 18px 18px 20px; }\n.rs-dsh-root .against-pill { white-space: normal; }\n.rs-dsh-root .lightbox-backdrop { padding: 12px; }\n.rs-dsh-root .lightbox-dialog { width: 100%;\n    height: 90vh; }\n.rs-dsh-root .lightbox-header { padding: 12px 14px; }\n.rs-dsh-root .book-masthead { grid-template-columns: 88px minmax(0, 1fr);\n    gap: 18px;\n    padding: 24px 18px; }\n.rs-dsh-root .masthead-cover { width: 88px;\n    height: 128px; }\n.rs-dsh-root .masthead-title { font-size: 24px; }\n.rs-dsh-root .sheet-body { padding-left: 18px;\n    padding-right: 18px; }\n.rs-dsh-root .modal-header, .rs-dsh-root .modal-scroll, .rs-dsh-root .modal-footer { padding-left: 16px;\n    padding-right: 16px; }\n.rs-dsh-root .modal-backdrop { padding: 16px 12px 76px; }\n.rs-dsh-root .modal-sheet { max-height: min(640px, 100%); }\n.rs-dsh-root .modal-footer { gap: 8px; }\n.rs-dsh-root .modal-btn-ghost { padding: 0 8px; }\n.rs-dsh-root .modal-btn-secondary { padding: 0 12px; }\n.rs-dsh-root .modal-btn-primary { padding: 0 14px; }\n.rs-dsh-root .toast-bar { left: 14px;\n    right: 14px;\n    bottom: 14px;\n    justify-content: space-between; }\n}\n\n\n.rs-dsh-root {\n  position: relative;\n  width: 100%;\n  height: 100%;\n  overflow: hidden;\n  isolation: isolate;\n  container: rs-gallery / inline-size;\n  text-align: left;\n  background: var(--bg);\n  color: var(--ink);\n  font-family: var(--sans);\n  line-height: 1.65;\n  -webkit-font-smoothing: antialiased;\n}\n.rs-dsh-root .rs-dsh-scroll {\n  width: 100%;\n  height: 100%;\n  overflow-y: auto;\n  overflow-x: hidden;\n}\n.rs-dsh-root .topbar-inner {\n  padding-left: max(32px, var(--dsh-frame-leading-clearance, 0px));\n}\n.rs-dsh-root .topbar button,\n.rs-dsh-root .topbar a {\n  -webkit-app-region: no-drag;\n}\n.rs-dsh-root svg {\n  display: inline-block;\n  vertical-align: middle;\n}\n.rs-dsh-root .lightbox-dialog {\n  max-width: 100%;\n  max-height: 100%;\n}\n.rs-dsh-root .modal-sheet {\n  max-height: min(640px, 100%);\n}\n.rs-dsh-root .cite-popover {\n  max-width: calc(100% - 24px);\n}\n@container rs-gallery (max-width: 960px) {\n  .rs-dsh-root .topbar-inner {\n    padding-left: max(20px, var(--dsh-frame-leading-clearance, 0px));\n  }\n}\n@container rs-gallery (max-width: 640px) {\n  .rs-dsh-root .topbar-inner {\n    padding-left: max(12px, var(--dsh-frame-leading-clearance, 0px));\n  }\n}\n";
    const __LOCALES__ = {"zh":{"书斋":"书斋","书架":"书架","主题阅读":"主题阅读","主题对读":"主题阅读","思辨书单":"思辨书单"},"en":{"书斋":"Study","书架":"Shelf","主题阅读":"Themes","主题对读":"Themes","思辨书单":"Counter List"}};
    const __ICONS__ = {"douban":"data:image/png;base64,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","weread":"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAIAAABMXPacAAAAAXNSR0IArs4c6QAAAHJlWElmTU0AKgAAAAgAAYdpAAQAAAABAAAAGgAAAAAABJKGAAcAAAAiAAAAUKABAAMAAAABAAEAAKACAAQAAAABAAAAgKADAAQAAAABAAAAgAAAAABBU0NJSQAAAEdLRUtQU0tMRjNPVTJGWktCSjVaSUlSWkdZQmduMQAAAj9pVFh0WE1MOmNvbS5hZG9iZS54bXAAAAAAADx4OnhtcG1ldGEgeG1sbnM6eD0iYWRvYmU6bnM6bWV0YS8iIHg6eG1wdGs9IlhNUCBDb3JlIDYuMC4wIj4KICAgPHJkZjpSREYgeG1sbnM6cmRmPSJodHRwOi8vd3d3LnczLm9yZy8xOTk5LzAyLzIyLXJkZi1zeW50YXgtbnMjIj4KICAgICAgPHJkZjpEZXNjcmlwdGlvbiByZGY6YWJvdXQ9IiIKICAgICAgICAgICAgeG1sbnM6ZGM9Imh0dHA6Ly9wdXJsLm9yZy9kYy9lbGVtZW50cy8xLjEvIgogICAgICAgICAgICB4bWxuczpleGlmPSJodHRwOi8vbnMuYWRvYmUuY29tL2V4aWYvMS4wLyI+CiAgICAgICAgIDxkYzpjcmVhdG9yPgogICAgICAgICAgICA8cmRmOlNlcT4KICAgICAgICAgICAgICAgPHJkZjpsaT5HS0VLUFNLTEYzT1UyRlpLQko1WklJUlpHWTwvcmRmOmxpPgogICAgICAgICAgICA8L3JkZjpTZXE+CiAgICAgICAgIDwvZGM6Y3JlYXRvcj4KICAgICAgICAgPGV4aWY6VXNlckNvbW1lbnQ+R0tFS1BTS0xGM09VMkZaS0JKNVpJSVJaR1k8L2V4aWY6VXNlckNvbW1lbnQ+CiAgICAgIDwvcmRmOkRlc2NyaXB0aW9uPgogICA8L3JkZjpSREY+CjwveDp4bXBtZXRhPgrCMJtRAAAXk0lEQVR4Ae1dW4wl11Wtut3teTh+zfg9jg1+BHvsTEgsQCGCWFgoKD+IQBRFIPGDeQuHHyTIDz/8AEGCSIQPECES/rACHwQlIhGJIqSQSCF27AFP4owzdvyKZ+yxx57xjLv7FuucVbXurn3OqXv7PT3TpavqfdZee51d+1Sdet07U7/v4abaWbauAqOt63qn51CBnQHYyv0Ak888+sefOlnbvOi1iLNFkGEJAmmoKY5DBprORQWCWGPRttDFtVwWlC1NGXIpXLIljguxTYXIsN55SGNJ15ZEr0WcLYIMSxBIQ01xHDLQdC4qEJRLRklfuA2HnQZaguvFiQw0JSvDkuMUNKCtoNSwMrQHdFKyDYFd0hcujkVS2ZKXONaO4JrqRYYC074sUqIBH3SFKSgsJNHQoQLDumKrna2crZBSZ+BLTWSKqOtUUwSFlPQpTj7WoClEoAzndQkwnGR1R302pSxDyoqyfAmmHdU4B1hU/XVCACgVAMvsCHA3TVWnLhLsWhyKqikOEfWnJoyUrCgalkDbIpbMqpW8lmlty+/ssOGWY+2OY7HUhkJ7Dkh9QijFtAGyy4l+tCZNhQ0b5QCMZc/ZawyLTvNGKa8/Lajkt3Voi8PxcPmX4ju8m4K6dumv6iCjxFwjvl30bZ6yZcxehJ37gNlrtSHMnQHYkLLOLtobAB1BMrJC9A5zBgLhmiW2xCnhkgVBHBpqiuPSm0og36qldspRL1ZfIA1/EhZVhgtg03av83OW6UDJynAE2yxxSjhi5XKGmuK4tFOCzUQ2aaU1adbrAtWU0TsChK7IsKmvKHBryedJ2uswAFtbx+3e+2hy0GY3BfvJjLvK7MxsR1PB1enPnrxLIBuYBV1gtllOfp53VpObOnuDIS3ER5y0tkUmODatjsnQwHdzLRxEHN41JwJZWqvbiUS1SfL0IhCLsqJit/b6kciIEGJiW1ne6osGDhbmJkNN0YwOWEGYOmTGNZXm0U1b3CAcuTTcmvTOH1od4ogOb/UtmbZF+mqtZ5im8GioFZLpNWJ2RDq8/ds124g+J4ZFpYh7p2K9I8QFTAQKAYgI1x0W/sZzQMK2jHWwN1p/HVLcXAlTkJ2T8OaWPultZwCSkmwigCPBDwAgc3yEXNh0oHBm6zgip4YLVFNMCgpn0+lnOQJtCGzEpuLExbSELN8SGKV1li8vjJQgNZyM/Z0wI8WwTQdSmgTZ4gwYIvOKQE2FOE026R3mKNCGpLalSVBGie8IVgT2sDcliO+PAKe7oU0lsaG9DIhveQLIbSsHYKA0F49rZwC2eKzDAGSPRAvCdk1mTVBecYRYmrXFFGjvUKyXUkSEWxAKwqnmkJbckdi0TCEdpRUsNW0s+5KCmpYjb1YwnoTxGhMnREbrzKgNIxLvpNs7dblgQDXGBnXpWDt2a/Xbe8LQXxtLQ/mhSbWAY4kJ0NvqAEQbKdFAK+ZAMIToxSxxICQHX1ioNuETUf4M5yaTr22MzS6+65egZGXEJNuI2GXIkwbQqN99K6LNqAvteCFYLm6MbdLGWnx5baC1ScjyBYZezTJVE1xxYDBPCciV1ZeXfBtuXda2+gZXcdVzMAzBN6Or8FLehaVCDkn5obfykuVnwbJG0WN1SnYxOClZyrSa1lvCLcfZ9c5VkKvIpjdHbtjUlJFNCV59RLAh9MKVBR1uFSQrBXqtjg23uA2xuPQZSBfJosnIdidQsVYzlRUiWRmSChx8MYtUotaX4pZjbSttbSlkQXmtVGrbWGvb8BlxK25DZMsg0zUVTjzrFShjap479wEq7NYYOwOwNXVXrzsDoFJsjdGeA3iJzAtczF8ymBS9sJ2hpss9DQdBspZMUDOmBGmoaUNgpzgQLupFyiLL6LgZHbrEpKE1vExViHqBy4JOxzXJJNg+jqYu13DIIElNZ6hJmtYOV1OGmDAsKJuGmpbvQuiyTNlORLjUUsSpWQVLzuIWdDquaaWmTUGWq8SdMQvHhai5lliIpOEOcU31u+7G6joKl6GK1IEBAwtwGrLJTL0KjHHFlQ20UgP6yoH8krTURFMgQ4TbHFy/JXHiA4HafHUqw/We6yJMQeGrO3ZRujLglS3Dgja8ZCswPuoKfRKxa4ESUZQQZ4Cg6tA1ICi11ECsSum6kL4lZBUEQsHaFLThEQElnoT7VNHafqNX4CS3ftQEn2a1soPbC+3ST1mGM7He1CZi1zZZ9mijWq+2NP4GRi3LhM2l9faZdGX1Mw/j1IEMxFu77Wq1fyQlwykRH/a6EDVtVGpbZetluPVK0Bk2qmRbNRue1Z92ErYCO/YGVGBnADagqCuRXM8ByB5isyQzfCxLwdIErtRYF5GBTlekD3Lme0H23DLQU9bF7oeTyOrbEGu7XgZcYmb15YUhkZSZIjYQ9lSC1XexaRNqmSNA+aUB64KcP/ppJiniNnkqwfGHm1DLDMBwzI53fSuwMwDrW88Vq43aL+Tw0OoOsBakGkB5ZcPVkds+bdPauZSK+qmswrOaAIXLAGbsQFAzNay+vBbM2RN9ig8HOgWRY2x7IxZAOjo3+uCvatrwDu81syAZCi+ctrx+F9XTR4PhWGPpdxfSEyH6LcHr21jaFqF+v4tW34IMiWQbHTpXWwkLgZegaMbVvg8IEsliaH1f0dGjtbtJmdwSGGRpqW2RrpOV6XdRk0oJKRi99CyHyeRSCqxhr9WJdjwHDGslMRcgUKoANnXANXshyiI7J+HZq7ghzPg4es3KGGBNfcNiszOtztQoEmxIyR5gygUDy5h/oo2twykB61UvFEsVhs4BK+qMHZici9Epk4NXDIiONMrxB7p2+mA6hFLLTbU0DlPOwqjaM1/tnasW5gIT4Nnl6sxSWMM7X1dzo95gpGopomxdnpnH0aJumuFyWvd+U32LwH5ruZqrqxsvre7Z19y9r/nRy5tr9lSXLjQYCZRyeVy9uVyfPFf94I3qiZP14y/XT52qMR7wIgqLVWPyKVLC63f9c4nMkAt5zdJfulD99PXNL9w8PrS/uWpXqDgmHxwNti4AR/gibZyFUPqjp+qvPFt/6dnRc6erS0YBX/Vy8Q4AJhYU7v6bml99x/jOKxtM8Yvj3rxfqimqPR/3/ZferP7t2Ojh741ePlvtmivRp+CZAcDIuxFNEaoSL3nTnkt8KTiCazpBRQkv8cWUgdn8lsuaBw+Nf/aGcLmP0q9iwfih7k+9Vn/y8dFXn68xI009FGyGtOtDq5iCtB0yVpH+QIhkZQyQZ3d1ameXqp+5sfnj9yzfsDecV9e4oO6Yr/7pyOjvnwjX9JMxQHdY3L4cMa3CwdSb6qyH8ZSwWt1mhEAIiGZjYVsaXSIzJwUSL3lFy+pbr1Vg71wrmUg4t1x98JbmT+5dxs679upDG0cPpq8HDo73767+4pERzh/tvRXzsZkony4lAIM3YpAgNf4NNcWHiAy67Dql0csQG25x67VqsJmGBbO9O4W02VSo/vsPNB+/dxlnTpwD1mvBLIax/OVbx39waIwBaHtOE0B/APnp7MIAMFgS65Xp6nRcGq45rGnI2FVvuyLMPJfMhUnDLQBxTOyea68snZdN7Ang8DOZajoqxuAjd4wxDBjmGRdkUbwPgI/HELS0CxKkugjOazlguqYyU3hWH14t0ifiBF1TUQ5HE5cuD75rjAv8tEC4nP/PZ+svPzvav7v58O3jA5dmjg/MMzhoPvvk6Nsn6ndc2fzKbeO9872rJnQBwm/dPf7WiRpnZpwblIMMpGdtNOeu/dCfKmlVXMj6GhutP5Ativ6Bm5tfv3OMey63YN//j2fqj39j7ruv1Y8crx97ub7/QLM7OTmioH97eIQLnu+fqr/2Yv3y2fq+A/6BKYp72UL1toXqy8+N0kPE9ctmbwpC/IYuG61fSh79oqAfvm3sCxYDMGt/4Zlw8sT8g5uyIyfrR0+E/dcuqOarb1W48wIn0Oar/3qhfv50zTthywynmRubg/uaGc8x/X6s0gVkoxZ4xoCiZK/3cVyiphgALmjuSnZ/OFFrnLpJw/kbT4QWuteJtlRgYhR//qZmqRO03tS+KAYAD3N+6roGU01p+cjt4327w+M2fDCxvPvqZrE/U+HQuXyh+ugdYwwPOBhRnAOu3zsZNquMYf6JaxsMw9QhAKE9CYuKDuwCnAgJzkumdZFPhF6ECJRtA2ETp0EX1oyiIZekRHOxilIgDMwnB69qtI8rlgbq9Z5rmr97//J//7Det6u578bwDC4lvzWuPnTrGPfP//tKjaup915fnGRwiXXjpc11e5pnXq/x3NQtSpi4/2IWNsAtFrF2ieY4bKZrG64QGfTapmwZjiNcRktoqj0L1bV7w0PN0sIr1B+7qsGejkKn1WcgKotdG6WHkZ7MJQ4RXCBdt6c6dqpKjzqXXpztMChuISvFHW3VTehvnDiyMvowd41w2syegCcbgFllltMmhgqfqQtOGJddUk0n6rY5ZMwPtW11gGPhml6tFZJ6hdAgU6AVtCCVhaSGuhaTHKz5SQkO2ZwmX58pf3WaIPEcYNGsTdC6qIhxEkgjRcAUp2SLoHAgsPFRSKofnZkjiUxpVtU5vFFZwo2UgRi7YWtMYq8vdj89Urd2c7quwzkChFk+ZPb43XMPhUNoYsc+bBN2Lzzt14RjyuDHhlCfSNCCAmm02exkgzcO4pnF6vibQ88YYvS6rVDnN5cqvC0I92Jui7rcWArsPf4f6xjIQuVzHDu5trqRAds1AVvE6ZSaNoS21qnLisiL8+qRV+tRckFiyeto48rnhTP1i2dqDIBySPXhQuk2K6m0/01EUIiv/7Be6l/ab1z/eOj0reP1qbcys2Pa6UUxALiuxxM0POpxDxjScqwdwayDpxFf+kHY/WdZLooBQCneWKw+e3TWosxSuBIH99tffzHzNKnEb88BYT4a/CDeEaTocDYt39pZMsCUkyKKjXSfj7xZA3X5/NMjzAx4mr9xC/Z6PKjAu0ncqcUTsE9SXSvJcASgMXVJOZLIxlq+tbNkgCknRRQL14BXNGugHHhh8lffHmFqTh9hWuZabAzzPz4RXhhgrstmyMyt66KYglhTFAXP+v/8kbDJM07QKxoMfJnu80/Xnz4yGnjqlwpeRAOAjcdj588dG/3lo2Gr1/c4QPXxTu3PvjmHW7DZzr7tWCSvJHF4UEBGOmprRKgs/dSgvvA1dteF46Ibd8PYPR96MkxEf/TuMV5dYbJe44KBxIX/w9+rP/HoXPiKY2mXzm5O+N9U05+ymJzCmcQ0lWu4r6eivIEqfzSI2OEUIRqTCIfHEGCBINeE3fVCJJJD12p2Ie3DBzYjjWp4Nofj4LnT9Sfet3wFHpl1/E531r/Qxykd99ifOjz616fCfR5mtrYs0FBK0jMdqYDhf1FqN9K4cyHCgtFybYi1yXWIa1IkAYM4QFOvtrI5pkmly8nQ2u1Kk6nDXITv2D73Rr1v/+Q9AUeQ9OE19nocSTiM/v3Y6NNHarwlhmBvYRpc53RV8+Tlm5UxG2PhYA+4HHWAOaOrRCvhLoG0Gb97i3cmb78sPNnHgntXVAmPo1FHAABxWNjxww4LAqYXlB6Po58/XX31+dHnjtV4gYwdP1999TuYZ3IOUNgFbaDWB/dV+C403tKgfPjS+We+E77qjFfH+I70LZdV+H4K3uPjxS/qjkcY55bC/v7C6RpM3EwcfgXfighevCVe41IcAAwb+r5QF2wd3hLjvRW+8v/Qd8M3nPGlB+zd/3M8fNEBePx2SRgDFAG7/OnF+tQi1uF9GWqOK1q/16+2Uv6VpNVJDx1kk4I2xNkr5bvwqc2sfhZ0UqgyDoJ/OVp/6vDc90+FCZ0FXYg8VPnEWTxPhlLYXvzB2ZVr1T2twyz9ujTQrO/8TCqV0i5ABPXiy0WcALZwKU5BW5jT5nQdvtuzpaXnZp4HKWxOvZNecAScD8vFOwDnQ/WRw+R3wvZUsLrzCeSygdrX1EWWVqrIjOQZaWkvKw0s8rF58K1wCY9NEWhvOqAwabJmbs0me7Iud43U0fCXH+U20Q+ddbCMDgh/Y3oTTkSsnxwPWynZMGRLon/DJTX5U2SSPNW0zla/0GmbSfiXczmgds3OlSsMSVsQNOGw5WK4XAqnIZoM8rkmyGQsDluuFCefPYImwzHZJIFqRGx3ipUBDgmWpnAZ1uv6TV0G6R5FUEhyTmIYz3qtoAgyhvUdzTZpWwRSw82pBBsuW4bCgZjC9bbAknuO2Ei9ROK6/5v7NHgbIdiedFPXkH9GLAOtoYMY2n5lsjS0w/KbGTWcifWWsirhNtbZKyr4KvTRXXsZuqKelOVmRqnTqUYpqxI+VXBGwur05/Ho1UeijdHEYh1CrJESFGVpUaxd8aIL2jSiAh724mELns9gd4C9oQv6xT2wfeDMR83tGn0jAVaAa5sNt1ebJpcQGXLRIE5bItGov3B00ZE3tIlO8QR4sanxgBff4MA3WE+eq/nkC1+mfOVsjS/w4DEZnrzjYe96vTrHw338YAj94tkDHnPu291cu6e6dk+Dn1ZfuasBgt984d0WfnKEfm2tNrQUFK9PnXlrE7qxXXAL23X8gwLhuRjG48TZ+unX6/97pXr0xOg7r9avnAtjgGe/YGHkGGKlsiAIxLHGS1qsUWj8cxw/fvUYPxO7+W3hWT8eOEOWA8zretAYGP9u3qo+8ToHgAmgY24mm9zw4Wwch80s6MTZVL9h8sF7PeyDqAu+3YffIH7jpfqLz8zhZ7do4okxRGdcIIrS49HxvdeMP/D28U9e19ywN/xGLBwK+AFMnAA7KaoObK/dlqnkTrX9a2MBsdkD6+Ovn7MwbCxpOsTpspxIb1cOV4iiIGs5sNkRCMIVhWHA+yY8msf3nB56cu4rz40wjWC3nbrg93Wg3X/T+KN3LL9zf0MRlB6LSwCI+qXt8gkxXZJKjBwbSBqQrL7lp2r18VPnGH/errHnYvnai6O/eWzu8Mka32nonai10dj++K9B4LXig4eW33t9+IEQZjbOMEGCFQrWxiyr0t8GA8Bq4SSJt7J//dj8w0dHPCtMqhj3RhQa5cavsT92aOnySzL/HsGEfz5ZHAAeJdm8VjWsWaU8uAJ9XKfi8w9H5j75+DwmKM5GTB1rXFn+/j3LD9y1BAOfrV5m3S5sxXCyw961b+YK9FFW7OMP3LX8e/cs4VyKSAUD/927l37z4BKM86D6KItSm1KiFfxEaYrSprixWbgi+o27ln/p1mX9c0swfvFHxg8cXOZF54yJzFqhGeUS2oz64WnohMrjRmuJggFQCwPsQeZsMBUyUTci8pKJtdNnUx2JBuE67OMfe+fSYydG+OcjEXj7Fc0fHlrEOYCXOpOTbSoinehqz88lmnAZNk9tQi5Jbs5E33JsDvE3YnB2nxCBAenWMPghaJuiMZYhstlULHGGCKRBpnUREU0uI7I8bnA3+zt3h38PA0X/7YNLV+/GPxzQ3woXmO2OmmlfLoepBNeXa1JNoG1WzXb9VgSeZNx3AJf5c3jA8HMHljEvbdNluw4A9nbcEPzaHeGMiyvU7TsA9UuvvblN9x2kzYc57dS/PTcDR0CYk7DgTEODG+KaBCc0UOO39RRi+SXbi6htjDa2rw8QS9oXSy9cMjYBgTSsS7bTdyFoitkTiUlacqtTwiPVSsGe/CMibjNcU91McHv5ZKoD5oTTtzMigjpjEmv0J2CkqSmji27/lnAUst3dZtORrBOcNCdW4OIKrd14h0uo8xMAa4aHWyZ425v9uqz/5qxc/yIbgPUv+VoVwzlgrRo78WuoQHsEcBC01pjAkG17cbjlpDbJCpEBQWerC+B2sU3ZiqWR4lSwuDQV6zhoWj5tklOcZItb/awtkLFY+5NwT647pQhs4y0OGwtPmMT1S8EY5mLVDIZ0rEiHixn0WZeE3+KRkLEtP8q1msIRk7U7sKdZOIFbjs052NCJbtfvpNO6+1cTIzFZWT3rtHhqE7G4jbW2ODLodU2FCJchV9YQTUaqb12yZVjZLGgJqe1C1DTGzjkgLdumIjtXQWsqt3bl1akg/P8BqF9+juoBLe8AAAAASUVORK5CYII="};
    const module = { exports: {} };
    const exports = module.exports;
    const require = (spec) => hostRequire(spec);
const React = require('react');
const h = React.createElement;
const { useCallback, useEffect, useMemo, useRef, useState } = React;

const API_BASE = '/api/reading-gallery';

async function requestJson(url, init) {
  const resp = await fetch(url, {
    headers: {
      'content-type': 'application/json',
      ...(init?.headers || {}),
    },
    ...init,
  });
  const text = await resp.text();
  let parsed = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = null;
  }
  if (!resp.ok || !parsed?.ok) {
    const reason = typeof parsed?.error === 'string' && parsed.error.trim();
    throw new Error(reason || (resp.status === 403 ? '当前书库不允许此操作。' : `请求失败（状态码 ${resp.status}）`));
  }
  return parsed.data;
}

/* 02 · 暖灯伴读定稿标识（支持侧栏继承 currentColor 与顶栏书斋配色） */
function LampLogoSvg(size = 24, inheritColor = false) {
  const ink = inheritColor ? 'currentColor' : 'var(--m-ink, #1e4b7a)';
  const shade = inheritColor ? 'currentColor' : 'var(--m-shade, #1e4b7a)';
  const page = inheritColor ? 'none' : 'var(--m-page, #ffffff)';
  const glow = '#e4a138';
  return h(
    'svg',
    {
      width: size,
      height: size,
      viewBox: '0 0 48 48',
      fill: 'none',
      xmlns: 'http://www.w3.org/2000/svg',
      'aria-hidden': 'true',
    },
    h('path', { d: 'M22.2 20.5H36.2L42.8 34.4H15.2L22.2 20.5Z', fill: glow, opacity: '0.24' }),
    h('path', {
      d: 'M8.0 39.8H17.6C17.6 36.8 15.5 34.8 12.8 34.8C10.1 34.8 8.0 36.8 8.0 39.8Z',
      fill: ink,
    }),
    h('path', {
      d: 'M12.8 35.4C11.4 21.4 14.4 10.2 24.4 10.2C27.8 10.2 29.5 11.7 29.8 14.0',
      stroke: ink,
      strokeWidth: 3.2,
      strokeLinecap: 'round',
      fill: 'none',
    }),
    h('circle', { cx: 29.4, cy: 21.5, r: 3.4, fill: glow }),
    h('path', {
      d: 'M21.2 20.8C21.2 15.5 24.8 12.4 29.5 12.4C34.2 12.4 37.8 15.5 37.8 20.8C37.8 21.5 37.2 22.1 36.4 22.1H22.6C21.8 22.1 21.2 21.5 21.2 20.8Z',
      fill: shade,
    }),
    h('path', {
      d: 'M19.2 34.0C23.0 31.8 27.1 32.2 30.2 34.6C33.3 32.2 37.4 31.8 41.2 34.0V39.4C37.4 37.5 33.3 37.9 30.2 40.2C27.1 37.9 23.0 37.5 19.2 39.4V34.0Z',
      fill: page,
      stroke: ink,
      strokeWidth: 2.15,
      strokeLinejoin: 'round',
    }),
    h('line', {
      x1: 30.2,
      y1: 34.6,
      x2: 30.2,
      y2: 39.8,
      stroke: ink,
      strokeWidth: 1.8,
      strokeLinecap: 'round',
    })
  );
}

function SettingsSvg() {
  return h(
    'svg',
    {
      className: 'source-trigger-icon',
      width: 15,
      height: 15,
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 1.85,
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
      'aria-hidden': 'true',
    },
    h('circle', { cx: 12, cy: 12, r: 3 }),
    h('path', {
      d: 'M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51h.01a1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z',
    })
  );
}

function HideSvg() {
  return h(
    'svg',
    {
      width: 13,
      height: 13,
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 2,
      'aria-hidden': 'true',
    },
    h('path', {
      d: 'M4 12h16',
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
    })
  );
}

function RefreshSvg({ spinning }) {
  return h(
    'svg',
    {
      width: 15,
      height: 15,
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 1.85,
      className: spinning ? 'spin' : undefined,
      'aria-hidden': 'true',
    },
    h('path', {
      d: 'M21 12a9 9 0 1 1-2.64-6.36M21 3v6h-6',
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
    })
  );
}

function CloseSvg() {
  return h(
    'svg',
    {
      width: 18,
      height: 18,
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 1.8,
      'aria-hidden': 'true',
    },
    h('path', { d: 'M18 6L6 18M6 6l12 12', strokeLinecap: 'round' })
  );
}

function extractBookYear(book) {
  if (book.year && /^\d{4}$/.test(book.year)) return book.year;
  const m = String(book.year_month || book.read_date || '').match(/(19|20)\d{2}/);
  return m ? m[0] : '';
}

function extractBookMonth(book) {
  const ym = String(book.year_month || '');
  const m1 = ym.match(/^\d{4}-(\d{2})$/);
  if (m1) return m1[1];
  const m2 = String(book.read_date || '').match(/(\d{1,2})\s*月/);
  if (m2) return m2[1].padStart(2, '0');
  return '';
}

function stripBookMarks(raw) {
  return String(raw || '').replace(/^[《〈]+|[》〉]+$/g, '').trim();
}

function formatCiteSource(book, chapter) {
  const cleanBook = stripBookMarks(book);
  const titlePart = cleanBook ? `《${cleanBook}》` : '';
  const chPart = String(chapter || '').trim();
  if (titlePart && chPart) return `${titlePart} · ${chPart}`;
  return titlePart || chPart || '原文摘录';
}

function parseCounterSubtitle(raw) {
  const cleaned = String(raw || '').replace(/^原名[\s：:]+/, '').trim();
  if (!cleaned) return null;
  const latinChars = (cleaned.match(/[A-Za-z]/g) || []).length;
  const cjkChars = (cleaned.match(/[\u4e00-\u9fff]/g) || []).length;
  return { text: cleaned, isLatin: latinChars > cjkChars };
}

function resolveContrastProse(item) {
  const direct = String(item.contrast_prose || '').trim();
  if (direct) return direct;
  const c = String(item.challenges || '').trim();
  const r = String(item.reason || '').trim();
  if (c && r) {
    const cNorm = c.replace(/[。；;\s]+$/, '') + '。';
    return r.startsWith(c.slice(0, 16)) ? r : `${cNorm}${r}`;
  }
  return r || c;
}

function normalizeCitations(citations) {
  const list = [];
  const map = new Map();
  (citations || []).forEach((ci, idx) => {
    const id = typeof ci.id === 'number' && ci.id > 0 ? ci.id : idx + 1;
    const item = {
      id,
      book: String(ci.book || '').trim(),
      chapter: String(ci.chapter || '').trim(),
      text: String(ci.text || '').trim(),
    };
    list.push(item);
    map.set(id, item);
  });
  return { list, map };
}

function resolveCoreClaims(comp) {
  if (Array.isArray(comp.core_claims) && comp.core_claims.length > 0) {
    return comp.core_claims;
  }
  return (comp.positions || []).map((pos) => ({
    title: pos.stance && pos.stance !== pos.prose ? pos.stance : stripBookMarks(pos.label),
    body: pos.prose || pos.stance || '',
    cite_ids: [],
  }));
}

function resolveTopicCategory(comp) {
  const cat = String(comp.category || '').trim();
  if (cat) return cat;
  if (Array.isArray(comp.themes) && comp.themes.length > 0 && comp.themes[0]) return comp.themes[0];
  return '专题阅读';
}

function PlatformChevronSvg() {
  return h(
    'svg',
    {
      className: 'platform-chevron',
      viewBox: '0 0 24 24',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 2.2,
      'aria-hidden': 'true',
    },
    h('path', { d: 'M9 6l6 6-6 6', strokeLinecap: 'round', strokeLinejoin: 'round' })
  );
}

/* ==============================================================
   确定性横向分支树状思想脉络布局引擎
   ============================================================== */
const REL_META = {
  origin: { label: '理论源头', color: '#525d6d' },
  extend: { label: '延续发展', color: '#1e4b7a' },
  revise: { label: '修正转向', color: '#945b1e' },
  parallel: { label: '并行路线', color: '#1d6952' },
  counter: { label: '反方观点', color: '#983636' },
};

function normalizeTitleKey(raw) {
  return String(raw || '')
    .replace(/[《》〈〉「」『』\s]/g, '')
    .toLowerCase();
}

function resolveRelationKey(node, idx) {
  const raw = String(node.relation || node.stage || '').trim();
  if (raw.includes('反方') || raw.includes('反制') || raw.includes('质疑')) {
    return { key: 'counter', label: '反方观点' };
  }
  if (raw.includes('并行') || raw.includes('竞争') || raw.includes('分叉')) {
    return { key: 'parallel', label: '并行路线' };
  }
  if (raw.includes('修正') || raw.includes('转向')) {
    return { key: 'revise', label: '修正转向' };
  }
  if (raw.includes('延续') || raw.includes('继承')) {
    return { key: 'extend', label: '延续发展' };
  }
  if (idx === 0 || raw.includes('源头') || raw.includes('起点')) {
    return { key: 'origin', label: '理论源头' };
  }
  return { key: 'extend', label: raw || '延续发展' };
}

function computeLineageTreeLayout(nodes) {
  const items = nodes.map((raw, idx) => {
    const rel = resolveRelationKey(raw, idx);
    return {
      id: `ln_${idx}`,
      parentId: null,
      relKey: rel.key,
      relLabel: rel.label,
      raw,
    };
  });

  const titleKeys = items.map((it) => normalizeTitleKey(it.raw.title));

  items.forEach((it, idx) => {
    if (idx === 0) return;
    const pRaw = String(it.raw.parent || '').trim();
    if (pRaw) {
      const pKey = normalizeTitleKey(pRaw);
      let foundIdx = titleKeys.findIndex((tk, j) => j !== idx && tk === pKey);
      if (foundIdx < 0) {
        foundIdx = titleKeys.findIndex(
          (tk, j) => j !== idx && tk && pKey && (tk.includes(pKey) || pKey.includes(tk))
        );
      }
      if (foundIdx >= 0) {
        it.parentId = items[foundIdx].id;
        return;
      }
    }
    it.parentId = items[idx - 1].id;
  });

  const byId = Object.fromEntries(items.map((it) => [it.id, it]));
  items.forEach((it) => {
    const seen = new Set([it.id]);
    let cur = it.parentId;
    while (cur && byId[cur]) {
      if (seen.has(cur)) {
        it.parentId = null;
        break;
      }
      seen.add(cur);
      cur = byId[cur].parentId;
    }
  });

  const childrenMap = {};
  items.forEach((it) => {
    childrenMap[it.id] = [];
  });
  const roots = [];
  items.forEach((it) => {
    if (it.parentId && byId[it.parentId]) {
      childrenMap[it.parentId].push(it);
    } else {
      roots.push(it);
    }
  });

  let maxDepth = 0;
  function measureDepth(it, d) {
    if (d > maxDepth) maxDepth = d;
    (childrenMap[it.id] || []).forEach((k) => measureDepth(k, d + 1));
  }
  roots.forEach((r) => measureDepth(r, 0));

  const colCount = Math.max(1, maxDepth + 1);
  const NODE_W = 240;
  const titleCharsPerLine = Math.max(10, Math.floor((NODE_W - 28) / 14.5));
  const summaryCharsPerLine = Math.max(12, Math.floor((NODE_W - 28) / 12.2));
  const NODE_H = Math.max(
    182,
    ...items.map((it) => {
      const titleLen = String(it.raw.title || '').length;
      const summaryLen = String(it.raw.summary || '').length;
      const titleLines = Math.max(1, Math.ceil(titleLen / titleCharsPerLine));
      const summaryLines = summaryLen > 0 ? Math.ceil(summaryLen / summaryCharsPerLine) : 0;
      const hasAuthor = Boolean(it.raw.author);
      const hasLink = (it.raw.kind === 'read' && Boolean(it.raw.book_id)) || it.raw.kind === 'extended';
      return 24 + 22 + 18 + titleLines * 20 + (hasAuthor ? 18 : 0) + summaryLines * 19.5 + (hasLink ? 24 : 0) + 12;
    })
  );
  const COL_GAP = 54;
  const ROW_GAP = 22;
  const PAD_X = 18;
  const PAD_Y = 18;

  const positions = {};
  let leafIdx = 0;

  function place(it, depth) {
    const kids = childrenMap[it.id] || [];
    const x = PAD_X + depth * (NODE_W + COL_GAP);
    if (!kids.length) {
      const y = PAD_Y + leafIdx * (NODE_H + ROW_GAP);
      leafIdx += 1;
      positions[it.id] = { x, y, w: NODE_W, h: NODE_H };
      return y;
    }
    const ys = kids.map((k) => place(k, depth + 1));
    const y = (ys[0] + ys[ys.length - 1]) / 2;
    positions[it.id] = { x, y, w: NODE_W, h: NODE_H };
    return y;
  }
  roots.forEach((r) => place(r, 0));

  const edges = [];
  items.forEach((it) => {
    if (it.parentId && positions[it.parentId] && positions[it.id]) {
      const p = positions[it.parentId];
      const c = positions[it.id];
      const x1 = p.x + p.w;
      const y1 = p.y + p.h / 2;
      const x2 = c.x - 2;
      const y2 = c.y + c.h / 2;
      const midX = x1 + (x2 - x1) * 0.52;
      edges.push({
        from: it.parentId,
        to: it.id,
        relKey: it.relKey,
        color: REL_META[it.relKey].color,
        d: `M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2} ${y2}`,
      });
    }
  });

  const width = PAD_X * 2 + colCount * NODE_W + maxDepth * COL_GAP;
  const height = PAD_Y * 2 + Math.max(1, leafIdx) * NODE_H + Math.max(0, leafIdx - 1) * ROW_GAP;
  return { items, positions, edges, width, height };
}

function getBranchNodeSet(items, focusId) {
  if (!focusId) return null;
  const byId = Object.fromEntries(items.map((it) => [it.id, it]));
  if (!byId[focusId]) return null;
  const set = new Set([focusId]);
  let cur = byId[focusId];
  while (cur && cur.parentId && byId[cur.parentId]) {
    set.add(cur.parentId);
    cur = byId[cur.parentId];
  }
  const q = [focusId];
  while (q.length) {
    const id = q.shift();
    items.forEach((it) => {
      if (it.parentId === id && !set.has(it.id)) {
        set.add(it.id);
        q.push(it.id);
      }
    });
  }
  return set;
}

/* ==============================================================
   GPU 弹簧物理堆叠书架子组件
   ============================================================== */
function RibbonShelfList({ books, useStack, showThemePill, onOpenBook, onRemoveBook }) {
  const listRef = useRef(null);
  const engineRef = useRef({
    rafId: null,
    active: false,
    cards: [],
    states: [],
    activeIdx: -1,
    pointerY: -1,
    cardH: 204,
    peek: 94,
    openGap: 18,
    openShift: 128,
    lastTs: 0,
  });

  const bookIdsKey = useMemo(() => books.map((b) => b.id).join('|'), [books]);

  const stopEngine = useCallback(() => {
    const eng = engineRef.current;
    if (eng.rafId !== null) {
      cancelAnimationFrame(eng.rafId);
      eng.rafId = null;
    }
    eng.active = false;
    eng.cards = [];
    eng.states = [];
    eng.activeIdx = -1;
    eng.pointerY = -1;
    listRef.current?.classList.remove('is-animating');
  }, []);

  const applyTransform = (el, st, zIndex, isActive) => {
    const nextTransform = `translate3d(0, ${st.y.toFixed(1)}px, 0) rotateX(${st.rotX.toFixed(2)}deg) rotateZ(${st.rotZ.toFixed(2)}deg) scale(${st.scale.toFixed(4)})`;
    if (el.dataset.tf !== nextTransform) {
      el.dataset.tf = nextTransform;
      el.style.transform = nextTransform;
    }
    const nextZ = String(zIndex);
    if (el.style.zIndex !== nextZ) {
      el.style.zIndex = nextZ;
    }
    el.classList.toggle('is-active-card', isActive);
  };

  const kickSpring = useCallback(() => {
    const eng = engineRef.current;
    if (!eng.active || eng.rafId !== null) return;
    eng.lastTs = 0;
    listRef.current?.classList.add('is-animating');

    const tick = (ts) => {
      if (!eng.active) return;
      const rawDt = eng.lastTs ? Math.min((ts - eng.lastTs) / 1000, 0.05) : 0.016;
      eng.lastTs = ts;

      const { states, activeIdx, pointerY, cardH, peek, openShift } = eng;
      for (let i = 0; i < states.length; i++) {
        const st = states[i];
        const altZ = i % 2 === 0 ? -0.62 : 0.56;
        if (activeIdx === -1) {
          st.ty = i * peek;
          st.tRotX = 2.1;
          st.tRotZ = altZ;
          st.tScale = 1.0;
        } else if (i < activeIdx) {
          const dist = activeIdx - i;
          st.ty = i * peek - Math.max(0, 7 - dist * 3);
          st.tRotX = 2.6;
          st.tRotZ = altZ;
          st.tScale = 0.992;
        } else if (i === activeIdx) {
          let microY = 0;
          let microPitch = 0;
          if (pointerY >= 0) {
            const cardTop = i * peek;
            const ratio = Math.max(-1, Math.min(1, ((pointerY - cardTop) / Math.max(1, cardH)) * 2 - 1));
            microY = ratio * 3.0;
            microPitch = -ratio * 0.7;
          }
          st.ty = i * peek - 4 + microY;
          st.tRotX = microPitch;
          st.tRotZ = 0;
          st.tScale = 1.012;
        } else {
          st.ty = i * peek + openShift;
          st.tRotX = 2.3;
          st.tRotZ = altZ;
          st.tScale = 0.996;
        }
      }

      const stiffness = 340;
      const damping = 34;
      const subSteps = rawDt > 0.02 ? 2 : 1;
      const stepDt = rawDt / subSteps;
      const lerp = 1 - Math.exp(-rawDt * 18);
      let moving = false;

      for (let i = 0; i < eng.cards.length; i++) {
        const st = states[i];
        for (let s = 0; s < subSteps; s++) {
          const ay = (st.ty - st.y) * stiffness - st.vy * damping;
          st.vy += ay * stepDt;
          st.y += st.vy * stepDt;
        }
        st.rotX += (st.tRotX - st.rotX) * lerp;
        st.rotZ += (st.tRotZ - st.rotZ) * lerp;
        st.scale += (st.tScale - st.scale) * lerp;

        if (
          Math.abs(st.ty - st.y) > 0.08 ||
          Math.abs(st.vy) > 0.12 ||
          Math.abs(st.tRotX - st.rotX) > 0.03 ||
          Math.abs(st.tRotZ - st.rotZ) > 0.02 ||
          Math.abs(st.tScale - st.scale) > 0.0005
        ) {
          moving = true;
        } else {
          st.y = st.ty;
          st.vy = 0;
          st.rotX = st.tRotX;
          st.rotZ = st.tRotZ;
          st.scale = st.tScale;
        }
        const isAct = i === eng.activeIdx;
        applyTransform(eng.cards[i], st, isAct ? 40 : i + 1, isAct);
      }

      if (moving) {
        eng.rafId = requestAnimationFrame(tick);
      } else {
        eng.rafId = null;
        eng.lastTs = 0;
        listRef.current?.classList.remove('is-animating');
      }
    };

    eng.rafId = requestAnimationFrame(tick);
  }, []);

  const initEngine = useCallback(() => {
    const listEl = listRef.current;
    stopEngine();
    if (!listEl) return;
    const cards = Array.from(listEl.querySelectorAll('.ribbon-card'));
    if (!useStack || !cards.length) {
      listEl.style.height = '';
      cards.forEach((c) => {
        delete c.dataset.tf;
        c.style.transform = '';
        c.style.zIndex = '';
        c.classList.remove('is-active-card');
      });
      return;
    }

    const narrow = listEl.clientWidth <= 600;
    const peek = narrow ? 94 : 100;
    const openGap = 18;
    const cardH = Math.max(...cards.map((c) => c.offsetHeight), narrow ? 158 : 204);
    const openShift = Math.max(0, cardH - peek + openGap);
    const totalH = (cards.length - 1) * peek + cardH + openShift + 16;
    listEl.style.height = `${totalH}px`;

    const eng = engineRef.current;
    eng.active = true;
    eng.cards = cards;
    eng.cardH = cardH;
    eng.peek = peek;
    eng.openGap = openGap;
    eng.openShift = openShift;
    eng.activeIdx = -1;
    eng.pointerY = -1;
    eng.states = cards.map((_, i) => {
      const altZ = i % 2 === 0 ? -0.62 : 0.56;
      return {
        y: i * peek,
        vy: 0,
        rotX: 2.1,
        rotZ: altZ,
        scale: 1.0,
        ty: i * peek,
        tRotX: 2.1,
        tRotZ: altZ,
        tScale: 1.0,
      };
    });
    cards.forEach((el, i) => applyTransform(el, eng.states[i], i + 1, false));
  }, [stopEngine, useStack]);

  useEffect(() => {
    initEngine();
    const listEl = listRef.current;
    let ro = null;
    if (listEl && typeof ResizeObserver !== 'undefined' && useStack) {
      let lastW = listEl.clientWidth;
      ro = new ResizeObserver(() => {
        if (Math.abs(listEl.clientWidth - lastW) > 6) {
          lastW = listEl.clientWidth;
          initEngine();
        }
      });
      ro.observe(listEl);
    }
    if (typeof document !== 'undefined' && document.fonts && document.fonts.ready && useStack) {
      document.fonts.ready.then(() => {
        if (engineRef.current.active) initEngine();
      });
    }
    return () => {
      if (ro) ro.disconnect();
      stopEngine();
    };
  }, [initEngine, stopEngine, useStack, bookIdsKey]);

  const handlePointerMove = (evt) => {
    const eng = engineRef.current;
    if (!eng.active || evt.pointerType === 'touch' || !listRef.current) return;
    const rect = listRef.current.getBoundingClientRect();
    const py = evt.clientY - rect.top;
    eng.pointerY = py;
    const n = eng.cards.length;
    if (!n || py < 0) return;

    let nextIdx = eng.activeIdx;
    if (eng.activeIdx === -1) {
      nextIdx = Math.max(0, Math.min(n - 1, Math.floor(py / eng.peek)));
    } else {
      const actTop = eng.activeIdx * eng.peek;
      const actBottom = actTop + eng.cardH + 6;
      if (py >= actTop && py <= actBottom) {
        nextIdx = eng.activeIdx;
      } else if (py < actTop) {
        nextIdx = Math.max(0, Math.min(eng.activeIdx - 1, Math.floor(py / eng.peek)));
      } else {
        const belowStart = actTop + eng.cardH + eng.openGap;
        nextIdx = Math.min(
          n - 1,
          eng.activeIdx + 1 + Math.max(0, Math.floor((py - belowStart) / eng.peek))
        );
      }
    }
    eng.activeIdx = nextIdx;
    kickSpring();
  };

  const handlePointerLeave = (evt) => {
    const eng = engineRef.current;
    if (!eng.active || evt.pointerType === 'touch') return;
    eng.activeIdx = -1;
    eng.pointerY = -1;
    kickSpring();
  };

  return h(
    'div',
    {
      ref: listRef,
      className: `ribbon-list${useStack ? ' is-stacked' : ''}`,
      onPointerMove: handlePointerMove,
      onPointerLeave: handlePointerLeave,
    },
    books.map((book, idx) =>
      h(
        'article',
        {
          key: book.id,
          role: 'button',
          tabIndex: 0,
          className: 'ribbon-card',
          onClick: () => {
            const eng = engineRef.current;
            if (eng.active && eng.activeIdx !== idx) {
              eng.activeIdx = idx;
              kickSpring();
              return;
            }
            onOpenBook(book.id);
          },
          onKeyDown: (e) => {
            if (e.target !== e.currentTarget) return;
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              onOpenBook(book.id);
            }
          },
          onPointerMove: (e) => {
            if (e.pointerType === 'touch') return;
            const r = e.currentTarget.getBoundingClientRect();
            if (r.width > 0 && r.height > 0) {
              const x = (((e.clientX - r.left) / r.width) * 100).toFixed(1);
              const y = (((e.clientY - r.top) / r.height) * 100).toFixed(1);
              e.currentTarget.style.setProperty('--mx', `${x}%`);
              e.currentTarget.style.setProperty('--my', `${y}%`);
            }
          },
          style: {
            '--ribbon-deep': book.ribbon_deep,
            '--ribbon-mid': book.ribbon_mid,
            '--ribbon-tint': book.ribbon_tint || '215, 228, 248',
          },
        },
        book.cover_watermark
          ? h('div', {
              className: 'ribbon-wm',
              style: { '--wm-img': `url('${book.cover_watermark}')` },
              'aria-hidden': 'true',
            })
          : null,
        h('div', { className: 'ribbon-glare', 'aria-hidden': 'true' }),
        h(
          'button',
          {
            type: 'button',
            className: 'ribbon-remove-btn',
            title: '移出书架，可随时恢复',
            'aria-label': `移出《${book.title}》`,
            onClick: (e) => {
              e.stopPropagation();
              onRemoveBook(book);
            },
          },
          h(HideSvg)
        ),
        h(
          'div',
          { className: 'ribbon-content' },
          h(
            'div',
            { className: 'ribbon-eyebrow tabular' },
            h('span', null, book.read_date),
            h('span', null, '·'),
            h('span', null, `${book.highlight_count} 条划线`),
            showThemePill && Array.isArray(book.themes) && book.themes.length > 0
              ? h('span', { className: 'ribbon-theme-pill' }, book.themes[0])
              : null
          ),
          h(
            'div',
            { className: 'ribbon-title-row' },
            h('h2', { className: 'ribbon-title' }, `《${book.title}》`),
            book.author ? h('span', { className: 'ribbon-author' }, book.author) : null
          ),
          book.one_liner ? h('p', { className: 'ribbon-liner' }, book.one_liner) : null
        ),
        h(
          'div',
          { className: 'ribbon-cover-wrap' },
          h(
            'div',
            { className: 'book-cover-frame ribbon-cover' },
            h('img', { src: book.cover, alt: `《${book.title}》封面` })
          )
        )
      )
    )
  );
}

function getLegacyDirKindLabel(kind) {
  if (kind === 'legacy_nested_dir') return '旧嵌套目录';
  if (kind === 'previous_notes_dir') return '原笔记目录';
  return '相关目录';
}

function getLegacyDirCount(item) {
  const files = Array.isArray(item.note_files)
    ? item.note_files.map((f) => String(f || '').trim()).filter(Boolean)
    : [];
  return typeof item.note_count === 'number' && item.note_count > 0
    ? item.note_count
    : files.length;
}

function buildDirNoticeSummary(validLegacyDirs, extraWarnings) {
  if (validLegacyDirs.length === 1) {
    const first = validLegacyDirs[0];
    const label = getLegacyDirKindLabel(first.kind);
    const count = getLegacyDirCount(first);
    return count > 0
      ? `${label}含 ${count} 份笔记（未移动）`
      : `${label}存在笔记差异（未移动）`;
  }
  if (validLegacyDirs.length > 1) {
    const totalCount = validLegacyDirs.reduce((sum, item) => sum + getLegacyDirCount(item), 0);
    return totalCount > 0
      ? `发现 ${validLegacyDirs.length} 处旧目录共 ${totalCount} 份笔记（未移动）`
      : `发现 ${validLegacyDirs.length} 处目录差异（未移动）`;
  }
  if (extraWarnings.length === 1) {
    return extraWarnings[0];
  }
  return `目录差异提示（${extraWarnings.length} 条）`;
}

function FolderModal({
  open,
  currentVaultDir,
  currentNotesDir = '',
  legacyDirs = [],
  directoryWarnings = [],
  sourceMode,
  demoMode: _demoMode,
  saving,
  errorText,
  ignoredEntries = [],
  restoringKey = '',
  onClose,
  onSave,
  onRestoreEntry,
  onRestoreAllIgnored,
}) {
  const effectiveNotesDir = String(currentNotesDir || currentVaultDir || '').trim();
  const [inputPath, setInputPath] = useState(effectiveNotesDir);
  const [scrolled, setScrolled] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    if (open) {
      setInputPath(effectiveNotesDir);
      setScrolled(false);
    }
  }, [open, effectiveNotesDir]);

  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (event) => {
      if (event.key === 'Escape' && !saving && !restoringKey) onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, saving, restoringKey, onClose]);

  if (!open) return null;

  const isVault = sourceMode === 'vault';
  const isBusy = saving || Boolean(restoringKey);
  const canResetDefault = isVault && Boolean(effectiveNotesDir);
  const validLegacyDirs = Array.isArray(legacyDirs)
    ? legacyDirs.filter((item) => item && typeof item.path === 'string' && item.path.trim())
    : [];
  const coveredMessages = new Set(
    validLegacyDirs.map((item) => String(item.message || '').trim()).filter(Boolean)
  );
  const extraWarnings = Array.isArray(directoryWarnings)
    ? directoryWarnings
        .map((w) => String(w || '').trim())
        .filter((w) => Boolean(w) && !coveredMessages.has(w))
    : [];
  const hasDirNotice = validLegacyDirs.length > 0 || extraWarnings.length > 0;
  const noticeSummaryText = hasDirNotice
    ? buildDirNoticeSummary(validLegacyDirs, extraWarnings)
    : '';

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (isBusy) return;
    await onSave(inputPath.trim());
  };

  const handleReset = async () => {
    if (isBusy || !canResetDefault) return;
    setInputPath('');
    await onSave('');
  };

  const handleClearInput = () => {
    if (isBusy) return;
    setInputPath('');
    inputRef.current?.focus();
  };

  return h(
    'div',
    {
      className: 'modal-backdrop',
      role: 'presentation',
      onClick: (e) => {
        if (e.target === e.currentTarget && !isBusy) onClose();
      },
    },
    h(
      'div',
      {
        className: 'modal-sheet',
        role: 'dialog',
        'aria-modal': 'true',
        'aria-labelledby': 'rsFolderModalTitle',
      },
      h(
        'div',
        { className: `modal-header${scrolled ? ' is-scrolled' : ''}` },
        h('h2', { className: 'modal-title', id: 'rsFolderModalTitle' }, '书库设置'),
        h(
          'button',
          {
            type: 'button',
            className: 'modal-close',
            onClick: onClose,
            disabled: isBusy,
            'aria-label': '关闭弹窗',
          },
          h(
            'svg',
            {
              width: 16,
              height: 16,
              viewBox: '0 0 16 16',
              fill: 'none',
              stroke: 'currentColor',
              strokeWidth: 1.7,
              strokeLinecap: 'round',
              'aria-hidden': 'true',
            },
            h('path', { d: 'M4 4l8 8M12 4l-8 8' })
          )
        )
      ),
      h(
        'form',
        { className: 'modal-form', onSubmit: handleSubmit },
        h(
          'div',
          {
            className: 'modal-scroll',
            onScroll: (e) => setScrolled(e.currentTarget.scrollTop > 4),
          },
          h(
            'div',
            { className: 'modal-section' },
            h(
              'div',
              { className: 'field-head' },
              h('label', { className: 'field-label', htmlFor: 'rsVaultDirInput' }, '阅读笔记文件夹')
            ),
            h(
              'div',
              { className: 'folder-input-wrap' },
              h('input', {
                ref: inputRef,
                id: 'rsVaultDirInput',
                type: 'text',
                className: 'folder-path-input',
                value: inputPath,
                onChange: (e) => setInputPath(e.target.value),
                placeholder: '输入笔记文件夹路径，例如 /Users/用户名/Obsidian/阅读',
                disabled: saving,
                spellCheck: false,
                autoComplete: 'off',
              }),
              inputPath && !isBusy
                ? h(
                    'button',
                    {
                      type: 'button',
                      className: 'folder-input-clear',
                      onClick: handleClearInput,
                      'aria-label': '清空路径',
                      title: '清空路径',
                    },
                    h(
                      'svg',
                      {
                        width: 13,
                        height: 13,
                        viewBox: '0 0 16 16',
                        fill: 'none',
                        stroke: 'currentColor',
                        strokeWidth: 1.8,
                        strokeLinecap: 'round',
                        'aria-hidden': 'true',
                      },
                      h('path', { d: 'M4.5 4.5l7 7M11.5 4.5l-7 7' })
                    )
                  )
                : null
            ),
            h('p', { className: 'field-hint' }, '导出与看板读取共用此目录，不再额外拼接子文件夹。'),
            hasDirNotice
              ? h(
                  'details',
                  { className: 'dir-notice', role: 'status', 'aria-live': 'polite' },
                  h(
                    'summary',
                    { className: 'dir-notice-summary' },
                    h(
                      'span',
                      { className: 'dir-notice-summary-left' },
                      h('span', { className: 'dir-notice-dot', 'aria-hidden': 'true' }),
                      h('span', { className: 'dir-notice-title' }, noticeSummaryText)
                    ),
                    h(
                      'span',
                      { className: 'dir-notice-expand' },
                      h('span', { className: 'dir-notice-expand-more' }, '查看详情'),
                      h('span', { className: 'dir-notice-expand-less' }, '收起详情')
                    )
                  ),
                  h(
                    'div',
                    { className: 'dir-notice-detail' },
                    effectiveNotesDir
                      ? h(
                          'div',
                          { className: 'dir-notice-block' },
                          h('span', { className: 'dir-notice-meta-label' }, '当前生效目录'),
                          h('code', { className: 'dir-notice-path' }, effectiveNotesDir)
                        )
                      : null,
                    validLegacyDirs.map((item) => {
                      const files = Array.isArray(item.note_files)
                        ? item.note_files.map((f) => String(f || '').trim()).filter(Boolean)
                        : [];
                      const count = getLegacyDirCount(item);
                      const sampleFiles = files.slice(0, 5);
                      return h(
                        'div',
                        { key: item.path, className: 'dir-notice-block' },
                        h(
                          'div',
                          { className: 'dir-notice-row-head' },
                          h('span', { className: 'dir-notice-kind' }, getLegacyDirKindLabel(item.kind)),
                          h('span', { className: 'dir-notice-count tabular' }, `${count} 份笔记`)
                        ),
                        h('code', { className: 'dir-notice-path' }, item.path),
                        sampleFiles.length > 0
                          ? h(
                              'div',
                              { className: 'dir-notice-files' },
                              `示例文件：${sampleFiles.join('、')}${count > sampleFiles.length ? ` 等共 ${count} 份` : ''}`
                            )
                          : null
                      );
                    }),
                    extraWarnings.map((warning, idx) =>
                      h(
                        'div',
                        { key: `warn-${idx}`, className: 'dir-notice-block' },
                        h('p', { className: 'dir-notice-warn-text' }, warning)
                      )
                    ),
                    validLegacyDirs.length > 0
                      ? h('p', { className: 'dir-notice-foot' }, '系统未自动移动上述文件，可按需手动整理。')
                      : null
                  )
                )
              : null,
            errorText ? h('div', { className: 'modal-error', role: 'alert' }, errorText) : null
          ),
          ignoredEntries.length > 0
            ? h(
                'section',
                {
                  className: 'modal-section',
                  'aria-label': '已隐藏书目管理',
                },
                h(
                  'div',
                  { className: 'field-head' },
                  h('span', { className: 'field-label' }, '已隐藏书目'),
                  ignoredEntries.length > 1
                    ? h(
                        'button',
                        {
                          type: 'button',
                          className: 'modal-text-action',
                          disabled: isBusy,
                          onClick: () => void onRestoreAllIgnored(),
                        },
                        restoringKey === '__all__' ? '处理中...' : '全部恢复'
                      )
                    : null
                ),
                h(
                  'ul',
                  { className: 'modal-ignored-list' },
                  ignoredEntries.map((entry) => {
                    const rowKey = entry.external_id || entry.book_id || entry.title;
                    const rowBusy = restoringKey === rowKey || restoringKey === '__all__';
                    return h(
                      'li',
                      { key: rowKey, className: 'modal-ignored-item' },
                      h(
                        'div',
                        { className: 'modal-ignored-meta' },
                        h('span', { className: 'modal-ignored-book' }, `《${entry.title || entry.external_id || entry.book_id}》`),
                        entry.author
                          ? h('span', { className: 'modal-ignored-author' }, entry.author)
                          : null
                      ),
                      h(
                        'button',
                        {
                          type: 'button',
                          className: 'modal-ignored-restore',
                          disabled: isBusy,
                          onClick: () => void onRestoreEntry(entry),
                        },
                        rowBusy ? '处理中...' : '恢复显示'
                      )
                    );
                  })
                )
              )
            : null
        ),
        h(
          'div',
          { className: 'modal-footer' },
          h(
            'button',
            {
              type: 'button',
              className: 'modal-btn-ghost',
              onClick: handleReset,
              disabled: isBusy || !canResetDefault,
            },
            '切回默认书库'
          ),
          h(
            'div',
            { className: 'modal-footer-right' },
            h(
              'button',
              {
                type: 'button',
                className: 'modal-btn-secondary',
                onClick: onClose,
                disabled: isBusy,
              },
              hasDirNotice ? '关闭' : '取消'
            ),
            h(
              'button',
              {
                type: 'submit',
                className: 'modal-btn-primary',
                disabled: isBusy,
              },
              saving ? '保存中...' : '保存设置'
            )
          )
        )
      )
    )
  );
}

/* ==============================================================
   主题阅读顶部书封展示（<= 4 册静态居中，>= 5 册阻尼轮播）
   ============================================================== */
function TopicHeroCovers({ books, onOpenBook }) {
  const stageRef = useRef(null);
  const cardElsRef = useRef([]);
  const [centerIdx, setCenterIdx] = useState(0);
  const carRef = useRef({
    rafId: null,
    pos: 0,
    target: 0,
    vel: 0,
    dragging: false,
    dragMoved: false,
    startX: 0,
    startPos: 0,
    lastTs: 0,
  });

  const bookIdsKey = useMemo(() => books.map((b) => b.id).join('|'), [books]);
  const isCarousel = books.length >= 5;

  const paintCarousel = useCallback(() => {
    const car = carRef.current;
    const count = books.length;
    if (!count) return;
    const spacing = 82;
    const p = car.pos;
    const curCenter = Math.max(0, Math.min(count - 1, Math.round(p)));
    setCenterIdx((prev) => (prev === curCenter ? prev : curCenter));
    cardElsRef.current.forEach((el, i) => {
      if (!el) return;
      const d = i - p;
      const absD = Math.abs(d);
      const x = d * spacing - Math.sign(d) * Math.min(absD, 3) * 5;
      const y = Math.min(12, absD * absD * 2.4);
      const scale = Math.max(0.72, 1.06 - absD * 0.13);
      const rotY = Math.max(-22, Math.min(22, -d * 8.5));
      const op = Math.max(0.22, 1 - absD * 0.22);
      const z = 20 - Math.round(absD * 4);
      el.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0) rotateY(${rotY.toFixed(2)}deg) scale(${scale.toFixed(4)})`;
      el.style.opacity = op.toFixed(3);
      el.style.zIndex = String(z);
      el.classList.toggle('is-center', i === curCenter);
    });
  }, [books.length]);

  const kickCarousel = useCallback(() => {
    const car = carRef.current;
    if (car.rafId !== null) return;
    car.lastTs = 0;
    const tick = (ts) => {
      const dt = car.lastTs ? Math.min((ts - car.lastTs) / 1000, 0.04) : 0.016;
      car.lastTs = ts;
      if (!car.dragging) {
        const stiffness = 210;
        const damping = 30;
        const acc = (car.target - car.pos) * stiffness - car.vel * damping;
        car.vel += acc * dt;
        car.pos += car.vel * dt;
        if (Math.abs(car.target - car.pos) < 0.002 && Math.abs(car.vel) < 0.008) {
          car.pos = car.target;
          car.vel = 0;
          paintCarousel();
          car.rafId = null;
          return;
        }
      }
      paintCarousel();
      car.rafId = requestAnimationFrame(tick);
    };
    car.rafId = requestAnimationFrame(tick);
  }, [paintCarousel]);

  const snapTo = useCallback(
    (idx) => {
      const car = carRef.current;
      car.target = Math.max(0, Math.min(books.length - 1, idx));
      kickCarousel();
    },
    [books.length, kickCarousel]
  );

  useEffect(() => {
    const car = carRef.current;
    if (car.rafId !== null) {
      cancelAnimationFrame(car.rafId);
      car.rafId = null;
    }
    if (!isCarousel) return undefined;
    const midIdx = Math.floor((books.length - 1) / 2);
    car.pos = midIdx;
    car.target = midIdx;
    car.vel = 0;
    car.dragging = false;
    car.dragMoved = false;
    setCenterIdx(midIdx);
    paintCarousel();

    const stage = stageRef.current;
    let wheelAcc = 0;
    const onWheel = (e) => {
      const delta = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      if (Math.abs(delta) < 2) return;
      e.preventDefault();
      wheelAcc += delta;
      if (Math.abs(wheelAcc) >= 42) {
        snapTo(Math.round(car.target) + (wheelAcc > 0 ? 1 : -1));
        wheelAcc = 0;
      }
    };
    if (stage) stage.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      if (car.rafId !== null) {
        cancelAnimationFrame(car.rafId);
        car.rafId = null;
      }
      if (stage) stage.removeEventListener('wheel', onWheel);
    };
  }, [isCarousel, bookIdsKey, books.length, paintCarousel, snapTo]);

  if (!books.length) return null;

  if (!isCarousel) {
    return h(
      'div',
      { className: 'covers-static-row' },
      books.map((bk) =>
        h(
          'button',
          {
            key: bk.id,
            type: 'button',
            className: 'cover-static-btn',
            title: `查看《${bk.title}》笔记`,
            onClick: () => onOpenBook(bk.id),
          },
          h(
            'div',
            { className: 'book-cover-frame cover-static-box' },
            h('img', { src: bk.cover, alt: `《${bk.title}》封面` })
          ),
          h('span', { className: 'cover-static-title' }, bk.title)
        )
      )
    );
  }

  return h(
    'div',
    { className: 'carousel-shell' },
    h(
      'button',
      {
        type: 'button',
        className: 'carousel-arrow is-prev',
        'aria-label': '上一本书',
        disabled: centerIdx <= 0,
        onClick: () => snapTo(Math.round(carRef.current.target) - 1),
      },
      h(
        'svg',
        { width: 14, height: 14, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, 'aria-hidden': 'true' },
        h('path', { d: 'M15 18l-6-6 6-6', strokeLinecap: 'round', strokeLinejoin: 'round' })
      )
    ),
    h(
      'button',
      {
        type: 'button',
        className: 'carousel-arrow is-next',
        'aria-label': '下一本书',
        disabled: centerIdx >= books.length - 1,
        onClick: () => snapTo(Math.round(carRef.current.target) + 1),
      },
      h(
        'svg',
        { width: 14, height: 14, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, 'aria-hidden': 'true' },
        h('path', { d: 'M9 18l6-6-6-6', strokeLinecap: 'round', strokeLinejoin: 'round' })
      )
    ),
    h(
      'div',
      {
        ref: stageRef,
        className: 'carousel-stage',
        onPointerDown: (e) => {
          const car = carRef.current;
          car.dragging = true;
          car.dragMoved = false;
          car.startX = e.clientX;
          car.startPos = car.pos;
          car.vel = 0;
          e.currentTarget.classList.add('is-dragging');
          e.currentTarget.setPointerCapture(e.pointerId);
        },
        onPointerMove: (e) => {
          const car = carRef.current;
          if (!car.dragging) return;
          const dx = e.clientX - car.startX;
          if (Math.abs(dx) > 6) car.dragMoved = true;
          const raw = car.startPos - dx / 115;
          car.pos = Math.max(-0.28, Math.min(books.length - 0.72, raw));
          paintCarousel();
        },
        onPointerUp: (e) => {
          const car = carRef.current;
          if (!car.dragging) return;
          car.dragging = false;
          e.currentTarget.classList.remove('is-dragging');
          snapTo(Math.round(car.pos));
        },
        onPointerCancel: (e) => {
          const car = carRef.current;
          if (!car.dragging) return;
          car.dragging = false;
          e.currentTarget.classList.remove('is-dragging');
          snapTo(Math.round(car.pos));
        },
      },
      books.map((bk, idx) =>
        h(
          'button',
          {
            key: bk.id,
            ref: (el) => {
              cardElsRef.current[idx] = el;
            },
            type: 'button',
            className: `carousel-card${idx === centerIdx ? ' is-center' : ''}`,
            title: bk.title,
            'aria-label': bk.title,
            onClick: () => {
              if (carRef.current.dragMoved) return;
              if (Math.round(carRef.current.target) === idx) {
                onOpenBook(bk.id);
              } else {
                snapTo(idx);
              }
            },
          },
          h('div', { className: 'book-cover-frame' }, h('img', { src: bk.cover, alt: `《${bk.title}》封面` }))
        )
      )
    )
  );
}

/* ==============================================================
   思想脉络矢量树渲染（内嵌预览 & 全图灯箱复用）
   ============================================================== */
function LineageTreeGraphic({
  layout,
  prefix,
  focusId,
  interactive,
  onToggleFocus,
  onOpenBook,
  onOpenExtended,
}) {
  const hiSet = useMemo(
    () => (interactive ? getBranchNodeSet(layout.items, focusId) : null),
    [interactive, layout.items, focusId]
  );

  return h(
    React.Fragment,
    null,
    h(
      'svg',
      {
        className: 'tree-links-svg',
        width: layout.width,
        height: layout.height,
        viewBox: `0 0 ${layout.width} ${layout.height}`,
        'aria-hidden': 'true',
      },
      h(
        'defs',
        null,
        Object.entries(REL_META).map(([k, m]) =>
          h(
            'marker',
            {
              key: k,
              id: `${prefix}-arr-${k}`,
              viewBox: '0 0 10 10',
              refX: 7.5,
              refY: 5,
              markerWidth: 6.5,
              markerHeight: 6.5,
              orient: 'auto',
            },
            h('path', { d: 'M 1.5 1.6 L 8.5 5 L 1.5 8.4 Z', fill: m.color })
          )
        )
      ),
      layout.edges.map((e, idx) => {
        const isHi = Boolean(hiSet && hiSet.has(e.from) && hiSet.has(e.to));
        const isDim = Boolean(hiSet && !isHi);
        return h('path', {
          key: `${e.from}-${e.to}-${idx}`,
          className: `tree-edge${isHi ? ' is-hi' : ''}${isDim ? ' is-dim' : ''}`,
          d: e.d,
          stroke: e.color,
          strokeDasharray: e.relKey === 'counter' ? '6 4' : undefined,
          markerEnd: `url(#${prefix}-arr-${e.relKey})`,
        });
      })
    ),
    layout.items.map((item) => {
      const pos = layout.positions[item.id];
      const node = item.raw;
      const isFoc = interactive && focusId === item.id;
      const isDim = Boolean(hiSet && !hiSet.has(item.id));
      return h(
        'article',
        {
          key: item.id,
          className: `tree-node${interactive ? ' is-interactive' : ''}${isFoc ? ' is-focused' : ''}${isDim ? ' is-dim' : ''}`,
          style: {
            left: `${pos.x}px`,
            top: `${pos.y}px`,
            width: `${pos.w}px`,
            height: `${pos.h}px`,
          },
          onClick: interactive
            ? (e) => {
                e.stopPropagation();
                if (onToggleFocus) onToggleFocus(item.id);
              }
            : undefined,
        },
        h(
          'div',
          { className: 'tn-top' },
          h('span', { className: 'tn-era tabular' }, node.era),
          h('span', { className: `rel-badge is-${item.relKey}` }, item.relLabel)
        ),
        h('h4', { className: 'tn-title' }, node.title),
        node.author ? h('div', { className: 'tn-author' }, node.author) : null,
        node.summary ? h('p', { className: 'tn-summary' }, node.summary) : null,
        interactive
          ? node.kind === 'read' && node.book_id
            ? h(
                'button',
                {
                  type: 'button',
                  className: 'tn-read-link',
                  onClick: (e) => {
                    e.stopPropagation();
                    if (onOpenBook) onOpenBook(node.book_id);
                  },
                },
                h('span', { className: 'status-dot', 'aria-hidden': 'true' }),
                '已读 · 查看笔记 →'
              )
            : node.kind === 'extended'
              ? h(
                  'button',
                  {
                    type: 'button',
                    className: 'tn-read-link is-extended',
                    onClick: (e) => {
                      e.stopPropagation();
                      if (onOpenExtended) onOpenExtended();
                    },
                  },
                  '查看思辨书单 →'
                )
              : null
          : node.kind === 'read'
            ? h(
                'span',
                { className: 'tn-status' },
                h('span', { className: 'status-dot', 'aria-hidden': 'true' }),
                '书架已读'
              )
            : node.kind === 'extended'
              ? h('span', { className: 'tn-status is-extended' }, '思辨书单')
              : null
      );
    })
  );
}

/* ==============================================================
   主题阅读主视图（左侧折叠目录 + 右侧专注纸面 + 全图灯箱 + 行内引证）
   ============================================================== */
function ThematicReadingView({
  comparisons,
  activeComparison,
  bookMap,
  rootRef,
  scrollRef,
  onSelectComparison,
  onOpenBook,
  onOpenExtended,
}) {
  const layoutRef = useRef(null);
  const treeVpRef = useRef(null);
  const lbCanvasRef = useRef(null);
  const lbWorldRef = useRef(null);
  const citePopRef = useRef(null);
  const activeCiteBtnRef = useRef(null);
  const citeHideTimerRef = useRef(null);

  const [railCollapsed, setRailCollapsed] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedGroups, setExpandedGroups] = useState(
    () => new Set([resolveTopicCategory(activeComparison)])
  );
  const [footnotesOpen, setFootnotesOpen] = useState(false);

  const [previewScale, setPreviewScale] = useState(1);
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [lbFocusedId, setLbFocusedId] = useState(null);
  const [lbZoomPct, setLbZoomPct] = useState(100);
  const lbTransformRef = useRef({
    scale: 1,
    x: 0,
    y: 0,
    panning: false,
    sx: 0,
    sy: 0,
    ox: 0,
    oy: 0,
  });

  const [activeCite, setActiveCite] = useState(null);
  const activeCategory = resolveTopicCategory(activeComparison);

  useEffect(() => {
    setExpandedGroups((prev) => {
      if (prev.has(activeCategory)) return prev;
      const next = new Set(prev);
      next.add(activeCategory);
      return next;
    });
    setFootnotesOpen(false);
    setLightboxOpen(false);
    setLbFocusedId(null);
    setActiveCite(null);
    activeCiteBtnRef.current = null;
  }, [activeComparison.id, activeCategory]);

  const coverBooks = useMemo(() => {
    const out = [];
    const seen = new Set();
    const candidateIds =
      Array.isArray(activeComparison.book_ids) && activeComparison.book_ids.length
        ? activeComparison.book_ids
        : [activeComparison.book_a_id, activeComparison.book_b_id];
    for (const bid of candidateIds) {
      const bk = bid ? bookMap.get(bid) : null;
      if (bk && !seen.has(bk.id)) {
        seen.add(bk.id);
        out.push(bk);
      }
    }
    return out;
  }, [activeComparison, bookMap]);

  const treeLayout = useMemo(() => {
    const lineage = activeComparison.lineage ?? [];
    return lineage.length > 0 ? computeLineageTreeLayout(lineage) : null;
  }, [activeComparison.lineage]);

  const hasCounterEdge = useMemo(
    () => (treeLayout ? treeLayout.edges.some((e) => e.relKey === 'counter') : false),
    [treeLayout]
  );

  const { list: citationsList, map: citationsMap } = useMemo(
    () => normalizeCitations(activeComparison.citations),
    [activeComparison.citations]
  );

  const coreClaims = useMemo(() => resolveCoreClaims(activeComparison), [activeComparison]);

  const synthesisParagraphs = useMemo(() => {
    const raw = String(activeComparison.synthesis || '').trim();
    if (!raw) return [];
    return raw
      .split(/\n{2,}/)
      .map((s) => s.trim())
      .filter(Boolean);
  }, [activeComparison.synthesis]);

  const groupedCatalog = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const filtered = comparisons.filter((c) => {
      if (!q) return true;
      const cat = resolveTopicCategory(c).toLowerCase();
      return (
        c.tab_title.toLowerCase().includes(q) ||
        c.headline.toLowerCase().includes(q) ||
        cat.includes(q) ||
        (c.themes ?? []).some((t) => t.toLowerCase().includes(q))
      );
    });
    const map = new Map();
    for (const c of filtered) {
      const g = resolveTopicCategory(c);
      if (!map.has(g)) map.set(g, []);
      map.get(g).push(c);
    }
    return Array.from(map.entries());
  }, [comparisons, searchQuery]);

  const computeFitScale = useCallback(() => {
    const vp = treeVpRef.current;
    if (!vp || !treeLayout) return;
    const availW = Math.max(200, vp.clientWidth - 28);
    const availH = Math.max(160, vp.clientHeight - 24);
    const scale = Math.min(1, availW / treeLayout.width, availH / treeLayout.height);
    setPreviewScale(scale);
  }, [treeLayout]);

  useEffect(() => {
    computeFitScale();
    const vp = treeVpRef.current;
    if (!vp || typeof ResizeObserver === 'undefined') return undefined;
    const ro = new ResizeObserver(() => computeFitScale());
    ro.observe(vp);
    return () => ro.disconnect();
  }, [computeFitScale, railCollapsed]);

  const applyLbTransform = useCallback(() => {
    const st = lbTransformRef.current;
    if (lbWorldRef.current) {
      lbWorldRef.current.style.transform = `translate3d(${st.x.toFixed(1)}px, ${st.y.toFixed(1)}px, 0) scale(${st.scale.toFixed(3)})`;
    }
    setLbZoomPct(Math.round(st.scale * 100));
  }, []);

  const resetLightboxView = useCallback(() => {
    const canvas = lbCanvasRef.current;
    if (!canvas || !treeLayout) return;
    const cw = canvas.clientWidth;
    const ch = canvas.clientHeight;
    const s = Math.min(1.0, (cw - 48) / treeLayout.width, (ch - 48) / treeLayout.height);
    const st = lbTransformRef.current;
    st.scale = Math.max(0.55, s);
    st.x = (cw - treeLayout.width * st.scale) / 2;
    st.y = (ch - treeLayout.height * st.scale) / 2;
    applyLbTransform();
  }, [treeLayout, applyLbTransform]);

  useEffect(() => {
    if (!lightboxOpen) return undefined;
    const raf = requestAnimationFrame(resetLightboxView);
    const canvas = lbCanvasRef.current;
    const onWheel = (e) => {
      e.preventDefault();
      const st = lbTransformRef.current;
      const step = e.deltaY < 0 ? 0.1 : -0.1;
      st.scale = Math.max(0.45, Math.min(1.6, st.scale + step));
      applyLbTransform();
    };
    if (canvas) canvas.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      cancelAnimationFrame(raf);
      if (canvas) canvas.removeEventListener('wheel', onWheel);
    };
  }, [lightboxOpen, resetLightboxView, applyLbTransform]);

  const computePopoverCoords = useCallback(
    (anchor) => {
      const rootEl = rootRef?.current;
      const rootRect = rootEl
        ? rootEl.getBoundingClientRect()
        : { left: 0, top: 0, width: window.innerWidth, height: window.innerHeight };
      const r = anchor.getBoundingClientRect();
      const popW = citePopRef.current?.offsetWidth || Math.min(400, rootRect.width - 24);
      const popH = citePopRef.current?.offsetHeight || 168;
      let left = r.left - rootRect.left + r.width / 2 - popW / 2;
      left = Math.max(12, Math.min(rootRect.width - popW - 12, left));
      const relTop = r.top - rootRect.top;
      const relBottom = r.bottom - rootRect.top;
      let top = relTop - popH - 10;
      if (top < 68 && relBottom + 10 + popH <= rootRect.height - 12) {
        top = relBottom + 10;
      } else if (top < 12) {
        top = relBottom + 10;
      }
      top = Math.max(12, Math.min(rootRect.height - popH - 12, top));
      return { left: Math.round(left), top: Math.round(top) };
    },
    [rootRef]
  );

  const hideCite = useCallback((force = false) => {
    if (citeHideTimerRef.current !== null) {
      clearTimeout(citeHideTimerRef.current);
      citeHideTimerRef.current = null;
    }
    setActiveCite((prev) => {
      if (!prev) return null;
      if (prev.pinned && !force) return prev;
      activeCiteBtnRef.current = null;
      return null;
    });
  }, []);

  const scheduleHideCite = useCallback(() => {
    if (citeHideTimerRef.current !== null) clearTimeout(citeHideTimerRef.current);
    citeHideTimerRef.current = setTimeout(() => hideCite(false), 180);
  }, [hideCite]);

  const showCite = useCallback(
    (cid, btn, pin = false) => {
      if (citeHideTimerRef.current !== null) {
        clearTimeout(citeHideTimerRef.current);
        citeHideTimerRef.current = null;
      }
      const item = citationsMap.get(cid);
      if (!item) return;
      activeCiteBtnRef.current = btn;
      const { left, top } = computePopoverCoords(btn);
      setActiveCite((prev) => ({
        item,
        pinned: pin || Boolean(prev?.pinned && prev.item.id === cid),
        left,
        top,
      }));
    },
    [citationsMap, computePopoverCoords]
  );

  useEffect(() => {
    if (!activeCite || !activeCiteBtnRef.current || !citePopRef.current) return;
    const { left, top } = computePopoverCoords(activeCiteBtnRef.current);
    if (Math.abs(left - activeCite.left) > 1 || Math.abs(top - activeCite.top) > 1) {
      setActiveCite((prev) => (prev ? { ...prev, left, top } : null));
    }
  }, [activeCite, computePopoverCoords]);

  useEffect(() => {
    if (!activeCite) return undefined;
    const onDocClick = (e) => {
      const target = e.target;
      if (target && !citePopRef.current?.contains(target) && !target.closest?.('.cite-ref')) {
        hideCite(true);
      }
    };
    const onScroll = () => {
      if (activeCiteBtnRef.current) {
        const { left, top } = computePopoverCoords(activeCiteBtnRef.current);
        setActiveCite((prev) => (prev ? { ...prev, left, top } : null));
      }
    };
    const scroller = scrollRef?.current;
    document.addEventListener('click', onDocClick);
    if (scroller) scroller.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => {
      document.removeEventListener('click', onDocClick);
      if (scroller) scroller.removeEventListener('scroll', onScroll);
      window.removeEventListener('scroll', onScroll);
    };
  }, [activeCite, computePopoverCoords, hideCite, scrollRef]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        hideCite(true);
        setLightboxOpen(false);
        setDrawerOpen(false);
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [hideCite]);

  const renderCiteBadge = (cid, key) => {
    const isOpen = activeCite?.item?.id === cid;
    return h(
      'button',
      {
        key,
        type: 'button',
        className: `cite-ref${isOpen ? ' is-open' : ''}`,
        'aria-label': `查看引文 ${cid}`,
        onMouseEnter: (e) => {
          if (!activeCite?.pinned) showCite(cid, e.currentTarget, false);
        },
        onMouseLeave: scheduleHideCite,
        onFocus: (e) => showCite(cid, e.currentTarget, false),
        onBlur: scheduleHideCite,
        onClick: (e) => {
          e.stopPropagation();
          if (activeCite?.pinned && activeCite.item.id === cid) {
            hideCite(true);
          } else {
            showCite(cid, e.currentTarget, true);
          }
        },
      },
      String(cid)
    );
  };

  const renderCitedText = (text, extraCiteIds) => {
    const nodes = [];
    const seenInline = new Set();
    const tokenRe = /\{\{(\d+)\}\}|\[(\d+)\]/g;
    let lastIdx = 0;
    let match;
    while ((match = tokenRe.exec(text)) !== null) {
      if (match.index > lastIdx) nodes.push(text.slice(lastIdx, match.index));
      const cid = Number(match[1] || match[2]);
      if (citationsMap.has(cid)) {
        seenInline.add(cid);
        nodes.push(renderCiteBadge(cid, `in-${cid}-${match.index}`));
      } else {
        nodes.push(match[0]);
      }
      lastIdx = match.index + match[0].length;
    }
    if (lastIdx < text.length) nodes.push(text.slice(lastIdx));
    for (const cid of extraCiteIds || []) {
      if (citationsMap.has(cid) && !seenInline.has(cid)) {
        seenInline.add(cid);
        nodes.push(renderCiteBadge(cid, `ex-${cid}`));
      }
    }
    return nodes;
  };

  const renderTopicGroups = (closeOnSelect) => {
    if (!groupedCatalog.length) {
      return h('div', { className: 'sidebar-empty' }, '未找到匹配的主题');
    }
    return groupedCatalog.map(([gName, items]) => {
      const isOpen = Boolean(searchQuery.trim()) || expandedGroups.has(gName);
      return h(
        'div',
        { key: gName, className: `sidebar-group${isOpen ? ' is-open' : ''}` },
        h(
          'button',
          {
            type: 'button',
            className: 'sidebar-group-toggle',
            'aria-expanded': isOpen,
            onClick: () => {
              setExpandedGroups((prev) => {
                const next = new Set(prev);
                if (next.has(gName)) next.delete(gName);
                else next.add(gName);
                return next;
              });
            },
          },
          h(
            'span',
            { className: 'sidebar-group-left' },
            h(
              'svg',
              { className: 'group-chevron', viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2.1, 'aria-hidden': 'true' },
              h('path', { d: 'M9 6l6 6-6 6', strokeLinecap: 'round', strokeLinejoin: 'round' })
            ),
            h('span', { className: 'sidebar-group-label' }, gName)
          ),
          h('span', { className: 'sidebar-group-cnt tabular' }, items.length)
        ),
        isOpen
          ? h(
              'div',
              { className: 'sidebar-group-items' },
              items.map((comp) =>
                h(
                  'button',
                  {
                    key: comp.id,
                    type: 'button',
                    className: `sidebar-item${comp.id === activeComparison.id ? ' is-active' : ''}`,
                    onClick: () => {
                      onSelectComparison(comp.id);
                      if (closeOnSelect) setDrawerOpen(false);
                    },
                  },
                  h('span', { className: 'sidebar-item-name' }, comp.tab_title)
                )
              )
            )
          : null
      );
    });
  };

  const supplementParagraphs = useMemo(() => {
    if (Array.isArray(activeComparison.supplements) && activeComparison.supplements.length > 0) {
      return activeComparison.supplements.map((s) => String(s || '').trim()).filter(Boolean);
    }
    const raw = String(activeComparison.user_notes || '').trim();
    if (!raw) return [];
    return raw
      .split(/\n{2,}/)
      .map((s) => s.trim())
      .filter(Boolean);
  }, [activeComparison.supplements, activeComparison.user_notes]);

  const chapterLabels = ['一', '二', '三', '四', '五'];
  let secIdx = 0;
  const nextChapter = (name) => `${chapterLabels[secIdx++] ?? String(secIdx)}、${name}`;

  const handleOpenRail = () => {
    const containerWidth = rootRef?.current?.clientWidth ?? layoutRef.current?.parentElement?.clientWidth ?? window.innerWidth;
    if (containerWidth <= 960) {
      setDrawerOpen(true);
    } else {
      setRailCollapsed(false);
    }
  };

  return h(
    React.Fragment,
    null,
    h(
      'div',
      {
        ref: layoutRef,
        className: `thematic-layout${railCollapsed ? ' is-rail-collapsed' : ''}`,
      },
      h(
        'aside',
        { className: 'topic-sidebar', 'aria-label': '主题目录' },
        h(
          'div',
          { className: 'sidebar-head' },
          h('div', { className: 'sidebar-title-wrap' }, h('h2', { className: 'sidebar-title' }, '主题目录')),
          h(
            'button',
            {
              type: 'button',
              className: 'rail-toggle-btn',
              title: '收起侧栏',
              'aria-label': '收起侧栏',
              onClick: () => setRailCollapsed(true),
            },
            h(
              'svg',
              { width: 16, height: 16, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, 'aria-hidden': 'true' },
              h('rect', { x: 3, y: 4, width: 18, height: 16, rx: 2 }),
              h('line', { x1: 9, y1: 4, x2: 9, y2: 20 }),
              h('path', { d: 'M15 9l-3 3 3 3', strokeLinecap: 'round', strokeLinejoin: 'round' })
            )
          )
        ),
        h(
          'div',
          { className: 'sidebar-search-wrap' },
          h(
            'svg',
            { className: 'sidebar-search-icon', width: 13, height: 13, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, 'aria-hidden': 'true' },
            h('circle', { cx: 11, cy: 11, r: 7 }),
            h('path', { d: 'M20 20l-3.5-3.5', strokeLinecap: 'round' })
          ),
          h('input', {
            type: 'search',
            className: 'sidebar-search',
            placeholder: '搜索主题',
            autoComplete: 'off',
            value: searchQuery,
            onChange: (e) => setSearchQuery(e.target.value),
          })
        ),
        h('div', { className: 'sidebar-list' }, renderTopicGroups(false))
      ),
      h(
        'div',
        { className: 'reading-column' },
        h(
          'div',
          { className: 'reading-rail-bar' },
          h(
            'button',
            { type: 'button', className: 'open-rail-btn', onClick: handleOpenRail },
            h(
              'svg',
              { width: 15, height: 15, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, 'aria-hidden': 'true' },
              h('rect', { x: 3, y: 4, width: 18, height: 16, rx: 2 }),
              h('line', { x1: 9, y1: 4, x2: 9, y2: 20 })
            ),
            h('span', null, '主题目录')
          )
        ),
        h(
          'article',
          { className: 'reading-sheet' },
          h(
            'header',
            { className: 'topic-hero' },
            h(TopicHeroCovers, { books: coverBooks, onOpenBook }),
            h('h1', { className: 'topic-headline' }, activeComparison.headline)
          ),
          h(
            'div',
            { className: 'reading-body' },
            treeLayout
              ? h(
                  'section',
                  null,
                  h('div', { className: 'chapter-head' }, h('h2', { className: 'chapter-title' }, nextChapter('思想脉络'))),
                  h(
                    'div',
                    {
                      ref: treeVpRef,
                      className: 'tree-viewport',
                      role: 'button',
                      tabIndex: 0,
                      'aria-label': '点击查看完整思想脉络图',
                      onClick: () => {
                        hideCite(true);
                        setLbFocusedId(null);
                        setLightboxOpen(true);
                      },
                      onKeyDown: (e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          hideCite(true);
                          setLbFocusedId(null);
                          setLightboxOpen(true);
                        }
                      },
                    },
                    h(
                      'div',
                      {
                        className: 'tree-fit-layer',
                        style: {
                          width: `${treeLayout.width}px`,
                          height: `${treeLayout.height}px`,
                          transform: `scale(${previewScale.toFixed(4)})`,
                        },
                      },
                      h(LineageTreeGraphic, {
                        layout: treeLayout,
                        prefix: 'dsh-emb',
                        focusId: null,
                        interactive: false,
                      })
                    ),
                    h(
                      'span',
                      { className: 'viewport-expand-icon', 'aria-hidden': 'true' },
                      h(
                        'svg',
                        { width: 14, height: 14, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2 },
                        h('path', { d: 'M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7', strokeLinecap: 'round', strokeLinejoin: 'round' })
                      )
                    )
                  )
                )
              : null,
            coreClaims.length > 0
              ? h(
                  'section',
                  null,
                  h('div', { className: 'chapter-head' }, h('h2', { className: 'chapter-title' }, nextChapter('核心主张'))),
                  h(
                    'div',
                    { className: 'essay-blocks' },
                    coreClaims.map((blk, idx) => {
                      const paras = String(blk.body || '')
                        .trim()
                        .split(/\n{2,}/)
                        .map((s) => s.trim())
                        .filter(Boolean);
                      const hasInlineCite = /\{\{\d+\}\}|\[\d+\]/.test(String(blk.body || ''));
                      return h(
                        'div',
                        { key: idx, className: 'essay-subblock' },
                        blk.title ? h('h3', { className: 'essay-subhead' }, blk.title) : null,
                        paras.map((para, pIdx) =>
                          h(
                            'p',
                            { key: pIdx, className: 'essay-p' },
                            renderCitedText(
                              para,
                              !hasInlineCite && pIdx === paras.length - 1 ? blk.cite_ids : undefined
                            )
                          )
                        )
                      );
                    })
                  )
                )
              : null,
            (activeComparison.clashes || []).length > 0
              ? h(
                  'section',
                  null,
                  h('div', { className: 'chapter-head' }, h('h2', { className: 'chapter-title' }, nextChapter('核心分歧'))),
                  h(
                    'div',
                    { className: 'essay-blocks' },
                    activeComparison.clashes.map((item, idx) => {
                      const paras = String(item.body || '')
                        .trim()
                        .split(/\n{2,}/)
                        .map((s) => s.trim())
                        .filter(Boolean);
                      return h(
                        'div',
                        { key: idx, className: 'essay-subblock' },
                        h('h3', { className: 'essay-subhead' }, item.title),
                        paras.map((para, pIdx) =>
                          h('p', { key: pIdx, className: 'essay-p' }, renderCitedText(para))
                        )
                      );
                    })
                  )
                )
              : null,
            synthesisParagraphs.length > 0 || supplementParagraphs.length > 0 || citationsList.length > 0
              ? h(
                  'section',
                  null,
                  synthesisParagraphs.length > 0
                    ? h(
                        React.Fragment,
                        null,
                        h('div', { className: 'chapter-head' }, h('h2', { className: 'chapter-title' }, nextChapter('综合判断'))),
                        h(
                          'div',
                          { className: 'essay-subblock' },
                          synthesisParagraphs.map((para, idx) =>
                            h('p', { key: idx, className: 'essay-p' }, renderCitedText(para))
                          )
                        )
                      )
                    : null,
                  supplementParagraphs.length > 0
                    ? h(
                        React.Fragment,
                        null,
                        h('div', { className: 'chapter-head' }, h('h2', { className: 'chapter-title' }, nextChapter('我的补充'))),
                        h(
                          'div',
                          { className: 'essay-subblock' },
                          supplementParagraphs.map((para, idx) =>
                            h('p', { key: idx, className: 'essay-p' }, renderCitedText(para))
                          )
                        )
                      )
                    : null,
                  citationsList.length > 0
                    ? h(
                        'div',
                        { className: 'footnotes-drawer' },
                        h(
                          'button',
                          {
                            type: 'button',
                            className: 'footnotes-toggle tabular',
                            'aria-expanded': footnotesOpen,
                            onClick: () => setFootnotesOpen((v) => !v),
                          },
                          h(
                            'svg',
                            { className: 'footnotes-chevron', viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, 'aria-hidden': 'true' },
                            h('path', { d: 'M9 6l6 6-6 6', strokeLinecap: 'round', strokeLinejoin: 'round' })
                          ),
                          h('span', null, '原文引证')
                        ),
                        footnotesOpen
                          ? h(
                              'ol',
                              { className: 'footnotes-list' },
                              citationsList.map((ci) =>
                                h(
                                  'li',
                                  { key: ci.id, className: 'footnote-row' },
                                  h('span', { className: 'footnote-num tabular' }, `[${ci.id}]`),
                                  h(
                                    'div',
                                    null,
                                    h('p', { className: 'footnote-quote' }, `“${ci.text}”`),
                                    h('div', { className: 'footnote-meta' }, formatCiteSource(ci.book, ci.chapter))
                                  )
                                )
                              )
                            )
                          : null
                      )
                    : null
                )
              : null
          )
        )
      )
    ),
    activeCite
      ? h(
          'div',
          {
            ref: citePopRef,
            className: 'cite-popover',
            role: 'tooltip',
            style: { left: `${activeCite.left}px`, top: `${activeCite.top}px` },
            onMouseEnter: () => {
              if (citeHideTimerRef.current !== null) {
                clearTimeout(citeHideTimerRef.current);
                citeHideTimerRef.current = null;
              }
            },
            onMouseLeave: scheduleHideCite,
          },
          h(
            'div',
            { className: 'cite-pop-head' },
            h('span', { className: 'cite-pop-source' }, formatCiteSource(activeCite.item.book, activeCite.item.chapter))
          ),
          h('p', { className: 'cite-pop-text' }, `“${activeCite.item.text}”`)
        )
      : null,
    drawerOpen
      ? h(
          'div',
          {
            className: 'drawer-backdrop',
            onClick: (e) => {
              if (e.target === e.currentTarget) setDrawerOpen(false);
            },
          },
          h(
            'div',
            { className: 'drawer-panel', role: 'dialog', 'aria-modal': 'true', 'aria-label': '主题目录' },
            h(
              'div',
              { className: 'sidebar-head' },
              h('div', { className: 'sidebar-title-wrap' }, h('h2', { className: 'sidebar-title' }, '主题目录')),
              h(
                'button',
                { type: 'button', className: 'rail-toggle-btn', 'aria-label': '关闭目录', onClick: () => setDrawerOpen(false) },
                h(CloseSvg)
              )
            ),
            h(
              'div',
              { className: 'sidebar-search-wrap' },
              h(
                'svg',
                { className: 'sidebar-search-icon', width: 13, height: 13, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, 'aria-hidden': 'true' },
                h('circle', { cx: 11, cy: 11, r: 7 }),
                h('path', { d: 'M20 20l-3.5-3.5', strokeLinecap: 'round' })
              ),
              h('input', {
                type: 'search',
                className: 'sidebar-search',
                placeholder: '搜索主题',
                autoComplete: 'off',
                autoFocus: true,
                value: searchQuery,
                onChange: (e) => setSearchQuery(e.target.value),
              })
            ),
            h('div', { className: 'sidebar-list' }, renderTopicGroups(true))
          )
        )
      : null,
    lightboxOpen && treeLayout
      ? h(
          'div',
          {
            className: 'lightbox-backdrop',
            onClick: (e) => {
              if (e.target === e.currentTarget) setLightboxOpen(false);
            },
          },
          h(
            'div',
            { className: 'lightbox-dialog', role: 'dialog', 'aria-modal': 'true', 'aria-label': '完整思想脉络图' },
            h(
              'div',
              { className: 'lightbox-header' },
              h('div', { className: 'lightbox-title-group' }, h('h3', { className: 'lightbox-title' }, '思想脉络')),
              h(
                'div',
                { className: 'lightbox-controls' },
                h(
                  'button',
                  {
                    type: 'button',
                    className: 'lb-btn',
                    'aria-label': '缩小',
                    onClick: () => {
                      lbTransformRef.current.scale = Math.max(0.45, lbTransformRef.current.scale - 0.15);
                      applyLbTransform();
                    },
                  },
                  '−'
                ),
                h(
                  'button',
                  { type: 'button', className: 'lb-btn tabular', 'aria-label': '重置视图', onClick: resetLightboxView },
                  `${lbZoomPct}%`
                ),
                h(
                  'button',
                  {
                    type: 'button',
                    className: 'lb-btn',
                    'aria-label': '放大',
                    onClick: () => {
                      lbTransformRef.current.scale = Math.min(1.6, lbTransformRef.current.scale + 0.15);
                      applyLbTransform();
                    },
                  },
                  '+'
                ),
                h('button', { type: 'button', className: 'lb-btn', onClick: () => setLightboxOpen(false) }, '关闭')
              )
            ),
            h(
              'div',
              {
                ref: lbCanvasRef,
                className: 'lightbox-canvas',
                onPointerDown: (e) => {
                  if (e.target.closest?.('.tree-node')) return;
                  const st = lbTransformRef.current;
                  st.panning = true;
                  st.sx = e.clientX;
                  st.sy = e.clientY;
                  st.ox = st.x;
                  st.oy = st.y;
                  e.currentTarget.classList.add('is-panning');
                  e.currentTarget.setPointerCapture(e.pointerId);
                },
                onPointerMove: (e) => {
                  const st = lbTransformRef.current;
                  if (!st.panning) return;
                  st.x = st.ox + (e.clientX - st.sx);
                  st.y = st.oy + (e.clientY - st.sy);
                  applyLbTransform();
                },
                onPointerUp: (e) => {
                  const st = lbTransformRef.current;
                  if (!st.panning) return;
                  st.panning = false;
                  e.currentTarget.classList.remove('is-panning');
                },
                onPointerCancel: (e) => {
                  const st = lbTransformRef.current;
                  if (!st.panning) return;
                  st.panning = false;
                  e.currentTarget.classList.remove('is-panning');
                },
              },
              h(
                'div',
                {
                  ref: lbWorldRef,
                  className: 'lightbox-world',
                  style: { width: `${treeLayout.width}px`, height: `${treeLayout.height}px` },
                },
                h(LineageTreeGraphic, {
                  layout: treeLayout,
                  prefix: 'dsh-lb',
                  focusId: lbFocusedId,
                  interactive: true,
                  onToggleFocus: (nid) => setLbFocusedId((prev) => (prev === nid ? null : nid)),
                  onOpenBook: (bookId) => {
                    setLightboxOpen(false);
                    onOpenBook(bookId);
                  },
                  onOpenExtended: () => {
                    setLightboxOpen(false);
                    onOpenExtended();
                  },
                })
              )
            ),
            h(
              'div',
              { className: 'lightbox-footer' },
              h(
                'div',
                { className: 'lb-legend' },
                h('span', { className: 'lb-legend-item' }, h('span', { className: 'lb-line', 'aria-hidden': 'true' }), '延续发展'),
                h('span', { className: 'lb-legend-item' }, h('span', { className: 'lb-line is-revise', 'aria-hidden': 'true' }), '修正转向'),
                h('span', { className: 'lb-legend-item' }, h('span', { className: 'lb-line is-parallel', 'aria-hidden': 'true' }), '并行路线'),
                hasCounterEdge
                  ? h('span', { className: 'lb-legend-item' }, h('span', { className: 'lb-line is-counter', 'aria-hidden': 'true' }), '反方观点')
                  : null,
                h(
                  'span',
                  { className: 'lb-legend-item' },
                  h('span', { className: 'status-dot', style: { color: 'var(--accent)' }, 'aria-hidden': 'true' }),
                  '书架已读'
                )
              )
            )
          )
        )
      : null
  );
}

function safeExternalUrl(raw) {
  const s = String(raw || '').trim();
  return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : '';
}

function renderResearchInline(text) {
  const nodes = [];
  const tokenRe = /`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*|\[([^\]]+)\]\(([^)]+)\)/g;
  let lastIdx = 0;
  let match;
  let k = 0;
  while ((match = tokenRe.exec(text)) !== null) {
    if (match.index > lastIdx) {
      nodes.push(text.slice(lastIdx, match.index));
    }
    if (match[1] !== undefined) {
      nodes.push(h('code', { key: `rc-${k++}`, className: 'research-code' }, match[1]));
    } else if (match[2] !== undefined) {
      nodes.push(h('strong', { key: `rb-${k++}` }, match[2]));
    } else if (match[3] !== undefined) {
      nodes.push(h('em', { key: `ri-${k++}` }, match[3]));
    } else if (match[4] !== undefined) {
      const href = safeExternalUrl(match[5]);
      if (href) {
        nodes.push(
          h(
            'a',
            {
              key: `ra-${k++}`,
              className: 'research-link',
              href,
              target: '_blank',
              rel: 'noopener noreferrer',
            },
            match[4]
          )
        );
      } else {
        nodes.push(match[4]);
      }
    }
    lastIdx = match.index + match[0].length;
  }
  if (lastIdx < text.length) {
    nodes.push(text.slice(lastIdx));
  }
  return nodes;
}

function ResearchMarkdownBlock({ markdown }) {
  const src = String(markdown || '').replace(/\r\n?/g, '\n').trim();
  if (!src) return null;

  const lines = src.split('\n');
  const blocks = [];
  let i = 0;
  let keyIdx = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed) {
      i += 1;
      continue;
    }
    if (/^(?:-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      blocks.push(h('hr', { key: `rhr-${keyIdx++}`, className: 'research-hr' }));
      i += 1;
      continue;
    }
    const hMatch = /^(#{1,4})\s+(.+)$/.exec(trimmed);
    if (hMatch) {
      const level = hMatch[1].length;
      const content = renderResearchInline(hMatch[2].trim());
      blocks.push(
        level <= 3
          ? h('h3', { key: `rh3-${keyIdx++}`, className: 'research-h3' }, content)
          : h('h4', { key: `rh4-${keyIdx++}`, className: 'research-h4' }, content)
      );
      i += 1;
      continue;
    }
    if (trimmed.startsWith('>')) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        let content = lines[i].trim().replace(/^>+\s?/, '').trim();
        const callout = /^\[!([A-Za-z0-9_-]+)\][-+]?\s*(.*)$/.exec(content);
        if (callout) content = callout[2].trim();
        if (content) qLines.push(content);
        i += 1;
      }
      if (qLines.length) {
        blocks.push(
          h(
            'blockquote',
            { key: `rq-${keyIdx++}`, className: 'research-quote' },
            qLines.map((line, qIdx) => h('p', { key: qIdx }, renderResearchInline(line)))
          )
        );
      }
      continue;
    }
    if (/^[-*+]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && /^[-*+]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*+]\s+/, '').trim());
        i += 1;
      }
      blocks.push(
        h(
          'ul',
          { key: `rul-${keyIdx++}`, className: 'research-list' },
          items.map((item, idx) => h('li', { key: idx }, renderResearchInline(item)))
        )
      );
      continue;
    }
    if (/^\d+[.、)]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && /^\d+[.、)]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+[.、)]\s+/, '').trim());
        i += 1;
      }
      blocks.push(
        h(
          'ol',
          { key: `rol-${keyIdx++}`, className: 'research-list' },
          items.map((item, idx) => h('li', { key: idx }, renderResearchInline(item)))
        )
      );
      continue;
    }
    const pLines = [];
    while (i < lines.length) {
      const t = lines[i].trim();
      if (
        !t ||
        /^(#{1,4})\s+/.test(t) ||
        t.startsWith('>') ||
        /^[-*+]\s+/.test(t) ||
        /^\d+[.、)]\s+/.test(t) ||
        /^(?:-{3,}|\*{3,}|_{3,})$/.test(t)
      ) {
        break;
      }
      pLines.push(t);
      i += 1;
    }
    if (pLines.length) {
      blocks.push(
        h('p', { key: `rp-${keyIdx++}`, className: 'essay-p' }, renderResearchInline(pLines.join(' ')))
      );
    }
  }

  if (!blocks.length) return null;
  return h(
    'section',
    { className: 'research-section', 'aria-label': '延展研究' },
    h('div', { className: 'research-head' }, h('h2', { className: 'research-title' }, '延展研究')),
    h('div', { className: 'research-body' }, blocks)
  );
}

function ReadingGalleryApp({ cssText, icons = {} }) {
  const rootRef = useRef(null);
  const scrollRef = useRef(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadError, setLoadError] = useState('');

  const [tab, setTab] = useState('shelf');
  const [activeBookId, setActiveBookId] = useState(null);
  const [bookSubTab, setBookSubTab] = useState('essay');
  const [activeComparisonId, setActiveComparisonId] = useState('');

  const [filterYear, setFilterYear] = useState('all');
  const [filterMonth, setFilterMonth] = useState('all');
  const [filterTheme, setFilterTheme] = useState('all');
  const [shelfModePref, setShelfModePref] = useState('stack');

  const [folderModalOpen, setFolderModalOpen] = useState(false);
  const [savingFolder, setSavingFolder] = useState(false);
  const [folderError, setFolderError] = useState('');
  const [restoringKey, setRestoringKey] = useState('');

  const [bookAction, setBookAction] = useState(null);
  const actionDialog = useRef(null);
  const [changingBook, setChangingBook] = useState(false);
  const changingBookRef = useRef(false);
  const localLibrary = data?.source_mode === 'library' && data.demo_mode === false;
  useEffect(() => {
    const dlg = actionDialog.current;
    if (!dlg) return;
    if (bookAction) {
      if (!dlg.open) dlg.showModal();
    } else if (dlg.open) {
      dlg.close();
    }
  }, [bookAction]);

  useEffect(() => {
    const dlg = actionDialog.current;
    if (!dlg) return undefined;
    const handleNativeClose = () => {
      if (!changingBookRef.current && !changingBook) {
        setBookAction(null);
      }
    };
    dlg.addEventListener('close', handleNativeClose);
    return () => dlg.removeEventListener('close', handleNativeClose);
  }, [changingBook]);

  const [toast, setToast] = useState(null);
  const toastTimerRef = useRef(null);

  const showToast = useCallback((next, durationMs = 2800) => {
    setToast(next);
    if (toastTimerRef.current !== null) {
      clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = setTimeout(() => {
      setToast(null);
      toastTimerRef.current = null;
    }, durationMs);
  }, []);

  const scrollTop = useCallback(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }, []);

  const applyPayload = useCallback((payload) => {
    setData(payload);
    setActiveBookId((prev) => (prev && payload.books.some((b) => b.id === prev) ? prev : null));
    setActiveComparisonId((prev) =>
      prev && payload.comparisons.some((c) => c.id === prev)
        ? prev
        : payload.comparisons[0]?.id ?? ''
    );
  }, []);

  const loadData = useCallback(
    async (isRefresh = false) => {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);
      setLoadError('');
      try {
        const qs = isRefresh ? '?refresh=1' : '';
        const payload = await requestJson(`${API_BASE}/data${qs}`);
        applyPayload(payload);
      } catch (err) {
        setLoadError(err instanceof Error ? err.message : '读取阅读馆数据失败');
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [applyPayload]
  );

  useEffect(() => {
    void loadData(false);
  }, [loadData]);

  const bookMap = useMemo(() => {
    const map = new Map();
    for (const b of data?.books ?? []) map.set(b.id, b);
    return map;
  }, [data]);

  const activeBook = activeBookId ? bookMap.get(activeBookId) ?? null : null;

  const activeComparison = useMemo(() => {
    if (!data?.comparisons?.length) return null;
    return data.comparisons.find((c) => c.id === activeComparisonId) ?? data.comparisons[0];
  }, [data, activeComparisonId]);

  const handleOpenBook = (bookId) => {
    const target = bookMap.get(bookId);
    const hasEssayBody = Boolean(
      target && (target.sections.length > 0 || String(target.research_markdown || '').trim())
    );
    setTab('shelf');
    setActiveBookId(bookId);
    setBookSubTab(target && !hasEssayBody && target.highlights.length > 0 ? 'highlights' : 'essay');
    scrollTop();
  };

  const handleSelectTab = (nextTab) => {
    setTab(nextTab);
    setActiveBookId(null);
    scrollTop();
  };

  const handleJumpComparison = (compId) => {
    setTab('comparisons');
    setActiveComparisonId(compId);
    setActiveBookId(null);
    scrollTop();
  };

  const handleSaveFolder = async (vaultDir) => {
    setSavingFolder(true);
    setFolderError('');
    try {
      const payload = await requestJson(`${API_BASE}/folder`, {
        method: 'PUT',
        body: JSON.stringify({ vault_dir: vaultDir }),
      });
      applyPayload(payload);
      setFilterYear('all');
      setFilterMonth('all');
      setFilterTheme('all');
      setTab('shelf');
      setActiveBookId(null);
      const hasNotice =
        (Array.isArray(payload.legacy_dirs) && payload.legacy_dirs.length > 0) ||
        (Array.isArray(payload.directory_warnings) && payload.directory_warnings.length > 0);
      if (hasNotice) {
        showToast({ message: '目录已更新，请查看下方目录差异提示。' }, 4000);
      } else {
        setFolderModalOpen(false);
        scrollTop();
      }
    } catch (err) {
      setFolderError(err instanceof Error ? err.message : '目录保存失败');
    } finally {
      setSavingFolder(false);
    }
  };

  const confirmBookAction = async () => {
    if (!bookAction || changingBookRef.current || changingBook) return;
    const { book, permanent } = bookAction;
    if ((permanent && !localLibrary) || !data?.books.includes(book)) {
      setBookAction(null);
      showToast({ message: '书库已更改，请重新选择书目。' });
      return;
    }
    changingBookRef.current = true;
    setChangingBook(true);
    try {
      if (permanent) {
        const result = await requestJson(`${API_BASE}/delete-book`, {
          method: 'POST',
          body: JSON.stringify({ book_id: book.id, confirm: true }),
        });
        if (!result?.ok || result.deleted_book_id !== book.id) throw new Error('未能确认删除结果，请刷新书架。');
        setActiveBookId(null);
        setData(null);
        setBookAction(null);
        showToast({ message: `已彻底删除《${book.title}》` });
        await loadData(false);
        return;
      }
      const payload = await requestJson(`${API_BASE}/remove-book`, {
        method: 'POST',
        body: JSON.stringify({
          book_id: book.id,
          title: book.title,
          external_id: book.external_book_id || '',
        }),
      });
      applyPayload(payload);
      setBookAction(null);
      showToast({
        message: `已隐藏《${book.title}》，可在右上角书库设置中恢复。`,
        undoLabel: '撤销',
        onUndo: () => void handleRestoreIgnoredEntry({
          book_id: book.id, title: book.title, external_id: book.external_book_id || '',
        }),
      }, 5200);
    } catch (err) {
      setBookAction(null);
      showToast({ message: err instanceof Error ? err.message : '书目操作失败，请刷新书架后重试。' });
    } finally {
      changingBookRef.current = false;
      setChangingBook(false);
    }
  };

  const handleRestoreIgnoredEntry = async (entry) => {
    const key = entry.external_id || entry.book_id || entry.title;
    setRestoringKey(key);
    try {
      const payload = await requestJson(`${API_BASE}/restore-book`, {
        method: 'POST',
        body: JSON.stringify({
          book_id: entry.book_id || '',
          title: entry.title || '',
          external_id: entry.external_id || '',
        }),
      });
      applyPayload(payload);
      showToast({ message: payload.message || '已解除该书的隐藏设置。' });
    } catch (err) {
      showToast({ message: err instanceof Error ? err.message : '恢复失败' });
    } finally {
      setRestoringKey('');
    }
  };

  const handleRestoreAllIgnored = async () => {
    setRestoringKey('__all__');
    try {
      const payload = await requestJson(`${API_BASE}/restore-book`, {
        method: 'POST',
        body: JSON.stringify({ all: true }),
      });
      applyPayload(payload);
      showToast({ message: payload.message || '已解除全部书目的隐藏设置。' });
    } catch (err) {
      showToast({ message: err instanceof Error ? err.message : '恢复失败' });
    } finally {
      setRestoringKey('');
    }
  };

  const renderShelf = () => {
    const books = data?.books ?? [];
    const ignoredCount = data?.ignored_books?.entries?.length ?? 0;

    if (!books.length) {
      return h(
        'div',
        { className: 'empty-card' },
        h('h2', null, '当前书库还没有可展示的书目'),
        h('p', null, '先在对话中通过阅读整理技能同步书架或写入笔记文件夹，也可更换笔记目录。'),
        h(
          'div',
          { className: 'empty-actions' },
          h(
            'button',
            {
              type: 'button',
              className: 'btn-primary',
              onClick: () => {
                setFolderError('');
                setFolderModalOpen(true);
              },
            },
            '配置笔记文件夹'
          ),
          ignoredCount > 0
            ? h(
                'button',
                {
                  type: 'button',
                  className: 'btn-secondary',
                  onClick: () => void handleRestoreAllIgnored(),
                },
                `恢复已隐藏书目（${ignoredCount}）`
              )
            : null
        )
      );
    }

    const yearCountMap = new Map();
    for (const b of books) {
      const y = extractBookYear(b);
      if (y) yearCountMap.set(y, (yearCountMap.get(y) || 0) + 1);
    }
    const years = Array.from(yearCountMap.keys()).sort((a, b) => Number(b) - Number(a));
    const effectiveYear = filterYear !== 'all' && yearCountMap.has(filterYear) ? filterYear : 'all';

    const yearBooks = effectiveYear === 'all' ? [] : books.filter((b) => extractBookYear(b) === effectiveYear);
    const monthCountMap = new Map();
    for (const b of yearBooks) {
      const m = extractBookMonth(b);
      if (m) monthCountMap.set(m, (monthCountMap.get(m) || 0) + 1);
    }
    const months = Array.from(monthCountMap.keys()).sort((a, b) => Number(b) - Number(a));
    const showMonths = effectiveYear !== 'all' && months.length >= 2;
    const effectiveMonth =
      showMonths && filterMonth !== 'all' && monthCountMap.has(filterMonth) ? filterMonth : 'all';

    const themeNames = [];
    const seenTheme = new Set();
    for (const t of data?.themes ?? []) {
      if (t.name && !seenTheme.has(t.name)) {
        seenTheme.add(t.name);
        themeNames.push(t.name);
      }
    }
    for (const b of books) {
      for (const t of b.themes ?? []) {
        if (t && !seenTheme.has(t)) {
          seenTheme.add(t);
          themeNames.push(t);
        }
      }
    }
    const effectiveTheme = filterTheme !== 'all' && seenTheme.has(filterTheme) ? filterTheme : 'all';

    const matched = books.filter((b) => {
      if (effectiveYear !== 'all' && extractBookYear(b) !== effectiveYear) return false;
      if (effectiveMonth !== 'all' && extractBookMonth(b) !== effectiveMonth) return false;
      if (effectiveTheme !== 'all' && !(b.themes ?? []).includes(effectiveTheme)) return false;
      return true;
    });

    const canStack = matched.length > 4;
    const useStack = canStack && shelfModePref === 'stack';
    const hasThemes = themeNames.length > 0;

    return h(
      'div',
      { className: 'shelf-wrap' },
      years.length > 0 || hasThemes || canStack
        ? h(
            'div',
            { className: 'filter-panel' },
            years.length > 0 || canStack
              ? h(
                  'div',
                  { className: 'filter-row' },
                  h('span', { className: 'filter-axis-label' }, '年份'),
                  h(
                    'div',
                    { className: 'filter-chips tabular', role: 'group', 'aria-label': '按阅读年份筛选' },
                    h(
                      'button',
                      {
                        type: 'button',
                        className: `f-chip${effectiveYear === 'all' ? ' is-active' : ''}`,
                        onClick: () => {
                          setFilterYear('all');
                          setFilterMonth('all');
                        },
                      },
                      '全部',
                      h('span', { className: 'f-chip-num' }, books.length)
                    ),
                    years.map((y) =>
                      h(
                        'button',
                        {
                          key: y,
                          type: 'button',
                          className: `f-chip${effectiveYear === y ? ' is-active' : ''}`,
                          onClick: () => {
                            setFilterYear(y);
                            setFilterMonth('all');
                          },
                        },
                        y,
                        h('span', { className: 'f-chip-num' }, yearCountMap.get(y))
                      )
                    )
                  ),
                  h(
                    'div',
                    { className: 'filter-row-right' },
                    canStack
                      ? h(
                          'div',
                          { className: 'layout-mini-toggle', role: 'group', 'aria-label': '多册展示方式' },
                          h(
                            'button',
                            {
                              type: 'button',
                              className: `layout-mini-btn${shelfModePref === 'stack' ? ' is-active' : ''}`,
                              onClick: () => setShelfModePref('stack'),
                            },
                            '堆叠'
                          ),
                          h(
                            'button',
                            {
                              type: 'button',
                              className: `layout-mini-btn${shelfModePref === 'expand' ? ' is-active' : ''}`,
                              onClick: () => setShelfModePref('expand'),
                            },
                            '展开'
                          )
                        )
                      : null
                  )
                )
              : null,
            showMonths
              ? h(
                  'div',
                  { className: 'month-substrip tabular', role: 'group', 'aria-label': '按阅读月份细化' },
                  h(
                    'button',
                    {
                      type: 'button',
                      className: `m-chip${effectiveMonth === 'all' ? ' is-active' : ''}`,
                      onClick: () => setFilterMonth('all'),
                    },
                    '全年',
                    h('span', { className: 'm-chip-num' }, `${yearBooks.length} 册`)
                  ),
                  months.map((m) =>
                    h(
                      'button',
                      {
                        key: m,
                        type: 'button',
                        className: `m-chip${effectiveMonth === m ? ' is-active' : ''}`,
                        onClick: () => setFilterMonth(m),
                      },
                      `${Number(m)} 月`,
                      h('span', { className: 'm-chip-num' }, `${monthCountMap.get(m)} 册`)
                    )
                  )
                )
              : null,
            hasThemes
              ? h(
                  'div',
                  { className: 'filter-row' },
                  h('span', { className: 'filter-axis-label' }, '主题'),
                  h(
                    'div',
                    { className: 'filter-chips tabular', role: 'group', 'aria-label': '按阅读主题筛选' },
                    h(
                      'button',
                      {
                        type: 'button',
                        className: `f-chip${effectiveTheme === 'all' ? ' is-active' : ''}`,
                        onClick: () => setFilterTheme('all'),
                      },
                      '全部主题'
                    ),
                    themeNames.map((t) =>
                      h(
                        'button',
                        {
                          key: t,
                          type: 'button',
                          className: `f-chip${effectiveTheme === t ? ' is-active' : ''}`,
                          onClick: () => setFilterTheme(t),
                        },
                        t
                      )
                    )
                  )
                )
              : null
          )
        : null,
      matched.length === 0
        ? h(
            'div',
            { className: 'empty-card' },
            h('h2', null, '当前筛选条件下暂无书目'),
            h('p', null, '可切换其他年份或主题，或点击「全部」查看完整书架。')
          )
        : h(RibbonShelfList, {
            books: matched,
            useStack,
            showThemePill: effectiveTheme === 'all',
            onOpenBook: handleOpenBook,
            onRemoveBook: (bk) => !changingBook && setBookAction({ book: bk, permanent: false }),
          })
    );
  };

  const renderBookDetail = (book) => {
    const related = book.related_comparison_id
      ? data?.comparisons.find((c) => c.id === book.related_comparison_id) ?? null
      : null;

    return h(
      'div',
      { className: 'reader-wrap' },
      h(
        'div',
        { className: 'reader-nav-bar' },
        h(
          'button',
          {
            type: 'button',
            className: 'back-link',
            onClick: () => {
              setActiveBookId(null);
              scrollTop();
            },
          },
          '← 返回书架'
        ),
        h(
          'div',
          { className: 'reader-source-links' },
          localLibrary ? h('button', {
            type: 'button', className: 'delete-book-link', disabled: changingBook,
            onClick: () => setBookAction({ book, permanent: true }),
          }, '彻底删除') : null,
          book.weread_url
            ? h(
                'a',
                {
                  className: 'platform-btn is-weread is-compact',
                  href: book.weread_url,
                  target: '_blank',
                  rel: 'noopener noreferrer',
                },
                icons.weread
                  ? h('img', { className: 'platform-icon-img', src: icons.weread, alt: '', 'aria-hidden': 'true' })
                  : null,
                h('span', null, '微信读书')
              )
            : null,
          book.douban_url
            ? h(
                'a',
                {
                  className: 'platform-btn is-douban is-compact',
                  href: book.douban_url,
                  target: '_blank',
                  rel: 'noopener noreferrer',
                },
                icons.douban
                  ? h('img', { className: 'platform-icon-img', src: icons.douban, alt: '', 'aria-hidden': 'true' })
                  : null,
                h('span', null, '豆瓣读书')
              )
            : null
        )
      ),
      h(
        'article',
        { className: 'reading-sheet' },
        h(
          'header',
          {
            className: 'book-masthead',
            style: { '--card-tint': book.tint_hex, '--card-rgb': book.tint_rgb },
          },
          h('div', {
            className: 'masthead-bg',
            style: { backgroundImage: `url('${book.cover}')` },
          }),
          h('div', { className: 'masthead-veil' }),
          h(
            'div',
            { className: 'book-cover-frame masthead-cover' },
            h('img', { src: book.cover, alt: `《${book.title}》封面` })
          ),
          h(
            'div',
            { className: 'masthead-info' },
            h('h1', { className: 'masthead-title' }, `《${book.title}》`),
            book.subtitle ? h('div', { className: 'masthead-sub' }, book.subtitle) : null,
            h(
              'div',
              { className: 'masthead-meta tabular' },
              book.author ? h('span', null, book.author) : null,
              book.translator ? h('span', null, book.translator) : null,
              book.publisher ? h('span', null, book.publisher) : null,
              h('span', null, book.read_date)
            ),
            related
              ? h(
                  'div',
                  { className: 'masthead-bridge' },
                  h(
                    'button',
                    {
                      type: 'button',
                      className: 'subtle-chip',
                      onClick: () => handleJumpComparison(related.id),
                    },
                    `主题阅读：${related.tab_title} →`
                  )
                )
              : null
          )
        ),
        h(
          'div',
          { className: 'sheet-body' },
          h(
            'div',
            { className: 'sheet-tabs', role: 'tablist', 'aria-label': '单书阅读视图' },
            h(
              'button',
              {
                type: 'button',
                role: 'tab',
                'aria-selected': bookSubTab === 'essay',
                className: `sheet-tab${bookSubTab === 'essay' ? ' active' : ''}`,
                onClick: () => setBookSubTab('essay'),
              },
              '本书内容梳理'
            ),
            h(
              'button',
              {
                type: 'button',
                role: 'tab',
                'aria-selected': bookSubTab === 'highlights',
                className: `sheet-tab tabular${bookSubTab === 'highlights' ? ' active' : ''}`,
                onClick: () => setBookSubTab('highlights'),
              },
              `原始划线 (${book.highlight_count})`
            )
          ),
          bookSubTab === 'essay'
            ? h(
                React.Fragment,
                null,
                book.summary_paras.length > 0
                  ? h(
                      'div',
                      { className: 'essay-lead' },
                      h('div', { className: 'section-kicker' }, book.sections.length > 0 ? '全书回顾' : '书目简介'),
                      book.summary_paras.map((para, idx) => h('p', { key: idx, className: 'essay-p' }, para))
                    )
                  : null,
                book.sections.length === 0 && !String(book.research_markdown || '').trim()
                  ? h(
                      'div',
                      { className: 'hl-empty' },
                      '本书尚未完成内容梳理；可切换至「原始划线」浏览全部摘录，或在对话中开始探讨。'
                    )
                  : null,
                book.sections.map((sec, idx) =>
                  h(
                    'article',
                    { key: `${sec.title}-${idx}`, className: 'essay-section' },
                    h(
                      'h2',
                      { className: 'essay-h2' },
                      h('span', { className: 'essay-num tabular' }, String(idx + 1).padStart(2, '0')),
                      h('span', null, sec.title)
                    ),
                    sec.quote
                      ? h(
                          'div',
                          { className: 'quote-card' },
                          h('span', { className: 'quote-mark', 'aria-hidden': 'true' }, '“'),
                          h('p', { className: 'quote-text' }, sec.quote),
                          sec.quote_source ? h('div', { className: 'quote-src' }, sec.quote_source) : null
                        )
                      : null,
                    sec.paragraphs.map((para, pIdx) => h('p', { key: pIdx, className: 'essay-p' }, para))
                  )
                ),
                h(ResearchMarkdownBlock, { markdown: book.research_markdown })
              )
            : book.highlights.length > 0
              ? h(
                  'div',
                  { className: 'hl-list' },
                  book.highlights.map((item, idx) =>
                    h(
                      'div',
                      { key: idx, className: 'hl-item' },
                      h('div', { className: 'hl-ch' }, item.chapter),
                      item.quote ? h('p', { className: 'hl-quote' }, `“${item.quote}”`) : null,
                      item.thought
                        ? h('p', { className: 'hl-thought' }, item.quote ? `批注：${item.thought}` : item.thought)
                        : null
                    )
                  )
                )
              : h('div', { className: 'hl-empty' }, '当前笔记暂未收录原始划线。')
        )
      )
    );
  };

  const renderComparisons = () => {
    const comparisons = data?.comparisons ?? [];
    if (!comparisons.length || !activeComparison) {
      return h(
        'div',
        { className: 'subview-narrow' },
        h(
          'div',
          { className: 'page-head-row' },
          h('div', { className: 'page-title-group' }, h('h1', { className: 'page-title' }, '主题阅读'))
        ),
        h(
          'div',
          { className: 'empty-card' },
          h('h2', null, '还没有主题阅读文章'),
          h('p', null, '在阅读文件夹的「主题阅读」子目录中保存跨书梳理与思想脉络笔记后，将自动呈现在此。')
        )
      );
    }

    return h(ThematicReadingView, {
      comparisons,
      activeComparison,
      bookMap,
      rootRef,
      scrollRef,
      onSelectComparison: (id) => {
        setActiveComparisonId(id);
        scrollTop();
      },
      onOpenBook: handleOpenBook,
      onOpenExtended: () => handleSelectTab('extended'),
    });
  };

  const renderExtended = () => {
    const items = data?.extended_books ?? [];
    if (!items.length) {
      return h(
        'div',
        { className: 'subview-narrow' },
        h(
          'div',
          { className: 'page-head-row' },
          h('div', { className: 'page-title-group' }, h('h1', { className: 'page-title' }, '思辨书单'))
        ),
        h(
          'div',
          { className: 'empty-card' },
          h('h2', null, '还没有思辨书单记录'),
          h('p', null, '在阅读文件夹中写入「思辨书单.md」，即可集中展示针对同一议题另一立场的推荐书目与平台链接。')
        )
      );
    }

    return h(
      'div',
      { className: 'subview-narrow' },
      h(
        'div',
        { className: 'page-head-row' },
        h('div', { className: 'page-title-group' }, h('h1', { className: 'page-title' }, '思辨书单'))
      ),
      h(
        'p',
        { className: 'subview-lead' },
        '针对已读书目的常见观点，补充不同立场与反例视角的延伸书目，帮助拓宽思考边界。'
      ),
      h(
        'div',
        { className: 'counter-stack' },
        items.map((item, idx) => {
          const subInfo = parseCounterSubtitle(item.subtitle);
          const cleanTitle = stripBookMarks(item.title);
          const metaLine = [item.author, item.publisher].filter(Boolean).join(' · ');
          const againstList = (item.against_books || []).map((b) => stripBookMarks(b)).filter(Boolean);
          const contrastProse = resolveContrastProse(item);

          return h(
            'article',
            {
              key: `${item.title}-${idx}`,
              className: 'counter-card',
              style: {
                '--c-deep': item.ribbon_deep || '30, 75, 122',
                '--c-tint': item.tint_rgb || '220, 229, 240',
              },
            },
            h('div', {
              className: 'counter-bg',
              style: { backgroundImage: `url('${item.cover}')` },
              'aria-hidden': 'true',
            }),
            h('div', { className: 'counter-veil', 'aria-hidden': 'true' }),
            h(
              'div',
              { className: 'counter-left' },
              h(
                'div',
                { className: 'book-cover-frame counter-cover' },
                h('img', { src: item.cover, alt: `${cleanTitle}封面` })
              )
            ),
            h(
              'div',
              { className: 'counter-right' },
              h(
                'div',
                { className: 'counter-top-row' },
                h(
                  'div',
                  null,
                  h('h2', { className: 'counter-clean-title' }, cleanTitle),
                  subInfo
                    ? h('div', { className: subInfo.isLatin ? 'counter-en-title' : 'counter-sub-zh' }, subInfo.text)
                    : null,
                  metaLine ? h('div', { className: 'counter-meta-line' }, metaLine) : null
                ),
                againstList.length > 0
                  ? h('span', { className: 'against-pill' }, `关联已读：${againstList.join('、')}`)
                  : null
              ),
              contrastProse ? h('p', { className: 'counter-contrast-prose' }, contrastProse) : null,
              h(
                'div',
                { className: 'counter-foot-actions' },
                h(
                  'a',
                  {
                    className: 'platform-btn is-douban',
                    href: item.douban_url,
                    target: '_blank',
                    rel: 'noopener noreferrer',
                  },
                  icons.douban
                    ? h('img', { className: 'platform-icon-img', src: icons.douban, alt: '', 'aria-hidden': 'true' })
                    : null,
                  h('span', null, '豆瓣读书'),
                  h(PlatformChevronSvg)
                ),
                h(
                  'a',
                  {
                    className: 'platform-btn is-weread',
                    href: item.weread_url,
                    target: '_blank',
                    rel: 'noopener noreferrer',
                  },
                  icons.weread
                    ? h('img', { className: 'platform-icon-img', src: icons.weread, alt: '', 'aria-hidden': 'true' })
                    : null,
                  h('span', null, '微信读书'),
                  h(PlatformChevronSvg)
                )
              )
            )
          );
        })
      )
    );
  };

  return h(
    'div',
    { className: 'rs-dsh-root', ref: rootRef },
    h('style', null, cssText),
    h(
      'div',
      { className: 'rs-dsh-scroll', ref: scrollRef },
      h(
        'header',
        { className: 'topbar', 'data-window-drag': '' },
        h(
          'div',
          { className: 'topbar-inner' },
          h(
            'div',
            { className: 'brand-group' },
            h(
              'button',
              {
                type: 'button',
                className: 'brand',
                'aria-label': '返回书架首页',
                onClick: () => handleSelectTab('shelf'),
              },
              LampLogoSvg(26, false),
              h('span', { className: 'brand-title' }, '书斋'),
              h('span', { className: 'brand-divider', 'aria-hidden': 'true' }, '·'),
              h('span', { className: 'brand-wordmark' }, 'Commonplace')
            )
          ),
          h(
            'nav',
            { className: 'nav', 'aria-label': '主导航' },
            h(
              'button',
              {
                type: 'button',
                className: `nav-tab${tab === 'shelf' ? ' active' : ''}`,
                onClick: () => handleSelectTab('shelf'),
              },
              '书架'
            ),
            h(
              'button',
              {
                type: 'button',
                className: `nav-tab${tab === 'comparisons' ? ' active' : ''}`,
                onClick: () => handleSelectTab('comparisons'),
              },
              '主题阅读'
            ),
            h(
              'button',
              {
                type: 'button',
                className: `nav-tab${tab === 'extended' ? ' active' : ''}`,
                onClick: () => handleSelectTab('extended'),
              },
              '思辨书单'
            )
          ),
          h(
            'div',
            { className: 'topbar-meta tabular' },
            data?.demo_mode
              ? h(
                  'span',
                  {
                    className: 'topbar-mode-tag',
                    title: '当前展示示例书房数据',
                  },
                  '示例书房'
                )
              : null,
            h(
              'button',
              {
                type: 'button',
                className: 'source-trigger',
                title: '书库设置',
                'aria-label': '书库设置',
                onClick: () => {
                  setFolderError('');
                  setFolderModalOpen(true);
                },
              },
              h(SettingsSvg)
            ),
            h(
              'button',
              {
                type: 'button',
                className: 'icon-btn',
                title: '重新读取书库与笔记',
                'aria-label': '重新读取书库与笔记',
                disabled: refreshing,
                onClick: () => void loadData(true),
              },
              h(RefreshSvg, { spinning: refreshing })
            )
          )
        )
      ),
      h(
        'main',
        { className: 'stage' },
        loading
          ? h(
              'div',
              { className: 'empty-card' },
              h('h2', null, '正在整理书架'),
              h('p', null, '正在读取当前阅读目录与书目封面，请稍候。')
            )
          : loadError
            ? h(
                'div',
                { className: 'empty-card' },
                h('h2', null, '未能读取阅读馆内容'),
                h('p', null, loadError),
                h(
                  'div',
                  { className: 'empty-actions' },
                  h(
                    'button',
                    { type: 'button', className: 'btn-primary', onClick: () => void loadData(false) },
                    '重新尝试'
                  )
                )
              )
            : tab === 'shelf'
              ? activeBook
                ? renderBookDetail(activeBook)
                : renderShelf()
              : tab === 'comparisons'
                ? renderComparisons()
                : renderExtended()
      )
    ),
    h('dialog', {
      ref: actionDialog,
      className: 'book-action-dialog',
      'aria-labelledby': 'book-action-title',
      'aria-describedby': 'book-action-description',
      onCancel: (e) => {
        if (changingBookRef.current || changingBook) {
          e.preventDefault();
          return;
        }
        setBookAction(null);
      },
      onClose: () => {
        if (!changingBookRef.current && !changingBook) {
          setBookAction(null);
        }
      },
      onClick: (e) => {
        if (e.target === e.currentTarget && !changingBookRef.current && !changingBook) {
          setBookAction(null);
        }
      },
    }, bookAction && h('div', { className: 'book-action-card' },
      h('h2', { className: 'modal-title', id: 'book-action-title' },
        `${bookAction.permanent ? '彻底删除' : '移出书架'}《${bookAction.book.title}》？`),
      h('p', { className: 'modal-desc', id: 'book-action-description' }, bookAction.permanent
        ? '将永久删除该书及其划线、语境、对话、整理笔记、思考主线、灵感和跨书关联，无法恢复。专题卡、圆桌记录、年度回顾和笔记文件会保留。'
        : '移出只会隐藏书目，原有划线、对话和笔记均完整保留。可随时在右上角书库设置中恢复显示。'),
      h('div', { className: 'book-action-buttons' },
        h('button', {
          type: 'button',
          className: 'btn-secondary',
          disabled: changingBook,
          onClick: () => setBookAction(null),
        }, '取消'),
        h('button', {
          type: 'button',
          className: bookAction.permanent ? 'btn-primary is-danger' : 'btn-primary',
          disabled: changingBook,
          onClick: () => void confirmBookAction(),
        }, changingBook ? '处理中...' : (bookAction.permanent ? '确认彻底删除' : '移出书架'))
      )
    )),
    h(FolderModal, {
      open: folderModalOpen,
      currentVaultDir: data?.vault_dir ?? '',
      currentNotesDir: data?.notes_dir ?? '',
      legacyDirs: data?.legacy_dirs ?? [],
      directoryWarnings: data?.directory_warnings ?? [],
      sourceMode: data?.source_mode ?? 'library',
      demoMode: Boolean(data?.demo_mode),
      saving: savingFolder,
      errorText: folderError,
      ignoredEntries: data?.ignored_books?.entries ?? [],
      restoringKey,
      onClose: () => setFolderModalOpen(false),
      onSave: handleSaveFolder,
      onRestoreEntry: handleRestoreIgnoredEntry,
      onRestoreAllIgnored: handleRestoreAllIgnored,
    }),
    h(
      'div',
      { className: `toast-bar${toast ? ' is-show' : ''}`, role: 'status', 'aria-live': 'polite' },
      h('span', null, toast?.message ?? ''),
      toast?.undoLabel && toast.onUndo
        ? h(
            'button',
            {
              type: 'button',
              className: 'toast-undo-btn',
              onClick: () => {
                const fn = toast.onUndo;
                setToast(null);
                if (toastTimerRef.current !== null) {
                  clearTimeout(toastTimerRef.current);
                  toastTimerRef.current = null;
                }
                if (fn) fn();
              },
            },
            toast.undoLabel
          )
        : null
    )
  );
}

exports.createDshReadingGalleryPlugin = function createDshReadingGalleryPlugin({ cssText, locales, icons = {} }) {
  return {
    inject: ['slots', 'locale'],
    apply(ctx) {
      if (ctx?.locale?.register) {
        for (const code of ['zh', 'en']) {
          ctx.effect(() => ctx.locale.register('readingGallery', code, locales[code] || {}));
        }
      }
      const tr = ctx?.locale?.bind ? ctx.locale.bind('readingGallery') : (s) => s;
      const Root = () => h(ReadingGalleryApp, { cssText, icons });
      ctx.slots.inject('main', () =>
        ctx.slots.register({ name: 'main', key: 'reading-gallery' }, Root)
      );
      ctx.slots.inject('sidebar.panellist', () =>
        ctx.slots.register(
          {
            name: 'sidebar.panellist',
            id: 'reading-gallery',
            order: 6,
            label: () => tr('书斋'),
          },
          (props) => LampLogoSvg(props?.size || 20, true)
        )
      );
    },
  };
}

    return exports.createDshReadingGalleryPlugin({ cssText: __CSS__, locales: __LOCALES__, icons: __ICONS__ });
  }
});
