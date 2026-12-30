import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);
const PLUGIN_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(PLUGIN_DIR, '..');
const BRIDGE_SCRIPT = path.join(PLUGIN_DIR, 'bridge.py');
const SKILL_PROVIDER_NAME = 'dsh-reading-gallery';
const BASE = '/api/reading-gallery';
const MAX_BUFFER = 32 * 1024 * 1024;
const MAX_BODY_BYTES = 1 * 1024 * 1024;
const VAULT_WATCH_SUBDIRS = ['', '主题阅读', '主题对读', '对比视角', '跨书专题', '核心专题', '专题', '核心问题'];
const VAULT_COVER_SUBDIRS = ['', 'covers', 'assets', 'images', 'attachments', '封面', '附件'];
const COVER_IMAGE_EXTS = new Set(['.jpg', '.jpeg', '.png', '.webp', '.gif']);

/**
 * DeepSeek Harness 0.2.2+ 书斋阅读看板后端插件入口：
 * - 通过 ctx.connection.fetch.register 挂载 /api/reading-gallery/* 路由（buffered 模式）
 * - 通过 ctx.tools.register 注册 reading_gallery 宿主工具（声明完整 output schema/render）
 * - 通过 ctx.inject({ skills: null }, ...) 自动注册随仓内置的 commonplace Skill
 * - 通过 computeSourceStamp 自动侦测配置、数据库与笔记目录变化，零手动刷新缓存失效
 * - 所有注册包入 ctx.effect(...) 确保热重载零残留；apply() 严格返回 undefined
 */

export const inject = ['connection', 'tools'];

