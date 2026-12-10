이 문제는 실제 시간으로 365일이 흐르면 플래그를 출력하는 프로그램이 주어집니다.

프로그램을 패치하여 플래그를 획득하세요!

플래그 형식은 DH{...} 입니다.


# [Dreamhack] simple patch me

## 1. 기본 개념

바이너리 패치에 관련된 문제다.

패치방법:
1. 패치할 부분을 Listing에서 확인한다.
2. 그 부분을 누르고 우클릭 -> Patch Instruction
3. 함수를 없애버리고 싶다 -> NOP 빈칸 
   이 문제에선 값을 바꾸기만 하면 됐다. 입력값을 치면 16진수로 바꿀 수 있음.

export program - original file



## 2. 프로그램 분석

## 2-1. 프로그램 행위 분석

$ ./simple_patch_me
I will show you the flag after 1 year :p


이런식으로 나온다. 

## 2-2. 데이터 흐름 분석

1. I will show you the flag after 1 year :p 는 최소 30 바이트가 넘어가기 때문에 
Search - For Strings... 로 들어가서 Minimum Length를 30으로 검색한다.

2. 나온 결과에서 I will show you...를 누른다.

3. 그 함수를 우클릭 후
References - Show References To Address 선택
context 열이 PARAM인 결과를 클릭!

4. 저 문자열을 참조하는 함수가 나오고 디컴파일된다. 

5. 알아보기 힘든 16진수들은 우클릭 후 Decimal로 바꾼다.

6. 함수를 살펴보면 while ( hours < 8760 ) 이면 sleep(3600)이다. 
while문이 끝나면 플래그가 나온다. 

==> sleep(3600)을 sleep(0)으로 바꾸면 1년을 기다리지 않고도 플래그가 나온다.


## 2-3. 프로그램 패치

1. sleep(3600)클릭 후 리스팅에서 우클릭을 한다.

2. Patch Instruction 
EDI, 0xe10 => EDI, 0x0
기존 명령어 길이와 같은 결과를 선택하여 적용

![Ghidra 분석 화면](images/main.png)

3. export 한 뒤 실행하면 플래그가 나온다.
















