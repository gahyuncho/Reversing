# [Dreamhack] Collect Me

> 이 문제에서 주어지는 프로그램은 이름이 `func_n()` 형태인 함수들을 가지고 있습니다.
> `func_0()`부터 `func_927()`까지 총 928개 함수가 있습니다.
> 각 함수는 `char`형 지역 변수 1개씩을 가지고 있습니다.
> 본 문제의 목표는 `func_0()`부터 `func_927()`까지 순차적으로 각 지역 변수를 추출하여 문자열을 만드는 것입니다.
> 해당 문자열 안에 `DH{...}` 형식의 플래그가 존재합니다.


## 1. 기본 개념

`Ghidra 스크립팅`
- 함수가 928개라 손으로 못 봄 → Ghidra 스크립트로 자동 추출
- Window → Script Manager → Create New Script → Python

`Ghidra 스크립트 메타데이터`
스크립트 맨 위 주석들 = 메타데이터 (Script Manager에 표시되는 정보)

```python
#TODO write a description for this script   ← 첫 줄: 스크립트 설명 (Script Manager에 표시)
#@author                                     ← 저자
#@category _NEW_                             ← 카테고리 (A.B 쓰면 A 폴더 아래 B 폴더에 들어감)
#@keybinding                                 ← 단축키 지정
#@menupath                                   ← 메뉴 경로 (Tools.HelloWorld → Tools 메뉴에 HelloWorld 생성)
#@toolbar                                    ← 툴바 아이콘 이미지 (예: myScriptImage.gif)
```
- @importpackage: 다른 번들의 파일을 import할 때 사용
- 메타데이터 아래부터 실제 코드 작성

`사용한 Ghidra API`
| API | 역할 |
|---|---|
| `getCurrentProgram()` | 현재 분석 중인 프로그램 |
| `getFunctionManager()` | 함수 목록 관리자 |
| `getFunctions(True)` | 모든 함수를 주소 순서대로 가져옴 |
| `getName()` | 함수 이름 |
| `getEntryPoint()` | 함수 시작 주소 |
| `getInstructionAt(주소)` | 그 주소의 명령어 |
| `getNext()` | 다음 명령어 |
| `getDefaultOperandRepresentation(n)` | n번째 피연산자를 문자열로 (0부터 시작) |


`강의(Ghidra 10.x) vs 내 환경(Ghidra 12.2) 차이 / 시행착오`

1. Python 스크립트 실행 안 됨
   - `Ghidra was not started with PyGhidra. Python is not available`
   - 강의: Jython(Python 2.7) 내장이라 그냥 실행됨 / Python 3 쓰려면 Ghidrathon + Gradle 빌드
   - 12.2: **PyGhidra**가 Python 3을 기본 지원 → Ghidrathon, Gradle 필요 없음
   - `ghidraRun` 대신 `support/pyghidraRun`으로 실행해야 함
     (alias 등록: `alias ghidra='~/ghidra_12.2_PUBLIC/support/pyghidraRun'`)

2. Python 2 → 3 차이 때문에 생긴 에러
   - 팝업에는 `PyExceptionProxy: null`만 나옴 → **Console 창**에 자세한 원인이 나옴
   - 들여쓰기에 탭과 스페이스가 섞이면 Python 3에서 에러(TabError) → 스페이스로 통일

   ![스크립트 실행 에러](images/script_error.png)

3. 오타
   - `getFunctionmanager()` → `getFunctionManager()` (Java 메서드는 대소문자 구분)
   - `getNext.getNext()` → `getNext().getNext()` (괄호 빠지면 함수 실행이 아님)
   - `text += ...` 전에 `text = ''`로 먼저 만들어야 함 (NameError)


## 2. 프로그램 분석

## 2-1. 실행 결과

```
# Program Description
 - I have so many functions. (func_0, func_1, ..., func_927)
 - Each function has 1 characater as local variable.

# To Do
1. Collect those characters and convert them as a string.
2. Find DH{[a-z0-9][32]} from the string!
```

## 2-2. 함수 구조 분석

func_0의 Listing

```asm
00401136  ENDBR64                              ; 1번째
0040113a  PUSH  RBP                            ; 2번째
0040113b  MOV   RBP, RSP                       ; 3번째
0040113e  MOV   byte ptr [RBP + local_9], 0x4c ; 4번째 ← char 지역변수에 값 저장
00401142  NOP
00401143  POP   RBP
00401144  RET
```

![func_0 Listing](images/func0_listing.png)

- 모든 func_n이 같은 구조
- **4번째 명령어**의 **두 번째 피연산자**(인덱스 1)가 char 값
=> 각 함수 시작 주소에서 명령어 3번 넘기고, 피연산자를 문자로 바꿔서 이어 붙이면 됨


# 3. 해결

```python
#TODO write a description for this script
#@author gahyuncho
#@category MyScript.Solver
#@keybinding
#@menupath Tools.CollectMeSolver
#@toolbar
#@runtime PyGhidra

import re

prog = getCurrentProgram()
print('Program', prog)

funcm = prog.getFunctionManager()
print('FunctionManager', funcm)

text = ''

funci = funcm.getFunctions(True)
while funci.hasNext():
    func = funci.next()
    if re.findall(r'func_[0-9]+', func.getName()):      # func_숫자 함수만
        func_ep = func.getEntryPoint()                   # 시작 주소
        instr = getInstructionAt(func_ep)                # 1번째 명령어
        fourth_instr = instr.getNext().getNext().getNext()  # 4번째 명령어
        operand = fourth_instr.getDefaultOperandRepresentation(1)  # "0x4c"
        print(operand)
        text += chr(int(operand, 16))                    # 16진수 → 문자

print(text)
print(re.findall(r'DH\{[0-9a-z]+}', text)[0])
```

![CollectMeSolver.py](images/solver_script.png)

- `getFunctions(True)`는 주소 순서로 돌려주는데, func_0~func_927이 주소 순서대로 있어서 그대로 이어 붙이면 됨
- 결과 문자열은 Lorem ipsum 문장이고, 그 안에 플래그가 섞여 있음

![Console 출력 결과](images/console_flag.png)

- 플래그: DH{...}
