"""极简人文阅读馆：真实书封缓存、Obsidian 笔记文件夹读取与独立单文件静态画廊生成。"""

from .covers import apply_adjacent_palette_spacing, load_platform_icons_data_uris, resolve_book_visual
from .site_builder import render_gallery_html, write_gallery_html
from .vault_reader import build_gallery_from_repo, build_gallery_from_vault, find_vault_book_ref

__all__ = [
    "resolve_book_visual",
    "apply_adjacent_palette_spacing",
    "load_platform_icons_data_uris",
    "build_gallery_from_vault",
    "build_gallery_from_repo",
    "find_vault_book_ref",
    "render_gallery_html",
    "write_gallery_html",
]
