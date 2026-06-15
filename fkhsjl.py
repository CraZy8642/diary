import sqlite3
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox
import hashlib
import os
DB_NAME = "expenses.db"
KEY_LENGTH = 32
SALT_LENGTH = 16
def get_salt():
    return os.urandom(SALT_LENGTH)
def hash_password(password, salt=None):
    if salt is None:
        salt = get_salt()
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations=100000, dklen=KEY_LENGTH)
    return key, salt
def verify_password(password, stored_key, stored_salt):
    key, _ = hash_password(password, stored_salt)
    return key == stored_key
def get_connection():
    return sqlite3.connect(DB_NAME)
def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY AUTOINCREMENT, record_date TEXT NOT NULL, amount REAL NOT NULL, category_id INTEGER NOT NULL, comment TEXT, user_id INTEGER NOT NULL, visible INTEGER DEFAULT 1, FOREIGN KEY (category_id) REFERENCES categories(id), FOREIGN KEY (user_id) REFERENCES users(id))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password_key BLOB NOT NULL, password_salt BLOB NOT NULL, created_at TEXT NOT NULL)""")
    default_categories = ["Еда", "Транспорт", "Развлечения", "Связь"]
    for cat in default_categories:
        cur.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (cat,))
    conn.commit()
    conn.close()
def create_user(username, password):
    if len(password) < 4:
        raise ValueError("Пароль должен содержать минимум 4 символа.")
    if len(username) < 3:
        raise ValueError("Имя пользователя должно содержать минимум 3 символа.")
    password_key, password_salt = hash_password(password)
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users (username, password_key, password_salt, created_at) VALUES (?, ?, ?, ?)", (username, password_key, password_salt, date.today().isoformat()))
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Имя пользователя уже существует.")
    conn.close()
def get_user(username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_key, password_salt FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return row
def verify_user_login(username, password):
    user = get_user(username)
    if user is None:
        return False
    user_id, username_db, password_key, password_salt = user
    return verify_password(password, password_key, password_salt)
def get_user_id(username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
def get_categories():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return rows
def add_record(amount, record_date, category_id, comment="", user_id=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO records (record_date, amount, category_id, comment, user_id, visible) VALUES (?, ?, ?, ?, ?, 1)", (record_date, amount, category_id, comment, user_id))
    conn.commit()
    conn.close()
def get_records(user_id, limit=20, visible_only=True):
    conn = get_connection()
    cur = conn.cursor()
    if visible_only:
        cur.execute("""SELECT records.id, records.record_date, records.amount, categories.name, records.comment FROM records JOIN categories ON records.category_id = categories.id WHERE records.visible = 1 AND records.user_id = ? ORDER BY records.id DESC LIMIT ?""", (user_id, limit))
    else:
        cur.execute("""SELECT records.id, records.record_date, records.amount, categories.name, records.comment FROM records JOIN categories ON records.category_id = categories.id WHERE records.user_id = ? ORDER BY records.id DESC LIMIT ?""", (user_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows
def delete_record(record_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM records WHERE id = ? AND user_id = ?", (record_id, user_id))
    conn.commit()
    conn.close()
def delete_record_by_id(record_id, current_user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM records WHERE id = ? AND user_id = ?", (record_id, current_user_id))
    conn.commit()
    conn.close()
def hide_record(record_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE records SET visible = 0 WHERE id = ? AND user_id = ?", (record_id, user_id))
    conn.commit()
    conn.close()
def show_record(record_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE records SET visible = 1 WHERE id = ? AND user_id = ?", (record_id, user_id))
    conn.commit()
    conn.close()
def get_hidden_records(user_id, limit=20):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""SELECT records.id, records.record_date, records.amount, categories.name, records.comment FROM records JOIN categories ON records.category_id = categories.id WHERE records.visible = 0 AND records.user_id = ? ORDER BY records.id DESC LIMIT ?""", (user_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows
def get_total_amount(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(SUM(amount), 0) FROM records WHERE visible = 1 AND user_id = ?", (user_id,))
    total = cur.fetchone()[0]
    conn.close()
    return total
class LoginDialog:
    def __init__(self, parent):
        self.root = tk.Toplevel(parent)
        self.root.title("Вход в систему")
        self.root.geometry("400x350")
        self.root.resizable(False, False)
        self.root.transient(parent)
        self.root.grab_set()
        self.username = None
        self.success = False
        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)
        self.mode_var = tk.StringVar(value="login")
        mode_frame = ttk.Frame(frame)
        mode_frame.grid(row=0, column=0, columnspan=2, pady=10)
        ttk.Radiobutton(mode_frame, text="Войти", variable=self.mode_var, value="login").pack(side="left", padx=10)
        ttk.Radiobutton(mode_frame, text="Создать пользователя", variable=self.mode_var, value="create").pack(side="left", padx=10)
        ttk.Label(frame, text="Имя пользователя:").grid(row=1, column=0, sticky="w", pady=5)
        self.username_entry = ttk.Entry(frame, width=30)
        self.username_entry.grid(row=1, column=1, sticky="w", pady=5)
        ttk.Label(frame, text="Пароль:").grid(row=2, column=0, sticky="w", pady=5)
        self.password_entry = ttk.Entry(frame, width=30, show="*")
        self.password_entry.grid(row=2, column=1, sticky="w", pady=5)
        self.password_hint = ttk.Label(frame, text="Минимум 4 символа", font=("Arial", 8))
        self.password_hint.grid(row=3, column=1, sticky="w", pady=2)
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        self.login_button = ttk.Button(button_frame, text="Войти", command=self.on_login)
        self.login_button.pack(side="left", padx=5)
        self.create_button = ttk.Button(button_frame, text="Создать", command=self.on_create)
        self.create_button.pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.root.destroy).pack(side="left", padx=5)
        self.update_buttons()
        self.mode_var.trace("w", lambda *args: self.update_buttons())
    def update_buttons(self):
        mode = self.mode_var.get()
        if mode == "login":
            self.login_button.pack(side="left", padx=5)
            self.create_button.pack_forget()
        else:
            self.create_button.pack(side="left", padx=5)
            self.login_button.pack_forget()
    def on_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username:
            messagebox.showerror("Ошибка", "Введите имя пользователя.")
            return
        if not password:
            messagebox.showerror("Ошибка", "Введите пароль.")
            return
        if verify_user_login(username, password):
            self.username = username
            self.success = True
            self.root.destroy()
        else:
            messagebox.showerror("Ошибка", "Неверное имя пользователя или пароль.")
    def on_create(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username:
            messagebox.showerror("Ошибка", "Введите имя пользователя.")
            return
        if len(username) < 3:
            messagebox.showerror("Ошибка", "Имя пользователя должно содержать минимум 3 символа.")
            return
        if not password:
            messagebox.showerror("Ошибка", "Введите пароль.")
            return
        if len(password) < 4:
            messagebox.showerror("Ошибка", "Пароль должен содержать минимум 4 символа.")
            return
        try:
            create_user(username, password)
            self.username = username
            self.success = True
            self.root.destroy()
            messagebox.showinfo("Успех", "Пользователь создан успешно!")
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
class ExpenseApp:
    def __init__(self, root):
        self.root = root
        self.current_user = None
        self.current_user_id = None
        self.show_hidden_mode = False
        login_dialog = LoginDialog(root)
        root.wait_window(login_dialog.root)
        if not login_dialog.success:
            root.destroy()
            return
        self.current_user = login_dialog.username
        self.current_user_id = get_user_id(self.current_user)
        self.root.title(f"Личная книжка учета расходов - {self.current_user}")
        self.root.geometry("750x500")
        self.root.resizable(False, False)
        self.category_map = {}
        self.build_ui()
        self.load_categories()
        self.refresh_records()
    def build_ui(self):
        frame = ttk.Frame(self.root, padding=15)
        frame.pack(fill="both", expand=True)
        self.exit_button = ttk.Button(frame, text="🚪 Выйти", command=self.on_exit)
        self.exit_button.grid(row=0, column=3, sticky="e", pady=5)
        ttk.Label(frame, text="Дата:").grid(row=0, column=0, sticky="w", pady=5)
        self.date_entry = ttk.Entry(frame, width=25)
        self.date_entry.grid(row=0, column=1, sticky="w", pady=5)
        self.date_entry.insert(0, date.today().isoformat())
        ttk.Label(frame, text="Формат: YYYY-MM-DD", font=("Arial", 8)).grid(row=0, column=2, sticky="e", pady=5)
        ttk.Label(frame, text="Сумма:").grid(row=1, column=0, sticky="w", pady=5)
        self.amount_entry = ttk.Entry(frame, width=25)
        self.amount_entry.grid(row=1, column=1, sticky="w", pady=5)
        ttk.Label(frame, text="Категория:").grid(row=2, column=0, sticky="w", pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(frame, textvariable=self.category_var, state="readonly", width=22)
        self.category_combo.grid(row=2, column=1, sticky="w", pady=5)
        ttk.Label(frame, text="Комментарий:").grid(row=3, column=0, sticky="w", pady=5)
        self.comment_entry = ttk.Entry(frame, width=25)
        self.comment_entry.grid(row=3, column=1, sticky="w", pady=5)
        self.add_button = ttk.Button(frame, text="Добавить", command=self.on_add)
        self.add_button.grid(row=4, column=1, sticky="w", pady=10)
        self.total_label = ttk.Label(frame, text="Общая сумма: 0.00 руб.", font=("Arial", 12, "bold"))
        self.total_label.grid(row=5, column=0, columnspan=3, sticky="w", pady=10)
        ttk.Label(frame, text="ID записи:").grid(row=6, column=0, sticky="w", pady=5)
        self.delete_id_entry = ttk.Entry(frame, width=15)
        self.delete_id_entry.grid(row=6, column=1, sticky="w", pady=5)
        self.delete_by_id_button = ttk.Button(frame, text="🗑 Удалить запись", command=self.on_delete_by_id)
        self.delete_by_id_button.grid(row=6, column=2, sticky="w", pady=5)
        columns = ("id", "date", "amount", "category", "comment")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        self.tree.grid(row=7, column=0, columnspan=3, sticky="nsew", pady=10)
        headings = {"id": "ID", "date": "Дата", "amount": "Сумма", "category": "Категория", "comment": "Комментарий"}
        widths = {"id": 50, "date": 100, "amount": 100, "category": 120, "comment": 250}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")
        button_row = 8
        self.hide_button = ttk.Button(frame, text="Убрать из списка", command=self.on_hide)
        self.hide_button.grid(row=button_row, column=0, sticky="w", pady=5)
        self.show_hidden_button = ttk.Button(frame, text="Показать скрытые", command=self.on_toggle_hidden)
        self.show_hidden_button.grid(row=button_row, column=2, sticky="e", pady=5)
        self.restore_button = ttk.Button(frame, text="↩Восстановить", command=self.on_restore)
        self.restore_button.grid(row=button_row, column=3, sticky="e", pady=5)
        self.restore_button.grid_remove()
        frame.columnconfigure(0, weight=1)
    def load_categories(self):
        categories = get_categories()
        self.category_map = {name: cat_id for cat_id, name in categories}
        self.category_combo["values"] = list(self.category_map.keys())
        if categories:
            self.category_combo.current(0)
    def refresh_records(self):
        self.tree.delete(*self.tree.get_children())
        if self.show_hidden_mode:
            records = get_hidden_records(self.current_user_id)
        else:
            records = get_records(self.current_user_id)
        for rec in records:
            self.tree.insert("", "end", values=rec)
        total = get_total_amount(self.current_user_id)
        self.total_label.config(text=f"Общая сумма: {total:.2f} руб.")
        if self.show_hidden_mode and self.tree.get_children():
            self.restore_button.grid()
        else:
            self.restore_button.grid_remove()
    def on_add(self):
        date_text = self.date_entry.get().strip()
        amount_text = self.amount_entry.get().strip()
        category_name = self.category_var.get().strip()
        comment = self.comment_entry.get().strip()
        if not date_text:
            messagebox.showerror("Ошибка", "Введите дату.")
            return
        try:
            from datetime import datetime
            datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте YYYY-MM-DD.")
            return
        if not amount_text:
            messagebox.showerror("Ошибка", "Введите сумму.")
            return
        try:
            amount = float(amount_text)
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть числом.")
            return
        if amount <= 0:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом.")
            return
        if category_name not in self.category_map:
            messagebox.showerror("Ошибка", "Выберите категорию.")
            return
        add_record(amount, date_text, self.category_map[category_name], comment, self.current_user_id)
        self.amount_entry.delete(0, tk.END)
        self.comment_entry.delete(0, tk.END)
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, date.today().isoformat())
        self.refresh_records()
    def on_hide(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите запись для скрытия.")
            return
        record_id = int(self.tree.get(selected[0], "id"))
        hide_record(record_id, self.current_user_id)
        self.refresh_records()
    def on_delete_by_id(self):
        id_text = self.delete_id_entry.get().strip()
        if not id_text:
            messagebox.showerror("Ошибка", "Введите ID записи для удаления.")
            return
        try:
            record_id = int(id_text)
        except ValueError:
            messagebox.showerror("Ошибка", "ID должен быть числом.")
            return
        if messagebox.askyesno("Удалить", f"Вы действительно хотите удалить запись с ID = {record_id} навсегда?"):
            delete_record_by_id(record_id, self.current_user_id)
            self.delete_id_entry.delete(0, tk.END)
            self.refresh_records()
            messagebox.showinfo("Успех", "Запись удалена.")
    def on_toggle_hidden(self):
        self.show_hidden_mode = not self.show_hidden_mode
        if self.show_hidden_mode:
            self.show_hidden_button.config(text="Показать обычные")
        else:
            self.show_hidden_button.config(text="Показать скрытые")
        self.refresh_records()
    def on_restore(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите запись для восстановления.")
            return
        record_id = int(self.tree.get(selected[0], "id"))
        show_record(record_id, self.current_user_id)
        self.refresh_records()
    def on_exit(self):
        if messagebox.askyesno("Выйти", f"Вы хотите выйти из системы ({self.current_user})?"):
            self.root.withdraw()
            login_dialog = LoginDialog(self.root)
            self.root.wait_window(login_dialog.root)
            if login_dialog.success:
                self.current_user = login_dialog.username
                self.current_user_id = get_user_id(self.current_user)
                self.root.title(f"Личная книжка учета расходов - {self.current_user}")
                self.root.deiconify()
                self.load_categories()
                self.refresh_records()
            else:
                self.root.quit()
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = ExpenseApp(root)
    root.mainloop()