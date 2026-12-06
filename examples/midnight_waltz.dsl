// Midnight Waltz (3/4 time, chords, accidentals, hairpins, and @pattern modifiers)
meta {
    title: "Midnight Waltz";
    bpm: 132;
    time: 3/4;
}

// 2-beat accompaniment patterns
pattern waltz_arp {
    A3:8 E4:8 A4:8 C5:8
}

pattern drum_waltz {
    [KICK, HIHAT]:4 [SNARE, HIHAT]:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // [Part A: Measures 1-4]
    | mp @waltz_arp [B4, E5]:4 |
    | < C5:4. B4:8 [G#4, D5]:4 > |
    | f [A4, C5, E5]:4! [Bb4, D5, F5]:4! [G#4, B4, E5]:8 R:8 |
    | << [A4, C5, E5]:4 [E4, A4, C5]:4 >> p A4:4 fine |

    // [Part B: Measures 5-6] Repeat section
    repeat {
        | pp D5:8 E5:8 F5:8 mf E5:8 D5:8 C#5:8 |
        | ff [D5, F5, A5]:4! [Eb5, G5, Bb5]:4! [E5, G#5, B5]:4! |
    }

    // Return to Part A and stop at measure 4 (Fine)
    dc
}

track Drums (instrument = drum) {
    // [Part A: Measures 1-4]
    | @drum_waltz HIHAT:8 HIHAT:8 |
    | @drum_waltz [SNARE, HIHAT]:4 |
    | [KICK, CRASH]:4! [SNARE, HIHAT]:4! SNARE:8 R:8 |
    | @drum_waltz [KICK, CRASH]:4 fine |

    // [Part B: Measures 5-6]
    repeat {
        | @drum_waltz [SNARE, HIHAT]:8 SNARE:8 |
        | [KICK, SNARE]:4! [KICK, SNARE]:4! [KICK, CRASH]:4! |
    }

    dc
}