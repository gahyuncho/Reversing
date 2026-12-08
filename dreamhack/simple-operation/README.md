문제 설명
Description
우리의 친구 아모가 미션을 주었습니다. "내가 원하는 결과가 나오도록 값을 입력해 줘!"

주어진 바이너리를 분석하고 알맞은 값을 입력하면 플래그가 출력됩니다. 플래그는 flag 파일에 있습니다.

플래그 형식은 DH{...} 입니다.

※ 서버 통신에는 30초 타임아웃이 적용되어 있습니다. 30초 안에 문제를 해결하지 못할 시에 다시 nc로 접속하여 문제를 해결해 주세요!



write-up

# [Dreamhack] simple-operation

## 1. 기본개념
- XOR 연산과 성질(`a ^ b ^ b = a`, 자기 자신이 역연산
XOR은 같으면 0 다르면 1을 반환한다
- `scanf("%d"): 입력을 부호 있는 32비트 정수로 읽는다. 
표현 범위: -2147483648 ~ 2147483647 (-2^31 ~ 2^31 - 1)
16진수로 0x80000000 이상인 값은 최상위 비트가 1이라 음수로 해석된다.
- `snprintf(buf, 9, "%08x", x)`: 숫자를 문자열로 바꾸는 함수
%x: 16진수 소문자로 출력
08: 최소 8자리, 모자라면 앞을 0으로 채움
크기 9: 8글자 + 문자열 끝의 널 문자(\0) 1개
## 1-2. 리버싱에서 역연산이란
프로그램이 입력을 여러단계로 변환한 뒤 정해진 값과 비교할 때, 비교 대상에서 출발해 각 단계를 반대 순서로 되돌리면 필요한 입력을 구할 수 있다.

```
정방향:  입력 → [변환1] → [변환2] → [변환3] → 비교값
역방향:  입력 ← [역변환1] ← [역변환2] ← [역변환3] ← 비교값
```
순서가 중요. 마지막에 한 변환을 가장 먼저 되돌려야 한다. 

## 1-3. Ghidra 기본 사용법
문제를 풀기전에 설치부터 하느라 힘들었다.
- **프로젝트 생성**: File → New Project → Non-Shared Project
- **파일 불러오기**: File → Import File → 바이너리 선택 → OK
- **분석**: 파일 더블클릭 → "Analyze?" → Yes → Analyze
- **함수 찾기**: 왼쪽 Symbol Tree → Functions → `main`
- **디컴파일 보기**: 오른쪽 Decompile 창 (없으면 Window → Decompile)
- **문자열 목록**: Window → Defined Strings
- **이름 바꾸기**: 변수 클릭 후 `L`


## 2. 프로그램 분석

### 2-1. 실행
```
$ ./chall
Random number: 0xb0607e2d
Input? 1234
Result: ...
Try again
```

난수 하나 보여주고 input을 받음
30초 안에 문제를 해결해야 하고 실행마다 난수가 바뀜

### 2-2. 파일 정보 확인

```
$ file chall
chall: ELF 64-bit LSB pie executable, x86-64, dynamically linked, not stripped
```
 
- **ELF 64-bit**: 리눅스용 64비트 실행 파일 → Windows용 옛날 IDA(PE 전용)로는 못 연다
- **not stripped**: 함수 이름이 남아 있어서 `main`을 바로 찾을 수 있다


### 2-3. 문자열로 단서 찾기

```
$ strings chall
/dev/urandom
./flag
Random number: %#x
Input?
%d
%08x
Result: %s
a0b4c1d7
Congrats!
Try again
```

| 문자열 | 알 수 있는 것 |
|---|---|
| `/dev/urandom` | 난수 출처. 시드 예측이 불가능하니 **출력된 값을 그대로 이용**해야 한다 |
| `./flag` | 성공하면 이 파일 내용을 출력한다 |
| `%d` | 입력은 **10진수 정수** |
| `%08x` | 어떤 값을 8자리 16진수 문자열로 바꾼다 |
| `a0b4c1d7` | 비교 대상으로 보이는 문자열 |
| `Congrats!` / `Try again` | 성공 / 실패 메시지 |
 
이 단계에서 "입력을 변환해서 `a0b4c1d7`과 비교한다"는 감을 잡을 수 있다.


### 2-4.Ghidra로 main분석


Ghidra에서 `main`을 디컴파일하고 변수 이름을 의미에 맞게 바꾸면 다음과 같다.
(원래 이름은 `local_2c`, `local_30` 같은 자동 생성 이름이다)
```c
int main(void)
{
    int input = 0;
    unsigned int rand = 0;
    unsigned int xored = 0;
    char hex[9];
    char reversed[9];
    char *flag;
    int fd, i;
 
    initialize();
 
    // 1) 플래그를 미리 메모리에 읽어 둔다
    flag = malloc(0x45);
    fd = open("./flag", O_RDONLY);
    read(fd, flag, 0x45);
    close(fd);
 
    // 2) /dev/urandom에서 난수를 얻어 출력
    get_rand_num(&rand);
    printf("Random number: %#x\n", rand);
 
    // 3) 10진수 정수 입력
    printf("Input? ");
    scanf("%d", &input);
 
    // 4) 입력과 난수를 XOR
    xored = input ^ rand;
 
    // 5) 8자리 16진수 문자열로 변환
    snprintf(hex, 9, "%08x", xored);
 
    // 6) 문자열을 뒤집는다
    for (i = 0; i <= 7; i++)
        reversed[i] = hex[7 - i];
 
    printf("Result: %s\n", reversed);
 
    // 7) 뒤집은 문자열을 "a0b4c1d7"과 비교
    if (strcmp(reversed, "a0b4c1d7") == 0) {
        puts("Congrats!");
        puts(flag);
    } else {
        puts("Try again");
    }
    return 0;
}
``` 

### 2-5. 데이터 흐름 정리

성공 조건: `strcmp(reversed, "a0b4c1d7") == 0` 

reversed가 만들어지는 과정

```
input ──(^ rand)──▶ xored ──(%08x)──▶ hex ──(뒤집기)──▶ reversed
                                                         │
                                                         ▼
                                                 == "a0b4c1d7" ?
```
 
| 단계 | 연산 | 예시 |
|---|---|---|
| ① | `xored = input ^ rand` | 숫자 |
| ② | `hex = "%08x" % xored` | `"7d1c4b0a"` |
| ③ | `reversed = hex[::-1]` | `"a0b4c1d7"` |
| ④ | `reversed == "a0b4c1d7"` | 성공 |
 
---

## 3. 역연산 시나리오 (예시)
 
실행했을 때 난수가 `0xb0607e2d`로 나왔다고 가정한다.
 
### 단계 ④ → ③: 비교 대상 확인
 
성공하려면 `reversed`가 정확히 `"a0b4c1d7"`이어야 한다.
 
### 단계 ③ → ②: 뒤집기 되돌리기
 
`reversed`는 `hex`를 뒤집은 것이므로, `hex`는 `reversed`를 다시 뒤집은 것이다.
 
```
reversed = a 0 b 4 c 1 d 7
hex      = 7 d 1 c 4 b 0 a   (뒤에서부터 읽기)
```
 
→ `hex = "7d1c4b0a"`
 
### 단계 ② → ①: 문자열을 숫자로
 
`hex`는 `xored`를 8자리 16진수로 쓴 것이므로
 
→ `xored = 0x7d1c4b0a`
 
### 단계 ① → 입력: XOR 되돌리기
 
`xored = input ^ rand`이고, XOR은 자기 자신이 역연산이므로
 
```
input = xored ^ rand
      = 0x7d1c4b0a ^ 0xb0607e2d
      = 0xcd7c3527
```
 
바이트 단위로 직접 계산해 보면:
 
```
  7d 1c 4b 0a
^ b0 60 7e 2d
-------------
  cd 7c 35 27
```

### 결과 확인
 
```
Random number: 0xb0607e2d
Input? -847497945
Result: a0b4c1d7
Congrats!
DH{**********************}
```
 
`Result`가 `a0b4c1d7`로 나오면서 성공한다.
 
> 주의: 난수는 실행할 때마다 바뀐다. 위 입력값은 난수가 `0xb0607e2d`일 때만 맞다.
> 매번 새로 계산해야 하므로 아래처럼 코드로 자동화한다.
 
---
 
## 4. 역연산 코드
 
```python
from pwn import *
import ctypes
 
# [단계 ③→②→①] "a0b4c1d7"을 뒤집으면 "7d1c4b0a" → 숫자로 0x7d1c4b0a
TARGET = 0x7d1c4b0a
 
# 로컬 실행. 원격 서버면 remote("호스트", 포트)로 바꾼다.
p = process("./chall")
 
# 프로그램이 출력한 난수 읽기
p.recvuntil(b"Random number: ")
rand = int(p.recvline().strip(), 16)   # "0xb0607e2d" → 정수
 
# [단계 ① → 입력] XOR 역연산: input = TARGET ^ rand
answer = TARGET ^ rand
 
# [입력 형식] %d이므로 부호 있는 32비트 정수로 변환 (2의 보수)
answer = ctypes.c_int32(answer).value
 
log.info(f"rand = {rand:#x}, answer = {answer}")
 
# 정답 전송 후 결과 출력
p.sendlineafter(b"Input? ", str(answer).encode())
print(p.recvall().decode())
```
 
### 코드 설명
 
| 코드 | 역할 |
|---|---|
| `TARGET = 0x7d1c4b0a` | 비교 문자열을 뒤집고 숫자로 바꾼 값 (시나리오 ③→②→①) |
| `recvuntil` / `recvline` | 프로그램이 출력한 난수를 읽는다 |
| `int(..., 16)` | `"0x..."` 문자열을 16진수 정수로 변환 |
| `TARGET ^ rand` | XOR 역연산 (시나리오 ①→입력) |
| `ctypes.c_int32(...).value` | `%d` 입력에 맞게 음수 변환 (2의 보수) |
| `sendlineafter` | `Input? `이 나온 뒤 정답을 보낸다 |
 
`pwntools`가 없으면 `pip install pwntools`로 설치한다.
 
---
 
## 5. 레퍼런스
 
- Dreamhack - simple-operation: (문제 링크)
- Ghidra 공식 저장소: https://github.com/NationalSecurityAgency/ghidra
- pwntools 문서: https://docs.pwntools.com/
- C `printf` 형식 지정자: https://en.cppreference.com/w/c/io/fprintf
- C `scanf` 형식 지정자: https://en.cppreference.com/w/c/io/fscanf
- 2의 보수(Two's complement): https://en.wikipedia.org/wiki/Two%27s_complement
- XOR 연산: https://en.wikipedia.org/wiki/Exclusive_or
 






