import sqlite3
from datetime import datetime
import sys


class Task:
    def __init__(self, id=None, title="", created_date=None):
        self.id = id
        self.title = title
        self.created_date = created_date or datetime.now().strftime("%Y-%m-%d")


class TaskManager:
    def __init__(self, db_path='tasks.db'):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_date DATE NOT NULL
            )
        ''')
        conn.commit()
        conn.close()

    def add_task(self, title):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (title, created_date) VALUES (?, ?)",
            (title, datetime.now().strftime("%Y-%m-%d"))
        )
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        print(f"Задача добавлена! ID: {task_id}")
        return task_id

    def print_table(self, headers, data):
        if not data:
            return

        col_widths = [len(h) for h in headers]
        for row in data:
            for i, cell in enumerate(row):
                col_widths[i] = max(col_widths[i], len(str(cell)))

        header_row = "│ " + " │ ".join(f"{h:<{w}}" for h, w in zip(headers, col_widths)) + " │"
        separator = "├" + "─" * (len(header_row) - 2) + "┤"

        print(header_row)
        print(separator)

        for row in data:
            row_str = "│ " + " │ ".join(f"{str(cell):<{w}}" for cell, w in zip(row, col_widths)) + " │"
            print(row_str)
        print("└" + "─" * (len(header_row) - 2) + "┘")

    def list_tasks(self, sort_by_date=False):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if sort_by_date:
            cursor.execute("SELECT id, title, created_date FROM tasks ORDER BY created_date DESC")
        else:
            cursor.execute("SELECT id, title, created_date FROM tasks ORDER BY id")

        tasks = cursor.fetchall()
        conn.close()

        if not tasks:
            print("Список задач пуст")
            return

        table_data = [[task[0], task[1], task[2]] for task in tasks]
        headers = ["ID", "Название", "Дата создания"]
        self.print_table(headers, table_data)

    def edit_task(self, task_id, new_title=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if new_title:
            cursor.execute("UPDATE tasks SET title=? WHERE id=?", (new_title, task_id))

        if cursor.rowcount > 0:
            conn.commit()
            print(f"Задача {task_id} обновлена!")
        else:
            print(f"Задача с ID {task_id} не найдена")

        conn.close()

    def delete_task(self, task_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id=?", (task_id,))

        if cursor.rowcount > 0:
            conn.commit()
            print(f"Задача {task_id} удалена!")
        else:
            print(f"Задача с ID {task_id} не найдена")

        conn.close()

    def find_by_date(self, date_str):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, title, created_date FROM tasks WHERE created_date = ? ORDER BY id",
            (date_str,)
        )
        tasks = cursor.fetchall()
        conn.close()

        if not tasks:
            print(f"Задач на {date_str} не найдено")
            return

        table_data = [[t[0], t[1], t[2]] for t in tasks]
        headers = ["ID", "Название", "Дата"]
        self.print_table(headers, table_data)


def print_menu():
    print("МЕНЮ:")
    print("1. Добавить задачу")
    print("2. Показать все задачи")
    print("3. Сортировать по дате")
    print("4. Изменить задачу")
    print("5. Удалить задачу")
    print("6. Поиск по дате")
    print("0. Выход")


def main():
    manager = TaskManager()

    while True:
        print_menu()
        choice = input("Выберите действие: ").strip()

        if choice == "1":
            title = input("Название задачи: ").strip()
            if title:
                manager.add_task(title)
            else:
                print("Название обязательно!")

        elif choice == "2":
            manager.list_tasks()

        elif choice == "3":
            manager.list_tasks(sort_by_date=True)

        elif choice == "4":
            task_id = input("ID задачи для изменения: ").strip()
            if task_id.isdigit():
                new_title = input("Новое название: ").strip()
                if new_title:
                    manager.edit_task(int(task_id), new_title)
                else:
                    print("Название не может быть пустым")
            else:
                print("Введите корректный ID")

        elif choice == "5":
            task_id = input("ID задачи для удаления: ").strip()
            if task_id.isdigit():
                confirm = input(f"Удалить задачу {task_id}? (да/нет): ").lower()
                if confirm == 'да':
                    manager.delete_task(int(task_id))
            else:
                print("Введите корректный ID")

        elif choice == "6":
            date = input("Дата (YYYY-MM-DD): ").strip()
            if len(date) == 10 and date.count('-') == 2:
                manager.find_by_date(date)
            else:
                print("Формат: YYYY-MM-DD")

        elif choice == "0":
            print("Выход из программы.")
            sys.exit(0)

        else:
            print("Неверный выбор.")


if __name__ == "__main__":
    main()