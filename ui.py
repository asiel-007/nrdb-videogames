"""
interfaz grafica del proyecto con tkinter.

se ejecuta con:
    python ui.py

las consultas de cada base viven en su propio archivo:
    Cassandra/ui_queries.py
    mongo/ui_queries.py
    dgraph/ui_queries.py
para agregar o conectar una consulta solo se edita ese archivo, aqui no hay que tocar nada.
"""

import json
import threading
import time
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk

import Cassandra.ui_queries as cassandra_ui
import dgraph.ui_queries as dgraph_ui
import mongo.ui_queries as mongo_ui
from connect import connect_cassandra, connect_dgraph, connect_mongo

# cada base: modulo con sus consultas, funcion de conexion y color
DATABASES = [
    {"module": cassandra_ui, "connect": connect_cassandra, "color": "#1E88E5"},
    {"module": mongo_ui, "connect": connect_mongo, "color": "#43A047"},
    {"module": dgraph_ui, "connect": connect_dgraph, "color": "#E64A8B"},
]

# colores generales
BG = "#F4F6FA"
SIDEBAR = "#1B2033"
SIDEBAR_HOVER = "#262D45"
SIDEBAR_TEXT = "#C9CFE0"
CARD = "#FFFFFF"
TEXT = "#1F2430"
MUTED = "#6B7280"
BORDER = "#E3E7EF"

MAX_CELL = 80  # largo maximo de texto en una celda


# ---------------------------------------------------------------
# ayudas para convertir resultados a filas de tabla
# ---------------------------------------------------------------
def to_text(value):
    # convierte cualquier valor a texto para mostrarlo en la tabla
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False, default=str)
    else:
        text = str(value)
    return text if len(text) <= MAX_CELL else text[:MAX_CELL - 1] + "…"


def to_dicts(result):
    # acepta lo que regresen las consultas: filas de cassandra, documentos de mongo o json de dgraph
    if result is None:
        return []
    if isinstance(result, dict):
        # si el diccionario trae una lista adentro, esa es la lista de resultados
        lists = [v for v in result.values() if isinstance(v, list)]
        result = lists[0] if len(lists) == 1 else [result]
    rows = []
    for item in result:
        if hasattr(item, "_asdict"):
            item = item._asdict()
        if not isinstance(item, dict):
            item = {"valor": item}
        item = {k: v for k, v in item.items() if k != "_id"}  # el _id de mongo no aporta
        rows.append(item)
    return rows


