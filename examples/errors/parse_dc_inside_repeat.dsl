meta {
    title: "DC Inside Repeat Error";
    bpm: 120;
    time: 4/4;
}

track Piano (instrument = piano) {
    | C4:1 fine |
    repeat {
        | D4:1 |
        dc
    }
}