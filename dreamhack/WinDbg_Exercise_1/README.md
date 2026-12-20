# [Dreamhack] WinDbg Exercise 1

> 입력이 플래그와 같으면 `Correct!`, 다르면 `Wrong!`을 출력하는 바이너리.
> 플래그 형식은 `DH{...}` 입니다.

## 1. 기본 개념

`정적 분석 + 동적 분석`
- Ghidra(정적)로 **어디서 멈출지** 찾고, WinDbg(동적)로 **그 순간의 값**을 읽음
- 플래그 생성 로직을 거꾸로 안 풀어도, 비교하는 순간에는 완성된 플래그가 메모리에 있음

`PDB(디버그 심볼)`
- 바이너리와 소스를 연결하는 파일 → `FUN_...` 대신 `main`, `gen_flag` 같은 실제 이름으로 보임
- Ghidra: `File → Load PDB File...` → `exercise_lecture.pdb` 선택 → Load → `Analysis → Auto Analyze` 한 번 더
- Symbol Tree → Functions에 `main`, `gen_flag`가 보이면 성공 (강의는 IDA `File → Load file → PDB file...`)

`WinDbg 모듈 이름`
- 실행 파일 이름에서 확장자 뺀 것 → `exercise_lecture.exe` → **`exercise_lecture`**
- `lm`으로 확인, `x exercise_lecture!main`처럼 사용

`이미지 베이스, RVA, ASLR`
- **가상 주소(VA) = 이미지 베이스 + RVA**
- Windows는 ASLR 때문에 실행할 때마다 이미지 베이스가 바뀜 → Ghidra 주소를 그대로 쓰면 안 맞음
- RVA(베이스로부터 거리)는 항상 같음 → Ghidra에서 RVA 구하고 WinDbg에서 베이스에 더함
  - Ghidra 이미지 베이스: `Window → Memory Map` 첫 줄(Headers) = `0x140000000`
  - `Memory Map`의 집 아이콘(Set Image Base)을 0으로 하면 화면 주소 = RVA (IDA의 Rebase program)
- WinDbg에서는 `모듈이름+RVA`로 쓰면 베이스를 알아서 더해줌 → `bp exercise_lecture+0x1380`

`x64 Windows 호출 규약`
- 인자를 레지스터로 넘김 → **1번째 `rcx`, 2번째 `rdx`, 3번째 `r8`, 4번째 `r9`**
- `call` 직전에 멈추면 레지스터만 보고 인자를 알 수 있음

`WinDbg 명령어`
```
lm                 # 모듈 목록 (이름, 베이스 주소)
x 모듈!심볼         # 심볼 주소
bp 주소            # 중단점
bl                 # 중단점 목록
g                  # 다음 중단점까지 실행
p / t              # 한 줄 실행 (Step Over / Step Into)
gu                 # 지금 함수에서 빠져나오기 (Step Out)
da 주소            # 메모리를 문자열로 보기
.restart           # 처음부터 다시
```
- 레지스터는 `@` 붙이기 (`@rdx`)
- Disassembly에서 줄 클릭 후 **F7** = 그 줄까지 실행, **F9** = 그 줄에 bp

`시행착오`
1. 강의는 `Breakpoint 2 hit`인데 나는 `Breakpoint 0 hit` → 그냥 bp 번호(만든 순서)라 상관없음
2. 노란 줄(현재 위치)이 안 생김 → `scanf`에서 입력 대기 중이었음. 프로그램 콘솔 창에 입력해야 넘어감
3. 회색 줄 = 클릭해서 선택만 된 것, 빨간 줄 = bp 위치(현재 위치와 같으면 빨강으로 보임)
4. `g`를 막 누르다가 `ntdll!NtTerminateProcess`로 들어감 → 프로그램이 끝난 것. `.restart`로 다시 시작
5. 함수 안으로 들어가면 뒤로가기는 없음 → `gu`로 빠져나오기 (되돌리려면 Time Travel Debugging 필요)
6. Command 창에 한/영 전환 실수로 `zWW`가 입력돼 있었음 → 지우고 입력


## 2. 프로그램 분석

## 2-1. 실행 결과

`FLAG: `를 출력하고 입력을 받은 뒤, 플래그와 같으면 `Correct!`, 다르면 `Wrong!` 출력

## 2-2. 데이터 흐름 정리

![PDB 로드 후 Ghidra main 디컴파일](images/ghidra_main.png)

```c
printf("FLAG: ");
scanf("%23s", local_58);                  // input
gen_flag(local_98);                        // flag 생성
iVar1 = memcmp(local_58, local_98, 0x17); // input과 flag 23바이트 비교
if (iVar1 == 0) printf("Correct!");
else            printf("Wrong!");
```

- `local_58` = input (`scanf`로 받음, `[RSP+0x60]`)
- `local_98` = flag (`gen_flag`에 들어감, `[RSP+0x20]`)
- `gen_flag` 안: 스택에 23바이트 배열 `enc`를 채우고 반복문으로 변환해서 flag에 씀

=> `memcmp` 호출 순간에는 flag가 이미 완성돼 있음
   `call memcmp`에서 멈추고 **2번째 인자(`rdx`)** 를 읽으면 됨


# 3. 해결

1. Ghidra Listing에서 `call memcmp` 주소 확인 → RVA 계산

```asm
140001370  41 b8 17 00 00 00   MOV   R8D, 0x17               ; 3번째: 길이 23
140001376  48 8d 54 24 20      LEA   RDX, [RSP + 0x20]       ; 2번째: flag
14000137b  48 8d 4c 24 60      LEA   RCX, [RSP + 0x60]       ; 1번째: input
140001380  e8 3a 0e 00 00      CALL  memcmp
```

```
RVA = 0x140001380 - 0x140000000 = 0x1380
```

2. WinDbg `파일 → Start debugging → Launch executable` → `exercise_lecture.exe`
   (`ntdll!LdrpDoDebuggerBreak`에서 한 번 멈추는 건 정상)

3. `call memcmp`에 bp → 실행

```
bp exercise_lecture+0x1380
g
```

4. 프로그램 콘솔 창에 아무 값이나 입력 → `Breakpoint 1 hit`에서 멈춤

```
Breakpoint 1 hit
exercise_lecture!main+0x50:
00007ff6`25a41380 e83a0e0000      call    exercise_lecture!memcmp
```

5. 2번째 인자 `rdx`를 문자열로 읽기

```
da @rdx
```

![call memcmp에서 da @rdx로 플래그 확인](images/windbg_flag.png)

- 플래그: DH{...}
