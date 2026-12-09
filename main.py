from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from errors import CompilerError, LexicalError
from tokens import TokenType
from ast_nodes import (
    ProgramNode,
    PatternNode,
    TrackNode,
    RepeatBlockNode,
    MeasureNode,
    DcNode,
    NoteEventNode,
    PatternCallNode,
)
from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from ir_generator import IRGenerator

def read_source_file(dsl_path: Path) -> str:
    try:
        return dsl_path.read_text(encoding="utf-8-sig")
    except OSError as err:
        raise LexicalError(f"Cannot read source file: {err.strerror or err}", 1, 1, code="LEX001") from err
    except UnicodeDecodeError as err:
        raise LexicalError("Invalid UTF-8 encoding in source file", 1, 1, code="LEX001") from err


def lex_source(source: str):
    tokens = Lexer(source).tokenize()
    if len(tokens) == 1 and tokens[0].type == TokenType.EOF:
        raise LexicalError("Empty source file: program is not valid", 1, 1, code="LEX002")
    return tokens


def compile_dsl_to_ir(source: str) -> dict:
    tokens = lex_source(source)
    ast = Parser(tokens).parse()
    SemanticAnalyzer().analyze(ast)
    return IRGenerator().generate(ast)


def format_ast(program: ProgramNode) -> str:
    lines: list[str] = ["Program"]

    for meta in program.metas:
        lines.append("  Meta")
        for entry in meta.entries:
            val_repr = f"{entry.value[0]}/{entry.value[1]}" if entry.key == "time" else repr(entry.value)
            lines.append(f"    {entry.key} = {val_repr}")

    def format_item(item, indent: str) -> None:
        if isinstance(item, PatternCallNode):
            mods = [
                m for m in (item.dynamic, item.hairpin_start, item.hairpin_end) if m is not None
            ]
            mod_str = f", modifiers={mods}" if mods else ""
            lines.append(f"{indent}PatternCall '@{item.pattern_name}'{mod_str}")
        elif isinstance(item, NoteEventNode):
            kind = "Rest" if item.is_rest else ("Chord" if item.is_chord else "Note")
            target = "" if item.is_rest else f"{item.pitches}, "
            dots = "." * item.dots
            extras = []
            if item.staccato:
                extras.append("staccato")
            if item.dynamic:
                extras.append(f"dyn={item.dynamic}")
            if item.hairpin_start:
                extras.append(item.hairpin_start)
            if item.hairpin_end:
                extras.append(item.hairpin_end)
            extra_str = f", {', '.join(extras)}" if extras else ""
            lines.append(f"{indent}{kind}({target}dur=1/{item.duration_denom}{dots}{extra_str})")

    def format_measure(measure: MeasureNode, indent: str) -> None:
        fine_tag = " [fine]" if measure.fine else ""
        lines.append(f"{indent}Measure{fine_tag}")
        for item in measure.items:
            format_item(item, indent + "  ")

    for pat in program.patterns:
        lines.append(f"  Pattern '{pat.name}'")
        for item in pat.items:
            format_item(item, "    ")

    for track in program.tracks:
        lines.append(f"  Track '{track.name}' (instrument={track.instrument})")
        for elem in track.elements:
            if isinstance(elem, MeasureNode):
                format_measure(elem, "    ")
            elif isinstance(elem, RepeatBlockNode):
                lines.append("    RepeatBlock")
                for m in elem.measures:
                    format_measure(m, "      ")
            elif isinstance(elem, DcNode):
                lines.append("    Dc")

    return "\n".join(lines)


def run_phase(
    phase: str,
    dsl_path: Path,
    output_dir: Path,
    play_audio: bool = False,
) -> None:
    source = read_source_file(dsl_path)
    tokens = lex_source(source)
    if phase == "lex":
        for tok in tokens:
            print(f"{tok.line}:{tok.column} {tok.type.name} {tok.lexeme!r}")
        return

    ast = Parser(tokens).parse()
    if phase == "parse":
        print(format_ast(ast))
        return

    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    if phase == "sema":
        print(
            f"Semantic analysis passed: {len(analyzer.patterns)} pattern(s), "
            f"{analyzer.track_count} track(s), {analyzer.measures_per_track} measure(s) per track."
        )
        return

    ir_data = IRGenerator().generate(ast)
    if phase == "ir":
        print(json.dumps(ir_data, ensure_ascii=False, indent=2))
        return

    # Lazy import backends so lex/parse/sema/ir phases work without numpy/music21
    try:
        from score_backend import render_score_from_ir
        from audio_backend import render_audio_from_ir
    except ModuleNotFoundError as err:
        raise CompilerError(
            f"Missing backend dependency '{err.name}'. Install required packages via 'pip install -r requirements.txt'.",
            1,
            1,
            code="ENV001",
        ) from err

    # Full pipeline: write JSON IR, MusicXML, MIDI, and WAV artifacts
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = dsl_path.stem
    ir_path = output_dir / f"{stem}_ir.json"
    ir_path.write_text(json.dumps(ir_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated IR JSON: {ir_path}")

    render_score_from_ir(
        str(ir_path),
        output_xml=str(output_dir / f"{stem}.musicxml"),
        output_mid=str(output_dir / f"{stem}.mid"),
    )
    render_audio_from_ir(
        str(ir_path),
        output_wav=str(output_dir / f"{stem}.wav"),
        play=play_audio,
    )


def main() -> None:
    arg_parser = argparse.ArgumentParser(description="miniMusic DSL Compiler")
    arg_parser.add_argument(
        "--phase",
        choices=["lex", "parse", "sema", "ir", "full"],
        default="full",
        help="Compilation phase to execute (lex, parse, sema, ir, or full)",
    )
    arg_parser.add_argument("dsl_file", type=str, help="Path to input DSL source file")
    arg_parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Output directory for full pipeline artifacts (default: output)",
    )
    arg_parser.add_argument(
        "--play",
        action="store_true",
        help="Play generated WAV audio in full mode",
    )
    arg_parser.add_argument(
        "--no-play",
        action="store_true",
        help="Do not play generated WAV audio (default behavior)",
    )
    args = arg_parser.parse_args()

    dsl_path = Path(args.dsl_file)
    try:
        if not dsl_path.is_file():
            raise LexicalError(f"Source file not found: {args.dsl_file}", 1, 1, code="LEX001")
        play_audio = args.play and not args.no_play
        run_phase(args.phase, dsl_path, args.output_dir, play_audio=play_audio)
    except CompilerError as err:
        print(err.format_cli(args.dsl_file), file=sys.stderr)
        sys.exit(2)
    except Exception as err:
        print(f"{args.dsl_file}:1:1: error [INT001]: Internal compiler error: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()