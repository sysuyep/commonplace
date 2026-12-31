import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import { existsSync } from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

import {
  apply,
  computeSourceStamp,
  createReadingSynthesisSkillProvider,
  inject,
  parseSkillMarkdown,
  resolveHomeDir,
} from '../index.js';
import { registerPlugin } from '../scripts/register-dsh.mjs';

const execFileAsync = promisify(execFile);
const PLUGIN_DIR = path.resolve(import.meta.dirname, '..');
const REPO_ROOT = path.resolve(PLUGIN_DIR, '..');
const localPython = path.resolve(REPO_ROOT, '.venv', 'bin', 'python');
const VENV_PYTHON = existsSync(localPython) ? localPython : 'python3';

function createMockCordisCtx() {
  const routes = new Map();
  const tools = new Map();
  const skillProviders = [];
  const cleanups = [];
  const ctx = {
    effect(fn) {
      const dispose = fn();
      if (typeof dispose === 'function') cleanups.push(dispose);
      return dispose;
    },
    inject(deps, fn) {
      if (deps && Object.prototype.hasOwnProperty.call(deps, 'skills')) {
        const dispose = fn({
          skills: {
            registerProvider(factory) {
              const provider = factory();
              skillProviders.push(provider);
              return () => {
                const i = skillProviders.indexOf(provider);
                if (i >= 0) skillProviders.splice(i, 1);
              };
            },
          },
        });
        if (typeof dispose === 'function') cleanups.push(dispose);
        return dispose;
      }
      return undefined;
    },
    connection: {
      fetch: {
        register(spec) {
          assert.equal(spec.requestBody, 'buffered');
          routes.set(spec.path, spec);
          return () => routes.delete(spec.path);
        },
      },
    },
    tools: {
      register(spec) {
        assert.ok(spec.output && typeof spec.output.render === 'function');
        tools.set(spec.name, spec);
        return () => tools.delete(spec.name);
      },
    },
  };
  return { ctx, routes, tools, skillProviders, cleanups };
}

test('DSH host plugin apply(), routes, folder switch, standalone HTML, and tool contract', async () => {
  assert.deepEqual(inject, ['connection', 'tools']);
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-test-'));
  const vaultDir = path.join(tmpHome, 'sample_vault');
  await fs.mkdir(path.join(vaultDir, '主题对读'), { recursive: true });
  await fs.writeFile(
    path.join(vaultDir, '穷查理宝典.md'),
    `---\ntitle: 穷查理宝典\nauthor: 彼得·考夫曼 编\n---\n\n# 穷查理宝典\n\n## 全书快速回顾\n\n以理性概率与跨学科思维模型建立长期决策护城河。\n`,
    'utf8'
  );

  const { ctx, routes, tools, skillProviders, cleanups } = createMockCordisCtx();
  try {
    const ret = await apply(ctx, { home: tmpHome });
    assert.equal(ret, undefined, 'Cordis apply() must return undefined');

    assert.ok(routes.has('/api/reading-gallery/data'));
    assert.ok(routes.has('/api/reading-gallery/folder'));
    assert.ok(routes.has('/api/reading-gallery/remove-book'));
    assert.ok(routes.has('/api/reading-gallery/restore-book'));
    assert.ok(routes.has('/api/reading-gallery/delete-book'));
    assert.ok(routes.has('/api/reading-gallery/standalone.html'));
    assert.ok(tools.has('reading_gallery'));
    assert.equal(skillProviders.length, 1);
    const listedSkills = await skillProviders[0].list();
    assert.equal(listedSkills.length, 1);
    assert.equal(listedSkills[0].name, 'commonplace');
    assert.ok(listedSkills[0].description.length > 10);
    const loadedSkill = await skillProviders[0].get(listedSkills[0]);
    assert.ok(loadedSkill.content.includes('Commonplace'));

    // 1. Cross-site header rejected
    const csrfResp = await routes.get('/api/reading-gallery/data').fetch(
      new Request('http://localhost/api/reading-gallery/data', {
        method: 'GET',
        headers: { 'sec-fetch-site': 'cross-site' },
      })
    );
    assert.equal(csrfResp.status, 403);

    // 2. Default demo load (5 books, 2 topics with 4-node lineage, 3 counter books)
    const getResp = await routes.get('/api/reading-gallery/data').fetch(
      new Request('http://localhost/api/reading-gallery/data', { method: 'GET' })
    );
    assert.equal(getResp.status, 200);
    const getBody = await getResp.json();
    assert.equal(getBody.ok, true);
    assert.equal(getBody.data.books.length, 5);
    assert.equal(getBody.data.comparisons.length, 2);
    assert.equal(getBody.data.comparisons[0].lineage.length, 4);
    assert.equal(getBody.data.extended_books.length, 3);

    // 3. Invalid folder rejected with 400
    const badFolderResp = await routes.get('/api/reading-gallery/folder').fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: path.join(tmpHome, 'does-not-exist') }),
      })
    );
    assert.equal(badFolderResp.status, 400);

    // 4. Switch to valid vault folder
    const switchResp = await routes.get('/api/reading-gallery/folder').fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: vaultDir }),
      })
    );
    assert.equal(switchResp.status, 200);
    const swBody = await switchResp.json();
    assert.equal(swBody.data.source_mode, 'vault');
    assert.equal(swBody.data.books.length, 1);
    assert.equal(swBody.data.books[0].title, '穷查理宝典');

    // 5. Standalone HTML route
    const htmlResp = await routes.get('/api/reading-gallery/standalone.html').fetch(
      new Request('http://localhost/api/reading-gallery/standalone.html', { method: 'GET' })
    );
    assert.equal(htmlResp.status, 200);
    const html = await htmlResp.text();
    assert.ok(html.includes('主题阅读'));
    assert.ok(html.includes('思想脉络'));
    assert.ok(html.includes('思辨书单'));

    // 6. Native DSH tool execution
    const tool = tools.get('reading_gallery');
    const summary = await tool.execute({ action: 'get_gallery' }, {});
    assert.equal(summary.book_count, 1);

    const outHtmlPath = path.join(tmpHome, 'exported.html');
    const built = await tool.execute(
      { action: 'build_standalone_html', output_path: outHtmlPath },
      {}
    );
    assert.equal(built.book_count, 1);
    assert.ok((await fs.readFile(outHtmlPath, 'utf8')).includes('穷查理宝典'));

    // 7. Reset back to demo via tool
    const resetRes = await tool.execute({ action: 'set_folder', vault_dir: '' }, {});
    assert.equal(resetRes.book_count, 5);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});

