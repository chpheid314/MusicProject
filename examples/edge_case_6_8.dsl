// Edge Case Study (6/8 time, nested patterns, and rest-ending hairpins)
meta {
    title: "Edge Case Waltz";
    bpm: 120;
    time: 6/8;
}

// 1.5-beat pattern ending with a rest
pattern motif_with_rest {
    C4:8 E4:8 R:8
}

// 3.0-beat nested pattern
pattern nested_phrase {
    @motif_with_rest D4:4.
}

pattern drum_68 {
    [KICK, HIHAT]:8 HIHAT:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // Measure 1: Crescendo ending on a rest-terminated pattern
    | < @motif_with_rest > [G4, B4, D5]:4. |
    // Measure 2: Dynamic modifier on nested pattern
    | mf @nested_phrase |
    // Measure 3: Chord decrescendo, staccato, and Fine
    | << [C5, E5, G5]:4. [B4, D5, G5]:8! [A4, C5, E5]:8! [G4, B4, D5]:8! >> fine |

    // Measure 4: 16th-note passage inside repeat block
    repeat {
        | f A4:16 B4:16 C5:16 D5:16 E5:16 F#5:16 G5:4. |
    }

    dc
}

track Drums (instrument = drum) {
    | @drum_68 |
    | @drum_68 |
    | @drum_68 fine |
    repeat {
        | @drum_68 |
    }
    dc
}