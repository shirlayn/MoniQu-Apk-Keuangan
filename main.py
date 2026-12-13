import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk,ImageDraw, ImageFont
import csv
import os
import hashlib
import secrets
import hmac
from tkinter import messagebox
import math
from datetime import datetime, timedelta

# Mengubah password menggunakan metode PBKDF2 dan salt acak
def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return salt, password_hash

# membuat nama file database CSV dan status sesi pengguna
USER_FILE = "users.csv"
current_user = None
default_transaction_type = "Expense"
TRANSACTION_FILE = "transactions.csv"

# Membuat file transaksi jika belum ada
if not os.path.exists(TRANSACTION_FILE):
    with open(TRANSACTION_FILE, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            "email",
            "type",
            "category",
            "amount",
            "description",
            "date"
        ])

# Mengambil riwayat transaksi milik pengguna yang sedang login
def get_user_transactions():
    if current_user is None:
        return []

    transactions = []

    with open(TRANSACTION_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if row["email"] == current_user["email"]:
                transactions.append(row)

    # Transaksi terbaru ditampilkan lebih dulu
    return transactions[::-1]

# Menghitung total pengeluaran per hari/minggu/bulan untuk grafik
def get_expense_analytics(period, reference_date=None):
    if reference_date is None:
        reference_date = datetime.today().date()

    transactions = get_user_transactions()
    # Menentukan label sumbu X dan jumlah slot data sesuai periode
    if period == "Weekly":
        labels = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
        values = [0] * 7

        start_date = reference_date - timedelta(
            days=reference_date.weekday()
        )

    elif period == "Monthly":
        labels = ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5"]
        values = [0] * 5

    elif period == "Yearly":
        labels = [
            "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
            "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
        ]
        values = [0] * 12

    else:
        return [], []
    
    # Mengelompokkan nominal pengeluaran ke dalam kelompok waktu yang sesuai
    for item in transactions:
        if item["type"] != "Pengeluaran":
            continue

        try:
            try:
                transaction_date = datetime.strptime(
                    item["date"], "%d/%m/%y"
                ).date()
            except ValueError:
                transaction_date = datetime.strptime(
                    item["date"], "%d/%m/%Y"
                ).date()

            amount = float(item["amount"])

        except (ValueError, TypeError, KeyError):
            continue

        if period == "Weekly":
            start_date = reference_date - timedelta(
                days=reference_date.weekday()
            )

            if start_date <= transaction_date <= reference_date:
                values[transaction_date.weekday()] += amount

        elif period == "Monthly":
            if (
                transaction_date.month == reference_date.month
                and transaction_date.year == reference_date.year
            ):
                week_index = (transaction_date.day - 1) // 7
                values[week_index] += amount

        elif period == "Yearly":
            if transaction_date.year == reference_date.year:
                values[transaction_date.month - 1] += amount

    return labels, values

# Menghitung total pemasukan, total pengeluaran, dan sisa saldo untuk halaman Home
def get_home_summary():
    transactions = get_user_transactions()

    total_income = 0
    total_expense = 0

    for transaction in transactions:
        amount = float(transaction["amount"])

        if transaction["type"] == "Pemasukan":
            total_income += amount

        elif transaction["type"] == "Pengeluaran":
            total_expense += amount

    total_balance = total_income - total_expense

    return total_balance, total_income, total_expense

# Membuat file CSV pengguna jika belum tersedia
if not os.path.exists(USER_FILE):
    with open(USER_FILE, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["name", "email", "phone","salt","password_hash"])

# Inisialisasi jendela utama aplikasi Tkinter
window = tk.Tk()
window.title("MoniQu")
window.geometry("324x576")
window.resizable(False, False)

# Tempat menampilkan gambar(latar belakang halaman)
screen = tk.Label(window, borderwidth=0)
screen.pack()

# Frame dan tombol navigasi bawah
nav_frame = tk.Frame(window, bg="white", height=65)
nav_frame.place(x=0, y=511, width=324, height=65)

nav_items = [
    ("Home", "home"),
    ("Analytics", "analytics"),
    ("History", "transactions"),
    ("Profile", "profile")
]

for index, (label, page) in enumerate(nav_items):
    button = tk.Button(
        nav_frame,
        text=label,
        font=("Arial", 8),
        bg="white",
        fg="#25477F",
        relief="flat",
        command=lambda p=page: show_page(
            "assets/" + p + ".png"
        )
    )
    button.place(
        x=index * 81,
        y=10,
        width=81,
        height=45
    )

# Fungsi untuk mengganti halaman
def show_page(image_path):
    global photo, name_entry, email_entry, phone_entry, password_entry
    global type_box
    global category_box
    global amount_entry
    global description_entry
    global date_entry
    global type_var
    global category_var

    # Hapus semua komponen halaman sebelumnya
    for widget in window.winfo_children():
        widget.destroy()

   # menyesuaikan ukuran gambar dgn ukuran jendela apk
    image = Image.open(image_path)
    image = image.resize((324, 576))

    # Menambahkan 3 transaksi terbaru pada gambar Home
    if image_path == "assets/home.png":
        recent_transactions = get_user_transactions()[:3]

        draw = ImageDraw.Draw(image)

        try:
            font_name = ImageFont.truetype("arial.ttf", 9)
            font_detail = ImageFont.truetype("arial.ttf", 7)
            font_amount = ImageFont.truetype("arialbd.ttf", 9)
        except OSError:
            font_name = ImageFont.load_default()
            font_detail = ImageFont.load_default()
            font_amount = ImageFont.load_default()

        positions = [337, 387, 437]

        if not recent_transactions:
            draw.text(
                (62, 345),
                "Belum ada aktivitas",
                fill="#777777",
                font=font_name
            )

        else:
            for item, y in zip(recent_transactions, positions):
                is_income = item["type"] == "Pemasukan"

                sign = "+" if is_income else "-"
                color = "#24866B" if is_income else "#C65368"

                description = (
                    item["description"]
                    if item["description"]
                    else item["category"]
                )

                draw.text(
                    (62, y),
                    description,
                    fill="#263247",
                    font=font_name
                )

                draw.text(
                    (62, y + 17),
                    f'{item["category"]} · {item["date"]}',
                    fill="#777777",
                    font=font_detail
                )

                amount_text = (
                    f'{sign}Rp. {float(item["amount"]):,.0f}'
                )

                draw.text(
                    (405, y + 7),
                    amount_text,
                    fill=color,
                    font=font_amount,
                    anchor="ra"
                )

    photo = ImageTk.PhotoImage(image)


    # Tampilkan gambar
    screen = tk.Label(window, image=photo, borderwidth=0)
    screen.image = photo
    screen.pack()

    # Halaman Login: menampilkan kolom input email, password, dan tombol masuk
    if image_path == "assets/login.png":
        email_entry = tk.Entry(window, font=("Arial", 11))
        email_entry.place(x=49, y=173, width=234, height=32)

        password_entry = tk.Entry(
            window,
            font=("Arial", 11),
            show="*"
        )
        password_entry.place(x=50, y=245, width=220, height=32)

        login_button = tk.Button(
            window,
            text="LOGIN",
            font=("Arial", 11, "bold"),
            bg="#25447D",
            fg="white",
            relief="flat",
            command= login
        )
        login_button.place(x=45, y=299, width=230, height=35)
        
        # Fungsi tombol mata untuk menampilkan atau menyembunyikan teks password
        def toggle_password():
            if password_entry.cget("show") == "*":
               password_entry.config(show="")
            else:
               password_entry.config(show="*")


        eye_button = tk.Button(
            window,
            text="👁",
            command=toggle_password,
            bg="white",
            relief="flat"
    )

        eye_button.place(x=270, y=249, width=30, height=30)
        
        
        

        create_account_button = tk.Button(
        window,
        text="Create Account",
        command=lambda: show_page("assets/register.png"),
        relief="flat",
        bg="#C3E4E1",
        fg="#25447D"
        )

        create_account_button.place(x=164, y=365)

    # Halaman Register: menampilkan formulir pendaftaran akun baru
    if image_path == "assets/register.png":

        name_entry = tk.Entry(window, bd=0, highlightthickness=0)
        name_entry.place(x=50, y=165, width=220, height=30)

        email_entry = tk.Entry(window, bd=0, highlightthickness=0)
        email_entry.place(x=50, y=236, width=220, height=30)

        phone_entry = tk.Entry(window, bd=0, highlightthickness=0)
        phone_entry.place(x=50, y=299, width=220, height=30)

        password_entry = tk.Entry(
            window, bd=0, highlightthickness=0, show="*"
        )
        password_entry.place(x=50, y=370, width=220, height=30)

        # Fungsi tombol mata untuk menampilkan atau menyembunyikan teks password
        def toggle_password():
            if password_entry.cget("show") == "*":
               password_entry.config(show="")
            else:
               password_entry.config(show="*")


        eye_button = tk.Button(
            window,
            text="👁",
            command=toggle_password,
            bg="white",
            relief="flat"
     )

        eye_button.place(x=265, y=370, width=30, height=30)

        agree_var = tk.BooleanVar()

        agree_check = tk.Checkbutton(
            window,
            variable=agree_var,
            bg="white",
            activebackground="white",
            selectcolor="#4169E1"
        )
        agree_check.place(x=16, y=414)

        create_button = tk.Button(
        window,
        text="CREATE ACCOUNT",
        bg="#25447D",
        fg="white",
        relief="flat",
        command=create_account
    )

        create_button.place(x=100, y=454)

        login_button = tk.Button(
            window,
            text="log in",
            command=lambda: show_page("assets/login.png"),
            relief="flat",
            bg="#C3E4E1",
            fg="#25447D"
        )
        login_button.place(x=200, y=493)


    # Halaman Home (Beranda)
    if image_path == "assets/home.png":

        # mengambil nama pengguna yang sedang login
        user_name = current_user["name"] if current_user else "User"

        # Menutup tulisan bawaan dari desain gambar awal
        cover_name = tk.Label(
            window,
            text="",
            bg="#FCECEF",
            bd=0
        )
        cover_name.place(x=20, y=33, width=130, height=40)

        # menampilkan sapaan dan nama pengguna aktif
        welcome_label = tk.Label(
            window,
            text="Good morning,",
            font=("Arial", 11),
            bg="#FCECEF",
            fg="#777777"
        )
        welcome_label.place(x=210, y=29)

        name_label = tk.Label(
            window,
            text=user_name,
            font=("Arial", 10, "bold"),
            bg="#FCECEF",
            fg="#263247"
        )
        name_label.place(x=210, y=48)

        


        # Mengambil ringkasan transaksi pengguna
        total_balance, total_income, total_expense = get_home_summary()

        # Format nominal Rupiah
        def format_rupiah(amount):
            formatted = f"{amount:,.2f}"
            formatted = formatted.replace(",", "X")
            formatted = formatted.replace(".", ",")
            formatted = formatted.replace("X", ".")
            return "Rp. " + formatted

        # Menampilkan total saldo
        balance_label = tk.Label(
            window,
            text=format_rupiah(total_balance),
            font=("Arial", 18, "bold"),
            bg="#24447E",
            fg="white"
        )
        balance_label.place(x=25, y=130, width=260)

        # Fitur tombol mata untuk menampilkan atau menyembunyikan saldo
        balance_visible = [True]

        def toggle_balance():
            if balance_visible[0]:
                balance_label.config(text="Rp. ••••••••••••••")
                balance_visible[0] = False
                eye_button.config(text="🙈")
            else:
                balance_label.config(text=format_rupiah(total_balance))
                balance_visible[0] = True
                eye_button.config(text="👁")

        eye_button = tk.Button(
            window,
            text="👁",
            font=("Arial", 10),
            bg="#24447E",
            fg="white",
            relief="flat",
            bd=0,
            command=toggle_balance
        )
        eye_button.place(x=267, y=105, width=27, height=22)

        # Menampilkan total pemasukan
        income_label = tk.Label(
            window,
            text=format_rupiah(total_income),
            font=("Arial", 9, "bold"),
            bg="#24447E",
            fg="white"
        )
        income_label.place(x=50, y=185)

        # Menampilkan total pengeluaran
        expense_label = tk.Label(
            window,
            text=format_rupiah(total_expense),
            font=("Arial", 9, "bold"),
            bg="#24447E",
            fg="white"
        )
        expense_label.place(x=202, y=185)

        # Recent Activity - menampilkan 3 transaksi terakhir
        recent_transactions = get_user_transactions()[:3]

        # Canvas dengan background gambar Home
        recent_canvas = tk.Canvas(
            window,
            width=294,
            height=150,
            bg="#FCECEF",
            highlightthickness=0,
            bd=0
        )
        recent_canvas.place(x=15, y=330)

        if not recent_transactions:
            recent_canvas.create_text(
                10, 15,
                text="Belum ada aktivitas",
                anchor="nw",
                font=("Arial", 9),
                fill="#777777"
            )

        else:
            for index, item in enumerate(recent_transactions):
                y = 10 + (index * 48)

                is_income = item["type"] == "Pemasukan"
                sign = "+" if is_income else "-"
                color = "#78977E" if is_income else "#B87989"

                recent_canvas.create_text(
                    10, y,
                    text=item["description"] or item["category"],
                    anchor="nw",
                    font=("Arial", 9, "bold"),
                    fill="#263247"
                )

                recent_canvas.create_text(
                    10, y + 18,
                    text=f'{item["category"]} · {item["date"]}',
                    anchor="nw",
                    font=("Arial", 7),
                    fill="#777777"
                )

                recent_canvas.create_text(
                    285, y + 10,
                    text=f'{sign}Rp {float(item["amount"]):,.0f}',
                    anchor="ne",
                    font=("Arial", 9, "bold"),
                    fill=color
                )



        # Navigasi Home
        def home_navigation(event):
            global default_transaction_type
            x = event.x
            y = event.y

            # Tombol Income
            if 220 <= y <= 275 and 15 <= x <= 80:
                default_transaction_type = "Income"
                show_page("assets/add_transaction.png")

            # Tombol Expense
            elif 220 <= y <= 275 and 85 <= x <= 155:
                default_transaction_type = "Expense"
                show_page("assets/add_transaction.png")

            # Tombol View All
            elif 285 <= y <= 330 and x >= 255:
                show_page("assets/transactions.png")

            # Navigasi bawah
            elif y >= 515:

                if x <= 80:
                    go_to_home()

                elif x <= 160:
                    show_page("assets/analytics.png")

                elif x <= 240:
                    show_page("assets/transactions.png")

                else:
                    show_page("assets/profile.png")

        screen.bind("<Button-1>", home_navigation)

    # Halaman Analytics (Grafik Pengeluaran)
    if image_path == "assets/analytics.png":

    # Tombol pilihan periode waktu untuk grafik (Weekly, Monthly, Yearly)
        selected_period = tk.StringVar(value="Monthly")

        weekly_button = tk.Button(
            window,
            text="Weekly",
            command=lambda: change_period("Weekly"),
            bd=0,
            bg="#FFFFFF",
            fg="#694852",
            font=("Arial", 9)
        )
        weekly_button.place(x=35, y=100, width=80, height=35)

        monthly_button = tk.Button(
            window,
            text="Monthly",
            command=lambda: change_period("Monthly"),
            bd=0,
            bg="#FFFFFF",
            fg="#694852",
            font=("Arial", 9)
        )
        monthly_button.place(x=120, y=100, width=85, height=35)

        yearly_button = tk.Button(
            window,
            text="Yearly",
            command=lambda: change_period("Yearly"),
            bd=0,
            bg="#FFFFFF",
            fg="#694852",
            font=("Arial", 9)
        )
        yearly_button.place(x=210, y=100, width=80, height=35)

        # Area canvas untuk gambar grafik
        chart_canvas = tk.Canvas(
            window,
            width=280,
            height=350,
            bg="#FFFFFF",
            highlightthickness=0
        )
        chart_canvas.place(x=22, y=140)

        # mempersingkat nominal rupiah untuk di grafik
        def format_rupiah(value):
            if value >= 1000000:
                return f"{value / 1000000:.1f}jt"
            elif value >= 1000:
                return f"{value / 1000:.0f}rb"
            return str(int(value))

        # Menggambar grafik
        def draw_analytics(period):

            chart_canvas.delete("all")

            labels, values = get_expense_analytics(period)

            chart_top = 45
            chart_bottom = 285
            chart_left = 38
            chart_right = 270

            chart_height = chart_bottom - chart_top

            max_amount = max(values) if values else 0

            # Menggambar garis bantu horizontal dan label nominal
            for i in range(5):

                y = chart_bottom - (i * chart_height / 4)

                chart_canvas.create_line(
                    chart_left, y,
                    chart_right, y,
                    fill="#F1E8EB",
                    width=1
                )

                amount_label = max_amount * i / 4

                chart_canvas.create_text(
                    17, y,
                    text=format_rupiah(amount_label),
                    font=("Arial", 6),
                    fill="#A58C94"
                )

            if max_amount == 0:

                chart_canvas.create_text(
                    150, 160,
                    text="Belum ada pengeluaran",
                    font=("Arial", 10),
                    fill="#A58C94"
                )

                return

            # mengukur ukuran batang agar sesuai dgn jumlah data
            count = len(labels)
            chart_width = chart_right - chart_left
            slot_width = chart_width / count

            bar_width = min(20, slot_width * 0.55)

            for index, (label, amount) in enumerate(
                zip(labels, values)
            ):

                center_x = chart_left + (
                    index * slot_width
                ) + slot_width / 2

                bar_height = (
                    amount / max_amount
                ) * 210

                x1 = center_x - bar_width / 2
                x2 = center_x + bar_width / 2

                y1 = chart_bottom - bar_height
                y2 = chart_bottom

                # menggambar warna batang
                if amount > 0:
                    chart_canvas.create_rectangle(
                        x1, y1,
                        x2, y2,
                        fill="#D994A7",
                        outline=""
                    )

                    # nominal pengeluaran di atas batang grafik (label)
                    chart_canvas.create_text(
                        center_x,
                        y1 - 12,
                        text=format_rupiah(amount),
                        font=("Arial", 6, "bold"),
                        fill="#694852"
                    )

                # Menampilkan label waktu pada sumbu X-Axis (hari, minggu, atau bulan)
                chart_canvas.create_text(
                    center_x,
                    300,
                    text=label,
                    font=("Arial", 7),
                    fill="#694852"
                )

        # Mengubah warna tombol periode yang lagi aktif dan tampilan grafik
        def change_period(period):

            selected_period.set(period)

            # Mereset warna semua tombol periode sebelum menandai yang aktif
            for button in [
                weekly_button,
                monthly_button,
                yearly_button
            ]:
                button.config(
                    bg="#FFFFFF",
                    fg="#694852"
                )

            if period == "Weekly":
                weekly_button.config(
                    bg="#D994A7",
                    fg="#FFFFFF"
                )

            elif period == "Monthly":
                monthly_button.config(
                    bg="#D994A7",
                    fg="#FFFFFF"
                )

            elif period == "Yearly":
                yearly_button.config(
                    bg="#D994A7",
                    fg="#FFFFFF"
                )

            draw_analytics(period)

        # NAVIGASI BAWAH
        def analytics_navigation(event):

            x = event.x
            y = event.y

            if y >= 515:

                if x <= 80:
                    go_to_home()

                elif x <= 160:
                    show_page("assets/analytics.png")

                elif x <= 240:
                    show_page("assets/transactions.png")

                else:
                    show_page("assets/profile.png")

        screen.bind("<Button-1>", analytics_navigation)

        # Tampilan grafik pertama kali dibuka
        change_period("Monthly")


      
    # Halaman Transactions (Riwayat Transaksi)
    if image_path == "assets/transactions.png":

        # Mengambil data transaksi pengguna dari CSV
        user_transactions = get_user_transactions()

        # Area daftar transaksi
        transaction_frame = tk.Frame(window, bg="white")
        transaction_frame.place(
            x=15, y=145, width=294, height=350
        )

        # Canvas dan scrollbar
        transaction_canvas = tk.Canvas(
            transaction_frame,
            bg="white",
            highlightthickness=0
        )
        

        
        transaction_scrollbar = tk.Scrollbar(
            transaction_frame,
            orient="vertical",
            command=transaction_canvas.yview,
            width=12,
            bg="#B87989",
            troughcolor="#FFF8F5",
            activebackground="#694852",
            relief="flat",
            bd=0
        )
        transaction_scrollbar.pack(
            side="right",
            fill="y"
        )
        transaction_canvas.pack(
            side="left",
            fill="both",
            expand=True
            )
        transaction_scrollbar.lift()

        
        transaction_canvas.configure(
            yscrollcommand=transaction_scrollbar.set
        )

        transaction_list = tk.Frame(
            transaction_canvas,
            bg="white"
        )

        canvas_window = transaction_canvas.create_window(
            (0, 0),
            window=transaction_list,
            anchor="nw"
        )

        # Menyesuaikan batas area scroll mengikuti jumlah item
        def update_scroll_region(event=None):
            transaction_canvas.configure(
            scrollregion=transaction_canvas.bbox("all")
        )

        transaction_list.bind(
            "<Configure>",
            update_scroll_region
        )

        def update_list_width(event):
            transaction_canvas.itemconfigure(
                canvas_window,
                width=event.width
            )
            update_scroll_region()

        transaction_canvas.bind(
            "<Configure>",
            update_list_width
        )

    
        # Scroll dengan roda mouse
        def scroll_history(event):
            if not transaction_canvas.winfo_exists():
                return
            direction = -1 if event.delta > 0 else 1

            transaction_canvas.yview_scroll(direction, "units")
            return "break"

        window.bind_all("<MouseWheel>", scroll_history)
       
        # Fungsi menampilkan transaksi sesuai kategori yang dipilih
        def show_transactions(filter_type):

            for widget in transaction_list.winfo_children():
                widget.destroy()

            if filter_type == "All":
                filtered_transactions = user_transactions

            elif filter_type == "Income":
                filtered_transactions = [
                    item for item in user_transactions
                    if item["type"] == "Pemasukan"
                ]

            else:
                filtered_transactions = [
                    item for item in user_transactions
                    if item["type"] == "Pengeluaran"
                ]

            if not filtered_transactions:
                empty_label = tk.Label(
                    transaction_list,
                    text="Belum ada transaksi.",
                    font=("Arial", 9),
                    bg="white",
                    fg="#777777"
                )
                empty_label.pack(pady=30)

            else:
                for item in filtered_transactions:
                    is_income = item["type"] == "Pemasukan"

                    transaction_color = (
                        "#78977E" if is_income else "#B87989"
                    )

                    sign = "+" if is_income else "-"

                    item_label = tk.Label(
                        transaction_list,
                        text=(
                            f'{item["category"]}\n'
                            f'{item["description"]}\n'
                            f'{item["date"]}   '
                            f'{sign} Rp {float(item["amount"]):,.0f}'
                        ),
                        font=("Arial", 8),
                        bg="#FFF8F5",
                        fg=transaction_color,
                        anchor="w",
                        justify="left",
                        padx=10,
                        pady=8
                    )
                    item_label.pack(
                        fill="x",
                        padx=8,
                        pady=5
                    )

            transaction_canvas.yview_moveto(0)
            update_scroll_region()

        # Mengubah warna tombol tab filter yang sedang aktif
        def select_filter(value):
            for name, button in filter_buttons.items():
                if name == value:
                    button.config(
                        bg="#25477F",
                        fg="white"
                    )
                else:
                    button.config(
                        bg="#F8F8FA",
                        fg="#687386"
                    )

            show_transactions(value)

        filter_buttons = {}

        # Tombol ALL
        all_button = tk.Button(
            window,
            text="All",
            font=("Arial", 9),
            bg="#25477F",
            fg="white",
            relief="flat",
            command=lambda: select_filter("All")
        )
        all_button.place(x=21, y=86, width=48, height=35)
        filter_buttons["All"] = all_button

        # Tombol INCOME
        income_button = tk.Button(
            window,
            text="Income",
            font=("Arial", 9),
            bg="#F8F8FA",
            fg="#687386",
            relief="flat",
            command=lambda: select_filter("Income")
        )
        income_button.place(x=76, y=86, width=70, height=35)
        filter_buttons["Income"] = income_button

        # Tombol EXPENSE
        expense_button = tk.Button(
            window,
            text="Expense",
            font=("Arial", 9),
            bg="#F8F8FA",
            fg="#687386",
            relief="flat",
            command=lambda: select_filter("Expense")
        )
        expense_button.place(x=153, y=86, width=69, height=35)
        filter_buttons["Expense"] = expense_button

        # Menampilkan semua transaksi saat pertama dibuka
        show_transactions("All")

        transaction_canvas.update_idletasks()        
        # Navigasi bawah
        def transactions_navigation(event):
            x = event.x
            y = event.y

            if y >= 515:
                if x <= 80:
                    go_to_home()

                elif x <= 160:
                    show_page("assets/analytics.png")

                elif x <= 240:
                    show_page("assets/transactions.png")

                else:
                    show_page("assets/profile.png")

        screen.bind("<Button-1>", transactions_navigation)
  
    # Halaman Profile (Profil Pengguna)
    if image_path == "assets/profile.png":

        # Mengambil data pengguna yang sedang login (nama, email, nomor hp)
        user_name = current_user["name"]
        user_email = current_user["email"]
        user_phone = current_user["phone"]

        # sapaan di bagian atas halaman profil
        greeting = tk.Label(
            window,
            text=f"{user_name}!",
            font=("Arial", 15, "bold"),
            bg="#FCEDEF",
            fg="#0F0F0F"
        )
        greeting.place(x=35, y=110)

        # menampilkan nama, email, dan nomor hp pengguna 
        name_label = tk.Label(
            window,
            text=user_name,
            font=("Arial", 10, "bold"),
            bg="#FCEDEF",
            fg="#694852"
        )
        name_label.place(x=20, y=238)

        email_value = tk.Label(
            window,
            text=user_email,
            font=("Arial", 10),
            bg="#FCEDEF",
            fg="#694852"
        )
        email_value.place(x=20, y=310)

        phone_value = tk.Label(
            window,
            text=user_phone,
            font=("Arial", 10),
            bg="#FCEDEF",
            fg="#694852"
        )
        phone_value.place(x=20, y=375)

        # tombol log out
        logout_button = tk.Button(
            window,
            text="Log Out",
            command=logout,
            font=("Arial", 10, "bold"),
            bg="#D994A7",
            fg="#FFFFFF",
            activebackground="#C77F94",
            activeforeground="#FFFFFF",
            bd=0,
            cursor="hand2"
        )
        logout_button.place(
            x=25,
            y=445,
            width=274,
            height=42
        )

        # NAVIGASI BAWAH
        def profile_navigation(event):
            x = event.x
            y = event.y

            if y >= 515:
                if x <= 80:
                    go_to_home()
                elif x <= 160:
                    show_page("assets/analytics.png")
                elif x <= 240:
                    show_page("assets/transactions.png")
                else:
                    show_page("assets/profile.png")

        screen.bind("<Button-1>", profile_navigation)

    # Halaman Add Transaction (Tambah Transaksi Baru)
    if image_path == "assets/add_transaction.png":

        # Variabel penyimpan jenis transaksi dan kategori yang dipilih
        type_var = tk.StringVar(value=default_transaction_type)
        category_var = tk.StringVar(value="Food")

        # Mengubah status warna aktif antara tombol Expense dan Income
        def select_type(value):
            type_var.set(value)

            if value == "Expense":
                expense_button.config(bg="#25477F", fg="white")
                income_button.config(bg="white", fg="#687386")
            else:
                income_button.config(bg="#25477F", fg="white")
                expense_button.config(bg="white", fg="#687386")

        # Tombol Expense
        expense_button = tk.Button(
            window,
            text="Expense",
            font=("Arial", 9, "bold"),
            bg="#25477F" if type_var.get() == "Expense" else "white",
            fg="white" if type_var.get() == "Expense" else "#687386",
            relief="flat",
            command=lambda: select_type("Expense")
        )
        expense_button.place(x=24, y=86, width=137, height=35)

        # Tombol Income
        income_button = tk.Button(
            window,
            text="Income",
            font=("Arial", 9, "bold"),
            bg="#25477F" if type_var.get() == "Income" else "white",
            fg="white" if type_var.get() == "Income" else "#687386",
            relief="flat",
            command=lambda: select_type("Income")
        )
        income_button.place(x=163, y=86, width=137, height=35)
        select_type(default_transaction_type)

        # Kolom nominal
        amount_entry = tk.Entry(
            window,
            font=("Arial", 23, "bold"),
            bg="#FFFFFF",
            fg="#010147",
            justify="center",
            relief="flat"
        )
        amount_entry.place(x=45, y=150, width=264, height=43)

        # Kategori transaksi
        categories = [
            "Food", "Transport", "Shopping", "Bills",
            "Health", "Home", "Leisure", "Other"
        ]

        category_buttons = {}

        positions = [
            (21, 239), (92, 239), (163, 239), (234, 239),
            (21, 298), (92, 298), (163, 298), (234, 298)
        ]

        # Menandai tombol kategori yang sedang dipilih pengguna
        def select_category(value):
            category_var.set(value)

            for name, button in category_buttons.items():
                if name == value:
                    button.config(
                        bg="#E8EDFF",
                        fg="#25477F",
                        highlightbackground="#25477F"
                    )
                else:
                    button.config(
                        bg="#F8F8FA",
                        fg="#687386",
                        highlightbackground="#F8F8FA"
                    )

        for category, position in zip(categories, positions):
            category_button = tk.Button(
                window,
                text=category,
                font=("Arial", 7),
                bg="#E8EDFF" if category == "Food" else "#F8F8FA",
                fg="#25477F" if category == "Food" else "#687386",
                relief="flat",
                highlightthickness=1,
                highlightbackground="#25477F" if category == "Food" else "#F8F8FA",
                command=lambda c=category: select_category(c)
            )

            category_button.place(
                x=position[0],
                y=position[1],
                width=65,
                height=49
            )

            category_buttons[category] = category_button

        # Kolom input tanggal transaksi 
        date_entry = tk.Entry(
        window,
        font=("Arial", 9)
        )
        date_entry.place(
        x=57,
        y=367,
        width=240,
        height=30
        )
        date_entry.insert(0, "dd/mm/yy")

        # Kolom catatan
        description_entry = tk.Entry(
            window,
            font=("Arial", 9),
            bg="#F8F8FA",
            fg="#263247",
            relief="flat"
        )
        description_entry.place(x=57, y=418, width=240, height=30)

        # Tombol kembali ke Home
        back_button = tk.Button(
            window,
            text="‹",
            font=("Arial", 20),
            bg="#FCECEF",
            fg="#263247",
            relief="flat",
            command=go_to_home
        )
        back_button.place(x=19, y=37, width=30, height=30)

        # Tombol simpan transaksi
        save_button = tk.Button(
            window,
            text="Save transaction",
            font=("Arial", 11, "bold"),
            bg="#25477F",
            fg="white",
            relief="flat",
            command=save_transaction
        )
        save_button.place(x=21, y=506, width=280, height=41)


# Validasi input dan menyimpan transaksi baru ke transactions.csv
def save_transaction():
    global current_user
    global type_var
    global category_var

    if current_user is None:
        messagebox.showwarning("Peringatan", "Silakan login terlebih dahulu!")
        return

    transaction_type = type_var.get()
    category = category_var.get()
    amount = amount_entry.get()
    description = description_entry.get()
    date = date_entry.get()

    # Validasi format tanggal (dd/mm/yy)
    try:
        datetime.strptime(date, "%d/%m/%y")
    except ValueError:
        messagebox.showwarning(
        "Format Tanggal Salah",
        "Masukkan tanggal dengan format dd/mm/yy.\nContoh: 22/12/26"
        )
        return
    
    # Validasi kelengkapan kolom dan nominal transaksi
    if not transaction_type or not category or not amount or not date:
        messagebox.showwarning(
            "Peringatan",
            "Lengkapi data transaksi terlebih dahulu!"
        )
        return

    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except ValueError:
        messagebox.showwarning(
            "Peringatan",
            "Nominal harus berupa angka lebih dari 0!"
        )
        return

    # Mengonversi bahasa sebelum disimpan ke CSV
    if transaction_type == "Expense":
        transaction_type = "Pengeluaran"
    else:
        transaction_type = "Pemasukan"

    with open(TRANSACTION_FILE, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            current_user["email"],
            transaction_type,
            category,
            amount,
            description,
            date
        ])

    messagebox.showinfo("Berhasil", "Transaksi berhasil disimpan!")
    show_page("assets/transactions.png")