test('DSH client.js bundle registers sidebar and main slots cleanly', async () => {
  const clientCode = await fs.readFile(path.join(PLUGIN_DIR, 'client.js'), 'utf8');
  let loaded = null;
  const sandbox = {
    window: {
      __ModuleLoader__: {
        load(spec) {
          loaded = spec;
        },
      },
    },
  };
  vm.runInNewContext(clientCode, sandbox, { filename: 'client.js' });
  assert.ok(loaded && loaded.id === 'dsh-reading-gallery');

  const fakeReact = {
    createElement: (...args) => args,
    Fragment: Symbol('Fragment'),
    useCallback: (f) => f,
    useEffect: () => {},
    useMemo: (f) => f(),
    useRef: () => ({ current: null }),
    useState: (v) => [v, () => {}],
  };
  const plugin = loaded.factory((spec) => {
    if (spec === 'react') return fakeReact;
    throw new Error(`unexpected require: ${spec}`);
  });

  const registeredSlots = [];
  const mockClientCtx = {
    effect: (fn) => fn(),
    locale: {
      register: () => () => {},
      bind: () => (k) => k,
    },
    slots: {
      inject: (_name, fn) => fn(),
      register: (meta, comp) => {
        registeredSlots.push({ meta, comp });
        return () => {};
      },
    },
  };
  plugin.apply(mockClientCtx);
  const mainSlot = registeredSlots.find((s) => s.meta.name === 'main');
  const sidebarSlot = registeredSlots.find((s) => s.meta.name === 'sidebar.panellist');
  assert.ok(mainSlot && mainSlot.meta.key === 'reading-gallery');
  assert.ok(sidebarSlot && sidebarSlot.meta.id === 'reading-gallery');
  assert.equal(sidebarSlot.meta.label(), '书斋');

  assert.ok(clientCode.includes('book-action-card'), 'client bundle must wrap dialog body in book-action-card');
  assert.ok(clientCode.includes('onClose:') && clientCode.includes("addEventListener('close'"), 'client bundle must sync dialog close state');
  assert.ok(clientCode.includes('source-trigger-icon'), 'client bundle must include settings icon in source-trigger');
  assert.ok(clientCode.includes("title: '书库设置'") && clientCode.includes("'aria-label': '书库设置'"), 'source-trigger must be an icon-only settings button');
  assert.ok(clientCode.includes('topbar-mode-tag') && clientCode.includes("'示例书房'"), 'topbar must show subtle static demo badge only in demo mode');
  assert.ok(!clientCode.includes('source-trigger-label') && !clientCode.includes('sync-dot') && !clientCode.includes('书库设置与已隐藏书目管理'), 'topbar must remove directory label, green dot, and duplicate book count');
  assert.ok(clientCode.includes('右上角书库设置'), 'client bundle must include top-right guidance copy');
  assert.ok(clientCode.includes('grid-template-columns: auto minmax(0, 1fr) auto'), 'client bundle must include narrow topbar layout fix');
  assert.ok(clientCode.includes('folder-path-input') && clientCode.includes("type: 'text'"), 'FolderModal must use single-line text input');
  assert.ok(!clientCode.includes('folder-textarea') && !clientCode.includes("h('textarea'"), 'FolderModal must not render textarea');
  assert.ok(clientCode.includes('folder-input-clear') && clientCode.includes('is-scrolled'), 'FolderModal must include clear button and scroll divider');
  assert.ok(clientCode.includes("h(\n                  'details'") || clientCode.includes("'details'"), 'FolderModal must render collapsible details notice');
  assert.ok(clientCode.includes('dir-notice-summary') && clientCode.includes('查看详情'), 'FolderModal must include compact collapsible dir-notice');
  assert.ok(clientCode.includes('切回默认书库') && clientCode.includes('保存设置'), 'FolderModal must include fixed footer actions');
  assert.ok(!clientCode.includes('打开单文件离线网页') && !clientCode.includes('/standalone.html'), 'FolderModal must remove bottom standalone HTML link');
  assert.ok(!clientCode.includes('配置本地阅读笔记文件夹，或恢复已隐藏的书目。'), 'FolderModal must remove old modal subtitle');
  assert.ok(clientCode.includes('!saving && !restoringKey'), 'FolderModal must preserve Escape busy guard');
});

