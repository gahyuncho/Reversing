# [Dreamhack] rev-basic-0

> 사용자에게 문자열 입력을 받아 정해진 방법으로 검증한 뒤 `Correct` 또는 `Wrong`을 출력하는 프로그램.
> `Correct`를 출력하는 입력값을 찾아 `DH{}` 포맷에 넣어 인증. (예: 입력값이 `Apple_Banana`이면 `DH{Apple_Banana}`)

## 1. 기본 개념

`main 함수 찾기 (stripped 바이너리)`
- 함수 이름이 `FUN_140001000`처럼 주소로만 보임 → `main`을 이름으로 찾을 수 없음
- 성공·실패 문자열에서 거꾸로 찾음
  - `Window → Defined Strings`에서 `Correct`나 `Wrong` 더블클릭
  - 오른쪽 `XREF`를 더블클릭하면 그 문자열을 쓰는 함수로 이동 → 그 함수가 `main`

`라이브러리 함수 추측하기`
- 이름이 없어도 **인자 모양과 쓰임새**로 알 수 있음
  - 문자열 하나를 넘겨서 화면에 출력 → `printf`
  - 형식 문자열(`%256s`) + **변수의 주소**를 넘김 → `scanf`
- `printf`는 값을 넘기고, `scanf`는 값을 채워 넣을 **주소**를 넘긴다는 차이로 구분

`Ghidra의 param_2, param_3, param_4`
- x64 Windows는 함수 인자를 `rcx`, `rdx`, `r8`, `r9` 순서로 넘김
- Ghidra는 이름 없는 함수의 인자 개수를 정확히 모르면 **레지스터 4개를 전부 인자로 가정**해서 보여줌
- 그래서 `FUN_1400011f0("%256s", local_118, param_3, param_4)`처럼 보이지만 실제로 의미 있는 건 앞의 두 개뿐
  - `"%256s"` : 형식 문자열 (1번째, `rcx`)
  - `local_118` : 입력이 저장될 지역 버퍼 (2번째, `rdx`)
  - `param_3`, `param_4` : `main`이 받은 값이 `r8`, `r9`에 남아 있던 것을 Ghidra가 그대로 표시한 것 → **무시해도 됨**
- `local_118`은 `main`의 스택 지역 변수라 이름이 `local_`로 시작함 (`param_`은 함수가 받은 인자)

`CONCAT71(extraout_var, bVar1)`
- 함수 반환값은 `rax`(8바이트)에 들어가는데, 반환 타입이 `bool`(1바이트)이라 Ghidra가 "하위 1바이트(`bVar1`) + 나머지 7바이트(`extraout_var`)"로 붙여서 표시한 것
- 실제 의미는 그냥 `bVar1 == 0`과 같음


## 2. 프로그램 분석

## 2-1. 실행 결과

`Input : `을 출력하고 문자열을 입력받은 뒤, 맞으면 `Correct`, 틀리면 `Wrong` 출력

## 2-2. 데이터 흐름 정리

![main 디컴파일](images/main.png)

```c
printf("Input : ");                 // FUN_140001190
scanf("%256s", local_118);          // FUN_1400011f0, 입력을 local_118에 저장
bVar1 = FUN_140001000(local_118);   // 입력을 검사하는 함수
if (bVar1 == 0) puts("Wrong");
else            puts("Correct");
```

- `FUN_140001190` : `"Input : "` 하나만 넘겨 출력 → `printf`
- `FUN_1400011f0` : 형식 문자열 `%256s`와 버퍼 주소 `local_118`을 넘김 → `scanf`
- `FUN_140001000` : 입력(`local_118`)을 받아서, **반환값으로 `Correct`/`Wrong`이 갈림** → 검사 함수로 의심하고 더블클릭해서 들어감

![검사 함수 FUN_140001000](images/check_func.png)

```c
bool FUN_140001000(char *param_1)
{
  iVar1 = strcmp(param_1, "(비교 문자열)");
  return iVar1 == 0;
}
```

- `strcmp`로 입력과 고정된 문자열을 비교
- `strcmp`는 두 문자열이 같으면 `0`을 반환 → `iVar1 == 0`이 참이면 `true` 반환 → `Correct`

=> 입력을 변환하지 않고 **고정 문자열과 그대로 비교**
   비교 문자열을 그대로 입력하면 `Correct`가 나옴


# 3. 해결

1. `Window → Defined Strings` → `Correct` → XREF로 `main` 찾기
2. `main`에서 입력을 받는 `local_118`이 `FUN_140001000`으로 들어가는 것 확인
3. `FUN_140001000` 안의 `strcmp` 두 번째 인자(비교 문자열) 확인
4. 그 문자열을 입력하면 `Correct` 출력 → `DH{}`에 넣어 인증

- 플래그: DH{...}
