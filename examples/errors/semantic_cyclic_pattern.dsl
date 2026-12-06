meta {
    title: "Cyclic Pattern Error";
    bpm: 120;
    time: 4/4;
}

pattern pat_a {
    C4:2 @pat_b
}

pattern pat_b {
    D4:2 @pat_a
}

track Piano (instrument = piano) {
    | @pat_a |
}