test('register-dsh.mjs safely registers and uninstalls on an isolated profile', async () => {
  const tmpProfile = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-profile-test-'));
  try {
    await fs.writeFile(
      path.join(tmpProfile, 'package.json'),
      JSON.stringify(
        {
          name: 'dsh-profile-test',
          private: true,
          dependencies: {},
          dsh: { profile: { bundles: ['@deepseek-ai/dsh-base'] } },
        },
        null,
        2
      )
    );
    const before = await registerPlugin('--check', tmpProfile);
    assert.equal(before.status, '可注册');

    const applied = await registerPlugin('--apply', tmpProfile);
    assert.equal(applied.changed, true);

    const after = await registerPlugin('--check', tmpProfile);
    assert.equal(after.status, '已注册');
    assert.equal(after.bundleCount, 1);
    assert.equal(after.symlinkMatched, true);

    const removed = await registerPlugin('--uninstall', tmpProfile);
    assert.equal(removed.changed, true);
    const finalState = await registerPlugin('--check', tmpProfile);
    assert.equal(finalState.status, '可注册');
  } finally {
    await fs.rm(tmpProfile, { recursive: true, force: true });
  }
});

async function seedIsolatedLibraryDb(tmpHome, booksSpec) {
  const pyCode = `
import json, sys
from pathlib import Path
sys.path.insert(0, ${JSON.stringify(path.resolve(PLUGIN_DIR, '..', 'src'))})
from commonplace.config import get_app_paths
from commonplace.storage import Database, LibraryRepository
paths = get_app_paths(sys.argv[1], demo=False)
repo = LibraryRepository(Database(paths.db_file))
for spec in json.loads(sys.argv[2]):
    bid, _ = repo.upsert_book({
        "id": spec["id"],
        "title": spec["title"],
        "title_clean": spec["title"],
        "author": spec.get("author", "测试作者"),
        "external_book_id": spec.get("external_id", spec["id"]),
        "themes": spec.get("themes", []),
    })
    repo.upsert_evidence_batch(bid, [{
        "source_uid": f"u_{bid}",
        "chapter_title": "第一章",
        "quote_text": spec.get("quote", "一条用于验证同步的划线。"),
        "created_at": spec.get("created_at", "2026-05-10T00:00:00+00:00"),
        "fingerprint": f"fp_{bid}",
    }])
`;
  await execFileAsync(VENV_PYTHON, ['-c', pyCode, tmpHome, JSON.stringify(booksSpec)]);
}

async function libraryRows(home, { seed = false, demo = false } = {}) {
  const pyCode = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.resolve(REPO_ROOT, 'src'))})
from commonplace.config import get_app_paths
from commonplace.storage import Database, LibraryRepository
repo = LibraryRepository(Database(get_app_paths(sys.argv[1], demo=sys.argv[3] == 'true').db_file))
if sys.argv[2] == 'true':
    bid = 'lib_b2'
    repo.replace_chapters(bid, [{"title": "第一章"}])
    eid = repo.get_evidence_by_book(bid)[0]["id"]
    repo.add_context_block(book_id=bid, evidence_id=eid, context_level="L2", content_text="虚构语境")
    repo.replace_threads(bid, [{"title": "讨论线索", "evidence_ids": [eid], "prose_markdown": "整理笔记"}])
    sid = repo.create_dialogue_session(bid, [])["id"]
    for role in ("user", "assistant"):
        repo.add_dialogue_turn(session_id=sid, topic_idx=0, role=role, stage="clarify",
                               content="虚构对话" + role, cited_evidence_ids=[eid])
    repo.add_idea_spark(book_id=bid, session_id=sid, content="虚构灵感")
    repo.upsert_cross_link({"source_book_id": "lib_b1", "target_book_id": bid, "rationale": "共同问题"})
tables = ("books", "chapters", "evidence_items", "context_blocks", "synthesis_threads", "dialogue_sessions",
          "dialogue_turns", "idea_sparks", "cross_links", "evidence_fts", "threads_fts")
