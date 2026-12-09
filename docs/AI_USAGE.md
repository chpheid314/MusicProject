# AI Usage Documentation

## 1. AI Tools Used by Phase

- **Core Specifications (Manual):** We manually designed the initial DSL grammar and the Intermediate Representation (IR) schema structured to feed into an output backend that generates MusicXML, MIDI, and WAV files.
- **Implementation & Backend (Gemini & ChatGPT):** Aside from defining the initial DSL and IR specifications, we used Gemini and ChatGPT incrementally across the remaining implementation stages—including the lexer, parser, semantic analyzer, IR generator, and the MusicXML/MIDI/WAV synthesis backend.

## 2. Example Where AI Was Helpful

- **Propagating Changes Across Dependent Code:** Whenever we modified or refined a specific part of the codebase, manually tracking down every downstream file and function affected by that change was tedious and error-prone. The AI proved highly effective at scanning broadly across the repository and identifying all dependent components that required corresponding updates.

## 3. Example Where AI Was Wrong (and How We Fixed It)

- **Redundant Token Validation in the Parser:** When implementing the parser for top-level DSL blocks, the AI wrote code that checked the same token twice. Specifically, the top-level dispatcher checked whether the current block keyword's `TokenType` was `META`, `PATTERN`, or `TRACK` to branch into the corresponding handler function, and the very first line of each handler function checked that exact `TokenType` a second time.
- **Detection & Fix:** We identified this duplicate check while reading through the parser code line by line from start to finish, and manually refactored the functions so that each top-level token type is validated only once.

## 4. Testing Strategy

- **Exhaustive Error-Case Verification:** Alongside manual testing, we prompted an LLM to generate targeted DSL programs designed to trigger every individual error condition defined in our compiler. We then executed each generated DSL input directly to verify whether the corresponding error actually occurred.
- **Removing Unreachable Errors:** Through this execution-based review, we discovered one error case in the codebase that could never be triggered under any valid or invalid input, and removed it.

## 5. Files We Can Explain Line by Line

1. `lexer.py`
2. `ir_generator.py`
