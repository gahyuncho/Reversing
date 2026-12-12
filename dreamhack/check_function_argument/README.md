# [Dreamhack] Check Function Argument

> 이 문제는 메인 함수에서 어떤 함수를 호출하는 프로그램이 주어집니다.
> 해당 함수는 플래그가 담긴 문자열의 주소를 인자로 받습니다. 하지만 그 문자열을 출력하지는 않습니다.
> 동적 디버깅을 통해 함수의 인자를 확인하여 플래그를 획득하세요!
> 플래그 형식은 `DH{...}` 입니다.


## 1. 기본 개념

`함수 인자 전달 (x86-64 System V 호출 규약)`
- 인자는 순서대로 RDI, RSI, RDX, RCX, R8, R9에 들어감
- `CALL` 직전에 멈추면 함수가 받을 인자가 레지스터에 들어 있음
=> CALL 줄에 bp → RDI 확인하면 첫 번째 인자(= 플래그 문자열 주소)를 볼 수 있음

- 인자 순서: 1번째 → RDI, 2번째 → RSI, 3번째 → RDX, 4번째 → RCX, 5번째 → R8, 6번째 → R9
- 이 문제의 함수는 인자가 하나(플래그 주소) → 첫 번째 인자 = RDI

** Registers 창 왼쪽 숫자는 인자 순서가 아니라 레지스터 고유 번호
   (RAX 0, RCX 1, RDX 2, RBX 3, RSP 4, RBP 5, RSI 6, RDI 7)
   → RDI가 7번에 있는 건 인자 순서랑 상관없음

![Registers 창 - 왼쪽 번호와 RDI](images/registers_number.png)


`강의(Ghidra 10.x) vs 내 환경(Ghidra 12.2, WSL2, GDB 15.1) 차이 / 시행착오`

1. 디버거 실행 메뉴가 바뀜
   - 강의: Debugger → Debug check_function_argument → in GDB locally IN-VM → GDB tty 설정 → 동기화
   - 12.2: Debugger → Configure and Launch check_function_argument using → gdb 한 번이면 연결까지 끝 (tty 설정 단계 없음)
   - 툴바에 디버그 버튼이 안 보이면 창이 좁아서 잘린 것 → 메뉴로 실행

   ![Debugger 메뉴 - Configure and Launch](images/debugger_menu.png)

2. GDB 10.2 필요 없음
   - 강의의 "GDB 10.2가 아니면 동기화 안 됨"은 구버전 얘기
   - 12.2는 Python 연동 방식이라 GDB 13 이상 + Python 포함 GDB면 됨

3. Python 패키지 설치 필요
   - 처음 실행 시 `Python Exception SystemExit: 253`, `Undefined command: "ghidra"` → 연동 패키지 없음
   - Ghidra 폴더 안의 패키지로 설치
     `pip install --break-system-packages --no-index -f <Ghidra>/Ghidra/Debug/Debugger-rmi-trace/pypkg/dist -f <Ghidra>/Ghidra/Debug/Debugger-agent-gdb/pypkg/dist ghidragdb`
   - `protobuf==3.20.3`은 구버전 문서 기준 → 12.2는 protobuf 6.31 이상 필요

   ![패키지 없을 때 Terminal 에러](images/python_exception.png)

4. 실행 파일 경로
   - `check_function_argument (1)`처럼 공백·괄호 들어간 파일명은 gdb가 경로를 잘못 읽을 수 있음 → 이름 바꾸거나 홈 폴더로 복사 + `chmod +x`
   - `cp ... ~/파일명` 은 홈 폴더(`/home/계정/파일명`)에 복사됨 → Launch의 Image 경로도 홈 폴더로

5. Run command는 `starti`
   - `run`이면 bp 걸기 전에 끝나버림 (`[Inferior 1 exited normally]`)

   ![Launch with gdb 설정 창](images/launch_gdb.png)

6. 동기화 = Static Mapping
   - 실행 파일 이름 ≠ 프로젝트에 import한 파일 이름이면 "not found in the project" 경고 → Listing에서 찍은 bp가 실제로 안 걸림
   - Debug Console 경고 줄의 두 번째 버튼(Map)으로 연결하거나 gdb에서 `b *주소`로 직접 걸기
   - ld-linux, /usr/lib/debug/... 경고는 라이브러리라 무시

   ![Debug Console - not found in the project 경고](images/debug_console_map.png)

7. 창 이름이 바뀜

   | 강의 | 12.2 |
   |---|---|
   | Debugger Targets | Connections |
   | Objects | Model |
   | Interpreter | Terminal |
   | Debug Console / Threads / Listing / Dynamic | 그대로 |

   - 레지스터는 Model 트리 말고 Registers 탭에서 보는 게 편함 (Model은 알파벳순)
   - 닫은 창은 Window 메뉴에서 다시 열기

   ![12.2 Debugger 전체 화면](images/debugger_layout.png)