with repo.db.transaction() as conn:
    print(json.dumps({t: [dict(row) for row in conn.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in tables}))
`;
  const { stdout } = await execFileAsync(VENV_PYTHON, ['-c', pyCode, home, String(seed), String(demo)]);
  return JSON.parse(stdout);
}

function post(routes, action, body) {
  const endpoint = '/api/reading-gallery/' + action;
  return routes.get(endpoint).fetch(new Request('http://localhost' + endpoint, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  }));
}

test('permanent deletion requires a boolean confirmation and the exact local book id', async () => {
  const home = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-delete-'));
  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home });
    const demo = await (await routes.get('/api/reading-gallery/data').fetch(new Request('http://localhost/'))).json();
    assert.equal((await post(routes, 'delete-book', { book_id: demo.data.books[0].id, confirm: true })).status, 403);
    await seedIsolatedLibraryDb(home, [{ id: 'lib_b1', title: '保留书目' }, { id: 'lib_b2', title: '待删除书目' }]);
    const before = await libraryRows(home, { seed: true });
    for (const confirm of [undefined, false, 'false', 'true', 1, null]) {
      const rejected = await post(routes, 'delete-book', { book_id: 'lib_b2', confirm });
      assert.equal(rejected.status, 400);
      assert.match((await rejected.json()).error, /无法恢复/);
    }
    const { stdout } = await execFileAsync(VENV_PYTHON, [
      path.join(PLUGIN_DIR, 'bridge.py'), '--home', home, 'delete-book', '--book-id', 'lib_b2',
    ]);
    assert.equal(JSON.parse(stdout).status, 400);
    assert.equal((await post(routes, 'delete-book', { title: '待删除书目', confirm: true })).status, 400);
    assert.equal((await post(routes, 'delete-book', { book_id: 'missing', title: '待删除书目', confirm: true })).status, 404);
    assert.deepEqual(await libraryRows(home), before);
    const deleted = await post(routes, 'delete-book', { book_id: 'lib_b2', confirm: true });
    assert.equal(deleted.status, 200);
    const { data } = await deleted.json();
    assert.equal(data.deleted_book_id, 'lib_b2');
    const after = await libraryRows(home);
    for (const [table, rows] of Object.entries(before)) {
      const kept = rows.filter((row) => (table === 'books' ? row.id : row.book_id) === 'lib_b1');
      assert.ok(rows.length > kept.length, table);
      assert.deepEqual(after[table], kept, table);
      assert.equal(data.deleted_counts[table], rows.length - kept.length, table);
    }
    const refreshed = await (await routes.get('/api/reading-gallery/data').fetch(new Request('http://localhost/'))).json();
    assert.deepEqual(refreshed.data.books.map((b) => b.id), ['lib_b1']);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(home, { recursive: true, force: true });
  }
});

test('DSH remove-book and restore-book work in both library mode and vault mode', async () => {
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-rm-'));
  const vaultDir = path.join(tmpHome, 'vault_notes');
  await fs.mkdir(vaultDir, { recursive: true });
  const bookAMd = path.join(vaultDir, '塞氏企业.md');
  const bookBMd = path.join(vaultDir, '穷查理宝典.md');
  const bookAContent = `---\ntitle: 塞氏企业\nauthor: 里卡多·塞姆勒\nfinishedAt: 2025-05-01\n主题: [组织管理]\n---\n\n# 塞氏企业\n\n## 全书回顾\n\n财务透明与基层自治。\n`;
  await fs.writeFile(bookAMd, bookAContent, 'utf8');
  await fs.writeFile(
    bookBMd,
    `---\ntitle: 穷查理宝典\nauthor: 彼得·考夫曼\nfinishedAt: 2026-03-10\n主题: [投资思维]\n---\n\n# 穷查理宝典\n\n## 全书回顾\n\n跨学科思维模型。\n`,
    'utf8'
  );

  await seedIsolatedLibraryDb(tmpHome, [
    { id: 'lib_b1', external_id: 'wr_001', title: '保留书目', themes: ['投资思维'] },
    { id: 'lib_b2', external_id: 'wr_002', title: '待移出书目', themes: ['组织管理'] },
  ]);

  const { ctx, routes, tools, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home: tmpHome });
    const getRoute = routes.get('/api/reading-gallery/data');
    const removeRoute = routes.get('/api/reading-gallery/remove-book');
    const restoreRoute = routes.get('/api/reading-gallery/restore-book');
    const folderRoute = routes.get('/api/reading-gallery/folder');
    const tool = tools.get('reading_gallery');

    // Hiding must never modify a book or its dependent rows.
    const before = await libraryRows(tmpHome, { seed: true });
    for (const rows of Object.values(before)) assert.ok(rows.length);
    const initial = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(initial.data.demo_mode, false);
    assert.equal(initial.data.books.length, 2);

    const remResp = await removeRoute.fetch(
      new Request('http://localhost/api/reading-gallery/remove-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ book_id: 'lib_b2' }),
      })
    );
    assert.equal(remResp.status, 200);
    const remBody = await remResp.json();
    assert.equal(remBody.ok, true);
    assert.deepEqual(await libraryRows(tmpHome), before, "Hiding changed the database");
    assert.equal(remBody.data.removed.deleted_from_db, false);
    assert.equal(remBody.data.books.length, 1);
    assert.equal(remBody.data.books[0].id, 'lib_b1');
    assert.ok(remBody.data.ignored_books.external_ids.includes('wr_002'));
    assert.ok(remBody.data.ignored_books.titles.includes('待移出书目'));
    const reload = await (await getRoute.fetch(new Request('http://localhost/?refresh=1'))).json();
    assert.deepEqual(reload.data.books.map((b) => b.id), ['lib_b1']);

    const resResp = await restoreRoute.fetch(
      new Request('http://localhost/api/reading-gallery/restore-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ title: '待移出书目' }),
      })
    );
    assert.equal(resResp.status, 200);
    const resBody = await resResp.json();
    assert.equal(resBody.data.restored_count, 1);
    assert.deepEqual(resBody.data.books, initial.data.books);
    assert.deepEqual(await libraryRows(tmpHome), before);
    assert.deepEqual(resBody.data.ignored_books.external_ids, []);
    assert.deepEqual(resBody.data.ignored_books.titles, []);

    // 2. Vault mode: remove only hides in ignored_books and NEVER deletes the .md file
    const sw = await (
      await folderRoute.fetch(
        new Request('http://localhost/api/reading-gallery/folder', {
          method: 'PUT',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ vault_dir: vaultDir }),
        })
      )
    ).json();
    assert.equal(sw.data.books.length, 2);
    assert.equal((await post(routes, 'delete-book', { book_id: 'lib_b2', confirm: true })).status, 403);
    assert.deepEqual(await libraryRows(tmpHome), before);
    const semco = sw.data.books.find((b) => b.title === '塞氏企业');
    assert.ok(semco);

    const toolRem = await tool.execute({ action: 'remove_book', book_id: semco.id }, {});
    assert.equal(toolRem.source_mode, 'vault');
    assert.equal(toolRem.removed.deleted_from_db, false);
    assert.equal(toolRem.book_count, 1);
    assert.ok(toolRem.ignored_books.titles.includes('塞氏企业'));
    // Original Obsidian markdown file must still exist untouched
    assert.equal(await fs.readFile(bookAMd, 'utf8'), bookAContent);

    const toolRestore = await tool.execute({ action: 'restore_book', title: '塞氏企业' }, {});
    assert.equal(toolRestore.book_count, 2);
    assert.deepEqual(toolRestore.ignored_books.titles, []);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});

