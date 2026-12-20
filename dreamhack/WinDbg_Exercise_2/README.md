# [Dreamhack] WinDbg Exercise 2

> 입력이 플래그와 같으면 `Correct!`, 다르면 `Wrong!`을 출력하는 바이너리.
> 플래그 형식은 `DH{...}` 입니다.

## 1. 기본 개념

`pdb 없는 바이너리`
- Exercise 1과 달리 pdb가 없음 → 함수 이름이 `FUN_140001a30`(Ghidra), `sub_140001970`(IDA)처럼 보임
- `main`은 이름 대신 흐름으로 찾음: `"FLAG: "` 출력 → 입력 → `Correct!`/`Wrong!` 분기
- 라이브러리 함수는 인자 모양으로 추측
  - 문자열 하나 출력 → `printf`
  - 형식 문자열(`%32s`) + 버퍼 주소 → `scanf`

`반환값 레지스터`
- x64에서 함수 반환값은 `rax`에 저장됨
- 1바이트(char) 반환값은 `rax`의 하위 1바이트인 **`al`**
- 함수가 끝나고 돌아온 직후 = **`call` 바로 다음 줄**에서 멈추면 `al`에 반환값이 들어 있음

`명령 달린 중단점`
```
bp 주소 "명령1; 명령2"
```
- 중단점에 걸릴 때마다 따옴표 안의 명령을 자동 실행
- 마지막에 `g`를 넣으면 멈추지 않고 계속 실행 → 반복문 안의 값을 한 번에 다 출력 가능
- 따옴표 안에 따옴표가 또 들어가면 `\"`로 이스케이프
- `bp`, 주소, 명령이 **한 줄**에 있어야 함

`시행착오`
1. V3가 exe를 막음 → CTF 바이너리 오탐. 문제 폴더만 예외 등록
2. Ghidra에 Exercise 1 파일이 열려 있었음 → 새 exe를 Import 해야 함
3. 따옴표 부분만 따로 입력 → `Syntax error`. `bp 주소`와 같은 줄에 붙여야 함
4. 결과에서 `DH`가 빠짐 → 명령 없는 bp로 이미 두 번 지나친 뒤 redefine해서 앞 두 글자가 사라짐. `.restart`, `bc *` 후 다시 하니 해결
   - 명령은 **멈추는 순간**에만 실행되므로, 이미 지나간 반복은 다시 안 찍힘


## 2. 프로그램 분석

## 2-1. 실행 결과

`FLAG: `를 출력하고 입력을 받은 뒤, 플래그와 같으면 `Correct!`, 다르면 `Wrong!` 출력

## 2-2. 데이터 흐름 정리

![Ghidra main Listing과 디컴파일](images/ghidra_main.png)

```c
printf("FLAG: ");
scanf("%32s", local_58);                     // input
lVar4 = 0;
uVar5 = 1;
do {
  uVar1 = FUN_140001000(DAT_140003288[lVar4]); // 데이터 1바이트 → 변환
  uVar3 = 0;
  if ((char)uVar1 == local_58[lVar4])         // 변환 결과와 입력 1글자 비교
    uVar3 = uVar5;
  lVar4 = lVar4 + 1;
  uVar5 = uVar3;
} while (lVar4 < 0x20);                        // 32번 반복
if (uVar3 == 0) printf("Wrong!\n");
else            printf("Correct!\n");
```

- `DAT_140003288`: 32바이트 데이터
- `FUN_140001000`: 데이터 1바이트를 받아 플래그 1글자로 변환
- 반복할 때마다 **변환 결과(정답 1글자)** 와 입력 1글자를 비교

=> `FUN_140001000`이 반환할 때마다 `al`을 찍으면 플래그가 한 글자씩 나옴
   변환 로직을 거꾸로 풀 필요 없음


# 3. 해결

1. Ghidra Listing에서 `CALL FUN_00001000` 다음 줄 주소 확인 (Image Base를 0으로 바꾼 상태 → 화면 주소 = RVA)

```asm
00001a77  0f b6 0c 33   MOVZX  ECX, byte ptr [RBX + RSI]   ; DAT_140003288[i]
00001a7b  e8 80 f5 ff ff CALL  FUN_00001000
00001a80  33 d2         XOR    EDX, EDX                    ; ← 여기서 멈추면 AL = 반환값
00001a82  40 0f b6 cf   MOVZX  ECX, DIL
00001a86  3a 44 1c 20   CMP    AL, byte ptr [RSP + RBX + 0x20] ; 입력과 비교
```

2. WinDbg `파일 → Start debugging → Launch executable` → `windbg_exercise.exe`

3. `CALL` 다음 줄에 명령 달린 bp → 실행

```
bc *
bp windbg_exercise+0x1A80 ".printf \"%c\", @al; g"
g
```

4. 프로그램 콘솔 창에 아무 값이나 입력 → 반복문 32번 동안 `al`이 한 글자씩 출력됨

![명령 달린 bp로 플래그 출력](images/windbg_flag.png)

- 마지막 `ntdll!NtTerminateProcess`는 프로그램 정상 종료
- 플래그: DH{...}
