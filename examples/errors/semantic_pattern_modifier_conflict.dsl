meta {
    title: "Pattern Modifier Conflict";
    bpm: 120;
    time: 4/4;
}

pattern soft_motif {
    p C4:2 D4:2
}

track Piano (instrument = piano) {
    | f @soft_motif |
}