test('DSH automatic cache invalidation reloads fresh data on vault and DB changes without ?refresh=1', async () => {
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-cache-'));
  const vaultDir = path.join(tmpHome, 'live_vault');
  await fs.mkdir(vaultDir, { recursive: true });
  await fs.writeFile(
    path.join(vaultDir, '第一本书.md'),
    `---\ntitle: 第一本书\nauthor: 作者一\n---\n\n# 第一本书\n\n## 全书回顾\n\n初始笔记。\n`,
    'utf8'
  );

  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home: tmpHome });
    const getRoute = routes.get('/api/reading-gallery/data');
    const folderRoute = routes.get('/api/reading-gallery/folder');

    // A. Vault mode auto-invalidation without ?refresh=1
    await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: vaultDir }),
      })
    );

    const first = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(first.data.books.length, 1);
    const stamp1 = await computeSourceStamp(tmpHome);

    // Externally add a new .md file to the vault
    const secondMd = path.join(vaultDir, '第二本书.md');
    await fs.writeFile(
      secondMd,
      `---\ntitle: 第二本书\nauthor: 作者二\n---\n\n# 第二本书\n\n## 原文索引\n\n### 第一章\n\n> 这是新增的第一条划线。\n`,
      'utf8'
    );
    const stamp2 = await computeSourceStamp(tmpHome);
    assert.notEqual(stamp1, stamp2);

    // Call GET /data WITHOUT ?refresh=1 -> automatically picks up the new note!
    const second = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(second.data.books.length, 2);
    const b2Before = second.data.books.find((b) => b.title === '第二本书');
    assert.equal(b2Before.highlight_count, 1);

    // Edit the existing .md file to append a second highlight -> auto-invalidates again!
    await fs.appendFile(secondMd, `\n> 这是追加的第二条划线内容。\n`, 'utf8');
    const third = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    const b2After = third.data.books.find((b) => b.title === '第二本书');
    assert.equal(b2After.highlight_count, 2);

    // B. Library mode auto-invalidation when SQLite DB changes externally without ?refresh=1
    await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: '' }),
      })
    );
    await seedIsolatedLibraryDb(tmpHome, [{ id: 'auto_1', title: '数据库首书' }]);
    const dbLoad1 = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(dbLoad1.data.demo_mode, false);
    assert.equal(dbLoad1.data.books.length, 1);

    const dbStamp1 = await computeSourceStamp(tmpHome);
    await seedIsolatedLibraryDb(tmpHome, [{ id: 'auto_2', title: '数据库新增第二书' }]);
    const dbStamp2 = await computeSourceStamp(tmpHome);
    assert.notEqual(dbStamp1, dbStamp2);

    const dbLoad2 = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(dbLoad2.data.books.length, 2);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});

test('Root package.json unifies DSH one-click install and bundled Skill provider', async () => {
  const rootPkg = JSON.parse(await fs.readFile(path.join(REPO_ROOT, 'package.json'), 'utf8'));
  assert.equal(rootPkg.name, 'dsh-reading-gallery');
  assert.equal(rootPkg.main, './dsh-plugin/index.js');
  assert.equal(rootPkg.exports['./client'], './dsh-plugin/client.js');
  assert.equal(rootPkg.dsh.bundle.patch, './dsh-plugin/cordis.patch.yml');
  for (const required of ['SKILL.md', 'references', 'scripts', 'src', 'dsh-plugin/index.js', 'dsh-plugin/client.js', 'dsh-plugin/bridge.py']) {
    assert.ok(rootPkg.files.includes(required), `package.json files missing ${required}`);
  }
  await assert.rejects(() => fs.access(path.join(PLUGIN_DIR, 'package.json')), 'duplicate dsh-plugin/package.json should not exist');

  const parsedFolded = parseSkillMarkdown(
    '---\nname: demo-skill\ndescription: >-\n  第一行说明\n  第二行说明\n---\n\n# 标题\n正文',
    'demo/SKILL.md'
  );
  assert.equal(parsedFolded.name, 'demo-skill');
  assert.equal(parsedFolded.description, '第一行说明 第二行说明');
  assert.ok(parsedFolded.content.startsWith('# 标题'));

  const provider = createReadingSynthesisSkillProvider(REPO_ROOT);
  assert.ok(provider);
  const items = await provider.list();
  assert.equal(items[0].name, 'commonplace');
  assert.equal(items[0].resourceBase.kind, 'directory');
  assert.equal(items[0].resourceBase.path, REPO_ROOT.split(path.sep).join('/'));
});

