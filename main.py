from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from errors import CompilerError
from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from ir_generator import IRGenerator
from audio_backend import render_audio_from_ir
from score_backend import render_score_from_ir


def compile_dsl_to_ir(source: str) -> dict:
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    SemanticAnalyzer().analyze(ast)
    return IRGenerator().generate(ast)


def run_pipeline(dsl_path: Path, output_dir: Path, play_audio: bool = True) -> Path:
    source = dsl_path.read_text(encoding="utf-8-sig")
    ir_data = compile_dsl_to_ir(source)

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = dsl_path.stem
    ir_path = output_dir / f"{stem}_ir.json"

    ir_path.write_text(json.dumps(ir_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"IR JSON 생성 완료: {ir_path}")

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
    return ir_path


def main() -> None:
    arg_parser = argparse.ArgumentParser(description="miniMusic DSL Compiler")
    arg_parser.add_argument("dsl_file", type=Path, help="입력 DSL 파일 경로 (예: examples/airplane.dsl)")
    arg_parser.add_argument("-o", "--output-dir", type=Path, default=Path("output"), help="결과물 출력 디렉터리 (기본값: output)")
    arg_parser.add_argument("--no-play", action="store_true", help="WAV 생성 후 오디오 자동 재생을 생략합니다.")
    args = arg_parser.parse_args()

    if not args.dsl_file.is_file():
        print(f"Error: 유효한 DSL 파일이 아닙니다: {args.dsl_file}", file=sys.stderr)
        sys.exit(1)

    try:
        run_pipeline(args.dsl_file, args.output_dir, play_audio=not args.no_play)
    except CompilerError as err:
        print(f"[{type(err).__name__}] {err}", file=sys.stderr)
        sys.exit(1)
    except (OSError, UnicodeDecodeError, ValueError) as err:
        print(f"[RuntimeError] {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()