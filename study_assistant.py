from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_TITLE = "Study Assistant"
DATA_FILE = Path(__file__).with_name("study_assistant_data.json")


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


@dataclass
class Task:
    id: str
    title: str
    done: bool = False
    created_at: str = ""
    done_at: str | None = None


@dataclass
class SessionLog:
    at: str
    kind: str  # "focus" | "break"
    seconds: int


@dataclass
class AppState:
    tasks: list[Task]
    sessions: list[SessionLog]
    focus_minutes: int = 25
    break_minutes: int = 5


def default_state() -> AppState:
    return AppState(tasks=[], sessions=[], focus_minutes=25, break_minutes=5)


def load_state() -> AppState:
    if not DATA_FILE.exists():
        return default_state()
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        tasks = [Task(**t) for t in raw.get("tasks", [])]
        sessions = [SessionLog(**s) for s in raw.get("sessions", [])]
        focus_minutes = int(raw.get("focus_minutes", 25))
        break_minutes = int(raw.get("break_minutes", 5))
        return AppState(tasks=tasks, sessions=sessions, focus_minutes=focus_minutes, break_minutes=break_minutes)
    except Exception:
        backup = DATA_FILE.with_suffix(".broken.json")
        try:
            DATA_FILE.replace(backup)
        except Exception:
            pass
        return default_state()


def save_state(state: AppState) -> None:
    payload = {
        "tasks": [asdict(t) for t in state.tasks],
        "sessions": [asdict(s) for s in state.sessions],
        "focus_minutes": state.focus_minutes,
        "break_minutes": state.break_minutes,
        "saved_at": now_iso(),
    }
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DATA_FILE)


