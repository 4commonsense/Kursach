"""
Информационная система управления коворкинг-центром
База данных: MSSQL (SSMS)
Интерфейс: Tkinter
"""

import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc
from datetime import datetime
import re


# =============================================
# КОНФИГУРАЦИЯ ПОДКЛЮЧЕНИЯ К БАЗЕ ДАННЫХ
# =============================================
class Database:
    """Класс для работы с базой данных MSSQL"""
    
    def __init__(self):
        self.connection_string = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            "SERVER=(localdb)\\MSSQLLocalDB;"
            "DATABASE=Coworking;"
            "Trusted_Connection=yes;"
        )
        self.conn = None
        self.cursor = None
        self.table_columns = {}  # Кэш структуры таблиц
    
    def connect(self):
        """Установка соединения с БД"""
        try:
            self.conn = pyodbc.connect(self.connection_string)
            self.cursor = self.conn.cursor()
            
            # Автоматически проверяем структуру БД
            self.check_database_structure()
            
            return True
        except Exception as e:
            messagebox.showerror("Ошибка подключения", f"Не удалось подключиться к БД:\n{e}")
            return False
    
    def check_database_structure(self):
        """Проверка и сохранение структуры базы данных"""
        try:
            # Получаем список всех таблиц
            self.cursor.execute("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
                ORDER BY TABLE_NAME
            """)
            tables = self.cursor.fetchall()
            
            print("\n" + "="*60)
            print("СТРУКТУРА БАЗЫ ДАННЫХ")
            print("="*60)
            
            for table in tables:
                table_name = table[0]
                
                # Получаем колонки для каждой таблицы
                self.cursor.execute(f"""
                    SELECT 
                        COLUMN_NAME,
                        DATA_TYPE,
                        CHARACTER_MAXIMUM_LENGTH,
                        IS_NULLABLE
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = '{table_name}'
                    ORDER BY ORDINAL_POSITION
                """)
                columns = self.cursor.fetchall()
                
                # Сохраняем структуру
                self.table_columns[table_name] = [col[0] for col in columns]
                
                print(f"\n📊 Таблица: {table_name}")
                print("   Колонки:")
                for col in columns:
                    length_info = f"({col[2]})" if col[2] else ""
                    null_info = "NULL" if col[3] == 'YES' else "NOT NULL"
                    print(f"     - {col[0]} ({col[1]}{length_info}) {null_info}")
            
            print("="*60 + "\n")
            
        except Exception as e:
            print(f"⚠️ Предупреждение при проверке структуры: {e}")
    
    def table_has_column(self, table_name, column_name):
        """Проверяет, существует ли колонка в таблице"""
        if table_name in self.table_columns:
            return column_name in self.table_columns[table_name]
        return True  # Если не знаем структуру, пробуем выполнить запрос
    
    def execute_query(self, query, params=None, fetch=True):
        """Выполнение SQL-запроса с проверкой структуры"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            if fetch:
                columns = [column[0] for column in self.cursor.description] if self.cursor.description else []
                rows = self.cursor.fetchall()
                return columns, rows
            else:
                self.conn.commit()
                return True, None
        except Exception as e:
            error_msg = str(e)
            print(f"SQL Error: {error_msg}")
            messagebox.showerror("Ошибка БД", f"Ошибка выполнения запроса:\n{error_msg}")
            return None, None
    
    def close(self):
        """Закрытие соединения с БД"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()


# =============================================
# ОСНОВНОЙ КЛАСС ПРИЛОЖЕНИЯ
# =============================================
class CoworkingApp:
    """Главный класс приложения"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Coworking Center Management System v1.0")
        self.root.geometry("1400x800")
        self.root.configure(bg='#f0f0f0')
        
        # Инициализация БД
        self.db = Database()
        if not self.db.connect():
            self.root.destroy()
            return
        
        # Настройка стилей
        self.setup_styles()
        
        # Создание интерфейса
        self.create_widgets()
        
        # Загрузка данных
        self.load_dashboard()
    
    def setup_styles(self):
        """Настройка стилей оформления"""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Arial', 18, 'bold'), foreground='#2c3e50')
        style.configure('Header.TLabel', font=('Arial', 12, 'bold'), foreground='#34495e')
        style.configure('Dashboard.TFrame', background='#ecf0f1')
        style.configure('Action.TButton', font=('Arial', 10, 'bold'), padding=8)
        style.configure('Treeview', font=('Arial', 10), rowheight=25)
        style.configure('Treeview.Heading', font=('Arial', 11, 'bold'))
    
    def create_widgets(self):
        """Создание всех элементов интерфейса"""
        self.create_header()
        self.create_sidebar()
        self.create_main_area()
        self.create_statusbar()
    
    def create_header(self):
        """Создание верхней панели"""
        header_frame = tk.Frame(self.root, bg='#2c3e50', height=60)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        
        title_label = tk.Label(
            header_frame, 
            text="COWORKING CENTER MANAGEMENT SYSTEM", 
            font=('Arial', 20, 'bold'), 
            bg='#2c3e50', 
            fg='white'
        )
        title_label.pack(pady=15)
        
        self.clock_label = tk.Label(
            header_frame, 
            font=('Arial', 10), 
            bg='#2c3e50', 
            fg='#bdc3c7'
        )
        self.clock_label.pack(side=tk.RIGHT, padx=20, pady=5)
        self.update_clock()
    
    def create_sidebar(self):
        """Создание боковой панели навигации"""
        self.sidebar = tk.Frame(self.root, bg='#34495e', width=200)
        self.sidebar.pack(fill=tk.Y, side=tk.LEFT)
        self.sidebar.pack_propagate(False)
        
        buttons = [
            ("📊 Дашборд", self.load_dashboard),
            ("👥 Пользователи", self.load_users),
            ("🏢 Рабочие места", self.load_workspaces),
            ("📅 Бронирования", self.load_bookings),
            ("🛠 Услуги", self.load_services),
            ("💰 Платежи", self.load_payments),
            ("📈 Структура БД", self.show_database_structure),
        ]
        
        for text, command in buttons:
            btn = tk.Button(
                self.sidebar,
                text=text,
                command=command,
                font=('Arial', 11),
                bg='#34495e',
                fg='white',
                relief=tk.FLAT,
                padx=20,
                pady=10,
                anchor='w',
                cursor='hand2'
            )
            btn.pack(fill=tk.X)
            btn.bind('<Enter>', lambda e, b=btn: b.configure(bg='#2c3e50'))
            btn.bind('<Leave>', lambda e, b=btn: b.configure(bg='#34495e'))
    
    def create_main_area(self):
        """Создание основной рабочей области"""
        self.main_frame = tk.Frame(self.root, bg='#ecf0f1')
        self.main_frame.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        
        self.section_title = tk.Label(
            self.main_frame,
            text="Дашборд",
            font=('Arial', 16, 'bold'),
            bg='#ecf0f1',
            fg='#2c3e50'
        )
        self.section_title.pack(pady=10, anchor='w', padx=20)
        
        self.content_frame = tk.Frame(self.main_frame, bg='#ecf0f1')
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    def create_statusbar(self):
        """Создание строки состояния"""
        self.statusbar = tk.Label(
            self.root,
            text="Готов к работе | База данных подключена",
            relief=tk.SUNKEN,
            anchor='w',
            bg='#bdc3c7'
        )
        self.statusbar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def clear_content(self):
        """Очистка рабочей области"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def update_clock(self):
        """Обновление часов"""
        current_time = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        self.clock_label.config(text=current_time)
        self.root.after(1000, self.update_clock)
    
    # =============================================
    # ПОКАЗ СТРУКТУРЫ БАЗЫ ДАННЫХ
    # =============================================
    def show_database_structure(self):
        """Отображение структуры базы данных в интерфейсе"""
        self.clear_content()
        self.section_title.config(text="📈 СТРУКТУРА БАЗЫ ДАННЫХ")
        
        # Создаем текстовое поле с прокруткой
        frame = tk.Frame(self.content_frame, bg='white')
        frame.pack(fill=tk.BOTH, expand=True)
        
        text_widget = tk.Text(frame, wrap=tk.NONE, font=('Consolas', 10))
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Скроллбары
        vsb = tk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
        hsb = tk.Scrollbar(frame, orient="horizontal", command=text_widget.xview)
        text_widget.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Заполняем информацией о структуре
        text_widget.insert(tk.END, "="*80 + "\n")
        text_widget.insert(tk.END, "СТРУКТУРА БАЗЫ ДАННЫХ COWORKING\n")
        text_widget.insert(tk.END, "="*80 + "\n\n")
        
        try:
            # Получаем список таблиц
            self.db.cursor.execute("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
                ORDER BY TABLE_NAME
            """)
            tables = self.db.cursor.fetchall()
            
            for table in tables:
                table_name = table[0]
                text_widget.insert(tk.END, f"📊 Таблица: {table_name}\n")
                text_widget.insert(tk.END, "-"*50 + "\n")
                
                # Получаем колонки
                self.db.cursor.execute(f"""
                    SELECT 
                        COLUMN_NAME,
                        DATA_TYPE,
                        CHARACTER_MAXIMUM_LENGTH,
                        IS_NULLABLE,
                        COLUMN_DEFAULT
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = '{table_name}'
                    ORDER BY ORDINAL_POSITION
                """)
                columns = self.db.cursor.fetchall()
                
                text_widget.insert(tk.END, "  Колонки:\n")
                for col in columns:
                    col_name = col[0]
                    data_type = col[1]
                    max_len = f"({col[2]})" if col[2] else ""
                    nullable = "NULL" if col[3] == 'YES' else "NOT NULL"
                    default = f" DEFAULT {col[4]}" if col[4] else ""
                    
                    text_widget.insert(tk.END, f"    • {col_name}: {data_type}{max_len} {nullable}{default}\n")
                
                # Получаем количество записей
                self.db.cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
                count = self.db.cursor.fetchone()[0]
                text_widget.insert(tk.END, f"  Записей: {count}\n\n")
                
                # Показываем первые 3 записи
                if count > 0:
                    self.db.cursor.execute(f"SELECT TOP 3 * FROM [{table_name}]")
                    # Получаем имена колонок
                    col_names = [desc[0] for desc in self.db.cursor.description]
                    rows = self.db.cursor.fetchall()
                    
                    text_widget.insert(tk.END, f"  Примеры данных:\n")
                    for row in rows:
                        text_widget.insert(tk.END, "    ")
                        for name, value in zip(col_names, row):
                            text_widget.insert(tk.END, f"{name}={value}, ")
                        text_widget.insert(tk.END, "\n")
                    text_widget.insert(tk.END, "\n")
        
        except Exception as e:
            text_widget.insert(tk.END, f"❌ Ошибка при получении структуры: {e}\n")
        
        text_widget.insert(tk.END, "="*80 + "\n")
        text_widget.config(state=tk.DISABLED)  # Делаем текст только для чтения
    
    # =============================================
    # ДАШБОРД
    # =============================================
    def load_dashboard(self):
        """Загрузка дашборда с общей статистикой"""
        self.clear_content()
        self.section_title.config(text="📊 ДАШБОРД")
        
        # Статистические карточки
        cards_frame = tk.Frame(self.content_frame, bg='#ecf0f1')
        cards_frame.pack(fill=tk.X, pady=10)
        
        # Получение статистики
        stats = []
        
        # Количество пользователей
        _, users = self.db.execute_query("SELECT COUNT(*) FROM Users")
        if users:
            stats.append(("👥 Всего пользователей", users[0][0]))
        
        # Активные бронирования (проверяем наличие колонки Status)
        if self.db.table_has_column('Bookings', 'Status'):
            _, bookings = self.db.execute_query(
                "SELECT COUNT(*) FROM Bookings WHERE Status = 'Confirmed'"
            )
        else:
            _, bookings = self.db.execute_query("SELECT COUNT(*) FROM Bookings")
        
        if bookings:
            stats.append(("📅 Бронирований", bookings[0][0]))
        
        # Всего рабочих мест
        _, spaces = self.db.execute_query("SELECT COUNT(*) FROM Workspaces")
        if spaces:
            stats.append(("🏢 Рабочих мест", spaces[0][0]))
        
        # Общая выручка (проверяем наличие таблицы Payments)
        if 'Payments' in self.db.table_columns:
            _, revenue = self.db.execute_query("SELECT COALESCE(SUM(Amount), 0) FROM Payments")
            if revenue:
                stats.append(("💰 Общая выручка", f"{revenue[0][0]:.2f} ₽"))
        
        # Отображение карточек
        for i, (title, value) in enumerate(stats):
            card = tk.Frame(cards_frame, bg='white', relief=tk.RAISED, bd=2)
            card.pack(side=tk.LEFT, padx=10, pady=10, expand=True, fill=tk.BOTH)
            
            tk.Label(card, text=title, font=('Arial', 11), bg='white', fg='#7f8c8d').pack(pady=5)
            tk.Label(card, text=str(value), font=('Arial', 24, 'bold'), bg='white', fg='#2c3e50').pack(pady=5)
        
        # Последние бронирования
        self.show_recent_bookings()
    
    def show_recent_bookings(self):
        """Отображение последних бронирований"""
        frame = tk.Frame(self.content_frame, bg='white', relief=tk.GROOVE, bd=2)
        frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        tk.Label(
            frame,
            text="Последние бронирования",
            font=('Arial', 12, 'bold'),
            bg='white',
            fg='#2c3e50'
        ).pack(anchor='w', padx=10, pady=5)
        
        # Безопасный запрос с проверкой существования таблиц
        query = """
            SELECT TOP 10 
                b.BookingID,
                u.FirstName + ' ' + u.LastName as Client,
                w.Name as Workspace,
                b.StartTime,
                b.EndTime,
                b.TotalPrice,
                COALESCE(b.Status, 'N/A') as Status
            FROM Bookings b
            LEFT JOIN Users u ON b.UserID = u.UserID
            LEFT JOIN Workspaces w ON b.WorkspaceID = w.WorkspaceID
            ORDER BY b.CreatedAt DESC
        """
        
        columns, rows = self.db.execute_query(query)
        
        if rows:
            # Создаем фрейм для таблицы
            table_frame = tk.Frame(frame, bg='white')
            table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            tree = ttk.Treeview(
                table_frame,
                columns=['ID', 'Client', 'Workspace', 'Start', 'End', 'Price', 'Status'],
                show='headings',
                height=8
            )
            
            # Настройка колонок
            display_columns = [
                ('ID', 'ID', 50),
                ('Client', 'Клиент', 150),
                ('Workspace', 'Рабочее место', 120),
                ('Start', 'Начало', 130),
                ('End', 'Конец', 130),
                ('Price', 'Стоимость', 100),
                ('Status', 'Статус', 100),
            ]
            
            for col_id, col_text, width in display_columns:
                tree.heading(col_id, text=col_text)
                tree.column(col_id, width=width, anchor='center')
            
            # Заполнение данных
            for row in rows:
                # Форматируем данные
                formatted_row = list(row)
                # Форматируем даты
                for i in [3, 4]:  # StartTime, EndTime
                    if formatted_row[i] and isinstance(formatted_row[i], datetime):
                        formatted_row[i] = formatted_row[i].strftime("%d.%m.%Y %H:%M")
                # Форматируем цену
                if formatted_row[5]:
                    formatted_row[5] = f"{formatted_row[5]:.2f} ₽"
                
                tree.insert('', 'end', values=formatted_row)
            
            # Скроллбары
            vsb = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
            hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=tree.xview)
            tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
            
            tree.grid(row=0, column=0, sticky='nsew')
            vsb.grid(row=0, column=1, sticky='ns')
            hsb.grid(row=1, column=0, sticky='ew')
            
            table_frame.grid_rowconfigure(0, weight=1)
            table_frame.grid_columnconfigure(0, weight=1)
    
    # =============================================
    # ПОЛЬЗОВАТЕЛИ
    # =============================================
    def load_users(self):
        """Управление пользователями"""
        self.clear_content()
        self.section_title.config(text="👥 УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ")
        
        # Панель инструментов
        toolbar = tk.Frame(self.content_frame, bg='#ecf0f1')
        toolbar.pack(fill=tk.X, pady=5)
        
        tk.Button(
            toolbar,
            text="➕ Добавить",
            command=self.add_user_dialog,
            bg='#27ae60',
            fg='white',
            font=('Arial', 10),
            padx=15,
            pady=5,
            cursor='hand2'
        ).pack(side=tk.LEFT, padx=5)
        
        # Получаем данные с проверкой структуры
        query = "SELECT UserID, FirstName, LastName, Email, Phone, UserType, CreatedAt FROM Users ORDER BY CreatedAt DESC"
        columns, rows = self.db.execute_query(query)
        
        if rows:
            self.create_table(
                tree_columns=['ID', 'Имя', 'Фамилия', 'Email', 'Телефон', 'Тип', 'Создан'],
                data=rows,
                widths=[50, 120, 120, 180, 130, 80, 150],
                identifier='users_table'
            )
    
    def add_user_dialog(self):
        """Диалог добавления пользователя"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавление пользователя")
        dialog.geometry("400x400")
        dialog.resizable(False, False)
        
        fields = [
            ("Имя:", "first_name"),
            ("Фамилия:", "last_name"),
            ("Email:", "email"),
            ("Телефон:", "phone"),
        ]
        
        entries = {}
        for label_text, field_name in fields:
            frame = tk.Frame(dialog)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            tk.Label(frame, text=label_text, width=12, anchor='w').pack(side=tk.LEFT)
            entry = tk.Entry(frame, width=30)
            entry.pack(side=tk.LEFT, padx=5)
            entries[field_name] = entry
        
        # Тип пользователя
        frame = tk.Frame(dialog)
        frame.pack(fill=tk.X, padx=20, pady=5)
        tk.Label(frame, text="Тип:", width=12, anchor='w').pack(side=tk.LEFT)
        user_type = ttk.Combobox(frame, values=['Client', 'Staff'], width=28)
        user_type.pack(side=tk.LEFT, padx=5)
        user_type.current(0)
        entries['user_type'] = user_type
        
        def save():
            first_name = entries['first_name'].get()
            last_name = entries['last_name'].get()
            email = entries['email'].get()
            phone = entries['phone'].get()
            u_type = entries['user_type'].get()
            
            if not all([first_name, last_name, email, phone]):
                messagebox.showwarning("Проверка", "Заполните все поля!")
                return
            
            if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                messagebox.showwarning("Проверка", "Некорректный email!")
                return
            
            success, _ = self.db.execute_query(
                "INSERT INTO Users (FirstName, LastName, Email, Phone, UserType, CreatedAt) VALUES (?, ?, ?, ?, ?, GETDATE())",
                (first_name, last_name, email, phone, u_type),
                fetch=False
            )
            
            if success:
                messagebox.showinfo("Успех", "Пользователь добавлен!")
                dialog.destroy()
                self.load_users()
        
        tk.Button(
            dialog,
            text="Сохранить",
            command=save,
            bg='#27ae60',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=10
        ).pack(pady=20)
    
    # =============================================
    # РАБОЧИЕ МЕСТА
    # =============================================
    def load_workspaces(self):
        """Управление рабочими местами"""
        self.clear_content()
        self.section_title.config(text="🏢 РАБОЧИЕ МЕСТА")
        
        # Проверяем структуру таблицы
        if self.db.table_has_column('Workspaces', 'Status'):
            query = "SELECT WorkspaceID, Name, Status FROM Workspaces ORDER BY Name"
            tree_columns = ['ID', 'Название', 'Статус']
            widths = [80, 250, 150]
        else:
            query = "SELECT WorkspaceID, Name FROM Workspaces ORDER BY Name"
            tree_columns = ['ID', 'Название']
            widths = [80, 350]
        
        columns, rows = self.db.execute_query(query)
        
        if rows:
            self.create_table(
                tree_columns=tree_columns,
                data=rows,
                widths=widths,
                identifier='workspaces_table'
            )
    
    # =============================================
    # БРОНИРОВАНИЯ
    # =============================================
    def load_bookings(self):
        """Управление бронированиями"""
        self.clear_content()
        self.section_title.config(text="📅 БРОНИРОВАНИЯ")
        
        toolbar = tk.Frame(self.content_frame, bg='#ecf0f1')
        toolbar.pack(fill=tk.X, pady=5)
        
        tk.Button(
            toolbar,
            text="➕ Новое бронирование",
            command=self.new_booking_dialog,
            bg='#27ae60',
            fg='white',
            font=('Arial', 10),
            padx=15,
            pady=5,
            cursor='hand2'
        ).pack(side=tk.LEFT, padx=5)
        
        query = """
            SELECT 
                b.BookingID,
                u.FirstName + ' ' + u.LastName,
                w.Name,
                b.StartTime,
                b.EndTime,
                b.TotalPrice,
                COALESCE(b.Status, 'N/A')
            FROM Bookings b
            LEFT JOIN Users u ON b.UserID = u.UserID
            LEFT JOIN Workspaces w ON b.WorkspaceID = w.WorkspaceID
            ORDER BY b.StartTime DESC
        """
        
        columns, rows = self.db.execute_query(query)
        
        if rows:
            self.create_table(
                tree_columns=['ID', 'Клиент', 'Место', 'Начало', 'Конец', 'Стоимость', 'Статус'],
                data=rows,
                widths=[50, 180, 150, 130, 130, 100, 100],
                identifier='bookings_table'
            )
    
    def new_booking_dialog(self):
        """Диалог создания нового бронирования"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Новое бронирование")
        dialog.geometry("500x450")
        
        # Выбор клиента
        tk.Label(dialog, text="Клиент:", font=('Arial', 10, 'bold')).pack(pady=5)
        _, users = self.db.execute_query(
            "SELECT UserID, FirstName + ' ' + LastName FROM Users WHERE UserType = 'Client'"
        )
        user_combo = ttk.Combobox(
            dialog,
            values=[f"{u[0]} - {u[1]}" for u in users] if users else [],
            width=50
        )
        user_combo.pack(pady=5)
        
        # Выбор рабочего места
        tk.Label(dialog, text="Рабочее место:", font=('Arial', 10, 'bold')).pack(pady=5)
        
        # Проверяем наличие колонки Status
        if self.db.table_has_column('Workspaces', 'Status'):
            spaces_query = "SELECT WorkspaceID, Name FROM Workspaces WHERE Status = 'Available'"
        else:
            spaces_query = "SELECT WorkspaceID, Name FROM Workspaces"
        
        _, spaces = self.db.execute_query(spaces_query)
        space_combo = ttk.Combobox(
            dialog,
            values=[f"{s[0]} - {s[1]}" for s in spaces] if spaces else [],
            width=50
        )
        space_combo.pack(pady=5)
        
        # Даты
        tk.Label(dialog, text="Дата и время начала:", font=('Arial', 10, 'bold')).pack(pady=5)
        start_entry = tk.Entry(dialog, width=30)
        start_entry.insert(0, "2026-05-10 09:00")
        start_entry.pack(pady=5)
        
        tk.Label(dialog, text="Дата и время окончания:", font=('Arial', 10, 'bold')).pack(pady=5)
        end_entry = tk.Entry(dialog, width=30)
        end_entry.insert(0, "2026-05-10 18:00")
        end_entry.pack(pady=5)
        
        def save_booking():
            if not user_combo.get() or not space_combo.get():
                messagebox.showwarning("Проверка", "Выберите клиента и рабочее место!")
                return
            
            user_id = user_combo.get().split(' - ')[0]
            space_id = space_combo.get().split(' - ')[0]
            
            try:
                start = datetime.strptime(start_entry.get(), "%Y-%m-%d %H:%M")
                end = datetime.strptime(end_entry.get(), "%Y-%m-%d %H:%M")
                hours = (end - start).total_seconds() / 3600
                total_price = hours * 300
            except:
                messagebox.showwarning("Ошибка", "Неверный формат даты!")
                return
            
            success, _ = self.db.execute_query(
                "INSERT INTO Bookings (UserID, WorkspaceID, StartTime, EndTime, TotalPrice, Status, CreatedAt) VALUES (?, ?, ?, ?, ?, 'Pending', GETDATE())",
                (user_id, space_id, start, end, total_price),
                fetch=False
            )
            
            if success:
                messagebox.showinfo("Успех", "Бронирование создано!")
                dialog.destroy()
                self.load_bookings()
        
        tk.Button(
            dialog,
            text="Создать бронирование",
            command=save_booking,
            bg='#27ae60',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=10
        ).pack(pady=20)
    
    # =============================================
    # УСЛУГИ
    # =============================================
    def load_services(self):
        """Управление услугами"""
        self.clear_content()
        self.section_title.config(text="🛠 ДОПОЛНИТЕЛЬНЫЕ УСЛУГИ")
        
        columns, rows = self.db.execute_query("""
            SELECT ServiceID, Name, Description, Price
            FROM Services
            ORDER BY Name
        """)
        
        if rows:
            self.create_table(
                tree_columns=['ID', 'Название', 'Описание', 'Цена'],
                data=rows,
                widths=[50, 200, 300, 100],
                identifier='services_table'
            )
    
    # =============================================
    # ПЛАТЕЖИ
    # =============================================
    def load_payments(self):
        """Управление платежами"""
        self.clear_content()
        self.section_title.config(text="💰 ПЛАТЕЖИ")
        
        query = """
            SELECT 
                p.PaymentID,
                u.FirstName + ' ' + u.LastName,
                p.Amount,
                p.PaymentDate,
                p.PaymentMethod
            FROM Payments p
            JOIN Bookings b ON p.BookingID = b.BookingID
            JOIN Users u ON b.UserID = u.UserID
            ORDER BY p.PaymentDate DESC
        """
        
        columns, rows = self.db.execute_query(query)
        
        if rows:
            self.create_table(
                tree_columns=['ID', 'Клиент', 'Сумма', 'Дата', 'Метод'],
                data=rows,
                widths=[50, 200, 100, 150, 100],
                identifier='payments_table'
            )
    
    # =============================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # =============================================
    def create_table(self, tree_columns, data, widths, identifier):
        """Создание таблицы с данными"""
        frame = tk.Frame(self.content_frame, bg='white')
        frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Создаем Treeview
        tree = ttk.Treeview(
            frame,
            columns=tree_columns,
            show='headings',
            height=15
        )
        
        # Настройка колонок
        for col_name, width in zip(tree_columns, widths):
            tree.heading(col_name, text=col_name)
            tree.column(col_name, width=width, anchor='center')
        
        # Добавление данных
        if data:
            for row in data:
                # Форматируем даты и числа
                formatted_row = []
                for value in row:
                    if isinstance(value, datetime):
                        formatted_row.append(value.strftime("%d.%m.%Y %H:%M"))
                    elif isinstance(value, float):
                        formatted_row.append(f"{value:.2f}")
                    else:
                        formatted_row.append(value)
                tree.insert('', 'end', values=formatted_row)
        
        # Скроллбары
        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        
        # Сохраняем ссылку
        setattr(self, identifier, tree)
    
    def get_selected_item(self, table_attr):
        """Получение выбранного элемента из таблицы"""
        tree = getattr(self, table_attr, None)
        if not tree:
            return None
        
        selection = tree.selection()
        if not selection:
            return None
        
        item = tree.item(selection[0])
        values = item['values']
        return values[0] if values else None


# =============================================
# ЗАПУСК ПРИЛОЖЕНИЯ
# =============================================
def main():
    root = tk.Tk()
    app = CoworkingApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.db.close(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()