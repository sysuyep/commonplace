import React, { useEffect, useRef, useState } from "react";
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

function getLegacyDirCount(item: GalleryLegacyDir): number {
  const files = Array.isArray(item.note_files)
    ? item.note_files.map((f) => String(f || "").trim()).filter(Boolean)
    : [];
  return typeof item.note_count === "number" && item.note_count > 0
    ? item.note_count
    : files.length;
}

function buildDirNoticeSummary(
  validLegacyDirs: GalleryLegacyDir[],
  extraWarnings: string[]
): string {
  if (validLegacyDirs.length === 1) {
    const first = validLegacyDirs[0];
    const label = getLegacyDirKindLabel(first.kind);
    const count = getLegacyDirCount(first);
    return count > 0
      ? `${label}含 ${count} 份笔记（未移动）`
      : `${label}存在笔记差异（未移动）`;
  }
  if (validLegacyDirs.length > 1) {
    const totalCount = validLegacyDirs.reduce(
      (sum, item) => sum + getLegacyDirCount(item),
      0
    );
    return totalCount > 0
      ? `发现 ${validLegacyDirs.length} 处旧目录共 ${totalCount} 份笔记（未移动）`
      : `发现 ${validLegacyDirs.length} 处目录差异（未移动）`;
  }
  if (extraWarnings.length === 1) {
    return extraWarnings[0];
  }
  return `目录差异提示（${extraWarnings.length} 条）`;
}