class StudyAssistant(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master = master
        self.state = load_state()

        self.new_task_var = tk.StringVar()
        self.focus_min_var = tk.IntVar(value=self.state.focus_minutes)
        self.break_min_var = tk.IntVar(value=self.state.break_minutes)
        self.timer_mode_var = tk.StringVar(value="focus")
        self.timer_running_var = tk.BooleanVar(value=False)
        self.timer_remaining_sec = self.state.focus_minutes * 60
        self.timer_job: str | None = None

        self._build_menu()
        self._build_ui()
        self._refresh_all()

        self.master.protocol("WM_DELETE_WINDOW", self._on_close)

    # --- UI ---
    def _build_menu(self) -> None:
        menu = tk.Menu(self.master)

        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="エクスポート（CSV）", command=self.export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="保存ファイルを開く場所", command=self.open_data_folder)
        file_menu.add_separator()
        file_menu.add_command(label="終了", command=self.master.destroy)

        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="About", command=self.show_about)

        menu.add_cascade(label="ファイル", menu=file_menu)
        menu.add_cascade(label="ヘルプ", menu=help_menu)
        self.master.config(menu=menu)

    def _build_ui(self) -> None:
        self.master.title(APP_TITLE)
        self.master.geometry("760x520")
        self.master.minsize(760, 520)

        title = ttk.Label(self, text="Study Assistant（タスク + ポモドーロ + ログ）", font=("Meiryo", 14, "bold"))
        title.grid(row=0, column=0, columnspan=3, sticky="w")

        # Task input
        task_frame = ttk.LabelFrame(self, text="タスク", padding=10)
        task_frame.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

        ttk.Label(task_frame, text="追加:").grid(row=0, column=0, sticky="w")
        entry = ttk.Entry(task_frame, textvariable=self.new_task_var)
        entry.grid(row=0, column=1, sticky="we", padx=(8, 0))
        entry.bind("<Return>", lambda _e: self.add_task())
        ttk.Button(task_frame, text="追加", command=self.add_task).grid(row=0, column=2, sticky="e", padx=(8, 0))

        self.task_tree = ttk.Treeview(task_frame, columns=("status", "title"), show="headings", height=14)
        self.task_tree.heading("status", text="状態")
        self.task_tree.heading("title", text="タスク")
        self.task_tree.column("status", width=60, anchor="center")
        self.task_tree.column("title", width=380, anchor="w")
        self.task_tree.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(10, 0))
        self.task_tree.bind("<Double-1>", self.toggle_selected_task)

        task_btns = ttk.Frame(task_frame)
        task_btns.grid(row=2, column=0, columnspan=3, sticky="we", pady=(10, 0))
        ttk.Button(task_btns, text="完了/未完了 切替", command=self.toggle_selected_task).grid(row=0, column=0, sticky="w")
        ttk.Button(task_btns, text="削除", command=self.delete_selected_task).grid(row=0, column=1, sticky="w", padx=(8, 0))
        ttk.Button(task_btns, text="全消し", command=self.clear_tasks).grid(row=0, column=2, sticky="w", padx=(8, 0))

        task_frame.columnconfigure(1, weight=1)
        task_frame.rowconfigure(1, weight=1)

        # Timer + logs
        right = ttk.Frame(self)
        right.grid(row=1, column=1, sticky="nsew", padx=(12, 0), pady=(12, 0))

        timer_frame = ttk.LabelFrame(right, text="ポモドーロ", padding=10)
        timer_frame.grid(row=0, column=0, sticky="we")

        mode_row = ttk.Frame(timer_frame)
        mode_row.grid(row=0, column=0, sticky="we")
        ttk.Radiobutton(mode_row, text="集中", variable=self.timer_mode_var, value="focus", command=self.reset_timer).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Radiobutton(mode_row, text="休憩", variable=self.timer_mode_var, value="break", command=self.reset_timer).grid(
            row=0, column=1, sticky="w", padx=(10, 0)
        )

        settings_row = ttk.Frame(timer_frame)
        settings_row.grid(row=1, column=0, sticky="we", pady=(10, 0))
        ttk.Label(settings_row, text="集中(分)").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(settings_row, from_=1, to=180, textvariable=self.focus_min_var, width=5, command=self.apply_settings).grid(
            row=0, column=1, sticky="w", padx=(6, 0)
        )
        ttk.Label(settings_row, text="休憩(分)").grid(row=0, column=2, sticky="w", padx=(12, 0))
        ttk.Spinbox(settings_row, from_=1, to=60, textvariable=self.break_min_var, width=5, command=self.apply_settings).grid(
            row=0, column=3, sticky="w", padx=(6, 0)
        )
        ttk.Button(settings_row, text="適用", command=self.apply_settings).grid(row=0, column=4, sticky="e", padx=(12, 0))

        self.timer_label = ttk.Label(timer_frame, text="25:00", font=("Consolas", 28, "bold"))
        self.timer_label.grid(row=2, column=0, sticky="w", pady=(12, 0))

        timer_btns = ttk.Frame(timer_frame)
        timer_btns.grid(row=3, column=0, sticky="we", pady=(10, 0))
        ttk.Button(timer_btns, text="開始", command=self.start_timer).grid(row=0, column=0, sticky="w")
        ttk.Button(timer_btns, text="一時停止", command=self.pause_timer).grid(row=0, column=1, sticky="w", padx=(8, 0))
        ttk.Button(timer_btns, text="リセット", command=self.reset_timer).grid(row=0, column=2, sticky="w", padx=(8, 0))

        logs_frame = ttk.LabelFrame(right, text="ログ（タイマー完了）", padding=10)
        logs_frame.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

        self.logs_list = tk.Listbox(logs_frame, height=12)
        self.logs_list.grid(row=0, column=0, sticky="nsew")
        s = ttk.Scrollbar(logs_frame, orient="vertical", command=self.logs_list.yview)
        s.grid(row=0, column=1, sticky="ns")
        self.logs_list.config(yscrollcommand=s.set)

        logs_frame.rowconfigure(0, weight=1)
        logs_frame.columnconfigure(0, weight=1)

        right.rowconfigure(1, weight=1)

        # Layout weights
        self.grid(row=0, column=0, sticky="nsew")
        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        self.rowconfigure(1, weight=1)

    # --- Tasks ---
    def add_task(self) -> None:
        title = self.new_task_var.get().strip()
        if not title:
            return
        task = Task(id=str(uuid.uuid4()), title=title, done=False, created_at=now_iso(), done_at=None)
        self.state.tasks.insert(0, task)
        self.new_task_var.set("")
        self._refresh_tasks()
        self._persist()

    def _selected_task_id(self) -> str | None:
        sel = self.task_tree.selection()
        if not sel:
            return None
        return str(sel[0])

    def toggle_selected_task(self, _event: tk.Event | None = None) -> None:
        task_id = self._selected_task_id()
        if not task_id:
            return
        for t in self.state.tasks:
            if t.id == task_id:
                t.done = not t.done
                t.done_at = now_iso() if t.done else None
                break
        self._refresh_tasks(keep_selection=task_id)
        self._persist()

    def delete_selected_task(self) -> None:
        task_id = self._selected_task_id()
        if not task_id:
            return
        self.state.tasks = [t for t in self.state.tasks if t.id != task_id]
        self._refresh_tasks()
        self._persist()

    def clear_tasks(self) -> None:
        if not self.state.tasks:
            return
        if not messagebox.askyesno("確認", "タスクを全て削除します。よろしいですか？"):
            return
        self.state.tasks = []
        self._refresh_tasks()
        self._persist()

    # --- Timer ---
    def _target_seconds(self) -> int:
        if self.timer_mode_var.get() == "break":
            return int(self.break_min_var.get()) * 60
        return int(self.focus_min_var.get()) * 60

    def apply_settings(self) -> None:
        self.state.focus_minutes = int(self.focus_min_var.get())
        self.state.break_minutes = int(self.break_min_var.get())
        if not self.timer_running_var.get():
            self.timer_remaining_sec = self._target_seconds()
            self._refresh_timer()
        self._persist()

    def start_timer(self) -> None:
        if self.timer_running_var.get():
            return
        self.timer_running_var.set(True)
        self._tick()

    def pause_timer(self) -> None:
        self.timer_running_var.set(False)
        if self.timer_job is not None:
            try:
                self.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None

    def reset_timer(self) -> None:
        self.pause_timer()
        self.timer_remaining_sec = self._target_seconds()
        self._refresh_timer()

    def _tick(self) -> None:
        if not self.timer_running_var.get():
            return
        if self.timer_remaining_sec <= 0:
            self.timer_running_var.set(False)
            self._on_timer_done()
            return
        self.timer_remaining_sec -= 1
        self._refresh_timer()
        self.timer_job = self.after(1000, self._tick)

    def _on_timer_done(self) -> None:
        kind = self.timer_mode_var.get()
        seconds = self._target_seconds()
        self.state.sessions.insert(0, SessionLog(at=now_iso(), kind=kind, seconds=seconds))
        self._refresh_logs()
        self._persist()

        label = "集中" if kind == "focus" else "休憩"
        messagebox.showinfo("タイマー", f"{label}が終わりました！")
        self.reset_timer()

    # --- Export / misc ---
    def export_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            title="CSVとして保存",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return

        lines = ["at,kind,seconds"]
        for s in reversed(self.state.sessions):
            lines.append(f"{s.at},{s.kind},{s.seconds}")
        Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        messagebox.showinfo("エクスポート", "CSVを書き出しました。")

    def open_data_folder(self) -> None:
        folder = str(DATA_FILE.parent)
        try:
            import os

            os.startfile(folder)  # type: ignore[attr-defined]
        except Exception:
            messagebox.showinfo("保存先", folder)

    def show_about(self) -> None:
        messagebox.showinfo(
            "About",
            "Study Assistant\n"
            "・タスク管理\n"
            "・ポモドーロタイマー\n"
            "・ログ/CSVエクスポート\n"
            f"・保存: {DATA_FILE.name}\n",
        )

    def _on_close(self) -> None:
        self.pause_timer()
        self._persist()
        self.master.destroy()

    # --- Refresh ---
    def _refresh_all(self) -> None:
        self._refresh_tasks()
        self._refresh_timer()
        self._refresh_logs()

    def _refresh_tasks(self, keep_selection: str | None = None) -> None:
        self.task_tree.delete(*self.task_tree.get_children())
        for t in self.state.tasks:
            status = "✓" if t.done else " "
            self.task_tree.insert("", "end", iid=t.id, values=(status, t.title))
        if keep_selection and keep_selection in self.task_tree.get_children():
            self.task_tree.selection_set(keep_selection)

    def _refresh_timer(self) -> None:
        minutes = self.timer_remaining_sec // 60
        seconds = self.timer_remaining_sec % 60
        self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

    def _refresh_logs(self) -> None:
        self.logs_list.delete(0, "end")
        for s in self.state.sessions[:200]:
            label = "集中" if s.kind == "focus" else "休憩"
            mm = s.seconds // 60
            self.logs_list.insert("end", f"[{s.at}] {label} {mm}分")

    def _persist(self) -> None:
        try:
            save_state(self.state)
        except Exception:
            pass


def main() -> None:
    root = tk.Tk()
    ttk.Style().theme_use("clam")
    StudyAssistant(root)
    root.mainloop()


if __name__ == "__main__":
    main()

