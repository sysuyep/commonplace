"""深度整理、跨书星图、多书圆桌与年度思想体检导出。"""

from .annual_checkup import generate_annual_checkup
from .book_composer import compose_book_synthesis
from .cross_graph import get_graph_payload, promote_links_to_topic_card, scan_cross_book_resonance
from .dialogue import (
    STAGES,
    advance_dialogue_topic,
    confirm_dialogue_agenda,
    start_book_dialogue,
    stream_dialogue_turn,
)
from .roundtable import (
    prepare_roundtable_evidence_pack,
    promote_roundtable_to_topic,
    run_roundtable,
    stream_roundtable_events,
    validate_roundtable_citations,
)

__all__ = [
    "STAGES",
    "advance_dialogue_topic",
    "compose_book_synthesis",
    "confirm_dialogue_agenda",
    "generate_annual_checkup",
    "get_graph_payload",
    "prepare_roundtable_evidence_pack",
    "promote_links_to_topic_card",
    "promote_roundtable_to_topic",
    "run_roundtable",
    "scan_cross_book_resonance",
    "start_book_dialogue",
    "stream_dialogue_turn",
    "stream_roundtable_events",
    "validate_roundtable_citations",
]