export function parseSkillMarkdown(raw, locator = 'SKILL.md') {
  const fmMatch = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u.exec(String(raw || ''));
  if (!fmMatch) {
    throw new Error(`${SKILL_PROVIDER_NAME}: ${locator} missing YAML frontmatter`);
  }
  const lines = fmMatch[1].split(/\r?\n/);
  const meta = {};
  let idx = 0;
  while (idx < lines.length) {
    const line = lines[idx];
    const m = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(line);
    if (!m) {
      idx += 1;
      continue;
    }
    const key = m[1];
    const rest = m[2].trim();
    if (/^[>|][-+]?$/.test(rest)) {
      const folded = rest.startsWith('>');
      const block = [];
      idx += 1;
      while (idx < lines.length && (/^\s+/.test(lines[idx]) || lines[idx].trim() === '')) {
        block.push(lines[idx].trim());
        idx += 1;
      }
      meta[key] = folded
        ? block.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim()
        : block.join('\n').trim();
    } else {
      meta[key] = rest.replace(/^(['"])(.*)\1$/, '$2').trim();
      idx += 1;
    }
  }
  const name = String(meta.name || 'commonplace').trim();
  const description = String(meta.description || '').trim();
  if (!description) {
    throw new Error(`${SKILL_PROVIDER_NAME}: ${locator} has no description`);
  }
  return {
    name,
    description,
    content: String(raw || '').slice(fmMatch[0].length).trim(),
  };
}

export function createReadingSynthesisSkillProvider(repoRoot = REPO_ROOT) {
  const rootDir = path.resolve(repoRoot).replace(
    `${path.sep}app.asar${path.sep}`,
    `${path.sep}app.asar.unpacked${path.sep}`
  );
  const locator = path.join(rootDir, 'SKILL.md');
  if (!existsSync(locator)) {
    return null;
  }
  const initial = parseSkillMarkdown(readFileSync(locator, 'utf8'), locator);
  const candidate = {
    name: initial.name,
    description: initial.description,
    invocation: { modelInvocable: true, userInvocable: true },
    provider: SKILL_PROVIDER_NAME,
    source: 'bundled',
    rank: 550,
    resourceBase: { kind: 'directory', path: rootDir.split(path.sep).join('/') },
    locator,
  };
  return {
    name: SKILL_PROVIDER_NAME,
    list: () => Promise.resolve([candidate]),
    async get(item) {
      const parsed = parseSkillMarkdown(readFileSync(item.locator, 'utf8'), item.locator);
      return { ...item, description: parsed.description, content: parsed.content };
    },
  };
}

function fail(message, status = 400) {
  return Object.assign(new Error(message), { status });
}

function expandHomePath(raw) {
  const s = String(raw || '').trim();
  if (!s) return '';
  if (s === '~') return os.homedir();
  if (s.startsWith('~/')) return path.join(os.homedir(), s.slice(2));
  return s;
}

const HOME_INIT_FILES = ['library.db', 'config.json', 'providers.json'];

function hasInitializedHomeFiles(dir) {
  return HOME_INIT_FILES.some((name) => existsSync(path.join(dir, name)));
}

function configHasUserState(configPath) {
  if (!existsSync(configPath)) return false;
  try {
    const stored = JSON.parse(readFileSync(configPath, 'utf8'));
    if (!stored || typeof stored !== 'object') return false;
    if (stored.migrated_from_legacy) return true;
    const exporters = stored.exporters || {};
    for (const key of [
      'obsidian_notes_dir',
      'obsidian_vault',
      'notion_token',
      'notion_books_db_id',
      'notion_topics_db_id',
      'flomo_webhook_url',
    ]) {
      if (String(exporters?.[key] || '').trim()) return true;
    }
    if (String(stored.llm?.api_key || '').trim()) return true;
    if (String(stored.weread?.api_key || '').trim()) return true;
    const ignored = stored.ignored_books || {};
    return Boolean(
      (ignored.entries && ignored.entries.length) ||
        (ignored.external_ids && ignored.external_ids.length) ||
        (ignored.titles && ignored.titles.length)
    );
  } catch {
    return false;
  }
}

export function resolveHomeDir(homeOverride = '', { homeBase = os.homedir() } = {}) {
  const override = expandHomePath(homeOverride);
  if (override) return path.resolve(override);
  const envHome = expandHomePath(
    process.env.COMMONPLACE_HOME || process.env.READING_SYNTHESIS_HOME || ''
  );
  if (envHome) return path.resolve(envHome);
  const primary = path.resolve(path.join(homeBase, '.commonplace'));
  const legacy = path.resolve(path.join(homeBase, '.reading-synthesis'));
  if (existsSync(legacy) && hasInitializedHomeFiles(legacy)) {
    if (!hasInitializedHomeFiles(primary)) return legacy;
    if (
      !existsSync(path.join(primary, 'library.db')) &&
      !configHasUserState(path.join(primary, 'config.json')) &&
      configHasUserState(path.join(legacy, 'config.json'))
    ) {
      return legacy;
    }
  }
  return primary;
}

function resolvePythonBin(config = {}) {
  const candidates = [
    config.python,
    path.resolve(REPO_ROOT, '.venv', 'bin', 'python'),
    path.resolve(REPO_ROOT, '.venv', 'bin', 'python3'),
    '/opt/homebrew/bin/python3',
    '/usr/local/bin/python3',
    '/Library/Frameworks/Python.framework/Versions/Current/bin/python3',
    '/usr/bin/python3',
    'python3',
  ].filter(Boolean);
  for (const cand of candidates) {
    if (cand === 'python3' || existsSync(cand)) return cand;
  }
  return 'python3';
}

async function statSignature(filePath) {
  try {
    const st = await fs.stat(filePath, { bigint: true });
    return `${st.mtimeNs}:${st.size}`;
  } catch {
    return 'missing';
  }
}

async function scanCoverDirSignature(dirPath, { maxDepth = 2, skipGeneratedCache = false } = {}) {
  let rootStat;
  try {
    rootStat = await fs.stat(dirPath, { bigint: true });
    if (!rootStat.isDirectory()) return 'missing';
  } catch {
    return 'missing';
  }

  let fileCount = 0;
  let latestMtime = 0n;
  let totalSize = 0n;
  const sigs = [];

  async function walk(curDir, relPrefix, depth) {
    let entries;
    try {
      entries = await fs.readdir(curDir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (entry.name.startsWith('.')) continue;
      const fullPath = path.join(curDir, entry.name);
      const relName = relPrefix ? `${relPrefix}/${entry.name}` : entry.name;
      if (entry.isDirectory()) {
        if (depth < maxDepth) {
          await walk(fullPath, relName, depth + 1);
        }
        continue;
      }
      if (!entry.isFile() && !entry.isSymbolicLink()) continue;
      const ext = path.extname(entry.name).toLowerCase();
      if (!COVER_IMAGE_EXTS.has(ext)) continue;
      if (skipGeneratedCache && (entry.name.startsWith('wm_') || entry.name.startsWith('pal_'))) {
        continue;
      }
      try {
        const st = await fs.stat(fullPath, { bigint: true });
        if (!st.isFile()) continue;
        fileCount += 1;
        if (st.mtimeNs > latestMtime) latestMtime = st.mtimeNs;
        totalSize += st.size;
        sigs.push(`${relName}:${st.mtimeNs}:${st.size}`);
      } catch {
        // 忽略并发移除的临时文件
      }
    }
  }

  await walk(dirPath, '', 0);
  sigs.sort();
  return `${rootStat.mtimeNs}:${fileCount}:${latestMtime}:${totalSize}:${sigs.join('|')}`;
}

async function extractFrontmatterCoverPath(mdPath) {
  let fh;
  try {
    fh = await fs.open(mdPath, 'r');
    const buf = Buffer.alloc(2048);
    const { bytesRead } = await fh.read(buf, 0, buf.length, 0);
    const head = buf.subarray(0, bytesRead).toString('utf8');
    const fm = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(head);
    if (!fm) return '';
    const m = /^cover:\s*(.+)$/m.exec(fm[1]);
    if (!m) return '';
    const raw = m[1].trim().replace(/^(['"])(.*)\1$/, '$2').trim();
    if (!raw || /^https?:\/\//i.test(raw) || raw.startsWith('data:')) return '';
    const expanded = expandHomePath(raw);
    return path.isAbsolute(expanded) ? path.resolve(expanded) : path.resolve(path.dirname(mdPath), expanded);
  } catch {
    return '';
  } finally {
    if (fh) await fh.close().catch(() => {});
  }
}

export async function computeSourceStamp(homeOverride = '') {
  const homeDir = resolveHomeDir(homeOverride);
  const configPath = path.join(homeDir, 'config.json');
  const dbPath = path.join(homeDir, 'library.db');
  const walPath = path.join(homeDir, 'library.db-wal');
  const demoConfigPath = path.join(homeDir, 'demo', 'config.json');
  const demoDbPath = path.join(homeDir, 'demo', 'library.db');
  const demoWalPath = path.join(homeDir, 'demo', 'library.db-wal');
  const homeCacheCoversDir = path.join(homeDir, 'cache', 'covers');
  const homeCoversDir = path.join(homeDir, 'covers');

  const [
    configSig,
    dbSig,
    walSig,
    demoCfgSig,
    demoDbSig,
    demoWalSig,
    homeCacheCoversSig,
    homeCoversSig,
  ] = await Promise.all([
    statSignature(configPath),
    statSignature(dbPath),
    statSignature(walPath),
    statSignature(demoConfigPath),
    statSignature(demoDbPath),
    statSignature(demoWalPath),
    scanCoverDirSignature(homeCacheCoversDir, { maxDepth: 2, skipGeneratedCache: true }),
    scanCoverDirSignature(homeCoversDir, { maxDepth: 2, skipGeneratedCache: false }),
  ]);

  const parts = [
    `home=${homeDir}`,
    `cfg=${configSig}`,
    `db=${dbSig}`,
    `wal=${walSig}`,
    `demo_cfg=${demoCfgSig}`,
    `demo_db=${demoDbSig}`,
    `demo_wal=${demoWalSig}`,
    `cache_covers=${homeCacheCoversSig}`,
    `home_covers=${homeCoversSig}`,
  ];

  // 未显式指定 home 覆盖且新旧目录并存时，同步侦测另一侧目录核心文件变动，避免桥接回退后缓存失步
  let siblingDir = '';
  if (!expandHomePath(homeOverride) && !expandHomePath(process.env.COMMONPLACE_HOME || process.env.READING_SYNTHESIS_HOME || '')) {
    const primary = path.resolve(path.join(os.homedir(), '.commonplace'));
    const legacy = path.resolve(path.join(os.homedir(), '.reading-synthesis'));
    const sibling = homeDir === primary ? legacy : primary;
    if (existsSync(sibling)) {
      siblingDir = sibling;
      const [sibCfg, sibDb, sibWal, sibCacheCovers, sibCovers] = await Promise.all([
        statSignature(path.join(sibling, 'config.json')),
        statSignature(path.join(sibling, 'library.db')),
        statSignature(path.join(sibling, 'library.db-wal')),
        scanCoverDirSignature(path.join(sibling, 'cache', 'covers'), { maxDepth: 2, skipGeneratedCache: true }),
        scanCoverDirSignature(path.join(sibling, 'covers'), { maxDepth: 2, skipGeneratedCache: false }),
      ]);
      parts.push(
        `sib=${sibling}`,
        `sib_cfg=${sibCfg}`,
        `sib_db=${sibDb}`,
        `sib_wal=${sibWal}`,
        `sib_cache_covers=${sibCacheCovers}`,
        `sib_covers=${sibCovers}`
      );
    }
  }

  let vaultRaw = '';
  let folderRaw = '阅读';
  const readVaultFromConfig = async (cfgPath) => {
    try {
      const cfg = JSON.parse(await fs.readFile(cfgPath, 'utf8'));
      const exporters = cfg?.exporters || {};
      const notesDir = String(exporters.obsidian_notes_dir || '').trim();
      if (notesDir) return { raw: notesDir, folder: '' };
      const vault = String(exporters.obsidian_vault || '').trim();
      const folder = Object.prototype.hasOwnProperty.call(exporters, 'obsidian_folder')
        ? String(exporters.obsidian_folder || '').trim().replace(/^[/\\]+|[/\\]+$/g, '')
        : '阅读';
      return { raw: vault, folder };
    } catch {
      return { raw: '', folder: '阅读' };
    }
  };
  if (configSig !== 'missing') {
    const res = await readVaultFromConfig(configPath);
    vaultRaw = res.raw;
    folderRaw = res.folder;
  }
  if (!vaultRaw && siblingDir && existsSync(path.join(siblingDir, 'config.json'))) {
    const res = await readVaultFromConfig(path.join(siblingDir, 'config.json'));
    vaultRaw = res.raw;
    folderRaw = res.folder;
  }

  if (vaultRaw) {
    let vaultRoot = path.resolve(expandHomePath(vaultRaw));
    if (
      folderRaw &&
      path.basename(vaultRoot) !== folderRaw &&
      existsSync(path.join(vaultRoot, folderRaw)) &&
      existsSync(path.join(vaultRoot, '.obsidian'))
    ) {
      vaultRoot = path.join(vaultRoot, folderRaw);
    }
    parts.push(`vault=${vaultRoot}`);
    const explicitCoverPaths = new Set();
    for (const sub of VAULT_WATCH_SUBDIRS) {
      const dirPath = sub ? path.join(vaultRoot, sub) : vaultRoot;
      let dirStat;
      try {
        dirStat = await fs.stat(dirPath, { bigint: true });
        if (!dirStat.isDirectory()) continue;
      } catch {
        continue;
      }
      let mdCount = 0;
      let latestMtime = 0n;
      let totalSize = 0n;
      const mdSigs = [];
      try {
        const entries = await fs.readdir(dirPath, { withFileTypes: true });
        for (const entry of entries) {
          if (entry.name.startsWith('.') || !entry.name.endsWith('.md')) continue;
          if (!entry.isFile() && !entry.isSymbolicLink()) continue;
          const fullMdPath = path.join(dirPath, entry.name);
          try {
            const st = await fs.stat(fullMdPath, { bigint: true });
            if (!st.isFile()) continue;
            mdCount += 1;
            if (st.mtimeNs > latestMtime) latestMtime = st.mtimeNs;
            totalSize += st.size;
            mdSigs.push(`${entry.name}:${st.mtimeNs}:${st.size}`);
            if (!sub) {
              const covPath = await extractFrontmatterCoverPath(fullMdPath);
              if (covPath) explicitCoverPaths.add(covPath);
            }
          } catch {
            // 忽略并发移除的临时文件
          }
        }
      } catch {
        // 忽略目录不可读异常
      }
      mdSigs.sort();
      parts.push(
        `dir[${sub || '.'}]=${dirStat.mtimeNs}:${mdCount}:${latestMtime}:${totalSize}:${mdSigs.join('|')}`
      );
    }

    for (const sub of VAULT_COVER_SUBDIRS) {
      const covDirPath = sub ? path.join(vaultRoot, sub) : vaultRoot;
      const covSig = await scanCoverDirSignature(covDirPath, {
        maxDepth: sub ? 2 : 0,
        skipGeneratedCache: false,
      });
      if (covSig !== 'missing') {
        parts.push(`coverdir[${sub || '.'}]=${covSig}`);
      }
    }

    if (explicitCoverPaths.size > 0) {
      const sortedPaths = Array.from(explicitCoverPaths).sort();
      const explicitSigs = await Promise.all(
        sortedPaths.map(async (p) => `${p}=${await statSignature(p)}`)
      );
      parts.push(`explicit_covers=${explicitSigs.join('|')}`);
    }
  }

  return createHash('sha1').update(parts.join('\n')).digest('hex');
}

async function readJsonBody(request) {
  const text = await request.text();
  if (Buffer.byteLength(text, 'utf8') > MAX_BODY_BYTES) {
    throw fail('请求体超过大小限制', 413);
  }
  if (!text.trim()) return {};
  try {
    return JSON.parse(text);
  } catch {
    throw fail('请求正文不是有效的 JSON 格式', 400);
  }
}

export function createReadingGalleryBridge(config = {}) {
  const pythonBin = resolvePythonBin(config);
  const homeOverride = typeof config.home === 'string' ? config.home.trim() : '';
  let cachedPayload = null;
  let cachedStamp = null;

  async function runBridge(args, { expectJson = true, signal } = {}) {
    const fullArgs = [BRIDGE_SCRIPT];
    if (homeOverride) fullArgs.push('--home', homeOverride);
    fullArgs.push(...args);

    const { stdout } = await execFileAsync(pythonBin, fullArgs, {
      maxBuffer: MAX_BUFFER,
      timeout: 30_000,
      signal,
    });
    if (!expectJson) return stdout;
    const parsed = JSON.parse(stdout);
    if (!parsed || parsed.ok === false) {
      throw fail(parsed?.error || '读取阅读馆数据失败', Number(parsed?.status) || 500);
    }
    return parsed.data;
  }

  async function getGallery({ refresh = false, fetchCovers = false, signal } = {}) {
    const stamp = await computeSourceStamp(homeOverride);
    if (!refresh && !fetchCovers && cachedPayload && cachedStamp === stamp) {
      return cachedPayload;
    }
    const args = ['get'];
    if (fetchCovers) args.push('--fetch-covers');
    const data = await runBridge(args, { expectJson: true, signal });
    cachedPayload = data;
    cachedStamp = await computeSourceStamp(homeOverride);
    return data;
  }

  async function setFolder(vaultDir, { signal } = {}) {
    const data = await runBridge(['set-folder', '--vault', String(vaultDir ?? '')], {
      expectJson: true,
      signal,
    });
    cachedPayload = data;
    cachedStamp = await computeSourceStamp(homeOverride);
    return data;
  }

  async function removeBook({ bookId = '', title = '', externalId = '' } = {}, { signal } = {}) {
    const bid = String(bookId ?? '').trim();
    const rawTitle = String(title ?? '').trim();
    const eid = String(externalId ?? '').trim();
    if (!bid && !rawTitle && !eid) {
      throw fail('请提供 book_id、title 或 external_id', 400);
    }
    const args = ['remove-book'];
    if (bid) args.push('--book-id', bid);
    if (rawTitle) args.push('--title', rawTitle);
    if (eid) args.push('--external-id', eid);
    const data = await runBridge(args, { expectJson: true, signal });
    cachedPayload = data;
    cachedStamp = await computeSourceStamp(homeOverride);
    return data;
  }

  async function deleteBook({ bookId, confirm } = {}, { signal } = {}) {
    if (confirm !== true) {
      throw fail('彻底删除将永久删除该书及其划线、语境、对话、整理笔记、思考主线、灵感和跨书关联，无法恢复。请再次确认。', 400);
    }
    if (typeof bookId !== 'string' || !bookId.trim()) throw fail('请选择要彻底删除的书目。', 400);
    const result = await runBridge(['delete-book', '--book-id=' + bookId.trim(), '--confirm'], { signal });
    cachedPayload = null;
    cachedStamp = null;
    return result;
  }

  async function restoreBook(
    { bookId = '', title = '', externalId = '', all = false } = {},
    { signal } = {}
  ) {
    const bid = String(bookId ?? '').trim();
    const rawTitle = String(title ?? '').trim();
    const eid = String(externalId ?? '').trim();
    const restoreAll = all === true;
    if (!restoreAll && !bid && !rawTitle && !eid) {
      throw fail('请提供 book_id、title、external_id 或设置 all=true', 400);
    }
    const args = ['restore-book'];
    if (restoreAll) args.push('--all');
    if (bid) args.push('--book-id', bid);
    if (rawTitle) args.push('--title', rawTitle);
    if (eid) args.push('--external-id', eid);
    const data = await runBridge(args, { expectJson: true, signal });
    cachedPayload = data;
    cachedStamp = await computeSourceStamp(homeOverride);
    return data;
  }

  async function renderStandaloneHtml({ fetchCovers = false, signal } = {}) {
    const args = ['standalone-html'];
    if (fetchCovers) args.push('--fetch-covers');
    return runBridge(args, { expectJson: false, signal });
  }

  async function writeStandaloneHtml(outputPath, { fetchCovers = false, signal } = {}) {
    const args = ['standalone-html', '--out', String(outputPath || '')];
    if (fetchCovers) args.push('--fetch-covers');
    return runBridge(args, { expectJson: true, signal });
  }

  return {
    getGallery,
    setFolder,
    removeBook,
    deleteBook,
    restoreBook,
    renderStandaloneHtml,
    writeStandaloneHtml,
    computeStamp() {
      return computeSourceStamp(homeOverride);
    },
    clearCache() {
      cachedPayload = null;
      cachedStamp = null;
    },
  };
}

function wrapRoute(allowedMethods, handler) {
  return async (request) => {
    try {
      if (!allowedMethods.includes(request.method)) {
        throw fail('不支持此请求方式', 405);
      }
      if (request.headers.get('sec-fetch-site') === 'cross-site') {
        throw fail('安全拦截：仅允许从当前阅读馆界面访问本地接口', 403);
      }
      const result = await handler(request);
      if (result instanceof Response) return result;
      return Response.json(
        { ok: true, data: result },
        { headers: { 'cache-control': 'no-store' } }
      );
    } catch (error) {
      const status = Number(error?.status) || 500;
      return Response.json(
        { ok: false, error: error?.message || '操作执行失败' },
        { status, headers: { 'cache-control': 'no-store' } }
      );
    }
  };
}

export async function apply(ctx, config = {}) {
  const fetchReg = ctx?.connection?.fetch?.register;
  if (typeof fetchReg !== 'function') {
    throw new Error('当前 DeepSeek Harness 宿主未暴露 ctx.connection.fetch.register（需 DSH 0.2.2+ 运行时）');
  }

  const bridge = createReadingGalleryBridge(config);

  const registerRoute = (subpath, methods, fn) =>
    ctx.effect(() =>
      ctx.connection.fetch.register({
        path: `${BASE}/${subpath}`,
        methods,
        requestBody: 'buffered',
        fetch: wrapRoute(methods, fn),
      })
    );

  registerRoute('data', ['GET'], async (request) => {
    const url = new URL(request.url, 'http://localhost');
    const refresh = url.searchParams.get('refresh') === '1' || url.searchParams.get('refresh') === 'true';
    const fetchCovers = url.searchParams.get('fetch_covers') === '1' || url.searchParams.get('fetch_covers') === 'true';
    return bridge.getGallery({ refresh, fetchCovers });
  });

  registerRoute('folder', ['PUT', 'POST'], async (request) => {
    const body = await readJsonBody(request);
    return bridge.setFolder(body.vault_dir ?? '');
  });

  registerRoute('remove-book', ['POST'], async (request) => {
    const body = await readJsonBody(request);
    return bridge.removeBook({
      bookId: body.book_id ?? '',
      title: body.title ?? '',
      externalId: body.external_id ?? '',
    });
  });

  registerRoute('delete-book', ['POST'], async (request) => {
    const body = await readJsonBody(request);
    return bridge.deleteBook({ bookId: body?.book_id, confirm: body?.confirm });
  });

  registerRoute('restore-book', ['POST'], async (request) => {
    const body = await readJsonBody(request);
    return bridge.restoreBook({
      bookId: body.book_id ?? '',
      title: body.title ?? '',
      externalId: body.external_id ?? '',
      all: body.all === true,
    });
  });

  registerRoute('standalone.html', ['GET'], async (request) => {
    const url = new URL(request.url, 'http://localhost');
    const fetchCovers = url.searchParams.get('fetch_covers') === '1' || url.searchParams.get('fetch_covers') === 'true';
    const html = await bridge.renderStandaloneHtml({ fetchCovers });
    return new Response(html, {
      status: 200,
      headers: {
        'content-type': 'text/html; charset=utf-8',
        'cache-control': 'no-store',
      },
    });
  });

  if (typeof ctx?.tools?.register === 'function') {
    ctx.effect(() =>
      ctx.tools.register({
        name: 'reading_gallery',
        description:
          '书斋阅读看板工具：读取当前书架、主题聚合、主题阅读（含思想脉络）与思辨书单，移出或恢复书架书籍，切换本地 Obsidian 阅读目录，或生成单文件离线 HTML 看板。',
        parameters: {
          type: 'object',
          required: ['action'],
          additionalProperties: false,
          properties: {
            action: {
              type: 'string',
              enum: ['get_gallery', 'set_folder', 'build_standalone_html', 'remove_book', 'restore_book'],
              description:
                '操作类型：get_gallery 获取书架摘要，set_folder 切换笔记文件夹，remove_book 移出书架/隐藏书籍，restore_book 恢复已隐藏书籍，build_standalone_html 生成离线单页 HTML',
            },
            vault_dir: {
              type: 'string',
              description: '笔记文件夹绝对路径（set_folder 留空可切回默认书库/示例书房）',
            },
            book_id: {
              type: 'string',
              description: '书籍 ID（用于 remove_book / restore_book）',
            },
            title: {
              type: 'string',
              description: '书名（用于 remove_book / restore_book）',
            },
            external_id: {
              type: 'string',
              description: '外部平台书籍 ID（用于 remove_book / restore_book）',
            },
            restore_all: {
              type: 'boolean',
              description: '设为 true 时恢复全部已隐藏书目（用于 restore_book）',
            },
            output_path: {
              type: 'string',
              description: '离线单文件 HTML 输出路径（用于 build_standalone_html）',
            },
            fetch_covers: {
              type: 'boolean',
              description: '是否联网补全尚未缓存的真实出版封面与豆瓣条目直链',
            },
          },
        },
        output: {
          schema: { type: 'object', additionalProperties: true },
          render: (_args, value) => [{ type: 'text', text: JSON.stringify(value, null, 2) }],
        },
        async execute(args, exec) {
          exec?.signal?.throwIfAborted();
          const action = String(args?.action || '');
          if (action === 'get_gallery') {
            const payload = await bridge.getGallery({
              refresh: true,
              fetchCovers: Boolean(args?.fetch_covers),
              signal: exec?.signal,
            });
            return {
              source_mode: payload.source_mode,
              source_label: payload.source_label,
              vault_dir: payload.vault_dir,
              notes_dir: payload.notes_dir || '',
              legacy_dirs: payload.legacy_dirs || [],
              directory_warnings: payload.directory_warnings || [],
              book_count: payload.books.length,
              topic_count: payload.comparisons.length,
              theme_count: (payload.themes || []).length,
              extended_count: payload.extended_books.length,
              ignored_count: (payload.ignored_books?.entries || []).length,
              books: payload.books.map((b) => ({
                id: b.id,
                title: b.title,
                author: b.author,
                highlight_count: b.highlight_count,
                note_count: b.note_count,
                read_date: b.read_date,
                year: b.year || '',
                year_month: b.year_month || '',
                themes: b.themes || [],
                one_liner: b.one_liner,
              })),
              themes: payload.themes || [],
              topics: payload.comparisons.map((c) => ({
                id: c.id,
                category: c.category || '',
                tab_title: c.tab_title,
                headline: c.headline,
                lineage_count: (c.lineage || []).length,
              })),
              counter_books: payload.extended_books.map((e) => ({
                title: e.title,
                author: e.author,
                against_books: e.against_books,
                douban_url: e.douban_url,
              })),
              ignored_books: payload.ignored_books || { external_ids: [], titles: [], entries: [] },
            };
          }
          if (action === 'set_folder') {
            const payload = await bridge.setFolder(args?.vault_dir ?? '', { signal: exec?.signal });
            return {
              source_mode: payload.source_mode,
              source_label: payload.source_label,
              vault_dir: payload.vault_dir,
              notes_dir: payload.notes_dir || '',
              legacy_dirs: payload.legacy_dirs || [],
              directory_warnings: payload.directory_warnings || [],
              book_count: payload.books.length,
              topic_count: payload.comparisons.length,
              extended_count: payload.extended_books.length,
            };
          }
          if (action === 'remove_book') {
            const payload = await bridge.removeBook(
              {
                bookId: args?.book_id ?? '',
                title: args?.title ?? '',
                externalId: args?.external_id ?? '',
              },
              { signal: exec?.signal }
            );
            return {
              source_mode: payload.source_mode,
              removed: payload.removed || null,
              book_count: payload.books.length,
              ignored_books: payload.ignored_books || { external_ids: [], titles: [], entries: [] },
            };
          }
          if (action === 'restore_book') {
            const payload = await bridge.restoreBook(
              {
                bookId: args?.book_id ?? '',
                title: args?.title ?? '',
                externalId: args?.external_id ?? '',
                all: Boolean(args?.restore_all),
              },
              { signal: exec?.signal }
            );
            return {
              source_mode: payload.source_mode,
              book_count: payload.books.length,
              ignored_books: payload.ignored_books || { external_ids: [], titles: [], entries: [] },
            };
          }
          if (action === 'build_standalone_html') {
            if (!args?.output_path) throw fail('请提供 output_path 输出路径', 400);
            return bridge.writeStandaloneHtml(args.output_path, {
              fetchCovers: Boolean(args?.fetch_covers),
              signal: exec?.signal,
            });
          }
          throw fail('不支持的操作类型', 400);
        },
      })
    );
  }

  if (typeof ctx?.inject === 'function') {
    const skillProvider = createReadingSynthesisSkillProvider(REPO_ROOT);
    if (skillProvider) {
      ctx.inject({ skills: null }, (sctx) => {
        if (typeof sctx?.skills?.registerProvider === 'function') {
          return sctx.skills.registerProvider(() => skillProvider);
        }
        return undefined;
      });
    }
  }
}
