"""王牌功能二：年度阅读思想体检与新年反向书单引擎（分层归约 + 冲突挖掘 + 直链赋能）。"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ..llm import ANNUAL_CHECKUP_SYSTEM_PROMPT, LLMClient
from ..sources.link_templates import build_lookup_links, validate_providers_config
from ..storage.repository import LibraryRepository
from ..storage.search import extract_terms, search_cross_book_candidates


DEFAULT_ANTI_ECHO_POOL = [
    {
        "title": "繁荣的本质",
        "author": "埃德蒙·费尔普斯",
        "focus_terms": {"工作", "劳动", "效率", "分工", "分配", "闲暇"},
        "why_recommended": "从草根创新与现代经济活力的视角，补足对“劳动只意味着消耗与异化”的单一批判，检视创造性工作本身的内在价值。",
        "challenges_assumption": "技术进步与现代工作制度主要带来焦虑与时间挤压。",
    },
    {
        "title": "反脆弱",
        "author": "纳西姆·尼古拉斯·塔勒布",
        "focus_terms": {"理性", "控制", "秩序", "预测", "规划", "稳定"},
        "why_recommended": "专门检验“靠理性规划与内在克制即可掌控局面”的假设，讨论非线性尾部风险与在波动中受益的结构设计。",
        "challenges_assumption": "清晰界定可控边界并保持理性自律，就足以抵御系统性冲击。",
    },
    {
        "title": "国家为什么会失败",
        "author": "达龙·阿西莫格鲁 / 詹姆斯·罗宾逊",
        "focus_terms": {"自由", "市场", "制度", "分工", "权力", "公共"},
        "why_recommended": "通过长时段比较经济史检验市场分工与个体自由的制度前提，说明包容性政治制度与攫取性制度的分岔机制。",
        "challenges_assumption": "市场交换与思想竞争能够自发维系长期繁荣，无需持续制度博弈。",
    },
    {
        "title": "公正：该如何做是好？",
        "author": "迈克尔·桑德尔",
        "focus_terms": {"自由", "效率", "功利", "市场", "道德", "价值"},
        "why_recommended": "围绕效用最大化、个体权利与共同体德性三组伦理标准展开对比，直接挑战纯粹功利或纯个体自由主义框架。",
        "challenges_assumption": "只要不伤害他人，个人自由与市场定价就能妥善处理公共分配问题。",
    },
    {
        "title": "大转型：我们时代的政治与经济起源",
        "author": "卡尔·波兰尼",
        "focus_terms": {"市场", "劳动", "资本", "社会", "分工", "制度"},
        "why_recommended": "提出“社会反向保护运动”概念，剖析土地、劳动与货币被商品化后引发的社会张力，为市场效率分析补上历史纵深。",
        "challenges_assumption": "市场边界扩张越彻底，社会协作效率与普遍福祉就必然同步提升。",
    },
]


def _quarter_of(iso_str: str | None) -> str:
    if not iso_str or len(iso_str) < 7:
        return "未标注时间"
    year = iso_str[:4]
    try:
        month = int(iso_str[5:7])
        q = (month - 1) // 3 + 1
        return f"{year} Q{q}"
    except ValueError:
        return "未标注时间"


def _attach_lookup_links(
    recommendations: list[dict[str, Any]],
    providers_doc: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    if not providers_doc:
        return recommendations
    try:
        providers, _ = validate_providers_config(providers_doc)
    except ValueError:
        return recommendations
    enriched: list[dict[str, Any]] = []
    for item in recommendations:
        links = build_lookup_links(
            providers,
            title=str(item.get("title") or ""),
            author=str(item.get("author") or ""),
        ).get("links", [])
        enriched.append({**item, "lookup_links": links[:3]})
    return enriched


def _build_local_checkup_report(
    books: list[dict[str, Any]],
    cross_links: list[dict[str, Any]],
    quarter_stats: list[dict[str, Any]],
    platform_stats: dict[str, int],
) -> dict[str, Any]:
    """零密钥本地分层归约引擎：基于真实书目、主线、时间轴与跨书冲突生成体检报告。"""
    book_by_id = {b["id"]: b for b in books}
    total_ev = sum(len(b.get("evidence") or []) for b in books)
    book_titles = [b["title_clean"] for b in books]

    # 1. 提取高频母题词并聚类到书目
    term_books: dict[str, set[str]] = defaultdict(set)
    term_freq: Counter[str] = Counter()
    for b in books:
        text_pool = " ".join(
            [b["title"], b.get("overview_markdown", "")]
            + [t["title"] + " " + t.get("prose_markdown", "") for t in (b.get("threads") or [])]
            + [e.get("quote_text", "") + " " + e.get("thought_text", "") for e in (b.get("evidence") or [])]
        )
        terms = extract_terms(text_pool, include_trigrams=False)
        for term in terms:
            if len(term) >= 2:
                term_freq[term] += 1
                term_books[term].add(b["title_clean"])

    cross_terms = [
        (term, freq)
        for term, freq in term_freq.most_common(40)
        if len(term_books[term]) >= min(2, len(books))
    ]

    # 构建核心母题（优先取真实思考主线 + 跨书高频词）
    core_themes: list[dict[str, Any]] = []
    if cross_links:
        seen_titles: set[str] = set()
        for link in cross_links[:4]:
            shared = link.get("shared_terms") or []
            theme_title = (
                f"{'与'.join(shared[:2])}的跨书追问"
                if len(shared) >= 2
                else (link.get("source_thread_title") or "跨书核心议题")
            )
            if theme_title in seen_titles:
                continue
            seen_titles.add(theme_title)
            involved = sorted({link["source_book_title"], link["target_book_title"]})
            core_themes.append(
                {
                    "title": theme_title,
                    "books": involved,
                    "description": link.get("rationale") or "多本书目在此议题上形成了跨文本呼应与边界对照。",
                    "share_pct": max(18, round(100 / max(1, min(4, len(cross_links))))),
                }
            )
    if not core_themes:
        for term, _ in cross_terms[:3]:
            involved = sorted(term_books[term])
            core_themes.append(
                {
                    "title": f"围绕「{term}」的持续思考",
                    "books": involved,
                    "description": f"在 {'、'.join(f'《{t}》' for t in involved)} 中均高频出现，构成这一阶段阅读的核心关注轴。",
                    "share_pct": 33,
                }
            )

    # 2. 按阅读时间顺序生成认知演变轨迹
    dated_books = sorted(
        books,
        key=lambda b: min(
            (e.get("created_at") or "9999" for e in (b.get("evidence") or [])),
            default=b.get("created_at") or "9999",
        ),
    )
    cognitive_shifts: list[dict[str, Any]] = []
    if len(dated_books) >= 2:
        early_book = dated_books[0]
        late_book = dated_books[-1]
        early_thread = (early_book.get("threads") or [{}])[0].get("title") or f"《{early_book['title_clean']}》核心摘录"
        late_thread = (late_book.get("threads") or [{}])[0].get("title") or f"《{late_book['title_clean']}》核心摘录"
        cognitive_shifts.append(
            {
                "topic": "从单一机制分析走向多维边界权衡",
                "early_view": f"早期阅读《{early_book['title_clean']}》时，关注点集中在「{early_thread}」，偏重单一体系内的效率与因果链。",
                "late_view": f"后期进入《{late_book['title_clean']}》后，判断明显转向「{late_thread}」，开始同时拷问制度约束、个体空间与反向制衡。",
            }
        )
    if len(dated_books) >= 3:
        mid_book = dated_books[len(dated_books) // 2]
        late_book = dated_books[-1]
        cognitive_shifts.append(
            {
                "topic": "内在自律与外部制度的坐标校准",
                "early_view": f"中段阅读《{mid_book['title_clean']}》着重向内界定可控范围与理性秩序。",
                "late_view": f"后段阅读《{late_book['title_clean']}》进一步补充了公共意见市场与制度容错的必要性，视角从个人修养扩展至公共规则。",
            }
        )

    # 3. 挖掘书库内部隐藏冲突（可直接一键拉入圆桌）
    internal_conflicts: list[dict[str, Any]] = []
    conflict_links = [l for l in cross_links if l.get("relation_type") == "contradicts"] or cross_links
    for link in conflict_links[:3]:
        s_book = book_by_id.get(link["source_book_id"])
        t_book = book_by_id.get(link["target_book_id"])
        if not s_book or not t_book:
            continue
        q = f"在「{'、'.join((link.get('shared_terms') or ['核心机制'])[:2])}」上，《{s_book['title_clean']}》与《{t_book['title_clean']}》的张力该如何调和？"
        internal_conflicts.append(
            {
                "title": f"《{s_book['title_clean']}》与《{t_book['title_clean']}》的前提张力",
                "books": [s_book["title_clean"], t_book["title_clean"]],
                "book_ids": [s_book["id"], t_book["id"]],
                "description": link.get("rationale") or "两本书在同一母题上给出了不同的优先级排序与风险判断。",
                "roundtable_question": q,
            }
        )

    # 4. 通用阅读检视提示（本地回退模式未进行全文语义倾向分类，严禁伪装为个性化诊断结论）
    top_words = {term for term, _ in term_freq.most_common(25)}
    generic_spot_basis = (
        "通用阅读检视提示（当前未配置大模型，未对个人批注做语义倾向分类，请结合实际记录自行核对）"
    )
    blind_spots = [
        {
            "assumption": "通用检视项一：核对抽象原则摘录与一线案例样本的比例",
            "diagnosis": f"当前周期汇总了 {total_ev} 条记录，建议自行回看摘录中一般性原则与具体反常案例的分布，避免只留存结论而忽略成立条件。",
            "is_generic_fallback": True,
            "basis_note": generic_spot_basis,
        },
        {
            "assumption": "通用检视项二：核对赞同性划线与反驳性批注的平衡",
            "diagnosis": "建议在后续阅读中主动为每本书记录至少 2 条保留意见或质疑前提，帮助区分认同作者观点与经过独立检验的判断。",
            "is_generic_fallback": True,
            "basis_note": generic_spot_basis,
        },
        {
            "assumption": "通用检视项三：核对跨学科对照与反方视角的覆盖面",
            "diagnosis": "在既有关注主题之外补充不同方法论或历史实证材料，有助于检验熟悉框架在陌生情境中的适用边界。",
            "is_generic_fallback": True,
            "basis_note": generic_spot_basis,
        },
    ]

    # 5. 从预设候选书池按高频词匹配 3–4 本通用候选建议（明确标注通用候选依据）
    scored_recs: list[tuple[int, list[str], dict[str, Any]]] = []
    for item in DEFAULT_ANTI_ECHO_POOL:
        if any(item["title"] in existing for existing in book_titles):
            continue
        matched = sorted(top_words & item["focus_terms"])
        scored_recs.append((len(matched), matched, item))
    scored_recs.sort(key=lambda trio: trio[0], reverse=True)
    anti_echo: list[dict[str, Any]] = []
    for overlap, matched, rec in scored_recs[:4]:
        if overlap > 0:
            rec_basis = (
                f"通用候选建议（当前未配置大模型，仅依据高频词「{'、'.join(matched[:4])}」"
                "从预设候选书池匹配，非个性化语义诊断结论）"
            )
        else:
            rec_basis = (
                "通用候选建议（当前未配置大模型，且与本期书库高频词无直接重合，仅作为预设书池通用延伸参考）"
            )
        anti_echo.append(
            {
                "title": rec["title"],
                "author": rec["author"],
                "why_recommended": rec["why_recommended"],
                "challenges_assumption": rec["challenges_assumption"],
                "is_generic_fallback": True,
                "matched_terms": matched,
                "basis_note": rec_basis,
            }
        )

    fallback_basis_note = (
        "当前未配置大模型，本报告仅基于本地书目词频、章节结构与预设候选书池生成；"
        "检视提示与反向书单均属于通用候选建议，不构成针对个人观点的个性化诊断结论。"
        "配置大模型后可生成基于全文批注的个性化年度回顾。"
    )
    executive_summary = (
        f"本周期共纳入 {len(books)} 本书目、{total_ev} 条个人划线与思考记录。"
        f"从本地词频与跨书重合度来看，高频焦点集中在「{'、'.join(t['title'] for t in core_themes[:3]) or '书目基础摘录'}」等方向。\n\n"
        f"{fallback_basis_note}"
    )

    return {
        "executive_summary": executive_summary,
        "is_generic_fallback": True,
        "analysis_basis": "local_rule_fallback",
        "basis_note": fallback_basis_note,
        "core_themes": core_themes,
        "cognitive_shifts": cognitive_shifts,
        "internal_conflicts": internal_conflicts,
        "blind_spots": blind_spots,
        "anti_echo_reading_list": anti_echo,
        "quarter_stats": quarter_stats,
        "platform_stats": platform_stats,
    }


def generate_annual_checkup(
    repo: LibraryRepository,
    *,
    period_label: str = "2026 年度",
    date_from: str = "",
    date_to: str = "",
    llm_config: dict[str, Any] | None = None,
    providers_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """执行分层归约年度阅读思想体检并落盘至 annual_checkups。"""
    summaries = repo.list_books()
    books: list[dict[str, Any]] = []
    quarter_counter: Counter[str] = Counter()
    platform_counter: Counter[str] = Counter()

    for b in summaries:
        full = repo.get_book(b["id"])
        if not full:
            continue
        ev_filtered = []
        for ev in full.get("evidence") or []:
            c_at = str(ev.get("created_at") or "")
            if date_from and c_at and c_at[:10] < date_from[:10]:
                continue
            if date_to and c_at and c_at[:10] > date_to[:10]:
                continue
            ev_filtered.append(ev)
            quarter_counter[_quarter_of(c_at)] += 1
        if (date_from or date_to) and not ev_filtered:
            continue
        full_copy = {**full, "evidence": ev_filtered if (date_from or date_to) else full.get("evidence", [])}
        books.append(full_copy)
        platform_counter[full.get("source_platform") or "universal"] += 1

    if not books:
        raise ValueError("当前筛选时间范围内暂无可供体检的书目记录，请放宽时间区间或先导入书籍。")

    cross_links = repo.list_cross_links()
    if not cross_links and len(books) >= 2:
        # 轻量现场发现候选关联，确保冲突模块有真实依据
        cands = search_cross_book_candidates(repo.db, min_score=0.05, max_pairs=8)
        for c in cands:
            cross_links.append(
                {
                    "source_book_id": c["source_book_id"],
                    "source_book_title": c["source_book_title"],
                    "source_thread_title": c["source_title"],
                    "target_book_id": c["target_book_id"],
                    "target_book_title": c["target_book_title"],
                    "target_thread_title": c["target_title"],
                    "relation_type": "contradicts",
                    "shared_terms": c["shared_terms"],
                    "rationale": f"两本书围绕「{'、'.join(c['shared_terms'][:3])}」存在不同立足点，值得放入圆桌对照。",
                }
            )

    quarter_stats = [
        {"quarter": q, "count": cnt}
        for q, cnt in sorted(quarter_counter.items())
        if q != "未标注时间"
    ]
    if quarter_counter.get("未标注时间"):
        quarter_stats.append({"quarter": "未标注时间", "count": quarter_counter["未标注时间"]})

    total_ev = sum(len(b.get("evidence") or []) for b in books)
    client = LLMClient(llm_config)
    mode = "local_grounded"
    report: dict[str, Any] | None = None

    if client.is_configured:
        # 第一层归约：每本书压缩为 300 字以内结构化摘要，极大节省模型费用
        digest_lines = [f"体检区间：{period_label}（{date_from or '全部'} 至 {date_to or '至今'}），共 {len(books)} 本书、{total_ev} 条记录。"]
        for b in books:
            dates = sorted(e.get("created_at", "")[:10] for e in (b.get("evidence") or []) if e.get("created_at"))
            date_span = f"{dates[0]}~{dates[-1]}" if dates else "时间未标注"
            thread_titles = "；".join(t["title"] for t in (b.get("threads") or [])[:4])
            sample_thoughts = "；".join(
                (e.get("thought_text") or e.get("quote_text") or "")[:60]
                for e in (b.get("evidence") or [])[:4]
            )
            digest_lines.append(
                f"- book_id={b['id']}｜《{b['title']}》（{b.get('author') or '未知'}）｜时段：{date_span}｜记录：{len(b.get('evidence') or [])} 条\n"
                f"  主线：{thread_titles or '暂无主线'}\n"
                f"  代表批注/摘录：{sample_thoughts}"
            )
        if cross_links:
            digest_lines.append("\n已识别跨书关联：")
            for l in cross_links[:8]:
                digest_lines.append(
                    f"- [{l.get('relation_type')}] 《{l['source_book_title']}》↔《{l['target_book_title']}》：{l.get('rationale')}"
                )
        try:
            parsed = client.complete_json(
                [
                    {"role": "system", "content": ANNUAL_CHECKUP_SYSTEM_PROMPT},
                    {"role": "user", "content": "\n".join(digest_lines)},
                ],
                max_tokens=3200,
            )
            if parsed.get("executive_summary") and parsed.get("core_themes"):
                llm_anti = [
                    {
                        **item,
                        "is_generic_fallback": bool(item.get("is_generic_fallback", False)),
                        "basis_note": str(
                            item.get("basis_note")
                            or "基于当前周期书库记录由大模型生成的个性化建议，具体书目请结合自身需求甄选。"
                        ),
                    }
                    for item in (parsed.get("anti_echo_reading_list") or [])
                    if isinstance(item, dict)
                ]
                report = {
                    **parsed,
                    "is_generic_fallback": False,
                    "analysis_basis": "llm_personalized",
                    "basis_note": "基于当前周期书库记录由大模型生成的个性化分析，具体判断仍请结合原书语境核对。",
                    "anti_echo_reading_list": llm_anti,
                    "quarter_stats": quarter_stats,
                    "platform_stats": dict(platform_counter),
                }
                mode = "llm"
        except Exception:
            report = None

    if report is None:
        report = _build_local_checkup_report(books, cross_links, quarter_stats, dict(platform_counter))

    report["mode"] = mode
    report["anti_echo_reading_list"] = _attach_lookup_links(
        list(report.get("anti_echo_reading_list") or []),
        providers_doc,
    )

    return repo.save_annual_checkup(
        {
            "period_label": period_label,
            "date_from": date_from,
            "date_to": date_to,
            "book_count": len(books),
            "evidence_count": total_ev,
            "report": report,
        }
    )
