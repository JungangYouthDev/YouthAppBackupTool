# YouthApp Backup Tool

YouthApp Flutter 프로젝트의 민감 파일을 백업/복원하는 GUI 툴.

- **Python 3.8+** 기본 내장 모듈만 사용 (추가 설치 없음)
- **Windows / macOS** 공용

---

## 파일 구성

```
📁 어디든/
├── backup_gui.py              ← 실행 파일 (이것만 있으면 됨)
└── backup_path_memory.json    ← 경로 기억 파일 (첫 실행 후 자동 생성)
```

---

## 실행

```bash
# Windows
python backup_gui.py

# macOS
python3 backup_gui.py
```

> Python 없으면 https://python.org 에서 설치. Windows는 설치 시 **"Add Python to PATH" 체크** 필수.

---

## 백업 탭

### 경로 설정

| 항목 | 기본값 | 설명 |
|------|--------|------|
| Flutter 프로젝트 루트 | `~/YouthAppDev/YouthApp` | Flutter 프로젝트 루트 폴더 |
| 키스토어 폴더 | `~/YouthAppDev/keystore` | 키스토어 폴더 (프로젝트 루트의 형제 폴더) |
| 백업 저장 폴더 | `~/Downloads/YouthApp_Backup` | 백업 저장 위치 ⚠️ 하위 폴더로 지정할 것 |

### 백업 대상

```
YouthAppDev/YouthApp/                     ← 프로젝트 루트
├── android/
│   └── app/
│       ├── google-services.json          ← Android Firebase 설정
│       └── build.gradle.kts              ← Kotlin DSL 빌드 설정
├── ios/
│   └── Runner/
│       └── GoogleService-Info.plist      ← iOS Firebase 설정
├── lib/
│   └── firebase_options.dart             ← FlutterFire 옵션
├── android/
│   └── key.properties                    ← 키스토어 비밀번호/경로
└── .env                                  ← 환경 변수

YouthAppDev/keystore/                     ← 키스토어 폴더 (전체 복사)
└── upload-keystore.jks
```

### 동작

- 백업 저장 폴더 하위에 `2026-06-05_202513` 형태 타임스탬프 폴더 자동 생성
- 파일 없으면 건너뜀(⚠️), 있으면 복사(✅)
- 기존 백업 폴더 일절 건드리지 않음 (삭제 없음)
- 완료 후 `📂 백업 폴더 열기` 버튼으로 탐색기/Finder 바로 열기

### 백업 결과 구조

```
Downloads/YouthApp_Backup/
└── 2026-06-05_202513/
    ├── android/app/google-services.json
    ├── android/app/build.gradle.kts
    ├── lib/firebase_options.dart
    ├── .env
    ├── keystore/
    │   └── upload-keystore.jks
    └── BACKUP_INFO.txt                   ← 백업 메타데이터 + 파일 트리 자동 기록
```

---

## 복원 탭

### 경로 설정

| 항목 | 설명 |
|------|------|
| 백업 폴더 (타임스탬프) | `2026-06-05_202513` 형태의 폴더 직접 지정 |
| 복원할 프로젝트 루트 | 복원 대상 Flutter 프로젝트 루트 |

### 동작

- 키스토어 경로는 별도 지정 없이 **프로젝트 루트 상위 폴더 기준 자동 결정**
  - 예: 프로젝트 `D:\dev\YouthApp` → 키스토어 `D:\dev\keystore`
- 키스토어 폴더 없으면 자동 생성
- 실행 전 덮어쓰기 확인 팝업
- 오류 발생 시 즉시 중단 (로그에 상세 출력)

---

## 공통

- 경로는 `backup_path_memory.json`에 자동 저장 → 다음 실행 시 그대로 유지
- 백업/복원 실행 중 진행 바 표시
- 로그 색상: ✅ 초록 / ⚠️ 노랑 / ❌ 빨강

---

## .gitignore 확인

이 툴로 백업하는 파일들이 Git에 올라가지 않도록 확인:

```gitignore
android/app/google-services.json
ios/Runner/GoogleService-Info.plist
lib/firebase_options.dart
android/key.properties
*.jks
*.keystore
.env
```
