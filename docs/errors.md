# Compiler Error Reference

All compilation errors are formatted as `<file>:<line>:<column>: error [<CODE>]: <message>` and exit with status code `2`.

## Lexical Errors (`LEX`)

| Code     | Phase         | Description                                                         | Example Trigger                    |
| :------- | :------------ | :------------------------------------------------------------------ | :--------------------------------- |
| `LEX001` | Input / Lexer | Source file is missing, unreadable, or contains invalid UTF-8 bytes | `./run.sh --phase lex garbage.src` |
| `LEX002` | Input / Lexer | Source file is empty or contains only whitespace/comments           | `./run.sh --phase lex empty.src`   |
| `LEX003` | Lexer         | Invalid escape sequence inside a string literal                     | `title: "Bad \q Escape";`          |
| `LEX004` | Lexer         | String literal reaches newline or EOF without a closing `"`         | `title: "Unterminated;`            |
| `LEX005` | Lexer         | Character not recognized by the miniMusic alphabet                  | `bpm: 120$;`                       |

## Syntax / Parse Errors (`PAR`)

| Code     | Phase  | Description                                                                                                                           | Example Trigger                    |
| :------- | :----- | :------------------------------------------------------------------------------------------------------------------------------------ | :--------------------------------- |
| `PAR001` | Parser | Unexpected top-level token (expected `meta`, `pattern`, or `track`)                                                                   | `C4:4` outside any block           |
| `PAR002` | Parser | Missing or unexpected syntactic token/delimiter (`{`, `}`, `(`, `)`, `[`, `]`, `:`, `;`, `/`, `=`, `\|`, `@`, literal, or identifier) | `bpm: 120` (missing `;`)           |
| `PAR003` | Parser | Unknown property key inside `meta` block                                                                                              | `tempo: 120;` inside `meta`        |
| `PAR004` | Parser | Empty `pattern` declaration body                                                                                                      | `pattern p1 { }`                   |
| `PAR005` | Parser | Unexpected token inside `track` body (expected `\|`, `repeat`, or `dc`)                                                               | `C4:4` outside `\| ... \|`         |
| `PAR006` | Parser | Nested `repeat` block inside another `repeat` block                                                                                   | `repeat { repeat { \| C4:1 \| } }` |
| `PAR007` | Parser | `dc` directive placed inside a `repeat` block                                                                                         | `repeat { \| C4:1 \| dc }`         |
| `PAR008` | Parser | Empty `repeat` block                                                                                                                  | `repeat { }`                       |
| `PAR009` | Parser | Empty measure (`\| \|` or `\| fine \|`)                                                                                               | `\| \|`                            |
| `PAR010` | Parser | Duplicate modifier on a note or pattern call (dynamic, hairpin, or staccato)                                                          | `mf f C4:4` or `C4:4!!`            |
| `PAR011` | Parser | Staccato `!` applied directly to a `@pattern` call                                                                                    | `@p1!`                             |
| `PAR012` | Parser | Invalid token inside chord brackets `[...]` (expected pitch or drum token)                                                            | `[C4, R]:4` or `[]:4`              |
| `PAR013` | Parser | Chord `[...]` contains fewer than two notes                                                                                           | `[C4]:4`                           |
| `PAR014` | Parser | Closing hairpin (`>` or `>>`) placed before a note or pattern call                                                                    | `> C4:4`                           |
| `PAR015` | Parser | Expected note, rest, chord, or `@pattern` inside a measure                                                                            | `\| C4:4 : \|`                     |

## Semantic Errors (`SEM`)

