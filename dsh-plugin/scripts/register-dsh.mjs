#!/usr/bin/env node
import { existsSync, realpathSync } from 'node:fs';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { randomUUID } from 'node:crypto';

/**
 * DeepSeek Harness 桌面端插件安全注册脚本（支持 --check / --apply / --upgrade / --uninstall）。
 * 自动维护 ~/.dsh/profiles/desktop/package.json 依赖声明、bundles 列表与 node_modules 软链。
 */

const ROOT = path.resolve(import.meta.dirname, '..', '..');
const PLUGIN_NAME = 'dsh-reading-gallery';
const DESIRED_DEP = `link:${ROOT}`;

async function inspect(profileDir) {
  const manifest = path.join(profileDir, 'package.json');
  const original = await fs.readFile(manifest, 'utf8');
  const pkg = JSON.parse(original);
  const bundles = pkg.dsh?.profile?.bundles ?? [];
  const linkPath = path.join(profileDir, 'node_modules', PLUGIN_NAME);
  const stat = await fs.lstat(linkPath).catch((e) => {
    if (e.code !== 'ENOENT') throw e;
    return null;
  });
  const isSymlink = Boolean(stat?.isSymbolicLink());
  const symlinkTarget = isSymlink
    ? path.resolve(path.dirname(linkPath), await fs.readlink(linkPath))
    : null;
  const occupiedByOther = Boolean(stat && (!isSymlink || symlinkTarget !== ROOT));
  const dep = pkg.dependencies?.[PLUGIN_NAME];
  return {
    manifest,
    pkg,
    bundles,
    linkPath,
    exists: Boolean(stat),
    isSymlink,
    symlinkTarget,
    occupiedByOther,
    declared: dep === DESIRED_DEP,
    existingDep: dep || null,
    listed: bundles.filter((x) => x === PLUGIN_NAME).length,
  };
}

export async function registerPlugin(mode, profileDir) {
  const profile = await fs.realpath(profileDir);
  if (!['--check', '--apply', '--upgrade', '--uninstall'].includes(mode)) {
    throw new Error('请选择 --check、--apply、--upgrade 或 --uninstall');
  }
  const pkg = JSON.parse(await fs.readFile(path.join(ROOT, 'package.json'), 'utf8'));
  if (pkg.name !== PLUGIN_NAME) throw new Error('插件标识不匹配');

  for (const requiredFile of [
    'SKILL.md',
    'dsh-plugin/index.js',
    'dsh-plugin/client.js',
    'dsh-plugin/bridge.py',
    'dsh-plugin/icon.svg',
    'dsh-plugin/cordis.patch.yml',
    'dsh-plugin/locale/zh.json',
    'dsh-plugin/locale/en.json',
  ]) {
    await fs.access(path.join(ROOT, requiredFile));
  }

  const state = await inspect(profile);
  if (mode === '--check') {
    const status =
      state.declared && state.listed === 1 && !state.occupiedByOther && state.exists
        ? '已注册'
        : state.occupiedByOther
          ? '检测到旧目录占用（可使用 --upgrade 自动备份并升级）'
          : '可注册';
    return {
      profile,
      plugin: PLUGIN_NAME,
      version: pkg.version,
      dependency: state.declared,
      existingDep: state.existingDep,
      bundleCount: state.listed,
      symlinkMatched: state.exists && !state.occupiedByOther,
      occupiedByOther: state.occupiedByOther,
      status,
      readOnly: true,
    };
  }

  if (mode === '--apply' && state.occupiedByOther) {
    throw new Error('同名插件目录已被占用，请改用 --upgrade 自动备份后替换');
  }

  const lockFile = path.join(profile, '.reading-gallery-register.lock');
  const handle = await fs.open(lockFile, 'wx');
  try {
    const cur = await inspect(profile);
    let backupPath = null;
    if (mode === '--upgrade' && cur.occupiedByOther) {
      backupPath = `${cur.linkPath}.backup-${Date.now()}`;
      await fs.rename(cur.linkPath, backupPath);
    }

    const install = mode === '--apply' || mode === '--upgrade';
    if (install) {
      (cur.pkg.dependencies ??= {})[PLUGIN_NAME] = DESIRED_DEP;
      ((cur.pkg.dsh ??= {}).profile ??= {}).bundles = [
        ...cur.bundles.filter((x) => x !== PLUGIN_NAME),
        PLUGIN_NAME,
      ];
      await fs.mkdir(path.dirname(cur.linkPath), { recursive: true });
      if (cur.occupiedByOther || !cur.exists) {
        await fs.symlink(
          process.platform === 'win32'
            ? ROOT
            : path.relative(path.dirname(cur.linkPath), ROOT),
          cur.linkPath,
          process.platform === 'win32' ? 'junction' : 'dir'
        );
      }
    } else {
      if (cur.pkg.dependencies) delete cur.pkg.dependencies[PLUGIN_NAME];
      if (cur.pkg.dsh?.profile?.bundles) {
        cur.pkg.dsh.profile.bundles = cur.bundles.filter((x) => x !== PLUGIN_NAME);
      }
      if (cur.isSymlink) await fs.unlink(cur.linkPath);
    }

    const tmp = `${cur.manifest}.${randomUUID()}.tmp`;
    await fs.writeFile(tmp, JSON.stringify(cur.pkg, null, 2) + '\n');
    await fs.rename(tmp, cur.manifest);

    return {
      profile,
      plugin: PLUGIN_NAME,
      mode,
      backupPath,
      changed: true,
    };
  } finally {
    await handle.close();
    await fs.unlink(lockFile).catch(() => {});
  }
}

if (
  process.argv[1] &&
  existsSync(process.argv[1]) &&
  import.meta.filename === realpathSync(process.argv[1])
) {
  const [, , mode = '--check', ...rest] = process.argv;
  const profileFlagIdx = rest.indexOf('--profile');
  const profileDir =
    profileFlagIdx >= 0 && rest[profileFlagIdx + 1]
      ? path.resolve(rest[profileFlagIdx + 1])
      : path.join(os.homedir(), '.dsh', 'profiles', 'desktop');
  try {
    console.log(JSON.stringify(await registerPlugin(mode, profileDir), null, 2));
  } catch (err) {
    process.stderr.write(`${err.message}\n`);
    process.exitCode = 1;
  }
}
