// A Minor Tango-Waltz: 모든 문법 및 음악 요소 통합 쇼케이스
meta {
    title: "Midnight Waltz";
    bpm: 132;
    time: 3/4;
}

// 2박짜리 반주 아르페지오 및 드럼 패턴 (3/4박자 마디 안에서 1박 음표/화음과 혼합 사용)
pattern waltz_arp {
    A3:8 E4:8 A4:8 C5:8
}

pattern drum_waltz {
    [KICK, HIHAT]:4 [SNARE, HIHAT]:8 HIHAT:8
}

track RightHand (instrument = piano) {
    // [A 파트: 1~4마디] 여리게 시작해 크레셴도로 고조된 뒤, 스타카토와 데크레셴도로 마무리
    | mp @waltz_arp [B4, E5]:4 |
    | < C5:4. B4:8 [G#4, D5]:4 > |
    | f [A4, C5, E5]:4! [Bb4, D5, F5]:4! [G#4, B4, E5]:8 R:8 |
    | << [A4, C5, E5]:4 [E4, A4, C5]:4 >> p A4:4 fine |

    // [B 파트: 5~6마디] 도돌이표 구간 (pp에서 ff까지 반음계적 긴장감 고조)
    repeat {
        | pp D5:8 E5:8 F5:8 mf E5:8 D5:8 C#5:8 |
        | ff [D5, F5, A5]:4! [Eb5, G5, Bb5]:4! [E5, G#5, B5]:4! |
    }

    // B 파트 2회 반복 후 처음으로 돌아가 4마디(fine)에서 종료
    dc
}

track Drums (instrument = drum) {
    // [A 파트: 1~4마디]
    | @drum_waltz HIHAT:8 HIHAT:8 |
    | @drum_waltz [SNARE, HIHAT]:4 |
    | [KICK, CRASH]:4! [SNARE, HIHAT]:4! SNARE:8 R:8 |
    | @drum_waltz [KICK, CRASH]:4 fine |

    // [B 파트: 5~6마디]
    repeat {
        | @drum_waltz [SNARE, HIHAT]:8 SNARE:8 |
        | [KICK, SNARE]:4! [KICK, SNARE]:4! [KICK, CRASH]:4! |
    }

    dc
}