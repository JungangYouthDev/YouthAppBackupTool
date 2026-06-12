#!/usr/bin/env python3
"""
YouthApp Flutter 민감 파일 백업/복원 — tkinter GUI
Windows / macOS 공용  (Python 3.8+ 기본 내장, 추가 설치 없음)

실행:
  Windows  >  python backup_gui.py
  macOS    $  python3 backup_gui.py
"""

import os, sys, shutil, platform, threading, subprocess, json
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ───────────────────────────────────────────────────────
#  환경 감지
# ───────────────────────────────────────────────────────
HOME   = Path.home()
IS_MAC = platform.system() == "Darwin"
IS_WIN = platform.system() == "Windows"
SANS   = "Malgun Gothic" if IS_WIN else ("Apple SD Gothic Neo" if IS_MAC else "sans-serif")
MONO   = SANS

# ───────────────────────────────────────────────────────
#  기본 경로
# ───────────────────────────────────────────────────────
DEFAULT_PROJECT  = str(HOME / "YouthAppDev" / "YouthApp")
DEFAULT_KEYSTORE = str(HOME / "YouthAppDev" / "keystore")
DEFAULT_OUTPUT   = str(HOME / "Downloads" / "YouthApp_Backup")

# ───────────────────────────────────────────────────────
#  설정 저장/불러오기
# ───────────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent / "backup_path_memory.json"

def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}

def save_config(data: dict):
    try:
        existing = load_config()
        existing.update(data)
        CONFIG_PATH.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass

# ───────────────────────────────────────────────────────
#  백업 대상 파일 목록
# ───────────────────────────────────────────────────────
BACKUP_FILES = [
    ("android/app/google-services.json",    "🤖 Android Firebase 설정"),
    ("ios/Runner/GoogleService-Info.plist", "🍎 iOS Firebase 설정"),
    ("lib/firebase_options.dart",           "🔥 FlutterFire 옵션"),
    (".env",                                "🔑 환경 변수"),
    ("android/key.properties",              "🏪 키스토어 설정"),
    ("android/app/build.gradle.kts",        "🔧 빌드 설정"),
]


# ───────────────────────────────────────────────────────
#  백업 로직
# ───────────────────────────────────────────────────────
def run_backup(project_root: Path, keystore_dir: Path,
               backup_root: Path, log_fn) -> dict:

    ts   = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    dest = backup_root / ts

    log_fn(f"▶  백업 시작  —  {ts}", "header")
    log_fn(f"   프로젝트  : {project_root}", "info")
    log_fn(f"   키스토어  : {keystore_dir}", "info")
    log_fn(f"   저장 위치 : {dest}\n", "info")

    if not project_root.exists():
        log_fn(f"❌  프로젝트 루트를 찾을 수 없습니다:\n    {project_root}", "error")
        return {"ok": False}

    dest.mkdir(parents=True, exist_ok=True)
    copied = skipped = 0

    log_fn("[ 개별 파일 ]", "section")
    for rel, label in BACKUP_FILES:
        src = project_root / rel
        dst = dest / rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            log_fn(f"  ✅  {label}\n      {rel}", "ok")
            copied += 1
        else:
            log_fn(f"  ⚠️   {label}  —  없음, 건너뜀\n      {rel}", "skip")
            skipped += 1

    log_fn("\n[ 키스토어 폴더 ]", "section")
    if keystore_dir.exists():
        dst_ks = dest / "keystore"
        shutil.copytree(keystore_dir, dst_ks)
        n = sum(1 for f in dst_ks.rglob("*") if f.is_file())
        log_fn(f"  ✅  keystore/ 전체 복사  ({n}개 파일)", "ok")
        copied += n
    else:
        log_fn(f"  ⚠️   키스토어 폴더 없음  —  건너뜀", "skip")
        skipped += 1

    # BACKUP_INFO.txt 작성
    _write_backup_info(dest, ts, project_root, keystore_dir, copied, skipped)

    log_fn(f"\n✅  완료  —  {copied}개 복사 / {skipped}개 건너뜀", "done")
    log_fn(f"   저장 위치 : {dest}", "info")
    return {"ok": True, "dest": dest, "copied": copied, "skipped": skipped}


