// Twinkle Little Star (repeat block, Fine, and D.C. al Fine)
meta {
    title: "Twinkle Little Star";
    bpm: 120;
    time: 4/4;
}

pattern drum_basic {
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // [Part A: Measures 1-4]
    | p C4:4 C4:4 < G4:4! G4:4 > |
    | f A4:4 A4:4 G4:2 |
    | F4:4 F4:4 E4:4 E4:4 |
    | D4:4 D4:4 C4:2 fine |         // End here after D.C. jump

    // [Part B: Measures 5-6] Repeated twice
    repeat {
        | G4:4 G4:4 F4:4 F4:4 |
        | E4:4 E4:4 D4:2 |
    }

    // Return to Part A and stop at Fine
    dc
}

track Drums (instrument = drum) {
    // [Part A: Measures 1-4]
    | @drum_basic |
    | @drum_basic |
    | @drum_basic |
    | [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8 [KICK, CRASH]:2 fine |

    // [Part B: Measures 5-6]
    repeat {
        | @drum_basic |
        | @drum_basic |
    }

    dc
}