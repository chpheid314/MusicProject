meta {
    title: "Pattern Staccato Error";
    bpm: 120;
    time: 4/4;
}

pattern motif {
    C4:4 D4:4 E4:4 F4:4
}

track Piano (instrument = piano) {
    | @motif! |
}