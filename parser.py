from __future__ import annotations
from tokens import Token, TokenType
from errors import ParseError
from ast_nodes import (
    ProgramNode,
    MetaNode,
    MetaEntryNode,
    PatternNode,
    TrackNode,
    RepeatBlockNode,
    MeasureNode,
    DcNode,
    NoteEventNode,
    PatternCallNode,
    MeasureItem,
    TrackElement,
)

HAIRPIN_OPEN_MAP: dict[TokenType, str] = {
    TokenType.CRESC_OPEN: "cresc_start",
    TokenType.DECRESC_OPEN: "decresc_start",
}

HAIRPIN_CLOSE_MAP: dict[TokenType, str] = {
    TokenType.CRESC_CLOSE: "cresc_end",
    TokenType.DECRESC_CLOSE: "decresc_end",
}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0

    def current(self) -> Token:
        return self.tokens[self.position]

    def is_at_end(self) -> bool:
        return self.current().type == TokenType.EOF

    def check(self, *types: TokenType) -> bool:
        return self.current().type in types

    def advance(self) -> Token:
        token = self.current()
        if not self.is_at_end():
            self.position += 1
        return token

    def match(self, *types: TokenType) -> Token | None:
        if self.check(*types):
            return self.advance()
        return None

    def expect(self, token_type: TokenType, message: str) -> Token:
        if self.check(token_type):
            return self.advance()
        tok = self.current()
        raise ParseError(f"{message} (got {tok.type.name} {tok.lexeme!r})", tok.line, tok.column)

    # ------------------------------------------------------------------
    # 최상위 프로그램 파싱
    # program := (meta_block | pattern_decl | track_decl)* EOF
    # ------------------------------------------------------------------
    def parse(self) -> ProgramNode:
        start_tok = self.current()
        metas: list[MetaNode] = []
        patterns: list[PatternNode] = []
        tracks: list[TrackNode] = []

        while not self.is_at_end():
            if self.check(TokenType.META):
                metas.append(self.parse_meta())
            elif self.check(TokenType.PATTERN):
                patterns.append(self.parse_pattern())
            elif self.check(TokenType.TRACK):
                tracks.append(self.parse_track())
            else:
                tok = self.current()
                raise ParseError(
                    f"Expected 'meta', 'pattern', or 'track', got {tok.lexeme!r}",
                    tok.line,
                    tok.column,
                )

        self.expect(TokenType.EOF, "Expected end of file")
        return ProgramNode(
            line=start_tok.line,
            column=start_tok.column,
            metas=metas,
            patterns=patterns,
            tracks=tracks,
        )

    # ------------------------------------------------------------------
    # meta 블록 파싱
    # meta_block := 'meta' '{' meta_entry* '}'
    # ------------------------------------------------------------------
    def parse_meta(self) -> MetaNode:
        meta_tok = self.expect(TokenType.META, "Expected 'meta'")
        self.expect(TokenType.LBRACE, "Expected '{' after 'meta'")

        entries: list[MetaEntryNode] = []
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            entries.append(self.parse_meta_entry())

        self.expect(TokenType.RBRACE, "Expected '}' to close 'meta' block")
        return MetaNode(line=meta_tok.line, column=meta_tok.column, entries=entries)

    def parse_meta_entry(self) -> MetaEntryNode:
        tok = self.current()
        if not self.match(TokenType.TITLE, TokenType.BPM, TokenType.TIME):
            raise ParseError(
                f"Unknown meta property {tok.lexeme!r}; expected 'title', 'bpm', or 'time'",
                tok.line,
                tok.column,
            )

        self.expect(TokenType.COLON, f"Expected ':' after {tok.lexeme!r}")

        if tok.type == TokenType.TITLE:
            val_tok = self.expect(TokenType.STRING, "Expected string literal for 'title'")
            key, value, end_label = "title", self._unescape_string(val_tok), "title value"
        elif tok.type == TokenType.BPM:
            num_tok = self.expect(TokenType.INTEGER, "Expected integer for 'bpm'")
            key, value, end_label = "bpm", int(num_tok.lexeme), "bpm value"
        else:
            num = self.expect(TokenType.INTEGER, "Expected time signature numerator")
            self.expect(TokenType.SLASH, "Expected '/' in time signature")
            denom = self.expect(TokenType.INTEGER, "Expected time signature denominator")
            key, value, end_label = "time", (int(num.lexeme), int(denom.lexeme)), "time signature"

        self.expect(TokenType.SEMICOLON, f"Expected ';' after {end_label}")
        return MetaEntryNode(line=tok.line, column=tok.column, key=key, value=value)

    @staticmethod
    def _unescape_string(token: Token) -> str:
        # Lexer가 저장한 원본 따옴표를 제거하고 이스케이프 시퀀스를 복원한다.
        raw = token.lexeme[1:-1]
        result: list[str] = []
        i = 0
        while i < len(raw):
            if raw[i] == "\\" and i + 1 < len(raw):
                result.append(raw[i + 1])
                i += 2
            else:
                result.append(raw[i])
                i += 1
        return "".join(result)

    # ------------------------------------------------------------------
    # pattern 블록 파싱
    # pattern_decl := 'pattern' IDENTIFIER '{' measure_item+ '}'
    # ------------------------------------------------------------------
    def parse_pattern(self) -> PatternNode:
        pat_tok = self.expect(TokenType.PATTERN, "Expected 'pattern'")
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected pattern name")
        self.expect(TokenType.LBRACE, "Expected '{' after pattern name")

        items: list[MeasureItem] = []
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            items.append(self.parse_measure_item())

        if not items:
            raise ParseError(
                f"Pattern {name_tok.lexeme!r} cannot be empty",
                pat_tok.line,
                pat_tok.column,
            )

        self.expect(TokenType.RBRACE, "Expected '}' to close 'pattern' block")
        return PatternNode(
            line=pat_tok.line,
            column=pat_tok.column,
            name=name_tok.lexeme,
            items=items,
        )

    # ------------------------------------------------------------------
    # track 블록 파싱
    # track_decl := 'track' IDENTIFIER '(' 'instrument' '=' IDENTIFIER ')' '{' track_element* '}'
    # ------------------------------------------------------------------
    def parse_track(self) -> TrackNode:
        track_tok = self.expect(TokenType.TRACK, "Expected 'track'")
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected track name")
        self.expect(TokenType.LPAREN, "Expected '(' after track name")
        self.expect(TokenType.INSTRUMENT, "Expected 'instrument' in track header")
        self.expect(TokenType.EQUAL, "Expected '=' after 'instrument'")
        inst_tok = self.expect(TokenType.IDENTIFIER, "Expected instrument name")
        self.expect(TokenType.RPAREN, "Expected ')' after instrument name")
        self.expect(TokenType.LBRACE, "Expected '{' to open track body")

        elements: list[TrackElement] = []
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            elements.append(self.parse_track_element())

        self.expect(TokenType.RBRACE, "Expected '}' to close 'track' body")
        return TrackNode(
            line=track_tok.line,
            column=track_tok.column,
            name=name_tok.lexeme,
            instrument=inst_tok.lexeme,
            elements=elements,
        )

    def parse_track_element(self) -> TrackElement:
        if self.check(TokenType.BAR):
            return self.parse_measure()

        if self.check(TokenType.REPEAT):
            return self.parse_repeat_block()

        if self.check(TokenType.DC):
            dc_tok = self.advance()
            return DcNode(line=dc_tok.line, column=dc_tok.column)

        tok = self.current()
        raise ParseError(
            f"Expected '|', 'repeat', or 'dc' inside track, got {tok.lexeme!r}",
            tok.line,
            tok.column,
        )

    def parse_repeat_block(self) -> RepeatBlockNode:
        rep_tok = self.expect(TokenType.REPEAT, "Expected 'repeat'")
        self.expect(TokenType.LBRACE, "Expected '{' after 'repeat'")

        measures: list[MeasureNode] = []
        while not self.check(TokenType.RBRACE) and not self.is_at_end():
            if self.check(TokenType.REPEAT):
                tok = self.current()
                raise ParseError("Nested 'repeat' blocks are not allowed", tok.line, tok.column)
            if self.check(TokenType.DC):
                tok = self.current()
                raise ParseError("'dc' cannot appear inside a 'repeat' block", tok.line, tok.column)
            measures.append(self.parse_measure())

        if not measures:
            raise ParseError("'repeat' block must contain at least one measure", rep_tok.line, rep_tok.column)

        self.expect(TokenType.RBRACE, "Expected '}' to close 'repeat' block")
        return RepeatBlockNode(line=rep_tok.line, column=rep_tok.column, measures=measures)

    # ------------------------------------------------------------------
    # 마디(Measure) 및 음표/패턴 아이템 파싱
    # measure      := '|' measure_item+ 'fine'? '|'
    # measure_item := prefix* '@' IDENTIFIER ('>>' | '>')* | note_event
    # ------------------------------------------------------------------
    def parse_measure(self) -> MeasureNode:
        bar_tok = self.expect(TokenType.BAR, "Expected '|' at start of measure")
        items: list[MeasureItem] = []

        while not self.check(TokenType.BAR, TokenType.FINE) and not self.is_at_end():
            items.append(self.parse_measure_item())

        if not items:
            raise ParseError("Measure cannot be empty", bar_tok.line, bar_tok.column)

        fine = self.match(TokenType.FINE) is not None
        self.expect(TokenType.BAR, "Expected '|' at end of measure")

        return MeasureNode(line=bar_tok.line, column=bar_tok.column, items=items, fine=fine)

    def parse_measure_item(self) -> MeasureItem:
        start_tok = self.current()
        dynamic, hairpin_start = self._parse_prefixes()

        if self.check(TokenType.AT):
            return self.parse_pattern_call(start_tok, dynamic, hairpin_start)
        return self.parse_note_event(start_tok, dynamic, hairpin_start)

    @staticmethod
    def _set_once(current_val: str | None, new_val: str, label: str, tok: Token) -> str:
        if current_val is not None:
            raise ParseError(f"Duplicate {label}", tok.line, tok.column)
        return new_val

    def _parse_prefixes(self) -> tuple[str | None, str | None]:
        dynamic: str | None = None
        hairpin_start: str | None = None

        while self.check(TokenType.DYNAMIC, *HAIRPIN_OPEN_MAP):
            tok = self.advance()
            if tok.type == TokenType.DYNAMIC:
                dynamic = self._set_once(dynamic, tok.lexeme, "dynamic marking", tok)
            else:
                hairpin_start = self._set_once(
                    hairpin_start,
                    HAIRPIN_OPEN_MAP[tok.type],
                    "hairpin start marking",
                    tok,
                )

        return dynamic, hairpin_start

    def parse_pattern_call(
        self,
        start_tok: Token | None = None,
        dynamic: str | None = None,
        hairpin_start: str | None = None,
    ) -> PatternCallNode:
        if start_tok is None:
            start_tok = self.current()
            dynamic, hairpin_start = self._parse_prefixes()

        self.expect(TokenType.AT, "Expected '@'")
        name_tok = self.expect(TokenType.IDENTIFIER, "Expected pattern name after '@'")

        hairpin_end: str | None = None
        while self.check(TokenType.EXCLAMATION, *HAIRPIN_CLOSE_MAP):
            tok = self.advance()
            if tok.type == TokenType.EXCLAMATION:
                raise ParseError(
                    "Staccato '!' cannot be applied to a pattern call",
                    tok.line,
                    tok.column,
                )
            hairpin_end = self._set_once(
                hairpin_end,
                HAIRPIN_CLOSE_MAP[tok.type],
                "hairpin end marking",
                tok,
            )

        return PatternCallNode(
            line=start_tok.line,
            column=start_tok.column,
            pattern_name=name_tok.lexeme,
            dynamic=dynamic,
            hairpin_start=hairpin_start,
            hairpin_end=hairpin_end,
        )

    # ------------------------------------------------------------------
    # 음표 / 화음 / 쉼표 이벤트 파싱
    # note_event := prefix* sound ':' INTEGER '.'* postfix*
    #   prefix   := DYNAMIC | '<<' | '<'
    #   sound    := PITCH | DRUM | REST | '[' (PITCH | DRUM) (',' (PITCH | DRUM))+ ']'
    #   postfix  := '!' | '>>' | '>'
    # ------------------------------------------------------------------
    def parse_note_event(
        self,
        start_tok: Token | None = None,
        dynamic: str | None = None,
        hairpin_start: str | None = None,
    ) -> NoteEventNode:
        # 1. 앞쪽 수식어 (셈여림, <, <<)
        if start_tok is None:
            start_tok = self.current()
            dynamic, hairpin_start = self._parse_prefixes()

        # 2. 음높이 / 드럼 / 쉼표 / 화음
        pitches, is_rest, is_chord = self._parse_sound_target()

        # 3. 길이 (:분모 + 선택적 부점)
        self.expect(TokenType.COLON, "Expected ':' before note duration")
        dur_tok = self.expect(TokenType.INTEGER, "Expected duration integer after ':'")
        duration_denom = int(dur_tok.lexeme)

        dots = 0
        while self.match(TokenType.DOT):
            dots += 1

        # 4. 뒤쪽 수식어 (!, >, >>)
        staccato_mark: str | None = None
        hairpin_end: str | None = None

        while self.check(TokenType.EXCLAMATION, *HAIRPIN_CLOSE_MAP):
            tok = self.advance()
            if tok.type == TokenType.EXCLAMATION:
                staccato_mark = self._set_once(staccato_mark, tok.lexeme, "staccato '!' on note", tok)
            else:
                hairpin_end = self._set_once(hairpin_end, HAIRPIN_CLOSE_MAP[tok.type], "hairpin end marking on note", tok)

        return NoteEventNode(
            line=start_tok.line,
            column=start_tok.column,
            pitches=pitches,
            duration_denom=duration_denom,
            dots=dots,
            is_rest=is_rest,
            is_chord=is_chord,
            staccato=staccato_mark is not None,
            dynamic=dynamic,
            hairpin_start=hairpin_start,
            hairpin_end=hairpin_end,
        )

    def _parse_sound_target(self) -> tuple[list[str], bool, bool]:
        if self.check(TokenType.PITCH, TokenType.DRUM):
            tok = self.advance()
            return [tok.lexeme], False, False

        if self.match(TokenType.REST):
            return [], True, False

        lbrack_tok = self.match(TokenType.LBRACKET)
        if lbrack_tok is not None:
            def read_chord_member(context: str) -> str:
                tok = self.current()
                if not self.check(TokenType.PITCH, TokenType.DRUM):
                    raise ParseError(f"Expected pitch or drum {context}, got {tok.lexeme!r}", tok.line, tok.column)
                return self.advance().lexeme

            pitches = [read_chord_member("inside chord '[...]'")]
            while self.match(TokenType.COMMA):
                pitches.append(read_chord_member("after ','"))

            self.expect(TokenType.RBRACKET, "Expected ']' to close chord")
            if len(pitches) < 2:
                raise ParseError(
                    "Chord '[...]' must contain at least two notes",
                    lbrack_tok.line,
                    lbrack_tok.column,
                )
            return pitches, False, True

        tok = self.current()
        if tok.type in HAIRPIN_CLOSE_MAP:
            raise ParseError(
                f"Unexpected hairpin end marking {tok.lexeme!r} before note",
                tok.line,
                tok.column,
            )
        raise ParseError(
            f"Expected note, rest, chord, or '@pattern', got {tok.lexeme!r}",
            tok.line,
            tok.column,
        )