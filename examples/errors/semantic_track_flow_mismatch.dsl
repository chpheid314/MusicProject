meta {
    title: "Track Flow Mismatch Error";
    bpm: 120;
    time: 4/4;
}

track RightHand (instrument = piano) {
    repeat {
        | C4:1 |
        | D4:1 |
    }
}

track LeftHand (instrument = piano) {
    | C3:1 |
    | G3:1 |
}