import React, { useEffect, useState } from "react";
import type { GalleryIgnoredEntry, GalleryLegacyDir } from "../api/client";

interface FolderModalProps {
  open: boolean;
  currentVaultDir: string;
  currentNotesDir?: string;
  legacyDirs?: GalleryLegacyDir[];
  directoryWarnings?: string[];
  sourceMode: "vault" | "library";
  demoMode: boolean;
  saving: boolean;
  errorText: string;
  ignoredEntries: GalleryIgnoredEntry[];
  restoringKey: string;
  onClose: () => void;
  onSave: (vaultDir: string) => Promise<void>;
  onRestoreEntry: (entry: GalleryIgnoredEntry) => Promise<void>;
  onRestoreAllIgnored: () => Promise<void>;
}

function getLegacyDirKindLabel(kind: string): string {
  if (kind === "legacy_nested_dir") return "旧嵌套目录";
  if (kind === "previous_notes_dir") return "原笔记目录";
  return "相关目录";
}

export function FolderModal({
  open,
  currentVaultDir,
  currentNotesDir = "",
  legacyDirs = [],
  directoryWarnings = [],
  sourceMode,
  demoMode,
  saving,
  errorText,
  ignoredEntries,
  restoringKey,
  onClose,
  onSave,
  onRestoreEntry,
  onRestoreAllIgnored,
}: FolderModalProps) {
  const effectiveNotesDir = (currentNotesDir || currentVaultDir || "").trim();
  const [inputPath, setInputPath] = useState(effectiveNotesDir);

  useEffect(() => {
    if (open) {
      setInputPath(effectiveNotesDir);
    }
  }, [open, effectiveNotesDir]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !saving) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, saving, onClose]);

  if (!open) return null;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    await onSave(inputPath.trim());
  };

  const handleReset = async () => {
    setInputPath("");
    await onSave("");
  };

  const isVault = sourceMode === "vault";
  const isBusy = saving || Boolean(restoringKey);
  const validLegacyDirs = Array.isArray(legacyDirs)
    ? legacyDirs.filter((item) => item && typeof item.path === "string" && item.path.trim())
    : [];
  const coveredMessages = new Set(validLegacyDirs.map((item) => String(item.message || "").trim()).filter(Boolean));
  const extraWarnings = Array.isArray(directoryWarnings)
    ? directoryWarnings
        .map((w) => String(w || "").trim())
        .filter((w) => Boolean(w) && !coveredMessages.has(w))
    : [];
  const hasDirNotice = validLegacyDirs.length > 0 || extraWarnings.length > 0;

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget && !isBusy) {
          onClose();
        }
      }}
    >
      <div
        className="modal-sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="folderModalTitle"
      >
        <div className="modal-header">
          <div>
            <h2 className="modal-title" id="folderModalTitle">
              书库设置
            </h2>
            <p className="modal-desc">
              配置本地阅读笔记文件夹，或恢复已隐藏的书目。
            </p>
          </div>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            disabled={isBusy}
            aria-label="关闭弹窗"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M18 6L6 18M6 6l12 12" strokeLinecap="round" />
            </svg>
          </button>
        </div>

        <div className="modal-scroll">
          <form className="modal-body" onSubmit={handleSubmit}>
            <label className="field-label" htmlFor="vaultDirInput">
              阅读笔记文件夹路径
            </label>
            <textarea
              id="vaultDirInput"
              className="folder-textarea"
              rows={2}
              value={inputPath}
              onChange={(e) => setInputPath(e.target.value)}
              placeholder="例如：/Users/用户名/Documents/Obsidian/阅读"
              disabled={saving}
              spellCheck={false}
            />
            <div className="field-hint">
              所选目录即最终笔记目录，导出与读取均直接使用此目录，不再额外嵌套一层“阅读”子目录。支持单书 Markdown 笔记、<code>主题阅读/</code>（兼容 <code>主题对读/</code>，含 <code>## 思想脉络</code>）与 <code>思辨书单.md</code>。
            </div>

            {hasDirNotice ? (
              <div className="dir-notice" role="status" aria-live="polite">
                <div className="dir-notice-title">目录差异提示</div>
                {effectiveNotesDir ? (
                  <div className="dir-notice-current">
                    当前生效目录：<code>{effectiveNotesDir}</code>
                  </div>
                ) : null}
                <ul className="dir-notice-list">
                  {validLegacyDirs.map((item) => {
                    const files = Array.isArray(item.note_files)
                      ? item.note_files.map((f) => String(f || "").trim()).filter(Boolean)
                      : [];
                    const count = typeof item.note_count === "number" && item.note_count > 0
                      ? item.note_count
                      : files.length;
                    const sampleFiles = files.slice(0, 5);
                    return (
                      <li key={item.path} className="dir-notice-item">
                        <div className="dir-notice-item-head">
                          <span className="dir-notice-tag">{getLegacyDirKindLabel(item.kind)}</span>
                          <span className="dir-notice-count tabular">{count} 个笔记文件</span>
                        </div>
                        <div className="dir-notice-path">
                          <code>{item.path}</code>
                        </div>
                        {sampleFiles.length > 0 ? (
                          <div className="dir-notice-files">
                            示例文件：{sampleFiles.join("、")}
                            {count > sampleFiles.length ? ` 等共 ${count} 个文件` : ""}
                          </div>
                        ) : null}
                      </li>
                    );
                  })}
                  {extraWarnings.map((warning, idx) => (
                    <li key={`warn-${idx}`} className="dir-notice-item">
                      <p className="dir-notice-warn-text">{warning}</p>
                    </li>
                  ))}
                </ul>
                <p className="dir-notice-foot">
                  系统未自动移动这些文件，可按需手动核对整理。
                </p>
              </div>
            ) : null}

            {errorText ? (
              <div className="modal-error" role="alert">
                {errorText}
              </div>
            ) : null}

            <div className="modal-actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={handleReset}
                disabled={saving || !effectiveNotesDir}
              >
                {demoMode ? "切换回示例书房" : "切换回默认书库"}
              </button>
              <div className="modal-actions-right">
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={onClose}
                  disabled={isBusy}
                >
                  {hasDirNotice ? "关闭" : "取消"}
                </button>
                <button type="submit" className="btn-primary" disabled={saving}>
                  {saving ? "读取中..." : "保存并读取"}
                </button>
              </div>
            </div>
          </form>

          {ignoredEntries.length > 0 ? (
            <section className="modal-ignored-section" aria-label="已隐藏书目管理">
              <div className="modal-ignored-head">
                <div className="modal-ignored-title">
                  <span>已隐藏书目</span>
                  <span className="modal-ignored-count tabular">{ignoredEntries.length}</span>
                </div>
                {ignoredEntries.length > 1 ? (
                  <button
                    type="button"
                    className="modal-ignored-all-btn"
                    disabled={Boolean(restoringKey)}
                    onClick={() => void onRestoreAllIgnored()}
                  >
                    {restoringKey === "__all__"
                      ? "处理中..."
                      : "全部恢复"}
                  </button>
                ) : null}
              </div>
              <p className="modal-ignored-hint">
                {isVault
                  ? "隐藏书目不会改动本地笔记文件。恢复后，书架会重新显示原有笔记。"
                  : demoMode
                    ? "恢复显示会保留示例书房的现有内容。"
                    : "隐藏期间会暂停同步该书。恢复后，书架会重新显示书库中保留的划线、对话和笔记。"}
              </p>
              <ul className="modal-ignored-list">
                {ignoredEntries.map((entry) => {
                  const rowKey = entry.external_id || entry.book_id || entry.title;
                  const rowBusy = restoringKey === rowKey || restoringKey === "__all__";
                  return (
                    <li key={rowKey} className="modal-ignored-item">
                      <div className="modal-ignored-meta">
                        <span className="modal-ignored-book">《{entry.title || entry.external_id || entry.book_id}》</span>
                        {entry.author ? (
                          <span className="modal-ignored-author">{entry.author}</span>
                        ) : null}
                      </div>
                      <button
                        type="button"
                        className="modal-ignored-restore"
                        disabled={Boolean(restoringKey)}
                        onClick={() => void onRestoreEntry(entry)}
                      >
                        {rowBusy ? "处理中..." : "恢复显示"}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </section>
          ) : null}
        </div>

        <div className="modal-footer">
          <span className="modal-footer-note">
            需要在离线环境或桌面预览工具中打开？
          </span>
          <a
            className="ext-link"
            href="/api/v1/gallery/standalone.html"
            target="_blank"
            rel="noopener noreferrer"
          >
            打开单文件离线网页 ↗
          </a>
        </div>
      </div>
    </div>
  );
}
