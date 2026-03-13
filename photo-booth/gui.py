#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interfaz grafica del Photo Booth (tkinter)
Muestra URL del servidor, estado de la impresora y ultimo trabajo.
"""

import time
import tkinter as tk
from tkinter import font as tkfont

import config
import thermal_bridge

REFRESH_MS = 2000  # cada 2s


class PhotoBoothWindow:
    def __init__(self, get_jobs: callable):
        """
        get_jobs: callable que devuelve el dict _jobs de app.py
                  { job_id: { "status": str, "error_code": str|None } }
        """
        self._get_jobs = get_jobs
        self._url = self._build_url()
        self._root = None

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
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
        except Exception:
            ip = "127.0.0.1"
        return f"http://{ip}:{config.PORT}"

    def _build_window(self):
        root = tk.Tk()
        root.title("Mati Photo Booth")
        root.resizable(False, False)
        root.configure(bg="#1a1a1a")

        # Centrar ventana
        w, h = 420, 290
        root.geometry(f"{w}x{h}")
        root.update_idletasks()
        x = (root.winfo_screenwidth() - w) // 2
        y = (root.winfo_screenheight() - h) // 2
        root.geometry(f"{w}x{h}+{x}+{y}")

        root.protocol("WM_DELETE_WINDOW", self._on_close)

        # --- Fuentes ---
        f_title  = tkfont.Font(family="Segoe UI", size=14, weight="bold")
        f_label  = tkfont.Font(family="Segoe UI", size=10)
        f_url    = tkfont.Font(family="Consolas",  size=11)
        f_small  = tkfont.Font(family="Segoe UI", size=9)
        f_btn    = tkfont.Font(family="Segoe UI", size=10)

        PAD = 20
        BG  = "#1a1a1a"
        SRF = "#2a2a2a"
        ACC = "#f5a623"
        TXT = "#f0f0f0"
        MUT = "#888888"

        # --- Titulo ---
        tk.Label(root, text="Mati Photo Booth", font=f_title,
                 bg=BG, fg=TXT).pack(pady=(PAD, 4))

        # --- Impresora ---
        printer_frame = tk.Frame(root, bg=BG)
        printer_frame.pack()

        self._dot = tk.Label(printer_frame, text="●", font=f_label, bg=BG, fg="#4caf50")
        self._dot.pack(side="left", padx=(0, 4))

        self._printer_lbl = tk.Label(
            printer_frame,
            text=f"{config.PRINTER_NAME}  —  verificando...",
            font=f_label, bg=BG, fg=TXT,
        )
        self._printer_lbl.pack(side="left")

        # --- Separador ---
        tk.Frame(root, height=1, bg=SRF).pack(fill="x", padx=PAD, pady=12)

        # --- URL ---
        tk.Label(root, text="Abrir en el celular:", font=f_small,
                 bg=BG, fg=MUT).pack()

        url_frame = tk.Frame(root, bg=SRF, bd=0)
        url_frame.pack(padx=PAD, pady=(4, 0), fill="x")

        self._url_entry = tk.Entry(
            url_frame, font=f_url, bg=SRF, fg=ACC,
            bd=0, relief="flat", readonlybackground=SRF,
            state="readonly", justify="center",
        )
        self._url_entry.pack(fill="x", ipady=8, padx=10)
        self._url_entry.config(state="normal")
        self._url_entry.insert(0, self._url)
        self._url_entry.config(state="readonly")

        tk.Button(
            root, text="Copiar URL", font=f_btn,
            bg=SRF, fg=TXT, activebackground="#3a3a3a", activeforeground=TXT,
            relief="flat", bd=0, cursor="hand2",
            command=self._copy_url,
        ).pack(pady=(6, 0))

        # --- Separador ---
        tk.Frame(root, height=1, bg=SRF).pack(fill="x", padx=PAD, pady=12)

        # --- Ultimo trabajo ---
        self._job_lbl = tk.Label(
            root, text="Ultimo trabajo: —",
            font=f_small, bg=BG, fg=MUT,
        )
        self._job_lbl.pack()

        # --- Boton cerrar ---
        tk.Button(
            root, text="Cerrar", font=f_btn,
            bg="#333333", fg=TXT, activebackground="#444444", activeforeground=TXT,
            relief="flat", bd=0, padx=20, pady=6, cursor="hand2",
            command=self._on_close,
        ).pack(pady=(14, 0))

        self._root = root

    # ------------------------------------------------------------------
    # Periodic refresh
    # ------------------------------------------------------------------

    def _refresh(self):
        self._update_printer_status()
        self._update_last_job()
        self._root.after(REFRESH_MS, self._refresh)

    def _update_printer_status(self):
        ok = thermal_bridge.is_available()
        if ok:
            self._dot.config(fg="#4caf50")
            self._printer_lbl.config(
                text=f"{config.PRINTER_NAME}  —  disponible", fg="#f0f0f0"
            )
        else:
            self._dot.config(fg="#f44336")
            self._printer_lbl.config(
                text=f"{config.PRINTER_NAME}  —  sin conexion", fg="#f44336"
            )

    def _update_last_job(self):
        jobs = self._get_jobs()
        if not jobs:
            return

        # Tomar el ultimo job insertado
        last_id, last_job = list(jobs.items())[-1]
        status = last_job.get("status", "?")
        error  = last_job.get("error_code")

        if status == "done":
            icon = "Listo"
            color = "#4caf50"
        elif status == "error":
            icon = f"Error {error or ''}"
            color = "#f44336"
        elif status in ("printing", "processing", "received"):
            icon = "Imprimiendo..."
            color = "#f5a623"
        else:
            icon = status
            color = "#888888"

        self._job_lbl.config(
            text=f"Ultimo trabajo:  {last_id}  —  {icon}",
            fg=color,
        )

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _copy_url(self):
        self._root.clipboard_clear()
        self._root.clipboard_append(self._url)

    def _on_close(self):
        self._root.destroy()