# pendaftaran akun baru dan disimpan ke users.csv
def create_account():
    name = name_entry.get()
    email = email_entry.get()
    phone = phone_entry.get()
    password = password_entry.get()
    print("CREATE ACCOUNT BERJALAN")


    if not name or not email or not phone or not password:
        messagebox.showwarning("Peringatan", "Semua kolom harus diisi!")
        return

    salt, password_hash = hash_password(password)

    with open(USER_FILE, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([name, email, phone, salt, password_hash])

    messagebox.showinfo("Berhasil", "Akun berhasil dibuat!")
    show_page("assets/login.png")

# verifikasi kecocokan password input dgn hash yang di CSV
def verify_password(password, salt, stored_hash):
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()

    return hmac.compare_digest(password_hash, stored_hash)

#validasi email dan password saat mencoba login
def login():
    global current_user

    email = email_entry.get()
    password = password_entry.get()

    if not email or not password:
        messagebox.showwarning(
            "Peringatan",
            "Email dan password harus diisi!"
        )
        return

    with open(USER_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for user in reader:
            if user["email"] == email:
                if verify_password(
                    password,
                    user["salt"],
                    user["password_hash"]
):
                    current_user = user
                    go_to_home()
                    return

                messagebox.showerror(
                    "Gagal",
                    "Password salah!"
                )
                return

    messagebox.showerror(
        "Gagal",
        "Akun tidak ditemukan!"
    )

# Menghapus sesi pengguna aktif dan kembali ke halaman Login
def logout():
    global current_user
    current_user = None
    show_page("assets/login.png")

# Fungsi untuk berpindah ke halaman Home
def go_to_home():
    show_page("assets/home.png")

# Tampilkan Splash Screen
show_page("assets/splash.png")

# Pindah ke Login setelah 3 detik
window.after(3000, lambda: show_page("assets/login.png"))

window.mainloop()