# [Dreamhack] Small Counter

> 문제 플래그를 생성하는 함수 `flag_gen()`을 호출하고 플래그를 출력하세요.
> 플래그 형식은 `DH{...}` 입니다.

## 1. 기본 개념

`지역변수와 RBP 오프셋`
- 함수 지역변수는 스택에 저장되고, RBP 기준으로 접근함 → `[RBP-0x4]`
- Ghidra 변수 이름 숫자는 함수 시작 RSP 기준 → **Ghidra 숫자 - 8 = RBP 오프셋**
  - `local_c` → -0xc + 8 = **RBP-0x4**
- 기계어로도 확인 가능: `83 7d fc 05` → `fc` = -4 → `CMP [RBP-0x4], 5`
- gdb `disas main`으로 보면 `[rbp-0x4]`로 바로 보임

`gdb로 메모리 값 바꾸기`
```
set {int}($rbp-0x4) = 5      # RBP-4 주소의 int 값을 5로
p {int}($rbp-0x4)            # 확인
```
- 레지스터는 반드시 `$` 붙이기 (`$rbp`)
- 값은 **bp에 멈춰 있을 때만** 바꿀 수 있음

`PIE 주소`
- Ghidra 주소 `0x1015aa` → gdb 실제 주소 = `0x555555554000 + 0x15aa` = `0x5555555555aa`

`시행착오`
1. main 시작에서 값을 바꿈 → 바로 다음 줄 `MOV [RBP-0x4], 0`과 반복문이 덮어써서 소용없음
2. `$rbp-0xf0`에 넣음 → 그건 local_f8(플래그 데이터) 자리라 엉뚱한 변수였음
3. `$` 빠뜨려서 `No symbol "rbp"`, 괄호가 틀려서 `syntax error`
4. `start`를 다시 치면 처음부터 재시작됨 → bp 걸어놨으면 `c`만 치면 됨

![main 시작에서 값을 바꾼 시행착오](images/set_too_early.png)


## 2. 프로그램 분석

## 2-1. 실행 결과

10부터 1까지 카운트다운하고 `---END---`만 출력하고 끝남

## 2-2. 데이터 흐름 정리

![main 디컴파일](images/decompile_main.png)

```c
for (local_c = 10; 0 < (int)local_c; local_c = local_c - 1) {
  printf("%d\n", local_c);
  if (local_c == 3) {
    local_f8 = ...;                     // 암호화된 플래그 데이터
    memcpy(local_58, &local_f8, 0x45);  // local_58에 복사
  }
}
if (local_c == 5) {
  puts("Nice!");
  flag_gen(local_58, local_a8, local_c);  // 데이터 + 5로 플래그 생성
  printf("\n%s\n", local_a8);
}
else {
  puts("---END---");
}
```

- local_c가 10 → 1로 줄어들고, 3일 때 플래그 데이터를 local_58에 복사
- 반복문이 끝나면 local_c = **0** → `local_c == 5`는 **절대 참이 될 수 없음**
- 5였다면 flag_gen이 플래그를 만들어서 출력

=> 반복문이 끝난 직후 local_c를 5로 바꾸면 됨
   (조건만 넘기면 안 되고 **값 자체를 5로** 바꿔야 함. flag_gen에 local_c가 그대로 들어가서 플래그 생성에 쓰임)


# 3. 해결

1. Listing에서 `if (local_c == 5)` 비교 줄 찾기

```asm
001015aa  83 7d fc 05   CMP  dword ptr [RBP + local_c], 0x5
001015ae  75 4e         JNZ  LAB_001015fe      ; 5가 아니면 ---END---로 점프
```

![CMP 줄에 bp 설정](images/cmp_listing.png)

2. 그 줄에 bp → 실행

```
b *0x5555555555aa
c
```

3. 반복문(10→1)이 다 돌고 `Breakpoint 8, 0x5555555555aa in main ()`에서 멈춤

4. local_c를 5로 바꾸고 계속 실행

```
set {int}($rbp-0x4) = 5
c
```

5. `Nice!`와 함께 플래그 출력

![플래그 출력](images/flag_result.png)

- 플래그: DH{...}
