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

export function createDshReadingGalleryPlugin({ cssText, locales, icons = {} }) {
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
