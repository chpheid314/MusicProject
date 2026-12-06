meta {
    title: "Airplane";
    bpm: 120;
    time: 4/4;
}

pattern drum_groove {
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // Measures 1-2: Dotted rhythm
    | mf E4:4. D4:8 C4:4 D4:4 |
    | E4:4 E4:4 E4:2 |

    // Measures 3-4: Staccato and quarter rest
    | D4:4! D4:4! D4:2 |
    | E4:4 G4:4 G4:4 R:4 |

    // Measures 5-6: Crescendo phrase
    | < E4:4. D4:8 C4:4 D4:4 |
    | E4:4 E4:4 E4:2 > |

    // Measures 7-8: Closing phrase
    | f D4:4. D4:8 E4:4 D4:4 |
    | C4:2. R:4 |
}

track Drums (instrument = drum) {
    | @drum_groove |
    | @drum_groove |
    | @drum_groove |
    | [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8 [KICK, CRASH]:4 R:4 |

    | @drum_groove |
    | @drum_groove |
    | @drum_groove |
    | [KICK, CRASH]:2. R:4 |
}