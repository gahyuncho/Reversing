# [Google CTF 2016] Unbreakable Enterprise Product Activation

> 실행 인자로 `product-key`를 받아 검증하는 프로그램입니다.
> 올바른 키를 입력하면 `Thank you - product activated!`를 출력합니다.
> 검사 조건이 수백 개라 손으로 풀기 어려우므로, angr 심볼릭 실행으로 키를 구합니다.


## 1. 기본 개념

`stripped 바이너리`
- 함수 이름(심볼)이 전부 지워진 바이너리 → Ghidra에서 `main`이 안 보이고 `FUN_주소`로만 보임
- `file`로 확인하면 끝에 `stripped`가 붙음

`stripped 바이너리에서 main 찾기`
- `entry`에서 `__libc_start_main`을 호출할 때 **첫 번째 인자(rdi)가 main 주소**

```asm
00400746  MOV   RDI, 0x400590        ; 첫 번째 인자 = main
0040074d  CALL  __libc_start_main
```

`angr / Simulation Manager`
- angr: 입력을 "아직 모르는 값(심볼)"으로 두고 실행해서, 원하는 지점까지 가는 입력을 찾아주는 도구
- 분기(`if`)를 만날 때마다 실행 경로(state)가 둘로 갈라짐
- Simulation Manager = 갈라진 state들을 바구니(stash)에 나눠 담아 관리

| stash | 의미 |
|---|---|
| `active` | 아직 실행 중인 경로 |
| `found` | find 주소(성공)에 도착한 경로 |
| `avoid` | avoid 주소(실패)로 간 경로 |
| `deadended` | 프로그램이 끝나버린 경로 |

- `explore(find=..., avoid=...)` 후 `found`에 담긴 state에서 입력값을 꺼내면 키

`angr 풀이에 필요한 값` (전부 Ghidra 분석으로 찾음)

| 값 | 의미 |
|---|---|
| START | 탐색 시작 주소 |
| KEY_ADDR | 입력이 저장되는 주소 |
| KEY_LEN | 입력 길이 |
| FIND | 성공 지점 |
| AVOID | 실패 지점 |

`강의 vs 내 환경(Ghidra 12.2, angr 10.0.8) 차이 / 시행착오`

1. `import claripy` 안 됨
   - `ModuleNotFoundError: No module named 'claripy'`
   - angr 10부터 claripy가 angr 안으로 합쳐짐 → `from angr import claripy`

2. `entry_state(args=[...])`로 argv에 심볼 넣는 방식은 키를 못 찾음
   - strncpy가 끝난 직후(`0x4005bd`)부터 `blank_state`로 시작
   - 키가 복사되는 `0x6042c0`에 심볼을 직접 저장하는 방식으로 변경

3. Ghidra 스크립트에서 `state` 변수 이름 충돌
   - `TypeError: No matching overloads found for ... ExposedField.fset(..., SimState)`
   - Ghidra 스크립트에는 `state`라는 기본 변수(현재 Ghidra 상태)가 이미 있음 → `init_state`로 변경

   ![state 충돌 에러](images/state_error.png)

4. angr 설치
   - Ubuntu 24.04에서는 그냥 `pip install`이 막힘(`externally-managed-environment`) → venv에 설치
   - Ghidra에서 angr를 쓰려면 venv를 켠 상태에서 `pyghidraRun`으로 실행

   ```bash
   python3 -m venv ~/angr-env
   source ~/angr-env/bin/activate
   pip install angr
   /opt/ghidra_12.2_PUBLIC/support/pyghidraRun
   ```

5. 스크립트 실행 중 Ghidra + WSL이 같이 꺼짐
   - WSL 메모리 3.7GB에 Ghidra와 angr를 동시에 올려서 메모리 부족
   - `.wslconfig`에서 메모리/swap 늘리거나, Ghidra 끄고 터미널에서 실행

6. `failed loading "unicornlib.so", unicorn support disabled`
   - angr 10.0.8에서 기본으로 뜨는 메시지, 풀이엔 영향 없음 → 무시


## 2. 프로그램 분석

## 2-1. 실행 결과

```
$ ./unbreakable
./unbreakable_enterprise_product_activation product-key

$ ./unbreakable aaaa
Product activation failure 255
```

```
$ file unbreakable
ELF 64-bit LSB executable, x86-64, dynamically linked, stripped
```

- 인자 없이 실행 → 사용법 출력
- 아무 값 넣으면 → `failure 255`
- stripped라 main을 직접 찾아야 함

## 2-2. main 찾기

1. Symbol Tree → `Functions` → `entry`
2. `__libc_start_main` 첫 번째 인자 = `0x400590`

   ![entry에서 main 주소 확인](images/entry_libc_start_main.png)

3. `G` → `400590`으로 이동 → `UndefinedFunction_00400590` / `LAB_00400590`으로 나옴
   - main 주소가 `MOV RDI, 상수`로만 전달돼서 Ghidra가 함수로 인식 못 함
   - 이 상태에서 `L` 누르면 `'Rename Variable' (L) not currently enabled in Decompiler`

   ![Rename 에러](images/rename_error.png)

   ![UndefinedFunction](images/undefined_function.png)

4. Listing에서 `00400590 SUB RSP,0x8` 줄 선택 → `F`(Create Function) → `FUN_00400590`
5. 함수 이름 클릭 → `L` → `main`으로 변경

## 2-3. main 분석

