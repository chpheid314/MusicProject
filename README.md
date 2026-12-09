# miniMusic DSL Compiler

A domain-specific language (DSL) compiler for musical score notation and audio synthesis.  
It translates `.dsl` source files through lexical, syntax, and semantic analysis into a dual-purpose intermediate representation (JSON IR), generating **WAV audio** as well as **MusicXML and MIDI scores**.

## Compilation Pipeline

```text
DSL (.dsl) ──▶ Lexer ──▶ Parser (AST) ──▶ Semantic Analyzer ──▶ IR Generator ──▶ JSON IR
                                                                                   ├──▶ audio_backend.py (.wav)
                                                                                   └──▶ score_backend.py (.musicxml, .mid)
```

## Environment and Dependencies

- **Python**: 3.10 or higher
- **Required Packages** (for `--phase full` and standalone backends):
  ```bash
  pip install -r requirements.txt
  ```

## Project Structure

```text
MusicProject/
├── run.sh                    # CLI wrapper script supporting phased execution (--phase)
├── requirements.txt          # Python package dependencies (numpy, music21, pygame, pytest)
├── errors.py                 # Compiler error classes and CLI formatter (LexicalError, ParseError, SemanticError)
├── tokens.py                 # Token types (TokenType) and immutable Token dataclass
├── lexer.py                  # Lexical analyzer (source string -> Token list)
├── ast_nodes.py              # Abstract Syntax Tree (AST) node definitions
├── parser.py                 # Recursive-descent parser (Token list -> ProgramNode AST)
├── semantic.py               # Symbol table, pattern expansion, and static semantic analyzer
├── ir_generator.py           # AST -> score_ir / audio_ir translator (IRGenerator)
├── audio_backend.py          # WAV audio synthesis and playback from audio_ir
├── score_backend.py          # MusicXML (including percussion clef notation) and MIDI generation from score_ir
├── main.py                   # CLI entrypoint for phased and full compilation pipelines
│
├── docs/                     # Project documentation
│   ├── errors.md             # Complete reference of compiler error codes (LEX/PAR/SEM)
│   └── AI_USAGE.md           # Summary of AI usage and testing methodology
│
├── examples/                 # Sample DSL source files
│   ├── airplane.dsl          # Children's song 'Airplane' (basic rhythm, staccato, crescendo)
│   ├── star.dsl              # 'Twinkle Little Star' (repeat block, Fine, D.C. al Fine)
│   ├── baby_shark.dsl        # 'Baby Shark' (accidentals, mixed @pattern calls)
│   ├── midnight_waltz.dsl    # Comprehensive integration piece (3/4 time, chords, decrescendo, pattern modifiers)
│   ├── edge_case_6_8.dsl     # Boundary test piece (6/8 time, nested patterns, rest-ending hairpins)
│   ├── error_playground.dsl  # Base template for reproducing compiler errors via single-line edits
│   └── errors/               # Single-fault DSL files for verifying Lexical, Parse, and Semantic errors
│
├── tests/                    # Unit and integration test suites
│   ├── test_tokens.py        # Token structure tests
│   ├── test_lexer.py         # Lexical analyzer tests
│   ├── test_parser.py        # Syntax parser tests
│   ├── test_semantic.py      # Semantic analyzer valid/error case tests
│   ├── test_ir.py            # IR schema and numerical accuracy tests
│   ├── test_regression.py    # Regression tests for edge cases, IR preservation, and backend sync
│   └── verify_errors.py      # Automated CLI verification script for all sample error files
│
└── output/                   # Generated compilation and backend artifacts (*_ir.json, *.wav, *.musicxml, *.mid)
```

## DSL Syntax and Language Specification

### 1. Core Language Features

- **Metadata (`meta`)**: Declares `title`, `bpm`, and `time` signature.
- **Patterns (`pattern`)**: Defines reusable rhythmic/melodic phrases invoked via `@pattern_name` inside measures (can be mixed with standalone notes and combined with dynamic/hairpin modifiers).
- **Tracks (`track`)**: Specifies `instrument = piano` or `instrument = drum`.
- **Notes, Chords, and Rests**: Single notes `C4:4.`, accidentals `F#4:4` / `Bb4:4`, chords `[C4, E4, G4]:4`, drum hits `[KICK, HIHAT]:8`, and rests `R:4`.
- **Performance Markings**:
  - Dynamics: `pp`, `p`, `mp`, `mf`, `f`, `ff`
  - Hairpins: Crescendo `< ... >` and decrescendo `<< ... >>`
  - Articulation: Staccato `!` (applicable to individual notes/chords only)
- **Control Flow**: Repeat blocks `repeat { ... }` (non-nested), measure-end `fine`, and track-level `dc` (`D.C. al Fine`).

### 2. EBNF Grammar Summary

