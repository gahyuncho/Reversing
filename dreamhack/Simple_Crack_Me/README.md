이 문제는 사용자에게 숫자를 받아 정해진 방법으로 입력값을 검증하여 correct 또는 wrong을 출력하는 프로그램이 주어집니다.

해당 바이너리를 분석하여 correct를 출력하는 10진수 양수 값을 찾으세요!

플래그는 DH{정답이되는10진수양수값} 입니다.

예시) 입력값이 12345678일 경우 플래그는 DH{12345678} 입니다.

write-up

# [Dreamhack] simple crack me

## 1. 기본 개념

``main`이 안 보일 때(stripped 바이너리):`
`- `entry` 함수에서 `__libc_start_main(첫 번째 인자, ...)`의 첫 번째 인자가 `main``
`- 또는 성공 문자열(`Congrats!` 등)을 Defined Strings에서 찾아 **References → Show References to**로 사용 위치를 추적` 
=> Window -> Defined Strings -> 찾기 -> 그 문자열에서 xref 누르면 함수로 이동됨


## 2. 프로그램 분석

## 2-1. Ghidra import 하기

import 해서 파일을 들어가본다. 
근데 main이 없다
1. Window → Defined Strings에서 Correct!를 더블클릭 → Listing이 문자열 위치(004b6007)로 이동
2. 그 줄 오른쪽에 있는 XREF[2]: FUN_00401... 을 더블클릭 → 이 문자열을 쓰는 코드 위치로 이동
3. 커서가 FUN_00401ad5 안으로 들어가니까 Decompile 창이 그 함수를 표시


** XREF는 "이 데이터를 참조하는 곳"이라는 뜻


# 2-2. 데이터 흐름 정리


![Correct! 문자열 XREF로 찾은 검사 함수](images/ghidra_main.png)

성공 조건은 
```c
local_14 = 0;
FUN_0040bb20(&DAT_004b6004, &local_14);   // scanf("%d", &input)
bVar1 = local_14 != 0x13371337;
if (bVar1) printf("%x is wrong x(\n", local_14);
else       puts("Correct!");
```

여기서 

- DAT_004b6004의 바이트가 25 64 00, 즉 "%d"라서 FUN_0040bb20은 scanf
=> 바이트를 ASCII 표로 바꾸면 됨

```c
bVar1 = local_14 != 0x13371337;   // 입력이 0x13371337과 "다르면" true
if (bVar1) → "%x is wrong"        // 다르면 실패
else       → "Correct!"           // 같으면 성공
```

따라서 0x13371337이여야함을 알 수 있음

# 3. 해결

- 입력 형식: scanf("%d") → 10진수로 넣어야 함
- 변환: 0x13371337 = 322376503
   (최상위 비트가 0이라 양수 그대로)
- 입력: 322376503 → "Correct!"









