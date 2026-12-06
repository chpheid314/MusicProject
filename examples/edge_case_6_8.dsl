// 6/8박자 + 쉼표 종료 패턴 헤어핀 + 중첩 패턴 수식어 엣지 케이스 검증용
meta {
    title: "Edge Case Waltz";
    bpm: 120;
    time: 6/8;
}

// 1.5박 패턴 (끝 음표가 쉼표 R:8인 경우)
pattern motif_with_rest {
    C4:8 E4:8 R:8
}

// 3.0박 중첩 패턴
pattern nested_phrase {
    @motif_with_rest D4:4.
}

pattern drum_68 {
    [KICK, HIHAT]:8 HIHAT:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // 1마디: 쉼표로 끝나는 패턴에 크레셴도(< ... >) 적용
    | < @motif_with_rest > [G4, B4, D5]:4. |
    // 2마디: 중첩 패턴에 셈여림(mf) 적용
    | mf @nested_phrase |
    // 3마디: 화음 데크레셴도 + 스타카토 + fine
    | << [C5, E5, G5]:4. [B4, D5, G5]:8! [A4, C5, E5]:8! [G4, B4, D5]:8! >> fine |

    // 4마디: 16분음표 패시지 도돌이표
    repeat {
        | f A4:16 B4:16 C5:16 D5:16 E5:16 F#5:16 G5:4. |
    }

    dc
}

track Drums (instrument = drum) {
    | @drum_68 |
    | @drum_68 |
    | @drum_68 fine |
    repeat {
        | @drum_68 |
    }
    dc
}