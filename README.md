# miniMusic DSL Compiler

음악 악보 및 오디오 합성을 위한 도메인 특화 언어(DSL) 컴파일러 프로젝트입니다.  
작성된 `.dsl` 소스를 어휘 분석·구문 분석·의미 분석을 거쳐 중간 표현(JSON IR)으로 변환한 뒤, **WAV 오디오**와 **MusicXML/MIDI 악보**를 생성합니다.

## 컴파일 파이프라인

```text
DSL (.dsl) ──▶ Lexer ──▶ Parser (AST) ──▶ Semantic Analyzer ──▶ IR Generator ──▶ JSON IR
                                                                                   ├──▶ audio_backend.py (.wav)
                                                                                   └──▶ score_backend.py (.musicxml, .mid)
```

## 실행 환경 및 필수 패키지

- **Python**: 3.10 이상
- **외부 라이브러리**:
  ```bash
  pip install numpy pygame music21
  ```

## 프로젝트 구조

```text
MusicProject/
├── errors.py                 # 컴파일 단계별 예외 클래스 (LexicalError, ParseError, SemanticError)
├── tokens.py                 # 토큰 종류(TokenType) 및 불변 Token 데이터클래스
├── lexer.py                  # 어휘 분석기 (소스 문자열 -> Token 리스트)
├── ast_nodes.py              # 추상 구문 트리(AST) 노드 정의
├── parser.py                 # 재귀 하강 파서 (Token 리스트 -> ProgramNode AST)
├── semantic.py               # 심볼 테이블 구축 및 정적 의미 분석기 (SemanticAnalyzer)
├── ir_generator.py           # AST -> score_ir / audio_ir 변환기 (IRGenerator)
├── audio_backend.py          # JSON IR(audio_ir) 기반 WAV 오디오 합성 및 재생
├── score_backend.py          # JSON IR(score_ir) 기반 MusicXML(퍼커션 드럼 악보 포함) 및 MIDI 생성
├── main.py                   # CLI 기반 전체 컴파일 및 백엔드 일괄 실행 진입점
│
├── examples/                 # 예제 DSL 소스
│   ├── airplane.dsl          # 동요 '비행기' (기본 리듬, 스타카토, 크레셴도)
│   ├── star.dsl              # 동요 '반짝반짝 작은별' (도돌이표, Fine, D.C. al Fine)
│   ├── baby_shark.dsl        # 동요 '상어 가족' (임시표, 패턴 혼합)
│   ├── midnight_waltz.dsl    # 전체 문법·음악 요소 통합 테스트 곡 (3/4박자, 화음, 데크레셴도)
│   ├── edge_case_6_8.dsl     # 경계 조건(Edge Case) 검증용 곡 (6/8박자, 중첩 패턴, 쉼표 헤어핀)
│   ├── error_playground.dsl  # 컴파일 오류 재현용 기본 템플릿 (일부 수정하여 예외 테스트)
│   └── errors/               # 단계별 컴파일 오류(Lexical, Parse, Semantic) 검증용 DSL 모음
│
├── tests/                    # 단계별 단위 및 통합 테스트
│   ├── test_tokens.py        # 토큰 자료구조 테스트
│   ├── test_lexer.py         # 어휘 분석기 테스트
│   ├── test_parser.py        # 구문 분석기 테스트
│   ├── test_semantic.py      # 의미 분석기 정상/에러 케이스 테스트
│   └── test_ir.py            # IR 생성기 스키마 및 수치 일치 검증 테스트
│
└── output/                   # 컴파일 및 백엔드 실행 결과물 (*_ir.json, *.wav, *.musicxml, *.mid)
```

## DSL 문법 및 언어 명세

### 1. 주요 문법 요소

- **메타데이터 (`meta`)**: `title`, `bpm`, `time` 선언
- **패턴 (`pattern`)**: 재사용 가능한 리듬/멜로디 조각 정의 후 마디 내 `@패턴명`으로 호출 (일반 음표와 혼합 및 셈여림·헤어핀 수식어 결합 가능)
- **트랙 (`track`)**: `instrument = piano` 또는 `instrument = drum` 지정
- **음표, 화음, 쉼표**: 단일 음 `C4:4.`, 임시표 `F#4:4` / `Bb4:4`, 화음 `[C4, E4, G4]:4`, 드럼 `[KICK, HIHAT]:8`, 쉼표 `R:4`
- **연주 지시어**:
  - 셈여림: `pp`, `p`, `mp`, `mf`, `f`, `ff`
  - 헤어핀: 크레셴도 `< ... >`, 데크레셴도 `<< ... >>`
  - 아티큘레이션: 스타카토 `!` (개별 음표 전용)
