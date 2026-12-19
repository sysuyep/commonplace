import React, { useEffect, useState } from "react";
import type { GalleryIgnoredEntry } from "../api/client";

interface FolderModalProps {
  open: boolean;
  currentVaultDir: string;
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

export function FolderModal({
  open,
  currentVaultDir,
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
  const [inputPath, setInputPath] = useState(currentVaultDir);

  useEffect(() => {
    if (open) {
      setInputPath(currentVaultDir);
    }
  }, [open, currentVaultDir]);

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
  const canRestoreImmediately = isVault || Boolean(demoMode);
  const isBusy = saving || Boolean(restoringKey);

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
              配置本地阅读笔记文件夹，或管理已从书架移出的书目。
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
              支持单书 Markdown 笔记、<code>主题阅读/</code>（兼容 <code>主题对读/</code>，含 <code>## 思想脉络</code>）与 <code>思辨书单.md</code>。
            </div>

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
                disabled={saving || !currentVaultDir}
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
                  取消
                </button>
                <button type="submit" className="btn-primary" disabled={saving}>
                  {saving ? "读取中..." : "保存并读取"}
                </button>
              </div>
            </div>
          </form>

          {ignoredEntries.length > 0 ? (
            <section className="modal-ignored-section" aria-label={canRestoreImmediately ? "已隐藏书目管理" : "已移出书目管理"}>
              <div className="modal-ignored-head">
                <div className="modal-ignored-title">
                  <span>{canRestoreImmediately ? "已隐藏书目" : "已移出书目"}</span>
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
                      : canRestoreImmediately
                        ? "全部恢复"
                        : "全部解除忽略"}
                  </button>
                ) : null}
              </div>
              <p className="modal-ignored-hint">
                {isVault
                  ? "隐藏仅影响书架展示，不改动本地笔记文件；恢复后立即重新显示。"
                  : demoMode
                    ? "隐藏仅影响示例书房展示；恢复后立即重新显示。"
                    : "移出后的书目在后续同步时不会自动重新导入；解除忽略后，下次同步可重新导入。"}
              </p>
              <ul className="modal-ignored-list">
                {ignoredEntries.map((entry) => {
                  const rowKey = entry.external_id || entry.book_id || entry.title;
                  const rowBusy = restoringKey === rowKey || restoringKey === "__all__";
                  return (
                    <li key={rowKey} className="modal-ignored-item">
                      <div className="modal-ignored-meta">
                        <span className="modal-ignored-book">《{entry.title}》</span>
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
                        {rowBusy ? "处理中..." : canRestoreImmediately ? "恢复显示" : "解除忽略"}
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