```c
void main(int argc, char **argv)
{
  if (argc != 2) {
    errx(1, "./unbreakable_enterprise_product_activation product-key");
  }
  strncpy((char *)0x6042c0, argv[1], 0x43);   // 키를 0x6042c0에 최대 0x43(67)바이트 복사
  FUN_004027f0();
  FUN_00402830();
  FUN_00402870();
  ...                                          // 체크 함수 수십 개
  FUN_00400830();                              // 전부 통과하면 성공
}
```

![main 디컴파일](images/main_decompile.png)

체크 함수 하나 (`FUN_004027f0`)

```asm
MOVZX EAX, byte [0x6042de]
MOVZX ECX, byte [0x6042c6]
MOVZX ESI, byte [0x6042c8]
MOVZX EDI, byte [0x6042c0]
XOR   EAX, EDX
SUB   EAX, ESI
ADD   EAX, ECX
CMP   DIL, AL
JNE   fail              ; 다르면 FUN_00400850(0xff) → 실패
```

- 키의 여러 바이트를 섞어 계산한 값이 다른 바이트와 같은지 검사
- 실패 분기가 300개 넘음 → 손으로 못 풂 → angr

=> START = `0x4005bd` (strncpy 끝난 직후), KEY_ADDR = `0x6042c0`

## 2-4. find / avoid 찾기

1. `Window → Defined Strings`
   - `Thank you - product activated!`
   - `Product activation failure %d`
2. 문자열 더블클릭 → 오른쪽 `XREF` 더블클릭 → 그 문자열을 쓰는 함수로 이동
3. 성공 → `FUN_00400830` (`puts` 후 `exit(0)`)
4. 실패 → `FUN_00400850` (`printf` 후 `exit(1)`)

![성공 문자열 XREF](images/find_xref.png)

=> FIND = `0x400830`, AVOID = `0x400850`

- 성공 문자열을 몰라도 Defined Strings를 훑으면 보임
- 문자열이 없으면 코드 흐름으로 찾음 (main 마지막에 가는 곳 = 성공, 체크 실패 시 가는 곳 = 실패)

## 2-5. 실제 키 길이

- strncpy는 0x43바이트 복사하지만, 체크 함수들이 실제로 읽는 범위는 따로 확인해야 함
- `G` → `6042c0` → 바이트마다 붙은 `XREF` 확인 → `0x6042f2`까지만 XREF가 있음

![0x6042c0 XREF 범위](images/key_xref.png)

```
0x6042f2 - 0x6042c0 + 1 = 0x33 = 51
```

=> KEY_LEN = `0x33`

- 처음에 0x43으로 풀었을 땐 키 뒤에 `@`가 16개(67 - 51) 붙어서 나옴 → 아무도 검사 안 하는 자리


# 3. 해결

```python
# Solve the challenge "unbreakable" with angr inside Ghidra
# @author gahyuncho
# @category MyScripts.Solver
# @keybinding Ctrl-Shift-F12
# @menupath Tools.UnbreakableSolver
# @toolbar
# @runtime PyGhidra

import logging
import sys

import angr
from angr import claripy  # angr 10부터 claripy가 angr 안에 포함됨

logging.getLogger("angr").setLevel("ERROR")

# Ghidra에서 실행하면 Ghidra가 연 바이너리 경로, 터미널에서 실행하면 인자로 준 경로
try:
    program_path = str(getProgramFile())
except NameError:
    program_path = sys.argv[1] if len(sys.argv) > 1 else "./unbreakable"

START = 0x4005bd     # strncpy 끝난 직후
KEY_ADDR = 0x6042c0  # 키가 복사되는 곳
KEY_LEN = 0x33       # 실제 검사 범위 (XREF 기준)
FIND = 0x400830      # 성공
AVOID = 0x400850     # 실패

proj = angr.Project(program_path, auto_load_libs=False)

# 1) 키를 심볼 변수로
my_argv1 = claripy.BVS("my_argv1", KEY_LEN * 8)

# 2) strncpy 직후부터 시작, 0x6042c0에 심볼 키 저장 (state는 Ghidra 기본 변수라 init_state)
init_state = proj.factory.blank_state(addr=START, add_options={angr.options.LAZY_SOLVES})
init_state.memory.store(KEY_ADDR, my_argv1)

# 3) 키보드로 입력 가능한 문자만
for b in my_argv1.chop(8):
    init_state.solver.add(b >= 0x20, b <= 0x7e)

# 4) 탐색
simgr = proj.factory.simulation_manager(init_state)
simgr.explore(find=FIND, avoid=AVOID)
print(simgr)

# 5) 성공 경로에서 키 꺼내기
if simgr.found:
    key = simgr.found[0].solver.eval(my_argv1, cast_to=bytes)
    print("product-key: " + key.decode())
else:
    print("못 찾음")
```

![UnbreakableSolver.py](images/solver_script.png)

- 3번 제약 없으면 `\x00`처럼 키보드로 못 치는 문자가 섞여 나올 수 있음
- 같은 파일을 Ghidra 스크립트(`Tools → UnbreakableSolver`)로도, 터미널(`python3 UnbreakableSolver.py ./unbreakable`)로도 실행 가능

```
<SimulationManager with 1 found, 51 avoid>
product-key: CTF{...}

$ ./unbreakable 'CTF{...}'
Thank you - product activated!
```

![실행 결과](images/result.png)

- 플래그: CTF{...}