def _write_backup_info(dest, ts, project_root, keystore_dir, copied, skipped):
    with open(dest / "BACKUP_INFO.txt", "w", encoding="utf-8") as f:
        f.write(f"YouthApp Backup  —  {ts}\n")
        f.write(f"OS : {platform.system()} {platform.release()}\n")
        f.write(f"복사 {copied}개 / 건너뜀 {skipped}개\n\n")

        f.write("[ 원본 경로 ]\n")
        f.write(f"{project_root}\n")

        tree_items = []
        for rel, label in BACKUP_FILES:
            src = project_root / rel
            tree_items.append((rel.replace("\\", "/"), src.exists()))

        def build_tree(items):
            root = {}
            for path, exists in items:
                parts = path.split("/")
                node = root
                for part in parts[:-1]:
                    node = node.setdefault(part + "/", {})
                node[parts[-1]] = exists
            return root

        def render_tree(node, f, indent=""):
            keys = list(node.keys())
            for i, key in enumerate(keys):
                is_last = (i == len(keys) - 1)
                prefix = "└── " if is_last else "├── "
                child_indent = indent + ("    " if is_last else "│   ")
                val = node[key]
                if isinstance(val, dict):
                    f.write(f"{indent}{prefix}{key}\n")
                    render_tree(val, f, child_indent)
                else:
                    mark = "✅" if val else "⚠️ (없음)"
                    f.write(f"{indent}{prefix}{key}  {mark}\n")

        render_tree(build_tree(tree_items), f)

        f.write(f"\nKEYSTORE_PATH={keystore_dir}\n")
        ks_dest = dest / "keystore"
        if ks_dest.exists():
            ks_files = [x for x in ks_dest.rglob("*") if x.is_file()]
            for k, kf in enumerate(ks_files):
                prefix = "└── " if k == len(ks_files) - 1 else "├── "
                f.write(f"{prefix}{kf.name}  ✅\n")
        else:
            f.write("└── (없음)  ⚠️\n")

        f.write("\n[ 백업 저장 위치 ]\n")
        f.write(f"{dest}\n")
        all_backed = sorted([x for x in dest.rglob("*")
                             if x.is_file() and x.name != "BACKUP_INFO.txt"])
        for k, bf in enumerate(all_backed):
            prefix = "└── " if k == len(all_backed) - 1 else "├── "
            f.write(f"{prefix}{'/'.join(bf.relative_to(dest).parts)}\n")


# ───────────────────────────────────────────────────────
#  복원 로직
# ───────────────────────────────────────────────────────
def _read_keystore_path_from_info(backup_ts_dir: Path):
    """BACKUP_INFO.txt 에서 원본 키스토어 경로를 읽어옴
    신버전: KEYSTORE_PATH=C:\...
    구버전: 키스토어 : C:\...
    """
    info_file = backup_ts_dir / "BACKUP_INFO.txt"
    if not info_file.exists():
        return None
    for line in info_file.read_text(encoding="utf-8").splitlines():
        # 신버전
        if line.startswith("KEYSTORE_PATH="):
            val = line[len("KEYSTORE_PATH="):].strip()
            if val:
                return Path(val)
        # 구버전 — "키스토어 : C:\path" → 콜론 이후 전체가 경로
        # (드라이브 문자 포함이라 split(":",1) 불가 → 첫 번째 " : " 기준으로 분리)
        if "키스토어" in line and " : " in line:
            val = line.split(" : ", 1)[1].strip()
            if val:
                return Path(val)
    return None


