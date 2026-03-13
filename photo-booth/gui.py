#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interfaz grafica del Photo Booth (tkinter)
Muestra QR escaneable, URL, estado de impresora y ultimo trabajo.
"""

import socket
import tkinter as tk
from tkinter import font as tkfont, ttk

import qrcode
from PIL import ImageTk

import config
import thermal_bridge

REFRESH_MS = 2000  # cada 2s
QR_SIZE    = 150   # px del QR en pantalla


class PhotoBoothWindow:
    def __init__(self, get_jobs: callable, enqueue_reprint: callable, has_last_image: callable):
        self._get_jobs       = get_jobs
        self._enqueue_reprint = enqueue_reprint
        self._has_last_image  = has_last_image
        self._url = self._build_url()
        self._root = None
        self._qr_photo = None  # mantener referencia para que no sea gc'd

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def run(self):
        """Arranca el mainloop de tkinter (bloqueante)."""
        self._build_window()
        self._refresh()
        self._root.mainloop()

    # ------------------------------------------------------------------
    # Window construction
    # ------------------------------------------------------------------

    def _build_url(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
        except Exception:
            ip = "127.0.0.1"
        return f"http://{ip}:{config.PORT}"

    def _make_qr_photo(self) -> ImageTk.PhotoImage:
        qr_pil = qrcode.make(self._url)
        qr_pil = qr_pil.resize((QR_SIZE, QR_SIZE))
        return ImageTk.PhotoImage(qr_pil)

    def _build_window(self):
        root = tk.Tk()
        root.title("Tresanim Photo Booth")
        root.resizable(False, False)
        root.configure(bg="#1a1a1a")

        # Centrar ventana
        w, h = 440, 410
        root.update_idletasks()
        x = (root.winfo_screenwidth()  - w) // 2
        y = (root.winfo_screenheight() - h) // 2
        root.geometry(f"{w}x{h}+{x}+{y}")

        root.protocol("WM_DELETE_WINDOW", self._on_close)

        # --- Fuentes ---
        f_title = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        f_label = tkfont.Font(family="Segoe UI", size=10)
        f_url   = tkfont.Font(family="Consolas",  size=10)
        f_small = tkfont.Font(family="Segoe UI", size=9)
        f_btn   = tkfont.Font(family="Segoe UI", size=10)

        BG  = "#1a1a1a"
        SRF = "#2a2a2a"
        ACC = "#f5a623"
        TXT = "#f0f0f0"
        MUT = "#888888"
        PAD = 16

        # --- Titulo ---
        tk.Label(root, text="Tresanim Photo Booth", font=f_title,
                 bg=BG, fg=TXT).pack(pady=(PAD, 6))

        # --- Impresora ---
        printer_frame = tk.Frame(root, bg=BG)
        printer_frame.pack(padx=PAD, fill="x")

        self._dot = tk.Label(printer_frame, text="●", font=f_label,
                             bg=BG, fg="#4caf50")
        self._dot.pack(side="left", padx=(0, 6))

        # Combobox con la lista de impresoras
        available = thermal_bridge.list_printers()
        current   = config.PRINTER_NAME

        # Asegurar que la seleccion actual figure en la lista
        if current not in available:
            available = [current] + available

        self._printer_var = tk.StringVar(value=current)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "PB.TCombobox",
            fieldbackground="#2a2a2a", background="#2a2a2a",
            foreground="#f0f0f0", selectbackground="#2a2a2a",
            selectforeground="#f0f0f0", arrowcolor="#f0f0f0",
        )
        self._combo = ttk.Combobox(
            printer_frame,
            textvariable=self._printer_var,
            values=available,
            state="readonly",
            style="PB.TCombobox",
            width=28,
        )
        self._combo.pack(side="left", fill="x", expand=True)
        self._combo.bind("<<ComboboxSelected>>", self._on_printer_selected)

        self._printer_status_lbl = tk.Label(
            printer_frame, text="verificando...",
            font=f_small, bg=BG, fg=MUT,
        )
        self._printer_status_lbl.pack(side="left", padx=(8, 0))

        # --- Separador ---
        tk.Frame(root, height=1, bg=SRF).pack(fill="x", padx=PAD, pady=10)

        # --- Seccion central: QR izquierda | URL derecha ---
        tk.Label(root, text="Escanear con el celular:", font=f_small,
                 bg=BG, fg=MUT).pack()

        center = tk.Frame(root, bg=BG)
        center.pack(padx=PAD, pady=(8, 0))

        # QR (fondo blanco para que el lector lo detecte bien)
        self._qr_photo = self._make_qr_photo()
        tk.Label(center, image=self._qr_photo, bg="white",
                 relief="flat", bd=4).pack(side="left", padx=(0, 16))

        # URL + boton copiar
        right = tk.Frame(center, bg=BG)
        right.pack(side="left", anchor="center")

        tk.Label(right, text="URL:", font=f_small,
                 bg=BG, fg=MUT).pack(anchor="w")

        url_box = tk.Frame(right, bg=SRF)
        url_box.pack(fill="x")

        self._url_entry = tk.Entry(
            url_box, font=f_url, bg=SRF, fg=ACC,
            bd=0, relief="flat", readonlybackground=SRF,
            state="readonly", justify="center", width=22,
        )
        self._url_entry.pack(ipady=6, padx=8)
        self._url_entry.config(state="normal")
        self._url_entry.insert(0, self._url)
        self._url_entry.config(state="readonly")

        tk.Button(
            right, text="Copiar URL", font=f_btn,
            bg=SRF, fg=TXT, activebackground="#3a3a3a", activeforeground=TXT,
            relief="flat", bd=0, cursor="hand2",
            command=self._copy_url,
        ).pack(pady=(8, 0), fill="x")

        # --- Separador ---
        tk.Frame(root, height=1, bg=SRF).pack(fill="x", padx=PAD, pady=10)

        # --- Ultimo trabajo ---
        self._job_lbl = tk.Label(
            root, text="Ultimo trabajo: —",
            font=f_small, bg=BG, fg=MUT,
        )
        self._job_lbl.pack()

        # --- Repetir + Cerrar ---
        btn_row = tk.Frame(root, bg=BG)
        btn_row.pack(pady=(10, 0))

        self._btn_reprint = tk.Button(
            btn_row, text="Repetir ultima impresion", font=f_btn,
            bg=SRF, fg=MUT, activebackground="#3a3a3a", activeforeground=TXT,
            relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
            state="disabled",
            command=self._on_reprint,
        )
        self._btn_reprint.pack(side="left", padx=(0, 8))

        tk.Button(
            btn_row, text="Cerrar", font=f_btn,
            bg="#333333", fg=TXT, activebackground="#444444", activeforeground=TXT,
            relief="flat", bd=0, padx=20, pady=6, cursor="hand2",
            command=self._on_close,
        ).pack(side="left")

        self._root = root

    # ------------------------------------------------------------------
    # Periodic refresh
    # ------------------------------------------------------------------

    def _refresh(self):
        self._update_printer_status()
        self._update_last_job()
        self._update_reprint_button()
        self._root.after(REFRESH_MS, self._refresh)

    def _update_reprint_button(self):
        if self._has_last_image():
            self._btn_reprint.config(state="normal", fg="#f0f0f0")
        else:
            self._btn_reprint.config(state="disabled", fg="#888888")

    def _update_printer_status(self):
        ok = thermal_bridge.is_available()
        if ok:
            self._dot.config(fg="#4caf50")
            self._printer_status_lbl.config(text="disponible", fg="#4caf50")
        else:
            self._dot.config(fg="#f44336")
            self._printer_status_lbl.config(text="sin conexion", fg="#f44336")

    def _update_last_job(self):
        jobs = self._get_jobs()
        if not jobs:
            return

        last_id, last_job = list(jobs.items())[-1]
        status = last_job.get("status", "?")
        error  = last_job.get("error_code")

        if status == "done":
            text  = f"Ultimo trabajo:  {last_id}  —  Listo"
            color = "#4caf50"
        elif status == "error":
            text  = f"Ultimo trabajo:  {last_id}  —  Error {error or ''}"
            color = "#f44336"
        elif status in ("printing", "processing", "received"):
            text  = f"Ultimo trabajo:  {last_id}  —  Imprimiendo..."
            color = "#f5a623"
        else:
            text  = f"Ultimo trabajo:  {last_id}  —  {status}"
            color = "#888888"

        self._job_lbl.config(text=text, fg=color)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _on_reprint(self):
        self._enqueue_reprint()

    def _on_printer_selected(self, _event=None):
        name = self._printer_var.get()
        thermal_bridge.set_printer(name)
        self._update_printer_status()

    def _copy_url(self):
        self._root.clipboard_clear()
        self._root.clipboard_append(self._url)

    def _on_close(self):
        self._root.destroy()