| Code     | Phase    | Description                                                                            | Example Trigger                            |
| :------- | :------- | :------------------------------------------------------------------------------------- | :----------------------------------------- |
| `SEM001` | Semantic | Missing required `meta` block                                                          | Program with only `track`                  |
| `SEM002` | Semantic | Duplicate `meta` block                                                                 | Two `meta { ... }` blocks                  |
| `SEM003` | Semantic | Duplicate property key inside `meta` block                                             | Two `bpm:` entries in `meta`               |
| `SEM004` | Semantic | Non-positive `bpm` value (`bpm <= 0`)                                                  | `bpm: 0;`                                  |
| `SEM005` | Semantic | Non-positive time signature numerator (`numerator <= 0`)                               | `time: 0/4;`                               |
| `SEM006` | Semantic | Time signature denominator is not a power of 2                                         | `time: 4/3;`                               |
| `SEM007` | Semantic | Missing required `title`, `bpm`, or `time` property in `meta`                          | `meta { title: "A"; bpm: 120; }`           |
| `SEM008` | Semantic | Duplicate `pattern` declaration name                                                   | Two `pattern p1` blocks                    |
| `SEM009` | Semantic | Reference to an undefined `@pattern`                                                   | `\| @missing_pat \|`                       |
| `SEM010` | Semantic | Cyclic `@pattern` reference chain                                                      | `pattern a { @b } pattern b { @a }`        |
| `SEM011` | Semantic | Conflicting dynamic or hairpin modifier between `@pattern` call and pattern definition | `pattern p { f C4:1 }` called with `mp @p` |
| `SEM012` | Semantic | Note duration denominator is not a power of 2                                          | `\| C4:3 \|`                               |
| `SEM013` | Semantic | Program contains no `track` blocks                                                     | Only `meta` block present                  |
| `SEM014` | Semantic | Duplicate `track` declaration name                                                     | Two `track Piano` blocks                   |
| `SEM015` | Semantic | Unsupported instrument identifier (expected `piano` or `drum`)                         | `instrument = violin`                      |
| `SEM016` | Semantic | `dc` directive appears before any measure in a track                                   | `track P (instrument = piano) { dc }`      |
| `SEM017` | Semantic | Duplicate `dc` directive in a track                                                    | `\| C4:1 \| dc dc`                         |
| `SEM018` | Semantic | `dc` directive is not the final element in a track                                     | `\| C4:1 \| dc \| D4:1 \|`                 |
| `SEM019` | Semantic | `fine` marking placed inside a `repeat` block                                          | `repeat { \| C4:1 fine \| }`               |
| `SEM020` | Semantic | Track total measure count differs from other tracks                                    | Track 1 has 2 measures, Track 2 has 1      |
| `SEM021` | Semantic | Track `repeat`/`fine`/`dc` control flow structure differs from other tracks            | Track 1 uses `repeat`, Track 2 does not    |
| `SEM022` | Semantic | Multiple `fine` markings in a single track                                             | `\| C4:1 fine \| \| D4:1 fine \|`          |
| `SEM023` | Semantic | `dc` used in a track without a `fine` marking                                          | `\| C4:1 \| dc`                            |
| `SEM024` | Semantic | Measure beat sum does not match the `meta` time signature                              | `\| C4:4 D4:4 \|` in `4/4` time            |
| `SEM025` | Semantic | Open hairpin crosses into a `repeat` block                                             | `\| < C4:1 \| repeat { \| D4:1 > \| }`     |
| `SEM026` | Semantic | Hairpin opened inside a `repeat` block is not closed before block end                  | `repeat { \| < C4:1 \| } \| D4:1 > \|`     |
| `SEM027` | Semantic | Nested hairpin (`<` or `<<` opened while another hairpin is active)                    | `\| < C4:2 < D4:2 > > \|`                  |
| `SEM028` | Semantic | Unmatched closing hairpin (`>` or `>>` without an open hairpin)                        | `\| C4:2 D4:2 > \|`                        |
| `SEM029` | Semantic | Mismatched hairpin pair (`<` closed with `>>` or `<<` closed with `>`)                 | `\| < C4:2 D4:2 >> \|`                     |
| `SEM030` | Semantic | Unclosed hairpin at the end of a track                                                 | `\| < C4:1 \|`                             |
| `SEM031` | Semantic | Unclosed hairpin when playback ends at `fine` after `D.C.`                             | `\| < C4:1 fine \| \| D4:1 > \| dc`        |
| `SEM032` | Semantic | Duplicate pitch inside a chord                                                         | `\| [C4, C4]:1 \|`                         |
| `SEM033` | Semantic | Drum tokens and musical pitches mixed in the same chord                                | `pattern p { [C4, KICK]:4 }`               |
| `SEM034` | Semantic | Drum token used inside a `piano` track                                                 | `\| KICK:1 \|` in `piano` track            |
| `SEM035` | Semantic | Musical pitch token used inside a `drum` track                                         | `\| C4:1 \|` in `drum` track               |
| `SEM036` | Semantic | Pitch MIDI number is outside the supported `0..127` (`C-1`..`G9`) range                | `\| G#9:1 \|` or `\| C-2:1 \|`             |
