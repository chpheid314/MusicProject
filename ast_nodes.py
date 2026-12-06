from __future__ import annotations
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ASTNode:
    line: int
    column: int


@dataclass(frozen=True)
class MetaEntryNode(ASTNode):
    key: str  # "title" | "bpm" | "time"
    value: str | int | tuple[int, int]


@dataclass(frozen=True)
class MetaNode(ASTNode):
    entries: list[MetaEntryNode] = field(default_factory=list)


@dataclass(frozen=True)
class NoteEventNode(ASTNode):
    pitches: list[str]                  # [] for rest, ["C4"] for single note, ["C4", "E4", "G4"] for chord
    duration_denom: int                 # Duration denominator (e.g., 1, 2, 4, 8, 16)
    dots: int = 0                       # Augmentation dot count ('.' -> 1)
    is_rest: bool = False
    is_chord: bool = False
    staccato: bool = False              # Whether staccato '!' is present
    dynamic: str | None = None          # "pp" | "p" | "mp" | "mf" | "f" | "ff"
    hairpin_start: str | None = None    # "cresc_start" | "decresc_start"
    hairpin_end: str | None = None      # "cresc_end" | "decresc_end"


@dataclass(frozen=True)
class PatternCallNode(ASTNode):
    pattern_name: str
    dynamic: str | None = None          # "pp" | "p" | "mp" | "mf" | "f" | "ff"
    hairpin_start: str | None = None    # "cresc_start" | "decresc_start"
    hairpin_end: str | None = None      # "cresc_end" | "decresc_end"


MeasureItem = NoteEventNode | PatternCallNode


@dataclass(frozen=True)
class PatternNode(ASTNode):
    name: str
    items: list[MeasureItem] = field(default_factory=list)


@dataclass(frozen=True)
class MeasureNode(ASTNode):
    items: list[MeasureItem] = field(default_factory=list)
    fine: bool = False


@dataclass(frozen=True)
class RepeatBlockNode(ASTNode):
    measures: list[MeasureNode] = field(default_factory=list)


@dataclass(frozen=True)
class DcNode(ASTNode):
    pass


TrackElement = MeasureNode | RepeatBlockNode | DcNode


@dataclass(frozen=True)
class TrackNode(ASTNode):
    name: str
    instrument: str
    elements: list[TrackElement] = field(default_factory=list)


@dataclass(frozen=True)
class ProgramNode(ASTNode):
    metas: list[MetaNode] = field(default_factory=list)
    patterns: list[PatternNode] = field(default_factory=list)
    tracks: list[TrackNode] = field(default_factory=list)