test('DSH remove-book rejects nonexistent book_id with 404 without blanking shelf, and demo restore recovers all 5 books', async () => {
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-bug-repro-'));
  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home: tmpHome });
    const getRoute = routes.get('/api/reading-gallery/data');
    const removeRoute = routes.get('/api/reading-gallery/remove-book');
    const restoreRoute = routes.get('/api/reading-gallery/restore-book');

    // 1. 复现原 bug：当库中不存在该 book_id（即使前端传入了 title 与 external_id），必须返回 404 且绝不污染 ignored_books 或清空书架
    const missingResp = await removeRoute.fetch(
      new Request('http://localhost/api/reading-gallery/remove-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          book_id: 'stale_book_from_other_db',
          title: '工作、消费主义和新穷人',
          external_id: '41598972',
        }),
      })
    );
    assert.equal(missingResp.status, 404);
    const missingBody = await missingResp.json();
    assert.equal(missingBody.ok, false);

    // 确认不会把书架变成 0 册空状态 + 恢复已移出（1）
    const afterMissing = await (await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'))).json();
    assert.equal(afterMissing.data.books.length, 5);
    assert.equal(afterMissing.data.ignored_books.entries.length, 0);

    // 2. 示例书房中移出 1 册再恢复，必须重新展示全部 5 册
    const firstDemo = afterMissing.data.books[0];
    const beforeDemo = await libraryRows(tmpHome, { demo: true });
    const demoRemResp = await removeRoute.fetch(
      new Request('http://localhost/api/reading-gallery/remove-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ book_id: firstDemo.id, title: firstDemo.title }),
      })
    );
    assert.equal(demoRemResp.status, 200);
    const demoRemBody = await demoRemResp.json();
    assert.equal(demoRemBody.data.books.length, 4);
    assert.equal(demoRemBody.data.removed.deleted_from_db, false);
    assert.equal(demoRemBody.data.ignored_books.entries.length, 1);

    // 示例书房隐藏记录保存在 demo/config.json，绝不污染正式主目录 config.json
    const mainCfgPath = path.join(tmpHome, 'config.json');
    const mainCfgExists = await fs.access(mainCfgPath).then(() => true, () => false);
    if (mainCfgExists) {
      const mainCfg = JSON.parse(await fs.readFile(mainCfgPath, 'utf8'));
      assert.deepEqual(mainCfg.ignored_books?.entries || [], []);
    }

    const demoRestoreResp = await restoreRoute.fetch(
      new Request('http://localhost/api/reading-gallery/restore-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ all: true }),
      })
    );
    assert.equal(demoRestoreResp.status, 200);
    const demoRestoreBody = await demoRestoreResp.json();
    assert.equal(demoRestoreBody.data.books.length, 5);
    assert.deepEqual(await libraryRows(tmpHome, { demo: true }), beforeDemo);
    assert.equal(demoRestoreBody.data.ignored_books.entries.length, 0);

    // 3. 通过工具仅按 title 预写忽略规则（无 book_id）时，不应把示例书房变成 0 册空书架
    const preIgnore = await routes.get('/api/reading-gallery/remove-book').fetch(
      new Request('http://localhost/api/reading-gallery/remove-book', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ title: '未来不想同步的书' }),
      })
    );
    assert.equal(preIgnore.status, 200);
    const preIgnoreBody = await preIgnore.json();
    assert.equal(preIgnoreBody.data.demo_mode, true);
    assert.equal(preIgnoreBody.data.books.length, 5);
    assert.equal(preIgnoreBody.data.removed.source_mode, 'ignore_rule');
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});

test('resolveHomeDir ignores cache-only .commonplace when .reading-synthesis has initialized files', async () => {
  const fakeHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-home-'));
  const prevC = process.env.COMMONPLACE_HOME;
  const prevR = process.env.READING_SYNTHESIS_HOME;
  delete process.env.COMMONPLACE_HOME;
  delete process.env.READING_SYNTHESIS_HOME;
  try {
    const legacy = path.join(fakeHome, '.reading-synthesis');
    const primary = path.join(fakeHome, '.commonplace');
    await fs.mkdir(legacy, { recursive: true });
    await fs.writeFile(path.join(legacy, 'library.db'), 'fake-db', 'utf8');

    // 仅存在 .commonplace/cache/... 时仍应解析为 .reading-synthesis
    await fs.mkdir(path.join(primary, 'cache', '41598972'), { recursive: true });
    await fs.writeFile(path.join(primary, 'cache', '41598972', 'context.md'), '# cache\n', 'utf8');
    assert.equal(resolveHomeDir('', { homeBase: fakeHome }), path.resolve(legacy));

    // 当 .commonplace 拥有正式初始化文件后，切换至 .commonplace
    await fs.writeFile(path.join(primary, 'library.db'), 'migrated-db', 'utf8');
    assert.equal(resolveHomeDir('', { homeBase: fakeHome }), path.resolve(primary));
  } finally {
    if (prevC !== undefined) process.env.COMMONPLACE_HOME = prevC;
    if (prevR !== undefined) process.env.READING_SYNTHESIS_HOME = prevR;
    await fs.rm(fakeHome, { recursive: true, force: true });
  }
});

test('restoring a partial demo library never reseeds it', async () => {
  const home = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-partial-'));
  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home });
    await routes.get('/api/reading-gallery/data').fetch(new Request('http://localhost/'));
    await execFileAsync(VENV_PYTHON, ['-c', `
import sqlite3, sys
with sqlite3.connect(sys.argv[1]) as conn:
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("DELETE FROM books WHERE id = (SELECT id FROM books LIMIT 1)")
`, path.join(home, 'demo', 'library.db')]);
    const before = await libraryRows(home, { demo: true });
    const book_id = before.books[0].id;
    assert.equal((await post(routes, 'remove-book', { book_id })).status, 200);
    const restored = await post(routes, 'restore-book', { book_id });
    assert.equal(restored.status, 200);
    assert.equal((await restored.json()).data.books.length, 4);
    assert.deepEqual(await libraryRows(home, { demo: true }), before);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(home, { recursive: true, force: true });
  }
});