# ---------------------------------------------------------------
# ventana principal
# ---------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Plataforma de Recomendación de Videojuegos · Equipo 7")
        self.geometry("1280x760")
        self.minsize(1050, 620)
        self.configure(bg=BG)

        self.connections = [None] * len(DATABASES)
        self.samples = [{} for _ in DATABASES]
        self.current_db = 0
        self.current_query = 0
        self.entries = []

        self.setup_styles()
        self.build_layout()
        self.select_db(0)
        self.connect_all()

    # ---------------- estilos ----------------
    def setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        base = ("Helvetica", 12)

        style.configure("Card.TFrame", background=CARD)
        style.configure("Treeview", font=base, rowheight=28, background=CARD,
                        fieldbackground=CARD, foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Heading", font=("Helvetica", 12, "bold"),
                        background="#EEF1F7", foreground=TEXT, relief="flat", padding=6)
        style.map("Treeview", background=[("selected", "#DCE6FF")], foreground=[("selected", TEXT)])
        style.map("Treeview.Heading", background=[("active", "#E3E8F3")])
        style.configure("Field.TEntry", padding=6, fieldbackground="#F8F9FC", bordercolor=BORDER,
                        lightcolor=BORDER, darkcolor=BORDER)
        # barras de scroll delgadas y planas
        for orient in ("Vertical", "Horizontal"):
            style.configure(f"{orient}.TScrollbar", background="#D5DAE5", troughcolor=CARD,
                            bordercolor=CARD, lightcolor="#D5DAE5", darkcolor="#D5DAE5",
                            arrowcolor=MUTED, gripcount=0, arrowsize=12)
            style.map(f"{orient}.TScrollbar", background=[("active", "#B8C0D2")])

    # ---------------- estructura ----------------
    def build_layout(self):
        # barra lateral con las bases de datos
        sidebar = tk.Frame(self, bg=SIDEBAR, width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🎮  GameRec", bg=SIDEBAR, fg="white",
                 font=("Helvetica", 20, "bold")).pack(anchor="w", padx=22, pady=(26, 2))
        tk.Label(sidebar, text="Equipo 7 · NoSQL", bg=SIDEBAR, fg=SIDEBAR_TEXT,
                 font=("Helvetica", 11)).pack(anchor="w", padx=24, pady=(0, 26))

        self.db_buttons = []
        for i, db in enumerate(DATABASES):
            self.db_buttons.append(self.make_db_button(sidebar, i, db))

        tk.Label(sidebar, text="El punto indica si la\nbase está conectada.", bg=SIDEBAR,
                 fg="#7C849C", font=("Helvetica", 10), justify="left").pack(side="bottom", anchor="w", padx=24, pady=20)

        # columna con la lista de consultas
        self.query_panel = tk.Frame(self, bg=CARD, width=320, highlightthickness=1, highlightbackground=BORDER)
        self.query_panel.pack(side="left", fill="y")
        self.query_panel.pack_propagate(False)

        self.db_title = tk.Label(self.query_panel, bg=CARD, fg=TEXT, font=("Helvetica", 18, "bold"))
        self.db_title.pack(anchor="w", padx=20, pady=(24, 0))
        self.db_subtitle = tk.Label(self.query_panel, bg=CARD, fg=MUTED, font=("Helvetica", 12))
        self.db_subtitle.pack(anchor="w", padx=20, pady=(0, 14))
        self.query_list = tk.Frame(self.query_panel, bg=CARD)
        self.query_list.pack(fill="both", expand=True, padx=10)

        # area principal con parametros y resultados
        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True, padx=22, pady=20)

        header = tk.Frame(main, bg=BG)
        header.pack(fill="x")
        self.query_title = tk.Label(header, bg=BG, fg=TEXT, font=("Helvetica", 20, "bold"), anchor="w")
        self.query_title.pack(fill="x")
        self.query_desc = tk.Label(header, bg=BG, fg=MUTED, font=("Helvetica", 12), anchor="w")
        self.query_desc.pack(fill="x", pady=(2, 14))

        # tarjeta de parametros
        # el boton se acomoda primero para que nunca quede fuera de la ventana
        self.params_card = tk.Frame(main, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        self.params_card.pack(fill="x")
        self.run_button = tk.Label(self.params_card, text="▶  Ejecutar", fg="white", cursor="hand2",
                                   font=("Helvetica", 13, "bold"), padx=22, pady=10)
        self.run_button.pack(side="right", padx=16, pady=14)
        self.params_frame = tk.Frame(self.params_card, bg=CARD)
        self.params_frame.pack(side="left", fill="x", expand=True, padx=16, pady=14)
        self.run_button.bind("<Button-1>", lambda e: self.run_query())
        self.bind("<Return>", lambda e: self.run_query())

        # tarjeta de resultados
        results = tk.Frame(main, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        results.pack(fill="both", expand=True, pady=(16, 0))
        self.tree = ttk.Treeview(results, show="headings")
        ysb = ttk.Scrollbar(results, orient="vertical", command=self.tree.yview)
        xsb = ttk.Scrollbar(results, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        results.rowconfigure(0, weight=1)
        results.columnconfigure(0, weight=1)
        self.tree.tag_configure("odd", background="#F8F9FC")

        self.status = tk.Label(main, text="", bg=BG, fg=MUTED, font=("Helvetica", 11), anchor="w")
        self.status.pack(fill="x", pady=(8, 0))

    def make_db_button(self, parent, index, db):
        # boton de la barra lateral con un punto de estado de conexion
        frame = tk.Frame(parent, bg=SIDEBAR, cursor="hand2")
        frame.pack(fill="x", padx=12, pady=3)
        bar = tk.Frame(frame, bg=SIDEBAR, width=4)
        bar.pack(side="left", fill="y")
        dot = tk.Label(frame, text="●", bg=SIDEBAR, fg="#7C849C", font=("Helvetica", 12))
        dot.pack(side="left", padx=(12, 6), pady=10)
        label = tk.Label(frame, text=db["module"].NAME, bg=SIDEBAR, fg=SIDEBAR_TEXT,
                         font=("Helvetica", 14), anchor="w")
        label.pack(side="left", fill="x", expand=True)

        widgets = [frame, dot, label]
        for w in widgets:
            w.bind("<Button-1>", lambda e, i=index: self.select_db(i))
            w.bind("<Enter>", lambda e, i=index: self.hover_db(i, True))
            w.bind("<Leave>", lambda e, i=index: self.hover_db(i, False))
        return {"frame": frame, "bar": bar, "dot": dot, "label": label}

    # ---------------- conexiones ----------------
    def connect_all(self):
        # se conecta a las tres bases en segundo plano para que la ventana no se congele
        for i, db in enumerate(DATABASES):
            self.set_dot(i, "#F2B33D")  # amarillo = conectando
            threading.Thread(target=self.connect_one, args=(i, db), daemon=True).start()

    def connect_one(self, index, db):
        try:
            conn = db["connect"]()
            sample = {}
            if hasattr(db["module"], "sample_values"):
                sample = db["module"].sample_values(conn) or {}
            self.after(0, self.on_connected, index, conn, sample, None)
        except Exception as e:
            self.after(0, self.on_connected, index, None, {}, e)

    def on_connected(self, index, conn, sample, error):
        self.connections[index] = conn
        self.samples[index] = sample
        self.set_dot(index, "#37C871" if error is None else "#E5484D")
        if index == self.current_db:
            self.select_query(self.current_query)
            if error is not None:
                self.show_message(f"No se pudo conectar a {DATABASES[index]['module'].NAME}: {error}", error=True)

    def set_dot(self, index, color):
        self.db_buttons[index]["dot"].configure(fg=color)

    # ---------------- seleccion ----------------
    def hover_db(self, index, inside):
        if index == self.current_db:
            return
        color = SIDEBAR_HOVER if inside else SIDEBAR
        for key in ("frame", "dot", "label"):
            self.db_buttons[index][key].configure(bg=color)

    def select_db(self, index):
        self.current_db = index
        db = DATABASES[index]
        for i, b in enumerate(self.db_buttons):
            active = i == index
            bg = SIDEBAR_HOVER if active else SIDEBAR
            for key in ("frame", "dot", "label"):
                b[key].configure(bg=bg)
            b["bar"].configure(bg=DATABASES[i]["color"] if active else SIDEBAR)
            b["label"].configure(fg="white" if active else SIDEBAR_TEXT,
                                 font=("Helvetica", 14, "bold" if active else "normal"))

        self.db_title.configure(text=db["module"].NAME, fg=db["color"])
        self.db_subtitle.configure(text=db["module"].SUBTITLE)
        self.run_button.configure(bg=db["color"])

        # lista de consultas de esa base
        for w in self.query_list.winfo_children():
            w.destroy()
        self.query_items = []
        for i, q in enumerate(db["module"].QUERIES):
            item = tk.Label(self.query_list, text=f"{i + 1}.  {q['title']}", bg=CARD, fg=TEXT,
                            font=("Helvetica", 12), anchor="w", justify="left", wraplength=280,
                            padx=12, pady=9, cursor="hand2")
            item.pack(fill="x", pady=1)
            item.bind("<Button-1>", lambda e, i=i: self.select_query(i))
            self.query_items.append(item)
        self.select_query(0)

    def select_query(self, index):
        self.current_query = index
        db = DATABASES[self.current_db]
        query = db["module"].QUERIES[index]

        for i, item in enumerate(self.query_items):
            active = i == index
            item.configure(bg="#EEF3FF" if active else CARD, fg=db["color"] if active else TEXT,
                           font=("Helvetica", 12, "bold" if active else "normal"))

        self.query_title.configure(text=query["title"])
        self.query_desc.configure(text=query.get("description", ""))

        # campos de parametros con su valor de ejemplo
        for w in self.params_frame.winfo_children():
            w.destroy()
        self.entries = []
        sample = self.samples[self.current_db]
        if not query["params"]:
            tk.Label(self.params_frame, text="Esta consulta no necesita parámetros.",
                     bg=CARD, fg=MUTED, font=("Helvetica", 12)).pack(anchor="w", pady=8)
        for col, (name, default) in enumerate(query["params"]):
            box = tk.Frame(self.params_frame, bg=CARD)
            box.grid(row=0, column=col, padx=(0, 14), sticky="w")
            tk.Label(box, text=name, bg=CARD, fg=MUTED, font=("Helvetica", 11)).pack(anchor="w")
            entry = ttk.Entry(box, width=16, style="Field.TEntry", font=("Helvetica", 12))
            entry.insert(0, sample.get(name, default))
            entry.pack(anchor="w", pady=(3, 0))
            self.entries.append(entry)

        self.clear_results()
        self.show_message("Presiona Ejecutar o Enter para correr la consulta.")

    # ---------------- ejecucion ----------------
    def run_query(self):
        db = DATABASES[self.current_db]
        conn = self.connections[self.current_db]
        if conn is None:
            self.show_message(f"No hay conexión con {db['module'].NAME}.", error=True)
            return

        query = db["module"].QUERIES[self.current_query]
        params = [e.get().strip() for e in self.entries]
        self.show_message("Ejecutando…")
        self.run_button.configure(text="⏳  Ejecutando")

        # la consulta corre en segundo plano y el resultado se muestra al terminar
        def work():
            start = time.perf_counter()
            try:
                rows = to_dicts(query["run"](conn, *params))
                error = None
            except NotImplementedError:
                rows, error = [], "Esta consulta todavía no está implementada."
            except Exception as e:
                rows, error = [], f"Error: {e}"
            elapsed = (time.perf_counter() - start) * 1000
            self.after(0, self.show_results, rows, error, elapsed)

        threading.Thread(target=work, daemon=True).start()

    def clear_results(self):
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()

    def show_results(self, rows, error, elapsed):
        self.run_button.configure(text="▶  Ejecutar")
        self.clear_results()
        if error:
            self.show_message(error, error=True)
            return
        if not rows:
            self.show_message(f"Sin resultados · {elapsed:.0f} ms")
            return

        # las columnas salen de las llaves de todas las filas, en orden de aparicion
        columns = []
        for row in rows:
            for key in row:
                if key not in columns:
                    columns.append(key)
        table = [[to_text(row.get(c, "")) for c in columns] for row in rows]

        # el ancho de cada columna depende del texto mas largo que tenga
        self.tree["columns"] = columns
        for j, c in enumerate(columns):
            longest = max([len(values[j]) for values in table[:200]])
            width = max(len(c) * 10 + 30, longest * 9 + 24)
            self.tree.heading(c, text=c, anchor="w")
            self.tree.column(c, width=min(360, width), minwidth=60, anchor="w", stretch=False)
        for i, values in enumerate(table):
            self.tree.insert("", "end", values=values, tags=("odd",) if i % 2 else ())
        self.show_message(f"{len(rows)} filas · {elapsed:.0f} ms")

    def show_message(self, text, error=False):
        self.status.configure(text=text, fg="#D33A3F" if error else MUTED)


if __name__ == "__main__":
    App().mainloop()
