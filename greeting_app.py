import random
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

APP_TITLE = "Greeting App"


def make_greeting(name: str, mode: str) -> str:
    if mode == "casual":
        templates = [
            "やあ、{name}！",
            "{name}、今日もいい感じ！",
            "{name}、元気？",
            "よう、{name}！",
        ]
    else:
        templates = [
            "{name}さん、こんにちは。",
            "{name}さん、本日もお疲れさまです。",
            "{name}さん、よろしくお願いします。",
            "{name}さん、良い一日になりますように。",
        ]
    return random.choice(templates).format(name=name)


def make_fortune() -> str:
    fortunes = [
        "大吉：今日は挑戦がうまくいく日。",
        "中吉：小さな積み重ねが効く日。",
        "小吉：焦らず丁寧に進めると吉。",
        "吉：いつも通りが一番強い。",
        "末吉：後半に良い流れが来るかも。",
    ]
    return random.choice(fortunes)


class App(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master = master

        self.name_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="polite")
        self.show_popup_var = tk.BooleanVar(value=True)
        self.keep_history_var = tk.BooleanVar(value=True)
        self.count_var = tk.IntVar(value=0)

        self._build_ui()
        self._build_menu()

    def _build_menu(self) -> None:
        menu = tk.Menu(self.master)

        app_menu = tk.Menu(menu, tearoff=False)
        app_menu.add_command(label="クリア", command=self.handle_clear)
        app_menu.add_separator()
        app_menu.add_command(label="終了", command=self.master.destroy)

        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="About", command=self.handle_about)

        menu.add_cascade(label="アプリ", menu=app_menu)
        menu.add_cascade(label="ヘルプ", menu=help_menu)
        self.master.config(menu=menu)

    def _build_ui(self) -> None:
        self.master.title(APP_TITLE)
        self.master.geometry("520x420")
        self.master.minsize(520, 420)

        title = ttk.Label(self, text="名前を入れて、あいさつを作ろう", font=("Meiryo", 14, "bold"))
        title.grid(row=0, column=0, columnspan=3, sticky="w")

        name_label = ttk.Label(self, text="名前:")
        name_label.grid(row=1, column=0, sticky="w", pady=(12, 0))

        self.name_entry = ttk.Entry(self, textvariable=self.name_var, width=30)
        self.name_entry.grid(row=1, column=1, sticky="we", pady=(12, 0))
        self.name_entry.insert(0, "例: 太郎")
        self.name_entry.bind("<FocusIn>", self._clear_placeholder_once)
        self.name_entry.bind("<Return>", self.handle_greet)

        greet_btn = ttk.Button(self, text="あいさつ", command=self.handle_greet)
        greet_btn.grid(row=1, column=2, sticky="e", padx=(12, 0), pady=(12, 0))

        mode_frame = ttk.LabelFrame(self, text="口調", padding=8)
        mode_frame.grid(row=2, column=0, columnspan=3, sticky="we", pady=(12, 0))
        ttk.Radiobutton(mode_frame, text="丁寧", variable=self.mode_var, value="polite").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Radiobutton(mode_frame, text="カジュアル", variable=self.mode_var, value="casual").grid(
            row=0, column=1, sticky="w", padx=(12, 0)
        )

        options_frame = ttk.Frame(self)
        options_frame.grid(row=3, column=0, columnspan=3, sticky="we", pady=(10, 0))
        ttk.Checkbutton(options_frame, text="ポップアップ表示", variable=self.show_popup_var).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Checkbutton(options_frame, text="履歴を残す", variable=self.keep_history_var).grid(
            row=0, column=1, sticky="w", padx=(12, 0)
        )
        ttk.Label(options_frame, textvariable=self._count_text()).grid(row=0, column=2, sticky="e")

        self.result_label = ttk.Label(self, text="ここに結果が出ます", font=("Meiryo", 12))
        self.result_label.grid(row=4, column=0, columnspan=3, sticky="w", pady=(14, 0))

        actions = ttk.Frame(self)
        actions.grid(row=5, column=0, columnspan=3, sticky="we", pady=(10, 0))
        ttk.Button(actions, text="コピー", command=self.handle_copy).grid(row=0, column=0, sticky="w")
        ttk.Button(actions, text="おみくじ", command=self.handle_fortune).grid(row=0, column=1, sticky="w", padx=(8, 0))
        ttk.Button(actions, text="クリア", command=self.handle_clear).grid(row=0, column=2, sticky="w", padx=(8, 0))

        history_frame = ttk.LabelFrame(self, text="履歴", padding=8)
        history_frame.grid(row=6, column=0, columnspan=3, sticky="nsew", pady=(12, 0))

        self.history_list = tk.Listbox(history_frame, height=8)
        self.history_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.history_list.config(yscrollcommand=scrollbar.set)

        history_frame.rowconfigure(0, weight=1)
        history_frame.columnconfigure(0, weight=1)

        self.grid(row=0, column=0, sticky="nsew")
        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)

        self.rowconfigure(6, weight=1)
        self.columnconfigure(1, weight=1)

        self.name_entry.focus_set()

    def _count_text(self) -> tk.StringVar:
        text = tk.StringVar()

        def update_text(*_args: object) -> None:
            text.set(f"回数: {self.count_var.get()}")

        self.count_var.trace_add("write", update_text)
        update_text()
        return text

    def _clear_placeholder_once(self, _event: tk.Event) -> None:
        current = self.name_var.get()
        if current.strip() == "例: 太郎":
            self.name_var.set("")

    def handle_greet(self, _event: tk.Event | None = None) -> None:
        name = self.name_var.get().strip()
        if not name or name == "例: 太郎":
            messagebox.showwarning("入力エラー", "名前を入力してください。")
            self.name_entry.focus_set()
            return

        greeting = make_greeting(name=name, mode=self.mode_var.get())
        self.result_label.config(text=greeting)

        self.count_var.set(self.count_var.get() + 1)

        if self.keep_history_var.get():
            now = datetime.now().strftime("%H:%M:%S")
            self.history_list.insert("end", f"[{now}] {greeting}")
            self.history_list.see("end")

        if self.show_popup_var.get():
            messagebox.showinfo("あいさつ", greeting)

    def handle_copy(self) -> None:
        text = self.result_label.cget("text").strip()
        if not text or text == "ここに結果が出ます":
            messagebox.showwarning("コピー", "コピーする内容がありません。")
            return
        self.master.clipboard_clear()
        self.master.clipboard_append(text)
        self.master.update()

    def handle_fortune(self) -> None:
        fortune = make_fortune()
        self.result_label.config(text=fortune)

        if self.keep_history_var.get():
            now = datetime.now().strftime("%H:%M:%S")
            self.history_list.insert("end", f"[{now}] {fortune}")
            self.history_list.see("end")

        if self.show_popup_var.get():
            messagebox.showinfo("おみくじ", fortune)

    def handle_clear(self) -> None:
        self.result_label.config(text="ここに結果が出ます")
        self.history_list.delete(0, "end")
        self.count_var.set(0)
        self.name_var.set("")
        self.name_entry.focus_set()

    def handle_about(self) -> None:
        messagebox.showinfo(
            "About",
            "Greeting App\n"
            "・Enterキーでも実行\n"
            "・履歴/コピー/回数カウンタ付き\n",
        )


def main() -> None:
    root = tk.Tk()
    ttk.Style().theme_use("clam")
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
