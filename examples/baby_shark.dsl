// Baby Shark (accidentals, crescendo, and mixed @pattern calls)
meta {
    title: "Baby Shark";
    bpm: 115;
    time: 4/4;
}

// 2-beat rhythmic motifs
pattern shark_motif {
    G4:8 G4:8 G4:8 G4:16 G4:16
}

pattern doo_end {
    G4:8 G4:8 G4:16 G4:16 R:8
}

pattern drum_half {
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // [Measures 1-4]
    | mp D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [Measures 5-8]
    | D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [Measures 9-12]
    | mf D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [Measures 13-16]
    | D4:8 D4:8 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:16 G4:16 F#4:4! F#4:8! R:8 |

    // [Measures 17-20]
    | D4:8 D4:8 E4:8 E4:8 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:16 G4:16 G4:16 G4:16 F#4:4! F#4:8! R:8 |

    // [Measures 21-24]
    | < D4:8 D4:8 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 > @doo_end |
    | f G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |
}

track Drums (instrument = drum) {
    // [Measures 1-4]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [Measures 5-8]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [Measures 9-12]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [Measures 13-16]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [Measures 17-20]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [Measures 21-24]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |
}