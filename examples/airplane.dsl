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
    // 1~2마디: 떴다 떴다 비행기 (점4분음표 + 8분음표 부점 리듬)
    | mf E4:4. D4:8 C4:4 D4:4 |
    | E4:4 E4:4 E4:2 |

    // 3~4마디: 날아라 날아라 (스타카토 + 4분쉼표)
    | D4:4! D4:4! D4:2 |
    | E4:4 G4:4 G4:4 R:4 |

    // 5~6마디: 높이 높이 날아라 (크레센도 적용)
    | < E4:4. D4:8 C4:4 D4:4 |
    | E4:4 E4:4 E4:2 > |

    // 7~8마디: 우리 비행기 (점2분음표 + 4분쉼표 마무리)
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