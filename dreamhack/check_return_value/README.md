# [Dramhack] Check Return Value

이 문제는 메인 함수에서 어떤 함수를 호출하는 프로그램이 주어집니다.

해당 함수는 플래그가 담긴 문자열의 주소를 반환합니다. 하지만 그 문자열을 출력하지는 않습니다.

동적 디버깅을 통해 함수의 반환값을 확인하여 플래그를 획득하세요!

플래그 형식은 DH{...} 입니다.


## 1. 기본 개념

System V AMD64 ABI 

ABI는 함수끼리 주고받는 방식에 대한 약속이다. 컴파일러가 다르거나 라이브러리를 따로 만들었어도 이 약속만 지키면 서로 호출할 수 있다. System V AMD64 ABI는 리눅스·macOS의 64비트 약속이고, Windows는 다른 약속(Microsoft x64)을 쓴다.

1. 인자는 레지스터로 넘김

```
인자 순서	            1	          2	  3  	4  	5	  6	  7번째부터
정수·포인터	          RDI	        RSI	RDX	RCX	R8	R9	스택
실수(float/double)	  XMM0 ~ XMM7	        	                         스택
```

3. 리턴값은 RAX

- 정수/포인터 리턴 -> RAX
- 실수 리턴 -> XMMO
- CALL 바로 다음 줄에서 RAX를 쓰고 있으면 그게 함수 결과다. 


3. 함수 호출 후에도 값이 보존되는 레지스터
- 보존됨(callee-saved): RBX, RBP, R12~R15, RSP -> 호출됨 함수가 쓰려면 저장했다가 원래대로 돌려놔야함. 함수 시작에 PUSH RBX, 끝에 POP RBX가 보이는 이.

- 보존 안 됨(caller-saved): RAX, RCX, RDX, RSI, RDI, R8~R11 → CALL 한 번 하면 값이 바뀌어 있을 수 있다.


4. 스택 규칙

- CALL 직전 RSP는 16바이트 정렬이 돼있어야함. 안맞으면 printf나 system 안에서 크래시 발생
- CALL하면 리턴 주소가 스택에 push됨. 이걸 덮으면 BOF.
- 함수 앞부분의 흔한 패턴: PUSH RBP → MOV RBP,RSP → SUB RSP,0x40 (지역변수 공간 확보) → 지역변수는 [RBP-0x..]로 접근

5. 자주 보이는 특이 패턴
- printf 같은 가변인자 함수: CALL 전에 MOV EAX, 0이 있다. 실수 인자를 XMM으로 몇 개 넘겼는지 AL에 넣는 규칙.
- syscall: 시스템콜 번호는 RAX, 인자는 RDI, RSI, RDX, R10, R8, R9 순서(4번째가 RCX 대신 R10). 리턴값은 RAX.


## 2. 프로그램 분석

## 2-1. 데이터 흐름 정리

1. 함수 실행 시 
```
OK. I will return flag.
I have returned the flag :)
```
가 뜬다. 

2. import 후 디버깅 -> search - to strings - 최소 길이:20 -> 저 문자열이 나오고 그 함수로 들어간다. 

3. 함수를 보면

```c
undefined8 FUN_004015b6(void)

{
  puts("OK. I will return flag.");
  FUN_0040152b(&DAT_00404080);
  puts("I have returned the flag :)");
  return 0;
}
```

- FUN_0040152b를 호출하면서 0x404080(원본 데이터 주소)을 인자로 넘김
- FUN_0040152b 안에서 malloc으로 heap에 공간 할당(0x405750) → 0x404080의 데이터로 플래그를 만들어 저장
- 그 주소(0x405750)를 RAX에 담아 리턴
- 호출한 쪽은 리턴값을 안 쓰고 버림 → 화면에 출력 안 됨
=> 함수가 리턴한 직후 RAX를 보면 플래그 주소가 나옴

4. DAT_00404080을 더블클릭하면 0x40157d로 이동 → 여기에 bp 설정

```
b *0x40157d
```

5. 다시 디버깅 실행 → bp에서 멈추면 Step Over
- 함수가 끝나야 리턴값이 RAX에 들어가서 Step Over 필요
- Registers 창에서 RAX = 0x405750 확인

![RAX에 들어간 리턴값 주소](images/registers_rax.png)

6. RAX가 가리키는 주소 확인

```
x/s $rax
```

또는 Memory 창에서 G → 0x405750 이동 → Chars로 확인

** Memory 창이 전부 00으로 보이면 갱신이 안 된 것
   → 새로고침 버튼(파란 원형 화살표) 또는 Auto-Read Memory를 Read Visible Memory로 변경
   → 닫은 Memory 창은 Window → Memory로 다시 열기

![Memory 창이 갱신 안 돼서 00으로 보임](images/memory_not_refreshed.png)
![x/s $rax로 확인한 플래그](images/xs_rax.png)

7. 결과
`ooh you figured out me :) Flag is DH{...}`






















