// 1. 곡 전체 메타데이터 설정
meta {
    title: "Twinkle Little Star";
    bpm: 120;
    time: 4/4;
}

// 2. 재사용 가능한 패턴 정의 (심볼 테이블 등록용 - 확장성 핵심!)
pattern drum_basic {
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
    [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8
}

// 3. 트랙별 악보 작성
track RightHand (instrument = piano) {
    // [A 파트] 도도솔솔 라라솔~ / 파파미미 레레도~
    | p C4:4 C4:4 < G4:4! G4:4 > |
    | f A4:4 A4:4 G4:2 |
    | F4:4 F4:4 E4:4 E4:4 |
    | D4:4 D4:4 C4:2 fine |         // 처음 연주할 땐 통과하고, D.C.로 돌아왔을 때 여기서 곡 종료!

    // [B 파트] 솔솔파파 미미레~ (도돌이표로 2번 반복)
    repeat {
        | G4:4 G4:4 F4:4 F4:4 |
        | E4:4 E4:4 D4:2 |
    }
    
    // [다카포] B 파트 반복이 끝나면 맨 처음(A 파트)으로 돌아감
    dc
}

track Drums (instrument = drum) {
    // [A 파트] 4마디 (RightHand의 A 파트와 동일한 마디 수)
    | @drum_basic |
    | @drum_basic |
    | @drum_basic |
    | [KICK, HIHAT]:8 HIHAT:8 [SNARE, HIHAT]:8 HIHAT:8 [KICK, CRASH]:2 fine |

    // [B 파트] 2마디 (도돌이표로 2번 반복)
    repeat {
        | @drum_basic |
        | @drum_basic |
    }

    // [다카포] A 파트 처음으로 돌아가서 4번째 마디의 fine에서 종료
    dc
}