- **흐름 제어**: 도돌이표 블록 `repeat { ... }` (중첩 불가), 마디 끝 `fine`, 트랙 내 `dc` (D.C. al Fine)

### 2. EBNF 문법 요약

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

### 3. 의미 분석(Semantic Analysis) 검증 규칙

- **`meta` 검증**: `meta` 블록은 정확히 1개 존재해야 하며, `title`·`bpm`·`time` 필수 포함 및 중복 금지, `bpm > 0`, 박자표 분모는 2의 거듭제곱이어야 합니다.
- **심볼 테이블 검증**: `pattern` 및 `track` 이름 중복 금지, 미선언 `@pattern` 호출, 패턴 간 순환 참조, 그리고 `@pattern` 호출부 수식어와 패턴 내부 첫/마지막 음표 수식어의 충돌을 차단합니다.
- **트랙·악기·음역 제한**: `piano` 트랙에는 일반 음높이(MIDI `0`~`127`, 즉 `C-1`~`G9`)와 쉼표만 허용되며, `drum` 트랙에는 드럼 토큰(`KICK`, `SNARE`, `HIHAT`, `CRASH`)과 쉼표만 허용됩니다.
- **박자 및 제어 흐름 검증**: 각 마디의 박자 합은 `meta`의 박자표와 일치해야 하며, 모든 트랙의 총 마디 수와 제어 흐름 구조가 동일해야 합니다. 또한 헤어핀의 짝 일치·중첩 금지와 `dc` 사용 시 `fine` 존재 여부를 검증합니다.

### 4. 이중 IR(Dual IR) 설계

- **`score_ir`**: 악보 표기용 표현으로, `@pattern`만 전개하고 `repeat_start`·`repeat_end`·`fine`·`dc` 플래그와 헤어핀 마커(`cresc_start`/`cresc_end`/`decresc_start`/`decresc_end`)를 보존합니다. 백엔드(`score_backend.py`)에서 드럼 트랙은 퍼커션 음자리표와 `x` 음표 머리 등 표준 드럼 악보 기보법으로 렌더링됩니다.
- **`audio_ir`**: 오디오 합성용 표현으로, `repeat`(2회)과 `D.C. al Fine` 흐름을 시간축(`start_beat`)으로 완전히 전개(unroll)하고, 스타카토는 길이를 `0.5`배로 축소하며, 셈여림(`pp`=30, `p`=45, `mp`=60, `mf`=75, `f`=100, `ff`=115)과 헤어핀 구간의 `velocity` 선형 보간을 계산합니다.

## 실행 명령어

모든 명령어는 프로젝트 루트(`MusicProject/`)에서 실행합니다.

```bash
# 1. 전체 컴파일 파이프라인 실행 (DSL -> IR JSON + MusicXML + MIDI + WAV 생성)
python main.py examples/airplane.dsl --no-play
python main.py examples/star.dsl
python main.py examples/baby_shark.dsl

# 출력 폴더를 별도로 지정할 경우 (-o 옵션)
python main.py examples/airplane.dsl -o output --no-play

# 2. 단계별 단위 및 통합 테스트 실행
python tests/test_tokens.py
python tests/test_lexer.py examples/airplane.dsl examples/star.dsl examples/baby_shark.dsl
python tests/test_parser.py
python tests/test_semantic.py
python tests/test_ir.py

# 3. 에러 테스트용 DSL 실행 (단계별 예외 메시지 및 위치 출력 확인)
# 개별 파일 실행 예시
python main.py examples/errors/semantic_measure_beat_mismatch.dsl --no-play

# examples/errors/ 내 전체 에러 케이스 일괄 실행
python -c "import glob, subprocess; [subprocess.run(['python', 'main.py', f, '--no-play']) for f in sorted(glob.glob('examples/errors/*.dsl'))]"

# 4. 생성된 IR JSON 파일을 이용한 백엔드 단독 실행 (main.py 실행 후)
python audio_backend.py output/airplane_ir.json
python score_backend.py output/airplane_ir.json
```