export function FolderModal({
  open,
  currentVaultDir,
  currentNotesDir = "",
  legacyDirs = [],
  directoryWarnings = [],
  sourceMode,
  demoMode: _demoMode,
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
  const [scrolled, setScrolled] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setInputPath(effectiveNotesDir);
      setScrolled(false);
    }
  }, [open, effectiveNotesDir]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !saving && !restoringKey) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, saving, restoringKey, onClose]);

  if (!open) return null;

  const isVault = sourceMode === "vault";
  const isBusy = saving || Boolean(restoringKey);
  const canResetDefault = isVault && Boolean(effectiveNotesDir);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (isBusy) return;
    await onSave(inputPath.trim());
  };

  const handleReset = async () => {
    if (isBusy || !canResetDefault) return;
    setInputPath("");
    await onSave("");
  };

  const handleClearInput = () => {
    if (isBusy) return;
    setInputPath("");
    inputRef.current?.focus();
  };

  const validLegacyDirs = Array.isArray(legacyDirs)
    ? legacyDirs.filter((item) => item && typeof item.path === "string" && item.path.trim())
    : [];
  const coveredMessages = new Set(
    validLegacyDirs.map((item) => String(item.message || "").trim()).filter(Boolean)
  );
  const extraWarnings = Array.isArray(directoryWarnings)
    ? directoryWarnings
        .map((w) => String(w || "").trim())
        .filter((w) => Boolean(w) && !coveredMessages.has(w))
    : [];
  const hasDirNotice = validLegacyDirs.length > 0 || extraWarnings.length > 0;
  const noticeSummaryText = hasDirNotice
    ? buildDirNoticeSummary(validLegacyDirs, extraWarnings)
    : "";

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
        <div className={`modal-header${scrolled ? " is-scrolled" : ""}`}>
          <h2 className="modal-title" id="folderModalTitle">
            书库设置
          </h2>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            disabled={isBusy}
            aria-label="关闭弹窗"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M4 4l8 8M12 4l-8 8" />
            </svg>
          </button>
        </div>

        <form className="modal-form" onSubmit={handleSubmit}>
          <div
            className="modal-scroll"
            onScroll={(e) => setScrolled(e.currentTarget.scrollTop > 4)}
          >
            <div className="modal-section">
              <div className="field-head">
                <label className="field-label" htmlFor="vaultDirInput">
                  阅读笔记文件夹
                </label>
              </div>
              <div className="folder-input-wrap">
                <input
                  ref={inputRef}
                  id="vaultDirInput"
                  type="text"
                  className="folder-path-input"
                  value={inputPath}
                  onChange={(e) => setInputPath(e.target.value)}
                  placeholder="输入笔记文件夹路径，例如 /Users/用户名/Obsidian/阅读"
                  disabled={saving}
                  spellCheck={false}
                  autoComplete="off"
                />
                {inputPath && !isBusy ? (
                  <button
                    type="button"
                    className="folder-input-clear"
                    onClick={handleClearInput}
                    aria-label="清空路径"
                    title="清空路径"
                  >
                    <svg
                      width="13"
                      height="13"
                      viewBox="0 0 16 16"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.8"
                      strokeLinecap="round"
                      aria-hidden="true"
                    >
                      <path d="M4.5 4.5l7 7M11.5 4.5l-7 7" />
                    </svg>
                  </button>
                ) : null}
              </div>
              <p className="field-hint">
                导出与看板读取共用此目录，不再额外拼接子文件夹。
              </p>

              {hasDirNotice ? (
                <details className="dir-notice" role="status" aria-live="polite">
                  <summary className="dir-notice-summary">
                    <span className="dir-notice-summary-left">
                      <span className="dir-notice-dot" aria-hidden="true" />
                      <span className="dir-notice-title">{noticeSummaryText}</span>
                    </span>
                    <span className="dir-notice-expand">
                      <span className="dir-notice-expand-more">查看详情</span>
                      <span className="dir-notice-expand-less">收起详情</span>
                    </span>
                  </summary>
                  <div className="dir-notice-detail">
                    {effectiveNotesDir ? (
                      <div className="dir-notice-block">
                        <span className="dir-notice-meta-label">当前生效目录</span>
                        <code className="dir-notice-path">{effectiveNotesDir}</code>
                      </div>
                    ) : null}
                    {validLegacyDirs.map((item) => {
                      const files = Array.isArray(item.note_files)
                        ? item.note_files.map((f) => String(f || "").trim()).filter(Boolean)
                        : [];
                      const count = getLegacyDirCount(item);
                      const sampleFiles = files.slice(0, 5);
                      return (
                        <div key={item.path} className="dir-notice-block">
                          <div className="dir-notice-row-head">
                            <span className="dir-notice-kind">
                              {getLegacyDirKindLabel(item.kind)}
                            </span>
                            <span className="dir-notice-count tabular">
                              {count} 份笔记
                            </span>
                          </div>
                          <code className="dir-notice-path">{item.path}</code>
                          {sampleFiles.length > 0 ? (
                            <div className="dir-notice-files">
                              示例文件：{sampleFiles.join("、")}
                              {count > sampleFiles.length ? ` 等共 ${count} 份` : ""}
                            </div>
                          ) : null}
                        </div>
                      );
                    })}
                    {extraWarnings.map((warning, idx) => (
                      <div key={`warn-${idx}`} className="dir-notice-block">
                        <p className="dir-notice-warn-text">{warning}</p>
                      </div>
                    ))}
                    {validLegacyDirs.length > 0 ? (
                      <p className="dir-notice-foot">
                        系统未自动移动上述文件，可按需手动整理。
                      </p>
                    ) : null}
                  </div>
                </details>
              ) : null}

              {errorText ? (
                <div className="modal-error" role="alert">
                  {errorText}
                </div>
              ) : null}
            </div>

            {ignoredEntries.length > 0 ? (
              <section className="modal-section" aria-label="已隐藏书目管理">
                <div className="field-head">
                  <span className="field-label">已隐藏书目</span>
                  {ignoredEntries.length > 1 ? (
                    <button
                      type="button"
                      className="modal-text-action"
                      disabled={isBusy}
                      onClick={() => void onRestoreAllIgnored()}
                    >
                      {restoringKey === "__all__" ? "处理中..." : "全部恢复"}
                    </button>
                  ) : null}
                </div>
                <ul className="modal-ignored-list">
                  {ignoredEntries.map((entry) => {
                    const rowKey = entry.external_id || entry.book_id || entry.title;
                    const rowBusy = restoringKey === rowKey || restoringKey === "__all__";
                    return (
                      <li key={rowKey} className="modal-ignored-item">
                        <div className="modal-ignored-meta">
                          <span className="modal-ignored-book">
                            《{entry.title || entry.external_id || entry.book_id}》
                          </span>
                          {entry.author ? (
                            <span className="modal-ignored-author">{entry.author}</span>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          className="modal-ignored-restore"
                          disabled={isBusy}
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
            <button
              type="button"
              className="modal-btn-ghost"
              onClick={handleReset}
              disabled={isBusy || !canResetDefault}
            >
              切回默认书库
            </button>
            <div className="modal-footer-right">
              <button
                type="button"
                className="modal-btn-secondary"
                onClick={onClose}
                disabled={isBusy}
              >
                {hasDirNotice ? "关闭" : "取消"}
              </button>
              <button
                type="submit"
                className="modal-btn-primary"
                disabled={isBusy}
              >
                {saving ? "保存中..." : "保存设置"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
