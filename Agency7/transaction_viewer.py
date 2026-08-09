"""Giao diện xem giao dịch đã chạy + nút Chạy để khởi động getTransaction.py.

Chạy: python transaction_viewer.py
"""

import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

from conn import query_mysql

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_SCRIPT = os.path.join(SCRIPT_DIR, "getTransaction.py")

# Cùng config với TANDOO_DB_CONFIG trong getTransaction.py (DB riêng của
# Transaction_App, khác server với .env dùng cho Agency28).
TANDOO_DB_CONFIG = {
    "host": "169.58.108.141",
    "port": 3306,
    "user": "root",
    "password": "Hien@123",
    "database": "DB_Tandoo",
}

STATUS_LABELS = {
    1: "Chờ xử lý",
    2: "Đang nạp",
    3: "Nạp thất bại",
    6: "Đã nạp (thành công)",
    7: "Nạp thất bại (ACB)",
}

REFRESH_INTERVAL_MS = 5000
COLUMNS = ("id", "numberID", "Money", "id_app", "time", "status")


class TransactionViewerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Giao dịch Tandoo")
        self.root.geometry("900x600")

        self.process = None
        self._refresh_after_id = None

        self._build_ui()
        self.refresh_transactions()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=8)
        top_frame.pack(fill=tk.X)

        self.run_button = ttk.Button(top_frame, text="▶ Chạy", command=self.toggle_run)
        self.run_button.pack(side=tk.LEFT)

        ttk.Button(top_frame, text="Làm mới", command=self.refresh_transactions).pack(
            side=tk.LEFT, padx=(8, 0)
        )

        self.status_label = ttk.Label(top_frame, text="⏹ Chưa chạy")
        self.status_label.pack(side=tk.LEFT, padx=(16, 0))

        table_frame = ttk.Frame(self.root, padding=(8, 0))
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(table_frame, columns=COLUMNS, show="headings")
        headings = {
            "id": "ID giao dịch",
            "numberID": "numberID",
            "Money": "Số tiền",
            "id_app": "App",
            "time": "Thời gian",
            "status": "Trạng thái",
        }
        for col in COLUMNS:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=140, anchor=tk.CENTER)
        self.tree.column("id", width=180)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        log_frame = ttk.Frame(self.root, padding=8)
        log_frame.pack(fill=tk.BOTH, expand=False)
        ttk.Label(log_frame, text="Log tiến trình:").pack(anchor=tk.W)

        log_container = ttk.Frame(log_frame)
        log_container.pack(fill=tk.BOTH, expand=True)
        self.log_text = tk.Text(log_container, height=12, state=tk.DISABLED, wrap=tk.NONE)
        log_scroll = ttk.Scrollbar(log_container, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # --- Chạy / dừng getTransaction.py ---

    def toggle_run(self):
        if self.process is None:
            self.start_process()
        else:
            self.stop_process()

    def start_process(self):
        self._append_log(f"Đang khởi động {os.path.basename(TARGET_SCRIPT)}...\n")
        child_env = dict(os.environ, PYTHONIOENCODING="utf-8")
        self.process = subprocess.Popen(
            [sys.executable, "-u", TARGET_SCRIPT],
            cwd=SCRIPT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=child_env,
        )
        self.run_button.config(text="⏹ Dừng")
        self.status_label.config(text="▶ Đang chạy")
        threading.Thread(target=self._read_process_output, daemon=True).start()

    def stop_process(self):
        if self.process is None:
            return
        self._append_log("Đang dừng tiến trình...\n")
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        self._on_process_ended()

    def _read_process_output(self):
        proc = self.process
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                self.root.after(0, self._append_log, line)
        except Exception as e:
            self.root.after(0, self._append_log, f"⚠️ Lỗi khi đọc log: {e}\n")
        proc.wait()
        self.root.after(0, self._on_process_ended)

    def _on_process_ended(self):
        if self.process is not None:
            self._append_log("Tiến trình đã dừng.\n")
        self.process = None
        self.run_button.config(text="▶ Chạy")
        self.status_label.config(text="⏹ Chưa chạy")

    def _append_log(self, text):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    # --- Bảng giao dịch ---

    def refresh_transactions(self):
        rows = query_mysql(
            "SELECT id, numberID, Money, id_app, time, Status "
            "FROM Transaction_App ORDER BY time DESC LIMIT 50",
            TANDOO_DB_CONFIG,
        )
        self.tree.delete(*self.tree.get_children())
        if rows:
            for row in rows:
                status = row.get("Status")
                status_text = STATUS_LABELS.get(status, str(status))
                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        row.get("id"),
                        row.get("numberID"),
                        row.get("Money"),
                        row.get("id_app"),
                        row.get("time"),
                        status_text,
                    ),
                )
        self._refresh_after_id = self.root.after(REFRESH_INTERVAL_MS, self.refresh_transactions)

    def _on_close(self):
        if self._refresh_after_id is not None:
            self.root.after_cancel(self._refresh_after_id)
        if self.process is not None:
            self.process.terminate()
        self.root.destroy()


def main():
    root = tk.Tk()
    TransactionViewerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