8. Emulate 주의
   - `Emulate Program in new Trace` 누르면 실제 프로세스가 아니라 에뮬레이터 화면 (탭에 [Read-Only])
   - 레지스터 값 이상하고 `Cannot access memory` 에러 남 → 탭 닫고 다시 Launch

   ![Emulate 탭 - Read-Only](images/emulate_readonly.png)

9. Go To(G)에 콜론 쓰지 말기
   - `0x405340: 4` → 콜론이 주소 공간 구분자라 엉뚱한 곳(전부 00)으로 감 → `0x405340`만 입력

10. Byte Viewer 아스키 보기
    - 강의의 Ascii → 12.2에서는 **Chars** (스패너 아이콘 → Chars 체크)

    ![Byte Viewer Options - Chars](images/byteviewer_chars.png)


## 2. 프로그램 분석

## 2-1. Ghidra import 하기

check_function_argument를 import 해서 main을 열어본다.
1. search - to strings - 30 - 나오는 문자열보기
2. "Below function takes the flag as an argument :)" => 참조함수 따라가보면 
3. 문제 설명대로 플래그는 출력 안 되고 함수 인자로만 넘어감 → 호출되는 순간을 잡아야 함

![Symbol Tree에서 main 찾기](images/symbol_tree_main.png)

위 main 함수는 내가 이름 바꾼거임

# 2-2. 데이터 흐름 정리

main 디스어셈블리

```asm
00401600  MOV  RDI, s_Below_function_takes...   ; puts 인자
00401603  CALL puts
00401608  MOV  RAX, qword ptr [DAT_00404...]     ; 전역변수에서 문자열 주소 읽음
0040160f  MOV  RDI, RAX                          ; 첫 번째 인자로 세팅
00401612  CALL FUN_004015e2                      ; 플래그 주소를 인자로 받는 함수
00401617  LEA  RAX, s_Can_you_see_that?...
0040161e  CALL puts
```

![main 디스어셈블리 - CALL FUN_004015e2](images/main_listing.png)

여기서

- `MOV RDI, RAX` → FUN_004015e2의 첫 번째 인자 = 플래그 문자열의 주소
- 문자열은 실행 중에 heap(0x405000~0x426000)에 만들어져서 정적 분석으로는 안 보임

따라서 0x401612(CALL 직전)에서 멈추고 RDI가 가리키는 곳을 보면 됨


# 3. 해결

- Configure and Launch check_function_argument using → gdb, Run command `starti`로 실행

`브레이크포인트(bp) 설정`
- bp = 프로그램이 그 주소에 도착하면 멈추게 하는 표시
- 이번 문제는 0x401612(`CALL FUN_004015e2`) 직전에 멈춰야 RDI에 인자가 들어 있음

방법 1. Ghidra에서 찍기
1. Listing에서 `00401612  CALL FUN_004015e2` 줄 클릭
2. `K` 키 (또는 우클릭 → Toggle Breakpoint)
3. 왼쪽 여백에 bp 마커가 생기고, Breakpoints 창에 등록됨
   - Breakpoints 창 아래 칸(Locations)에도 항목이 생겨야 실제 프로세스에 걸린 것
   - 안 생기면 동기화(Static Mapping) 안 된 상태 → 방법 2로

방법 2. gdb에서 직접 걸기 (동기화 상관없이 됨)
```
b *0x401612
```
- `*` 붙이면 함수 이름이 아니라 **주소**에 거는 것

- Terminal에 `Breakpoint 1 at 0x401612` 뜨면 성공

`실행해서 bp까지 가기`
- `c` (continue) 또는 툴바 초록 ▶(Resume)
- `Breakpoint 1, 0x0000000000401612 in ?? ()` 뜨면 멈춘 것
- Dynamic / Listing에서 0x401612 줄이 초록색으로 표시되고, Registers 창 RDI 값이 주소로 바뀜

- Terminal에서

```
b *0x401612
c
x/s $rdi
```

![0x401612 브레이크포인트에서 멈춘 화면](images/breakpoint_hit.png)

- 또는 Registes 창에서 RIP  value:401612, 7 RDI value:405340 -> Memory 창에서 G → `0x405340` 이동, 스패너 아이콘 → **Chars** 체크하면 아스키로 보임

![Memory 창 0x405340 - 플래그 문자열](images/memory_flag.png)

- 결과: `ooh you figured out me :) Flag is DH{...}`

