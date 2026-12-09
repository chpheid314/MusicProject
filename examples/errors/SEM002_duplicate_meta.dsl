meta {
    title: "Error Test";
    bpm: 120;
    time: 4/4;
}

meta {
    title: "Duplicate Meta";
    bpm: 120;
    time: 4/4;
}

pattern p1 {
    C4:4 D4:4
}

track Piano (instrument = piano) {
    | mf @p1 < E4:4 F4:4 > fine |
    repeat {
        | G4:2 A4:2 |
    }
    dc
}

track Drums (instrument = drum) {
    | KICK:2 SNARE:2 fine |
    repeat {
        | HIHAT:2 CRASH:2 |
    }
    dc
}