def run_restore(backup_ts_dir: Path, project_root: Path, log_fn) -> dict:

    log_fn(f"▶  복원 시작", "header")
    log_fn(f"   백업 폴더 : {backup_ts_dir}", "info")
    log_fn(f"   프로젝트  : {project_root}", "info")

    if not backup_ts_dir.exists():
        log_fn(f"❌  백업 폴더를 찾을 수 없습니다:\n    {backup_ts_dir}", "error")
        return {"ok": False}
    if not project_root.exists():
        log_fn(f"❌  프로젝트 루트를 찾을 수 없습니다:\n    {project_root}", "error")
        return {"ok": False}

    # 키스토어는 프로젝트 루트 상위 폴더의 keystore/ (원본과 동일한 상대 구조)
    # YouthAppDev/YouthApp  →  YouthAppDev/keystore
    keystore_dir = project_root.parent / "keystore"
    log_fn(f"   키스토어  : {keystore_dir}\n", "info")

    copied = skipped = 0

    log_fn("[ 개별 파일 ]", "section")
    for rel, label in BACKUP_FILES:
        src = backup_ts_dir / rel
        dst = project_root / rel
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            log_fn(f"  ✅  {label}\n      → {dst}", "ok")
            copied += 1
        else:
            log_fn(f"  ⚠️   {label}  —  백업에 없음, 건너뜀", "skip")
            skipped += 1

    log_fn("\n[ 키스토어 폴더 ]", "section")
    src_ks = backup_ts_dir / "keystore"
    if src_ks.exists():
        # 원본 경로 그대로 복원, 없으면 폴더 자동 생성
        if not keystore_dir:
            log_fn("  ❌  BACKUP_INFO.txt 에서 키스토어 경로를 읽을 수 없습니다.", "error")
            return {"ok": False}
        try:
            keystore_dir.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            log_fn(f"  ❌  키스토어 폴더 생성 권한 없음:\n      {keystore_dir}", "error")
            return {"ok": False}
        for kf in src_ks.rglob("*"):
            if kf.is_file():
                dst_kf = keystore_dir / kf.relative_to(src_ks)
                dst_kf.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(kf, dst_kf)
                log_fn(f"  ✅  {kf.name}\n      → {dst_kf}", "ok")
                copied += 1
    else:
        log_fn(f"  ⚠️   백업에 keystore/ 없음  —  건너뜀", "skip")
        skipped += 1

    log_fn(f"\n✅  완료  —  {copied}개 복원 / {skipped}개 건너뜀", "done")
    return {"ok": True, "copied": copied, "skipped": skipped}


