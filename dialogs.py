#!/usr/bin/env python3
"""メインウィンドウ用のダイアログ."""
import queue
import tkinter as tk
from tkinter import messagebox

from i18n import I18n
from tkinterex import CustomCombobox


class LogOutputDialog(tk.Toplevel):
    """標準出力・標準エラー出力を表示するモードレスダイアログ."""

    def __init__(self, master, on_close, i18n: I18n):
        super().__init__(master)
        self.i18n = i18n
        self.title(self.i18n.t("log_output_title"))
        self.geometry("900x420")
        self._on_close = on_close
        self._queue = queue.Queue()

        self.text = tk.Text(self, wrap="none")
        self.text.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.text.tag_configure("stderr", foreground="#c62828")

        button_frame = tk.Frame(self)
        button_frame.pack(fill="x", padx=10, pady=10)
        self.clear_button = tk.Button(button_frame,
                                      text=self.i18n.t("clear"),
                                      command=self.clear)
        self.clear_button.pack(side="left")
        self.close_button = tk.Button(button_frame,
                                      text=self.i18n.t("close"),
                                      command=self._close)
        self.close_button.pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(80, self._drain_queue)

    def append_stdout(self, text: str) -> None:
        """標準出力を追加する."""
        self._queue.put(("stdout", text))

    def append_stderr(self, text: str) -> None:
        """標準エラー出力を追加する."""
        self._queue.put(("stderr", text))

    def clear(self) -> None:
        """表示内容をクリアする."""
        self.text.delete("1.0", tk.END)

    def _drain_queue(self) -> None:
        """キューの内容をテキストへ反映する."""
        try:
            while True:
                stream_type, payload = self._queue.get_nowait()
                if stream_type == "stderr":
                    self.text.insert(tk.END, payload, "stderr")
                else:
                    self.text.insert(tk.END, payload)
        except queue.Empty:
            pass

        self.text.see(tk.END)
        if self.winfo_exists():
            self.after(80, self._drain_queue)

    def _close(self) -> None:
        """ウィンドウを閉じる."""
        if self._on_close:
            self._on_close()
        self.destroy()


class LocaleSettingsDialog(tk.Toplevel):
    """ロケール選択ダイアログ（モードレス）."""

    def __init__(self, parent, main_gui):
        super().__init__(parent)
        self.main_gui = main_gui
        self.i18n = main_gui.i18n
        self.title(self.i18n.t("locale_settings"))
        self.geometry("360x140")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        container = tk.Frame(self)
        container.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(container,
                 text=self.i18n.t("select_language")).pack(anchor="w")

        self.language_map = {
            f"{lang['code']} - {lang['name']}": lang["code"]
            for lang in self.i18n.get_available_languages()
        }
        values = list(self.language_map.keys())
        self.language_combo = CustomCombobox(container,
                                             values=values,
                                             state="readonly",
                                             width=30)
        current = self.i18n.get_current_language()
        selected = next(
            (label
             for label, code in self.language_map.items() if code == current),
            "")
        self.language_combo.value = selected
        self.language_combo.pack(anchor="w", pady=(6, 10))

        button_frame = tk.Frame(container)
        button_frame.pack(fill="x")
        tk.Button(button_frame, text=self.i18n.t("ok"),
                  command=self._on_ok).pack(side="left")
        tk.Button(button_frame,
                  text=self.i18n.t("cancel"),
                  command=self.destroy).pack(side="left", padx=6)

    def _on_ok(self) -> None:
        """選択した言語を適用して保存する."""
        selected_label = self.language_combo.value
        selected_code = self.language_map.get(selected_label)
        if not selected_code:
            self.destroy()
            return

        self.main_gui.i18n.change_language(selected_code)
        self.main_gui.save_settings(show_message=False)
        messagebox.showinfo(self.main_gui.i18n.t("info"),
                            self.main_gui.i18n.t("restart_required"))
        self.destroy()