test('set-folder unifies obsidian_notes_dir, reports legacy nested and previous dir differences without moving files', async () => {
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-notes-dir-'));
  const dirEmpty = path.join(tmpHome, 'clean_notes');
  const dirWithNested = path.join(tmpHome, 'nested_notes');
  const nestedReadDir = path.join(dirWithNested, '阅读');
  const dirNext = path.join(tmpHome, 'next_notes');
  await fs.mkdir(dirEmpty, { recursive: true });
  await fs.mkdir(nestedReadDir, { recursive: true });
  await fs.mkdir(dirNext, { recursive: true });

  const nestedNotePath = path.join(nestedReadDir, '旧目录书目.md');
  const nestedNoteContent = '---\n书名: 旧目录书目\n---\n\n# 旧目录书目\n\n## 全书回顾\n\n保留在旧嵌套目录中。\n';
  await fs.writeFile(nestedNotePath, nestedNoteContent, 'utf8');

  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home: tmpHome });
    const folderRoute = routes.get('/api/reading-gallery/folder');
    const getRoute = routes.get('/api/reading-gallery/data');

    // 1. 设定空目录：同步写入 obsidian_notes_dir、obsidian_vault，并将 obsidian_folder 置空
    const respEmpty = await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: dirEmpty }),
      })
    );
    assert.equal(respEmpty.status, 200);
    const bodyEmpty = await respEmpty.json();
    const resolvedEmpty = await fs.realpath(dirEmpty);
    assert.equal(bodyEmpty.data.notes_dir, resolvedEmpty);
    assert.deepEqual(bodyEmpty.data.legacy_dirs, []);
    assert.deepEqual(bodyEmpty.data.directory_warnings, []);

    const cfgAfterEmpty = JSON.parse(await fs.readFile(path.join(tmpHome, 'config.json'), 'utf8'));
    assert.equal(cfgAfterEmpty.exporters.obsidian_notes_dir, resolvedEmpty);
    assert.equal(cfgAfterEmpty.exporters.obsidian_vault, resolvedEmpty);
    assert.equal(cfgAfterEmpty.exporters.obsidian_folder, '');

    // 2. 设定存在旧嵌套 <dir>/阅读 笔记的目录：返回 legacy_nested_dir 且绝不移动原文件
    const respNested = await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: dirWithNested }),
      })
    );
    assert.equal(respNested.status, 200);
    const bodyNested = await respNested.json();
    const resolvedWithNested = await fs.realpath(dirWithNested);
    const resolvedNestedRead = await fs.realpath(nestedReadDir);
    assert.equal(bodyNested.data.notes_dir, resolvedWithNested);
    const legacyEntry = bodyNested.data.legacy_dirs.find((d) => d.kind === 'legacy_nested_dir');
    assert.ok(legacyEntry, 'expected legacy_nested_dir entry');
    assert.equal(legacyEntry.path, resolvedNestedRead);
    assert.equal(legacyEntry.note_count, 1);
    assert.ok(legacyEntry.note_files.includes('旧目录书目.md'));
    assert.ok(bodyNested.data.directory_warnings.length >= 1);
    // 确认旧嵌套目录里的原文件未被移动
    assert.equal(await fs.readFile(nestedNotePath, 'utf8'), nestedNoteContent);
    await assert.rejects(() => fs.access(path.join(dirWithNested, '旧目录书目.md')));

    // 3. 在当前目录写入一本笔记，再切换到新目录 dirNext：检测到 previous_notes_dir 差异且原文件未移动
    const prevBookPath = path.join(dirWithNested, '原目录书目.md');
    const prevBookContent = '---\n书名: 原目录书目\n---\n\n# 原目录书目\n';
    await fs.writeFile(prevBookPath, prevBookContent, 'utf8');

    const respNext = await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: dirNext }),
      })
    );
    assert.equal(respNext.status, 200);
    const bodyNext = await respNext.json();
    const resolvedNext = await fs.realpath(dirNext);
    assert.equal(bodyNext.data.notes_dir, resolvedNext);
    const prevEntry = bodyNext.data.legacy_dirs.find((d) => d.kind === 'previous_notes_dir');
    assert.ok(prevEntry, 'expected previous_notes_dir entry');
    assert.equal(prevEntry.path, resolvedWithNested);
    assert.ok(prevEntry.note_files.includes('原目录书目.md'));
    assert.ok(bodyNext.data.directory_warnings.some((w) => w.includes('原笔记目录')));
    assert.equal(await fs.readFile(prevBookPath, 'utf8'), prevBookContent);
    await assert.rejects(() => fs.access(path.join(dirNext, '原目录书目.md')));

    // 4. 仅配置 obsidian_notes_dir（清空 obsidian_vault）时，GET /data 与 computeSourceStamp 仍准确生效
    const onlyNotesCfg = JSON.parse(await fs.readFile(path.join(tmpHome, 'config.json'), 'utf8'));
    onlyNotesCfg.exporters.obsidian_vault = '';
    onlyNotesCfg.exporters.obsidian_notes_dir = resolvedWithNested;
    await fs.writeFile(path.join(tmpHome, 'config.json'), JSON.stringify(onlyNotesCfg, null, 2), 'utf8');
    const onlyNotesResp = await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'));
    assert.equal(onlyNotesResp.status, 200);
    const onlyNotesBody = await onlyNotesResp.json();
    assert.equal(onlyNotesBody.data.notes_dir, resolvedWithNested);
    assert.ok(onlyNotesBody.data.books.some((b) => b.title === '原目录书目'));

    // 5. 清空目录切回默认书库：恢复 obsidian_folder="阅读"
    const respClear = await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: '' }),
      })
    );
    assert.equal(respClear.status, 200);
    const bodyClear = await respClear.json();
    assert.equal(bodyClear.data.notes_dir, '');
    const cfgAfterClear = JSON.parse(await fs.readFile(path.join(tmpHome, 'config.json'), 'utf8'));
    assert.equal(cfgAfterClear.exporters.obsidian_notes_dir, '');
    assert.equal(cfgAfterClear.exporters.obsidian_vault, '');
    assert.equal(cfgAfterClear.exporters.obsidian_folder, '阅读');
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});

