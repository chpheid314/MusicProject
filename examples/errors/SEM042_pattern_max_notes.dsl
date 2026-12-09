meta {
    title: "Error Test";
    bpm: 120;
    time: 4/4;
}

pattern p1 {
    C4:4 D4:4
}

pattern p2 {
    @p1 @p1
}

pattern p3 {
    @p2 @p2
}

pattern p4 {
    @p3 @p3
}

pattern p5 {
    @p4 @p4
}

pattern p6 {
    @p5 @p5
}

pattern p7 {
    @p6 @p6
}

pattern p8 {
    @p7 @p7
}

pattern p9 {
    @p8 @p8
}

pattern p10 {
    @p9 @p9
}

pattern p11 {
    @p10 @p10
}

pattern p12 {
    @p11 @p11
}

pattern p13 {
    @p12 @p12
}

pattern p14 {
    @p13 @p13
}

track Piano (instrument = piano) {
    | mf @p14 < E4:4 F4:4 > fine |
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