# ───────────────────────────────────────────────────────
#  GUI 앱
# ───────────────────────────────────────────────────────
class App(tk.Tk):

    BG      = "#0d1117"
    BG2     = "#161b22"
    BG3     = "#21262d"
    BORDER  = "#30363d"
    FG      = "#e6edf3"
    FG2     = "#8b949e"
    ACCENT  = "#58a6ff"
    GREEN   = "#3fb950"
    YELLOW  = "#d29922"
    RED     = "#f85149"
    ORANGE  = "#f0883e"
    PURPLE  = "#bc8cff"

    def __init__(self):
        super().__init__()
        self.title("YouthApp Backup Tool")
        self.configure(bg=self.BG)
        self.resizable(True, True)
        self.geometry("700x820" if IS_MAC else "680x800")
        self.minsize(580, 640)
        self._last_dest = None
        self._build()
        self._center()

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"+{(sw-self.winfo_width())//2}+{(sh-self.winfo_height())//2}")

    # ── UI 조립 ─────────────────────────────────────────
    def _build(self):
        self._build_header()
        self._build_tabs()
        self._build_progressbar()
        self._build_log()

    def _build_header(self):
        wrap = tk.Frame(self, bg=self.BG2)
        wrap.pack(fill="x")
        tk.Frame(wrap, bg=self.BORDER, height=1).pack(fill="x", side="bottom")
        inner = tk.Frame(wrap, bg=self.BG2, padx=24, pady=16)
        inner.pack(fill="x")
        tk.Label(inner, text="🛡️  YouthApp Backup Tool",
                 font=(SANS, 16, "bold"),
                 bg=self.BG2, fg=self.ACCENT).pack(anchor="w")
        tk.Label(inner,
                 text="com.stephano.youth_app  ·  Flutter + Firebase  ·  Windows / macOS",
                 font=(SANS, 10), bg=self.BG2, fg=self.FG2).pack(anchor="w", pady=(3,0))

    def _build_tabs(self):
        # 탭 버튼 바
        tab_bar = tk.Frame(self, bg=self.BG2)
        tab_bar.pack(fill="x")
        tk.Frame(tab_bar, bg=self.BORDER, height=1).pack(fill="x", side="bottom")

        self._tab_frames = {}
        self._tab_btns   = {}
        self._active_tab = tk.StringVar(value="backup")

        for tid, label in [("backup", "▶  백업"), ("restore", "⬇  복원")]:
            btn = tk.Button(
                tab_bar, text=label,
                font=(SANS, 12, "bold"),
                relief="flat", bd=0, cursor="hand2",
                padx=28, pady=12,
                command=lambda t=tid: self._switch_tab(t),
            )
            btn.pack(side="left")
            self._tab_btns[tid] = btn

        # 탭 콘텐츠 영역
        self._tab_container = tk.Frame(self, bg=self.BG)
        self._tab_container.pack(fill="x")

        self._build_backup_tab()
        self._build_restore_tab()
        self._switch_tab("backup")

    def _switch_tab(self, tab_id):
        self._active_tab.set(tab_id)
        for tid, frame in self._tab_frames.items():
            if tid == tab_id:
                frame.pack(fill="x", padx=24, pady=16)
            else:
                frame.pack_forget()
        for tid, btn in self._tab_btns.items():
            if tid == tab_id:
                btn.configure(bg=self.BG3, fg=self.ACCENT,
                              activebackground=self.BG3, activeforeground=self.ACCENT)
            else:
                btn.configure(bg=self.BG2, fg=self.FG2,
                              activebackground=self.BG2, activeforeground=self.FG)

    # ── 백업 탭 ─────────────────────────────────────────
    def _build_backup_tab(self):
        cfg = load_config()
        frame = tk.Frame(self._tab_container, bg=self.BG)
        self._tab_frames["backup"] = frame

        self.var_project  = tk.StringVar(value=cfg.get("project",  DEFAULT_PROJECT))
        self.var_keystore = tk.StringVar(value=cfg.get("keystore", DEFAULT_KEYSTORE))
        self.var_output   = tk.StringVar(value=cfg.get("output",   DEFAULT_OUTPUT))

        for label, var in [
            ("Flutter 프로젝트 루트", self.var_project),
            ("키스토어 폴더",         self.var_keystore),
            ("백업 저장 폴더",        self.var_output),
        ]:
            self._path_row(frame, label, var)

        tk.Frame(frame, bg=self.BORDER, height=1).pack(fill="x", pady=(12, 0))

        btn_row = tk.Frame(frame, bg=self.BG, pady=12)
        btn_row.pack(fill="x")
        self.btn_backup = tk.Button(
            btn_row, text="▶  지금 백업 실행",
            font=(SANS, 13, "bold"),
            bg=self.ACCENT, fg="#0d1117",
            activebackground="#79c0ff", activeforeground="#0d1117",
            relief="flat", bd=0, cursor="hand2",
            padx=28, pady=10,
            command=self._start_backup,
        )
        self.btn_backup.pack(side="left")
        tk.Button(
            btn_row, text="📂  백업 폴더 열기",
            font=(SANS, 12),
            bg=self.BG3, fg=self.FG,
            activebackground=self.BORDER, activeforeground=self.FG,
            relief="flat", bd=0, cursor="hand2",
            padx=20, pady=10,
            command=self._open_output,
        ).pack(side="left", padx=(10, 0))

    # ── 복원 탭 ─────────────────────────────────────────
    def _build_restore_tab(self):
        cfg = load_config()
        frame = tk.Frame(self._tab_container, bg=self.BG)
        self._tab_frames["restore"] = frame

        self.var_restore_src     = tk.StringVar(value=cfg.get("restore_src", ""))
        self.var_restore_project = tk.StringVar(value=cfg.get("restore_project", DEFAULT_PROJECT))

        for label, var in [
            ("백업 폴더 (타임스탬프)", self.var_restore_src),
            ("복원할 프로젝트 루트",   self.var_restore_project),
        ]:
            self._path_row(frame, label, var)

        # 키스토어 자동 인식 안내
        info_row = tk.Frame(frame, bg=self.BG3, padx=12, pady=8)
        info_row.pack(fill="x", pady=(6, 0))
        tk.Label(info_row,
                 text="🗝  키스토어 경로는 BACKUP_INFO.txt 에서 자동으로 읽어옵니다.",
                 font=(SANS, 10), bg=self.BG3, fg=self.FG2,
                 anchor="w").pack(anchor="w")

        # 안내 문구
        note = tk.Frame(frame, bg=self.BG3, padx=12, pady=8)
        note.pack(fill="x", pady=(10, 0))
        tk.Label(note,
                 text="📌  백업 폴더는 2026-06-05_202513 형태의 타임스탬프 폴더를 선택하세요.",
                 font=(SANS, 10), bg=self.BG3, fg=self.FG2,
                 anchor="w", justify="left").pack(anchor="w")

        tk.Frame(frame, bg=self.BORDER, height=1).pack(fill="x", pady=(12, 0))

        btn_row = tk.Frame(frame, bg=self.BG, pady=12)
        btn_row.pack(fill="x")
        self.btn_restore = tk.Button(
            btn_row, text="⬇  복원 실행",
            font=(SANS, 13, "bold"),
            bg=self.PURPLE, fg="#0d1117",
            activebackground="#d2b0ff", activeforeground="#0d1117",
            relief="flat", bd=0, cursor="hand2",
            padx=28, pady=10,
            command=self._start_restore,
        )
        self.btn_restore.pack(side="left")

    # ── 공통 경로 행 ─────────────────────────────────────
    def _path_row(self, parent, label, var):
        row = tk.Frame(parent, bg=self.BG)
        row.pack(fill="x", pady=5)
        tk.Label(row, text=label,
                 font=(SANS, 11), bg=self.BG, fg=self.FG2,
                 width=22, anchor="w").pack(side="left")
        tk.Entry(row, textvariable=var,
                 font=(SANS, 11),
                 bg=self.BG3, fg=self.FG, insertbackground=self.FG,
                 relief="flat", bd=0,
                 highlightthickness=1,
                 highlightbackground=self.BORDER,
                 highlightcolor=self.ACCENT).pack(
                     side="left", fill="x", expand=True, padx=(8, 6), ipady=6)
        tk.Button(row, text="…",
                  font=(SANS, 11),
                  bg=self.BG3, fg=self.FG,
                  activebackground=self.BORDER, activeforeground=self.FG,
                  relief="flat", bd=0, cursor="hand2",
                  padx=10, pady=4,
                  command=lambda v=var: self._browse(v)).pack(side="left")

    # ── 진행 바 / 로그 ───────────────────────────────────
    def _build_progressbar(self):
        style = ttk.Style(self)
        style.theme_use("default")
        style.configure("Ya.Horizontal.TProgressbar",
                        troughcolor=self.BG3, background=self.ACCENT,
                        thickness=5, borderwidth=0)
        self.progress = ttk.Progressbar(
            self, mode="indeterminate", style="Ya.Horizontal.TProgressbar")
        self.progress.pack(fill="x", padx=24, pady=(0, 4))

    def _build_log(self):
        tk.Label(self, text="실행 로그",
                 font=(SANS, 10, "bold"),
                 bg=self.BG, fg=self.FG2).pack(anchor="w", padx=24)

        outer = tk.Frame(self, bg=self.BORDER, padx=1, pady=1)
        outer.pack(fill="both", expand=True, padx=24, pady=(4, 20))

        self.log = tk.Text(
            outer, font=(MONO, 11),
            bg=self.BG2, fg=self.FG, insertbackground=self.FG,
            relief="flat", bd=0, wrap="word",
            padx=14, pady=12, state="disabled",
        )
        self.log.pack(side="left", fill="both", expand=True)

        sb = tk.Scrollbar(outer, orient="vertical", command=self.log.yview,
                          bg=self.BG3, troughcolor=self.BG3,
                          activebackground=self.BORDER, relief="flat", bd=0)
        sb.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=sb.set)

        bold = (MONO, 11, "bold")
        self.log.tag_configure("header",  foreground=self.ACCENT,  font=bold)
        self.log.tag_configure("section", foreground=self.ORANGE,  font=bold)
        self.log.tag_configure("ok",      foreground=self.GREEN)
        self.log.tag_configure("skip",    foreground=self.YELLOW)
        self.log.tag_configure("error",   foreground=self.RED)
        self.log.tag_configure("done",    foreground=self.GREEN,   font=bold)
        self.log.tag_configure("info",    foreground=self.FG2)

        self._log("경로를 확인하고 버튼을 누르세요.\n", "info")

    # ── 이벤트 ──────────────────────────────────────────
    def _browse(self, var: tk.StringVar):
        path = filedialog.askdirectory(initialdir=var.get() or str(HOME))
        if path:
            var.set(path)

    def _log(self, msg: str, tag: str = ""):
        def write():
            self.log.configure(state="normal")
            self.log.insert("end", msg + "\n", tag)
            self.log.see("end")
            self.log.configure(state="disabled")
        self.after(0, write)

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def _start_backup(self):
        self._clear_log()
        self.btn_backup.configure(state="disabled", text="⏳  백업 중...")
        self.progress.start(12)

        project  = Path(self.var_project.get().strip())
        keystore = Path(self.var_keystore.get().strip())
        output   = Path(self.var_output.get().strip())
        save_config({"project": str(project),
                     "keystore": str(keystore),
                     "output": str(output)})

        def worker():
            result = run_backup(project, keystore, output, self._log)
            self.after(0, lambda: self._on_backup_done(result))

        threading.Thread(target=worker, daemon=True).start()

    def _on_backup_done(self, result: dict):
        self.progress.stop()
        self.btn_backup.configure(state="normal", text="▶  지금 백업 실행")
        if result.get("ok"):
            self._last_dest = result.get("dest")
        else:
            messagebox.showerror("오류", "백업 중 오류가 발생했습니다.\n로그를 확인하세요.")

    def _start_restore(self):
        src     = Path(self.var_restore_src.get().strip())
        project = Path(self.var_restore_project.get().strip())

        if not src.name or src == Path("."):
            messagebox.showwarning("경고", "백업 폴더를 선택하세요.")
            return

        answer = messagebox.askyesno(
            "복원 확인",
            f"아래 경로에 파일을 덮어씁니다.\n\n"
            f"프로젝트 : {project}\n"
            f"키스토어 : BACKUP_INFO.txt 에서 자동 인식\n\n"
            f"계속하시겠습니까?"
        )
        if not answer:
            return

        self._clear_log()
        self.btn_restore.configure(state="disabled", text="⏳  복원 중...")
        self.progress.start(12)

        save_config({"restore_src": str(src), "restore_project": str(project)})

        def worker():
            result = run_restore(src, project, self._log)
            self.after(0, lambda: self._on_restore_done(result))

        threading.Thread(target=worker, daemon=True).start()

    def _on_restore_done(self, result: dict):
        self.progress.stop()
        self.btn_restore.configure(state="normal", text="⬇  복원 실행")
        if not result.get("ok"):
            messagebox.showerror("오류", "복원 중 오류가 발생했습니다.\n로그를 확인하세요.")

    def _open_output(self):
        target = self._last_dest or Path(self.var_output.get().strip())
        if not target.exists():
            messagebox.showinfo("알림", f"폴더가 아직 없습니다:\n{target}")
            return
        if IS_WIN:
            os.startfile(str(target))
        elif IS_MAC:
            subprocess.run(["open", str(target)])
        else:
            subprocess.run(["xdg-open", str(target)])


# ───────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
