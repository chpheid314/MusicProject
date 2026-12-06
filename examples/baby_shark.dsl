// 핑크퐁 '상어 가족' (첨부 악보 1~24마디 기준, 다장조 / 임시표 생략 버전)
meta {
    title: "Baby Shark";
    bpm: 115;
    time: 4/4;
}

// 2박짜리 핵심 리듬 패턴 ("뚜 루 룻" / "뚜 루 룻 + 8분쉼표")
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
    // [1~4마디] 아기 상어 뚜루룻 / 뚜루 귀여운 뚜루룻 / 뚜루 바닷속 뚜루룻 / 뚜루 아기 상어
    | mp D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [5~8마디] 엄마 상어 뚜루룻 / 뚜루 어여쁜 뚜루룻 / 뚜루 바닷속 뚜루룻 / 뚜루 엄마 상어
    | D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [9~12마디] 아빠 상어 뚜루룻 / 뚜루 힘이스엔 뚜루룻 / 뚜루 바닷속 뚜루룻 / 뚜루 아빠 상어
    | mf D4:4 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |

    // [13~16마디] 할머니 상어 뚜루룻 / 뚜루 자상한 뚜루룻 / 뚜루 바닷속 뚜루룻 / 뚜루 할머니 상어
    | D4:8 D4:8 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:16 G4:16 F#4:4! F#4:8! R:8 |

    // [17~20마디] 할아버지 상어 뚜루룻 / 뚜루 멋있는 뚜루룻 / 뚜루 바닷속 뚜루룻 / 뚜루 할아버지 상어
    | D4:8 D4:8 E4:8 E4:8 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:16 G4:16 G4:16 G4:16 F#4:4! F#4:8! R:8 |

    // [21~24마디] 우리는 뚜루룻 / 뚜루 바다의 뚜루룻 / 뚜루 사냥꾼 뚜루룻 / 뚜루 상어 가족
    | < D4:8 D4:8 E4:4 @shark_motif |
    | G4:8 G4:8 D4:8 E4:8 > @doo_end |
    | f G4:8 G4:8 D4:8 E4:8 @doo_end |
    | G4:8 G4:8 G4:8 G4:8 F#4:4! F#4:8! R:8 |
}

track Drums (instrument = drum) {
    // [1~4마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [5~8마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [9~12마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [13~16마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [17~20마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |

    // [21~24마디]
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half @drum_half |
    | @drum_half [KICK, CRASH]:4 [SNARE, CRASH]:8 R:8 |
}