```ebnf
program       ::= ( meta_block | pattern_decl | track_decl )* EOF
meta_block    ::= "meta" "{" meta_entry* "}"
meta_entry    ::= "title" ":" STRING ";"
                | "bpm" ":" INTEGER ";"
                | "time" ":" INTEGER "/" INTEGER ";"

pattern_decl  ::= "pattern" IDENTIFIER "{" measure_item+ "}"
track_decl    ::= "track" IDENTIFIER "(" "instrument" "=" IDENTIFIER ")" "{" track_element* "}"
track_element ::= measure | repeat_block | "dc"
repeat_block  ::= "repeat" "{" measure+ "}"
measure       ::= "|" measure_item+ "fine"? "|"
measure_item  ::= prefix* "@" IDENTIFIER ( ">>" | ">" )* | note_event

note_event    ::= prefix* sound ":" INTEGER "."* postfix*
prefix        ::= DYNAMIC | "<<" | "<"
sound         ::= PITCH | DRUM | "R" | "[" ( PITCH | DRUM ) ( "," ( PITCH | DRUM ) )+ "]"
postfix       ::= "!" | ">>" | ">"
```

### 3. Semantic Analysis Rules

- **`meta` Validation**: Requires exactly one `meta` block containing non-duplicate `title`, `bpm`, and `time` entries, with `bpm > 0` and a supported power-of-2 time signature denominator (`1`, `2`, `4`, `8`, `16`, `32`, `64`).
- **Symbol Table & Pattern Checks**: Rejects duplicate `pattern` or `track` names, undefined `@pattern` calls, cyclic pattern references, conflicting modifiers between a `@pattern` call and the pattern's first or last note, nesting depths exceeding `16`, and expansions exceeding `10,000` notes per pattern (`50,000` per track).
- **Track, Instrument, and Pitch Range Constraints**: Requires every track to contain at least one measure. `piano` tracks accept only musical pitches (MIDI `0`–`127`, i.e., `C-1`–`G9`) without enharmonic duplicates in chords (e.g., `[C#4, Db4]`) and rests; `drum` tracks accept only drum tokens (`KICK`, `SNARE`, `HIHAT`, `CRASH`) and rests. Staccato `!` cannot be applied to rests.
- **Duration and Control Flow Validation**: Note duration denominators must be in `{1, 2, 4, 8, 16, 32, 64}` with at most `2` dots. Every measure's exact rational beat sum must match the `meta` time signature, and all tracks must share identical measure counts and `repeat`/`fine`/`dc` control flow. Hairpins must match in type, remain non-nested, forbid explicit dynamics on intermediate notes, and close properly across `repeat` blocks and `D.C. al Fine` jumps.

### 4. Dual-IR Design

- **`score_ir`**: Notation-oriented representation that expands `@pattern` calls while preserving `repeat_start`, `repeat_end`, `fine`, `dc` flags, and independent note-level `dynamic`, `hairpin_start`, and `hairpin_end` fields. `score_backend.py` renders drum tracks using a standard percussion clef, emits structural `Fine` and `D.C. al Fine` markings, and expands repeats for MIDI export so MIDI playback matches WAV duration.
- **`audio_ir`**: Playback-oriented representation (where `1.0` beat equals one quarter note) that unrolls `repeat` blocks and `D.C. al Fine` jumps along `start_beat`, halves staccato note durations (`0.5x`), maps dynamics (`pp`=30, `p`=45, `mp`=60, `mf`=75, `f`=100, `ff`=115), and linearly interpolates note velocities across hairpin spans without crossing jump boundaries. `audio_backend.py` bounds drum hit synthesis by `duration_beat` with a short fade-out.

## Execution Commands

Run all commands from the project root (`MusicProject/`).

```bash
# 1. Phased execution via run.sh (exit code: 0 = valid, 2 = invalid input, 1 = internal error)
./run.sh --phase lex examples/star.dsl
./run.sh --phase parse examples/star.dsl
./run.sh --phase sema examples/star.dsl
./run.sh --phase ir examples/star.dsl

# 2. Full compilation pipeline (DSL -> JSON IR + MusicXML + MIDI + WAV)
python main.py examples/airplane.dsl
python main.py examples/star.dsl --play
python main.py examples/baby_shark.dsl -o output

# 3. Unit, integration, and regression test suites
python -m pytest -v
python tests/test_tokens.py
python tests/test_lexer.py examples/airplane.dsl examples/star.dsl examples/baby_shark.dsl
python tests/test_parser.py
python tests/test_semantic.py
python tests/test_ir.py

# 4. Error verification (prints <file>:<line>:<column>: error [<CODE>]: <message> and exits with 2)
./run.sh --phase sema examples/errors/semantic_measure_beat_mismatch.dsl

# Run automated error verification across all sample error files in examples/errors/
python tests/verify_errors.py

# 5. Standalone backend execution from a generated IR JSON file
python audio_backend.py output/airplane_ir.json
python score_backend.py output/airplane_ir.json
```
