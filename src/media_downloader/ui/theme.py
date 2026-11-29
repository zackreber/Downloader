from tkinter import ttk

BG = "#f3f5f9"
CARD = "#ffffff"
INK = "#172b3a"
MUTED = "#627687"
ACCENT = "#087f8c"
SIDEBAR = "#142b39"


def configure_theme(root) -> None:
    root.configure(bg=BG)
    root.option_add("*TCombobox*Listbox.background", CARD)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=INK, font=("Segoe UI", 10))
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=INK)
    style.configure("Card.TLabel", background=CARD)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"))
    style.configure("Heading.TLabel", font=("Segoe UI", 11, "bold"), background=CARD)
    style.configure("TEntry", fieldbackground=CARD, padding=7, bordercolor="#d8e0e8")
    style.map("TEntry", bordercolor=[("focus", ACCENT)])
    style.configure("TCombobox", fieldbackground=CARD, padding=6, arrowsize=13)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CARD)],
        selectbackground=[("readonly", CARD)],
        selectforeground=[("readonly", INK)],
    )
    style.configure(
        "TButton",
        background="#e9eef3",
        foreground=INK,
        borderwidth=0,
        padding=(14, 9),
        font=("Segoe UI", 10),
    )
    style.map(
        "TButton",
        background=[("active", "#dce7ee"), ("disabled", "#edf0f4")],
        foreground=[("disabled", "#9aa8b5")],
    )
    style.configure(
        "Primary.TButton", background=ACCENT, foreground="white", font=("Segoe UI", 10, "bold")
    )
    style.map(
        "Primary.TButton",
        background=[("active", "#066b76"), ("disabled", "#c6dadd")],
        foreground=[("disabled", "#6a8d92")],
    )
    style.configure("Danger.TButton", background="#fdecef", foreground="#b84253")
    style.map("Danger.TButton", background=[("active", "#f8dbe1")])
    style.configure("TCheckbutton", background=CARD, padding=(0, 4))
    style.map("TCheckbutton", background=[("active", CARD)])
    style.configure(
        "Horizontal.TProgressbar",
        background=ACCENT,
        troughcolor="#e4ecef",
        borderwidth=0,
        lightcolor=ACCENT,
        darkcolor=ACCENT,
    )
    style.configure(
        "Treeview",
        background=CARD,
        fieldbackground=CARD,
        rowheight=36,
        borderwidth=0,
        font=("Segoe UI", 10),
    )
    style.configure(
        "Treeview.Heading",
        background="#eaf0f5",
        foreground=MUTED,
        relief="flat",
        padding=9,
        font=("Segoe UI", 9, "bold"),
    )
    style.map("Treeview", background=[("selected", "#d9eff0")], foreground=[("selected", INK)])
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 9))