function makeValidPngBuffer(r, g, b) {
  // 最小合法 1x1 PNG（含 IHDR / IDAT / IEND 合法结构与校验）
  const raw = Buffer.from([0x00, r, g, b]);
  // 预构造标准未压缩 zlib 块：78 01 01 04 00 fb ff + raw(4B) + adler32(4B)
  let s1 = 1;
  let s2 = 0;
  for (const byte of raw) {
    s1 = (s1 + byte) % 65521;
    s2 = (s2 + s1) % 65521;
  }
  const adler = Buffer.alloc(4);
  adler.writeUInt32BE(((s2 << 16) | s1) >>> 0, 0);
  const idatData = Buffer.concat([
    Buffer.from([0x78, 0x01, 0x01, 0x04, 0x00, 0xfb, 0xff]),
    raw,
    adler,
  ]);

  const crcTable = new Uint32Array(256);
  for (let n = 0; n < 256; n += 1) {
    let c = n;
    for (let k = 0; k < 8; k += 1) {
      c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    }
    crcTable[n] = c >>> 0;
  }
  const makeChunk = (typeStr, data) => {
    const type = Buffer.from(typeStr, 'ascii');
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length, 0);
    let crc = 0xffffffff;
    for (const byte of Buffer.concat([type, data])) {
      crc = crcTable[(crc ^ byte) & 0xff] ^ (crc >>> 8);
    }
    const crcBuf = Buffer.alloc(4);
    crcBuf.writeUInt32BE((crc ^ 0xffffffff) >>> 0, 0);
    return Buffer.concat([len, type, data, crcBuf]);
  };

  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(1, 0);
  ihdr.writeUInt32BE(1, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 2; // RGB
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    makeChunk('IHDR', ihdr),
    makeChunk('IDAT', idatData),
    makeChunk('IEND', Buffer.alloc(0)),
  ]);
}

test('computeSourceStamp detects cover image replacement without modifying markdown or db files', async () => {
  const tmpHome = await fs.mkdtemp(path.join(os.tmpdir(), 'dsh-rg-cover-stamp-'));
  const vaultDir = path.join(tmpHome, 'vault_cover_watch');
  const coversDir = path.join(vaultDir, 'covers');
  await fs.mkdir(coversDir, { recursive: true });

  const mdPath = path.join(vaultDir, '封面刷新测试书.md');
  await fs.writeFile(
    mdPath,
    '---\ntitle: 封面刷新测试书\nauthor: 测试作者\n---\n\n# 封面刷新测试书\n\n## 全书回顾\n\n用于验证替换封面自动刷新缓存。\n',
    'utf8'
  );
  const coverPath = path.join(coversDir, '封面刷新测试书.png');
  const pngA = makeValidPngBuffer(28, 74, 122);
  const pngB = makeValidPngBuffer(178, 44, 54);
  await fs.writeFile(coverPath, pngA);

  const { ctx, routes, cleanups } = createMockCordisCtx();
  try {
    await apply(ctx, { home: tmpHome });
    const folderRoute = routes.get('/api/reading-gallery/folder');
    const getRoute = routes.get('/api/reading-gallery/data');

    const sw = await folderRoute.fetch(
      new Request('http://localhost/api/reading-gallery/folder', {
        method: 'PUT',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ vault_dir: vaultDir }),
      })
    );
    assert.equal(sw.status, 200);

    const firstResp = await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'));
    assert.equal(firstResp.status, 200);
    const firstBody = await firstResp.json();
    const coverBefore = firstBody.data.books[0].cover;
    assert.equal(coverBefore, `data:image/png;base64,${pngA.toString('base64')}`);

    const stampBefore = await computeSourceStamp(tmpHome);

    // 仅替换封面图片（不改动 .md 或 .db），并推进 mtime 确保指纹感知变更
    await fs.writeFile(coverPath, pngB);
    const future = new Date(Date.now() + 5000);
    await fs.utimes(coverPath, future, future);

    const stampAfter = await computeSourceStamp(tmpHome);
    assert.notEqual(stampAfter, stampBefore, 'replacing cover image must change computeSourceStamp');

    // 不带 ?refresh=1 再次请求，插件应自动失效缓存并返回新封面
    const secondResp = await getRoute.fetch(new Request('http://localhost/api/reading-gallery/data'));
    assert.equal(secondResp.status, 200);
    const secondBody = await secondResp.json();
    const coverAfter = secondBody.data.books[0].cover;
    assert.equal(coverAfter, `data:image/png;base64,${pngB.toString('base64')}`);
    assert.notEqual(coverAfter, coverBefore);

    // 同步验证本地书库封面缓存目录变更也会刷新指纹
    const cacheCoversDir = path.join(tmpHome, 'cache', 'covers');
    await fs.mkdir(cacheCoversDir, { recursive: true });
    const stampBeforeCacheCover = await computeSourceStamp(tmpHome);
    const cachedCover = path.join(cacheCoversDir, 'custom_book_cover.png');
    await fs.writeFile(cachedCover, pngA);
    const stampAfterCacheCover = await computeSourceStamp(tmpHome);
    assert.notEqual(stampAfterCacheCover, stampBeforeCacheCover);
  } finally {
    for (const dispose of cleanups) dispose();
    await fs.rm(tmpHome, { recursive: true, force: true });
  }
});
