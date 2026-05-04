import subprocess
import sys
import os
import tkinter as tk
from tkinter import messagebox, filedialog
import webbrowser
import threading
import re

# ==========================================================
# 1. ESCUDO DE PROTECCIÓN Y DIAGNÓSTICO
# ==========================================================

def tiene_ffmpeg():
    try:
        # Busca FFmpeg en el sistema o en la carpeta local
        subprocess.check_output(["ffmpeg", "-version"], stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        return True
    except:
        return False

def instalar_dependencias():
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyperclip", "pillow", "customtkinter", "yt-dlp"])
        messagebox.showinfo("Éxito", "Librerías instaladas correctamente. El programa se reiniciará.")
        os.execv(sys.executable, [sys.executable] + sys.argv)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo instalar automáticamente: {e}")

# Verificación de librerías críticas
deps_faltantes = []
try:
    import pyperclip
    from PIL import Image, ImageTk
    import customtkinter as ctk
    import yt_dlp
except ImportError:
    deps_faltantes.append("Librerías Python (Pillow, CustomTkinter, etc.)")

ffmpeg_ok = tiene_ffmpeg()

# Interfaz de diagnóstico si algo falla
if deps_faltantes or not ffmpeg_ok:
    diag = tk.Tk()
    diag.title("Diagnóstico de Componentes")
    diag.geometry("500x400")
    diag.configure(bg="#1e272e")
    diag.eval('tk::PlaceWindow . center')

    tk.Label(diag, text="🔍 Diagnóstico de Sistema", font=("Arial", 16, "bold"), fg="#00d8d6", bg="#1e272e").pack(pady=20)
    
    lib_color = "#05c46b" if not deps_faltantes else "#ff3f34"
    tk.Label(diag, text=f"Librerías Python: {'✅ OK' if not deps_faltantes else '❌ Faltan'}", fg=lib_color, bg="#1e272e", font=("Arial", 11)).pack(pady=5)
    
    ff_color = "#05c46b" if ffmpeg_ok else "#ff3f34"
    tk.Label(diag, text=f"FFmpeg (Motor Multimedia): {'✅ OK' if ffmpeg_ok else '❌ No encontrado'}", fg=ff_color, bg="#1e272e", font=("Arial", 11)).pack(pady=5)

    if deps_faltantes:
        tk.Button(diag, text="Instalar Librerías Python", command=instalar_dependencias, bg="#2ecc71", fg="white", font=("Arial", 10, "bold"), width=30, pady=8).pack(pady=10)
    
    if not ffmpeg_ok:
        tk.Label(diag, text="Sin FFmpeg no hay conversión a MP3 ni Video 4K.", fg="#d2dae2", bg="#1e272e", font=("Arial", 9, "italic")).pack()
        tk.Button(diag, text="Descargar FFmpeg (Web Oficial)", command=lambda: webbrowser.open("https://www.gyan.dev/ffmpeg/builds/"), bg="#3498db", fg="white", font=("Arial", 10, "bold"), width=30, pady=8).pack(pady=10)

    tk.Button(diag, text="Continuar al Programa", command=diag.destroy, bg="#485e74", fg="white", width=25).pack(pady=20)
    diag.mainloop()
    if deps_faltantes: sys.exit()

# ==========================================================
# 2. APLICACIÓN PRINCIPAL
# ==========================================================

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

def recurso_ruta(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("yt-dlp Ultimate Downloader Pro")
        self.geometry("900x820")
        self.proceso_actual = None 
        self.last_clipboard = ""

        # --- ICONO ---
        try:
            ruta_icon = recurso_ruta("iconoYtDlp.png")
            img_abierta = Image.open(ruta_icon)
            self.icono_app = ImageTk.PhotoImage(img_abierta)
            self.wm_iconphoto(True, self.icono_app)
        except: pass

        self.grid_columnconfigure(0, weight=1)

        # --- CABECERA ---
        self.label_titulo = ctk.CTkLabel(self, text="🚀 Ultimate Media Downloader", font=ctk.CTkFont(size=28, weight="bold"))
        self.label_titulo.grid(row=0, column=0, padx=20, pady=(20, 10))

        # --- CARPETA ---
        self.frame_dir = ctk.CTkFrame(self)
        self.frame_dir.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        self.frame_dir.grid_columnconfigure(0, weight=1)

        self.carpeta_var = ctk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.entry_dir = ctk.CTkEntry(self.frame_dir, textvariable=self.carpeta_var)
        self.entry_dir.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        ctk.CTkButton(self.frame_dir, text="📁 Carpeta", width=90, command=self.elegir_carpeta).grid(row=0, column=1, padx=5)
        ctk.CTkButton(self.frame_dir, text="📂 Ver", width=60, fg_color="transparent", border_width=1, command=lambda: os.startfile(self.carpeta_var.get())).grid(row=0, column=2, padx=10)

        # --- OPCIONES ---
        self.frame_ops = ctk.CTkFrame(self)
        self.frame_ops.grid(row=2, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self.frame_ops, text="Modo:").grid(row=0, column=0, padx=10)
        self.modo_var = ctk.StringVar(value="Audio")
        self.combo_modo = ctk.CTkComboBox(self.frame_ops, values=["Audio", "Video"], variable=self.modo_var, width=100, command=self.actualizar_formatos)
        self.combo_modo.grid(row=0, column=1, padx=5, pady=15)

        ctk.CTkLabel(self.frame_ops, text="Fmt:").grid(row=0, column=2, padx=10)
        self.formato_var = ctk.StringVar(value="mp3")
        self.combo_fmt = ctk.CTkComboBox(self.frame_ops, values=["mp3", "m4a", "wav", "flac"], variable=self.formato_var, width=90)
        self.combo_fmt.grid(row=0, column=3, padx=5)

        ctk.CTkLabel(self.frame_ops, text="Calidad:").grid(row=0, column=4, padx=10)
        self.calidad_var = ctk.StringVar(value="192")
        self.combo_cal = ctk.CTkComboBox(self.frame_ops, values=["128", "192", "256", "320"], variable=self.calidad_var, width=80)
        self.combo_cal.grid(row=0, column=5, padx=5)

        # --- EXTRAS ---
        self.check_clip = ctk.CTkSwitch(self, text="Auto-Pegar Enlaces del Portapapeles", font=ctk.CTkFont(size=12))
        self.check_clip.grid(row=3, column=0, padx=30, pady=5, sticky="w")

        self.textbox_urls = ctk.CTkTextbox(self, height=130, border_width=1)
        self.textbox_urls.grid(row=4, column=0, padx=20, pady=5, sticky="ew")

        # --- CONSOLA ---
        self.consola = ctk.CTkTextbox(self, height=200, fg_color="#000000", text_color="#2ecc71", font=("Consolas", 12))
        self.consola.grid(row=5, column=0, padx=20, pady=10, sticky="nsew")

        self.progreso = ctk.CTkProgressBar(self)
        self.progreso.grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        self.progreso.set(0)

        # --- BOTONES ---
        self.frame_btns = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_btns.grid(row=7, column=0, padx=20, pady=15, sticky="ew")
        self.frame_btns.grid_columnconfigure((0,1), weight=1)

        self.btn_dl = ctk.CTkButton(self.frame_btns, text="🚀 INICIAR DESCARGA", height=55, font=ctk.CTkFont(size=16, weight="bold"), fg_color="#2ecc71", hover_color="#27ae60", command=self.iniciar_hilo)
        self.btn_dl.grid(row=0, column=0, padx=5, sticky="ew")

        self.btn_stop = ctk.CTkButton(self.frame_btns, text="🛑 DETENER", height=55, font=ctk.CTkFont(size=16, weight="bold"), fg_color="#e74c3c", hover_color="#c0392b", state="disabled", command=self.detener_descarga)
        self.btn_stop.grid(row=0, column=1, padx=5, sticky="ew")

        # Footer
        ctk.CTkButton(self, text="🔄 Actualizar motor yt-dlp", height=25, fg_color="#34495e", command=self.actualizar_motores).grid(row=8, column=0, padx=20, pady=(0, 20), sticky="ew")

        self.monitor_clipboard()

    def elegir_carpeta(self):
        d = filedialog.askdirectory()
        if d: self.carpeta_var.set(d)

    def actualizar_formatos(self, modo):
        if modo == "Video":
            self.combo_fmt.configure(values=["mp4", "mkv"])
            self.formato_var.set("mp4")
            self.combo_cal.configure(state="disabled")
        else:
            self.combo_fmt.configure(values=["mp3", "m4a", "wav", "flac"])
            self.formato_var.set("mp3")
            self.combo_cal.configure(state="normal")

    def monitor_clipboard(self):
        if self.check_clip.get() == 1:
            try:
                c = pyperclip.paste().strip()
                if ("youtube.com/" in c or "youtu.be/" in c) and c != self.last_clipboard:
                    self.last_clipboard = c
                    self.textbox_urls.insert("end", f"{c}\n")
            except: pass
        self.after(1000, self.monitor_clipboard)

    def detener_descarga(self):
        if self.proceso_actual:
            subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.proceso_actual.pid)])
            self.btn_dl.configure(state="normal")
            self.btn_stop.configure(state="disabled")

    def actualizar_motores(self):
        def run():
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "yt-dlp"])
                messagebox.showinfo("Motor", "yt-dlp actualizado.")
            except: messagebox.showerror("Error", "No se pudo actualizar.")
        threading.Thread(target=run, daemon=True).start()

    def iniciar_hilo(self):
        urls = self.textbox_urls.get("1.0", "end-1c").strip()
        if not urls: return
        self.btn_dl.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self.descargar, args=(urls.splitlines(),), daemon=True).start()

    def descargar(self, urls):
        try:
            for url in urls:
                if not url.strip(): continue
                
                # Configuración de comandos
                if self.modo_var.get() == "Audio":
                    cmd = ["yt-dlp", "-x", "--audio-format", self.formato_var.get(), "--audio-quality", f"{self.calidad_var.get()}K", "--embed-thumbnail", "--add-metadata"]
                else:
                    cmd = ["yt-dlp", "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best", "--merge-output-format", "mp4"]

                # Limpieza de títulos y ruta de salida
                cmd.extend(["--replace-in-metadata", "title", r"(?i)\(official video\)|\[.*\]|\b4k\b", "", "-o", f"{self.carpeta_var.get()}/%(title)s.%(ext)s", "--newline", url])

                self.proceso_actual = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                
                for linea in self.proceso_actual.stdout:
                    self.consola.insert("end", linea); self.consola.see("end")
                    m = re.search(r"Downloading video (\d+) of (\d+)", linea)
                    if m: self.progreso.set(int(m.group(1)) / int(m.group(2)))
                
                self.proceso_actual.wait()

            self.btn_dl.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            messagebox.showinfo("Hecho", "¡Todas las descargas han finalizado!")
        except:
            self.btn_dl.configure(state="normal")

if __name__ == "__main__":
    App().mainloop()