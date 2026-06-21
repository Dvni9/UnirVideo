import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import os
import re
import threading
import shutil
import tempfile
import sys

# Colores de la paleta moderna oscura
COLOR_BG = "#121214"          # Fondo principal ultra oscuro
COLOR_CARD = "#1c1c21"        # Fondo de tarjetas y marcos
COLOR_TEXT = "#e4e4e7"        # Texto claro
COLOR_TEXT_MUTED = "#a1a1aa"  # Texto secundario/apagado
COLOR_PRIMARY = "#6366f1"     # Índigo para botones principales
COLOR_PRIMARY_HOVER = "#4f46e5"
COLOR_DANGER = "#ef4444"      # Rojo para borrar/cancelar
COLOR_DANGER_HOVER = "#dc2626"
COLOR_SECONDARY = "#27272a"   # Gris oscuro para botones secundarios
COLOR_SECONDARY_HOVER = "#3f3f46"
COLOR_ACCENT = "#10b981"      # Verde para éxito

class VideoMergerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 Unidor de Vídeos Pro")
        self.root.geometry("750x650")
        self.root.configure(bg=COLOR_BG)
        self.root.minsize(700, 580)
        
        # Configurar icono de la ventana si existe
        icon_name = "VideoIco.ico"
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), icon_name)
        if not os.path.exists(icon_path) and hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, icon_name)
            
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass

        # Variables de estado
        self.video_paths = []
        
        # Buscar ffmpeg en el mismo directorio que el ejecutable/script
        exe_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        local_ffmpeg_win = os.path.join(exe_dir, "ffmpeg.exe")
        local_ffmpeg_unix = os.path.join(exe_dir, "ffmpeg")
        if os.path.exists(local_ffmpeg_win):
            self.ffmpeg_path = local_ffmpeg_win
        elif os.path.exists(local_ffmpeg_unix):
            self.ffmpeg_path = local_ffmpeg_unix
        else:
            self.ffmpeg_path = "ffmpeg"  # Por defecto en el PATH
            
        self.is_processing = False
        self.cancel_requested = False
        self.current_process = None
        
        # Configurar estilos de TTK
        self.setup_styles()
        
        # Construir Interfaz
        self.build_ui()
        
        # Verificar FFmpeg
        self.check_ffmpeg_initial()

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("default")
        
        # Estilo de la barra de progreso
        self.style.configure(
            "Custom.Horizontal.TProgressbar",
            troughcolor=COLOR_SECONDARY,
            background=COLOR_PRIMARY,
            thickness=12,
            bordercolor=COLOR_BG,
            lightcolor=COLOR_PRIMARY,
            darkcolor=COLOR_PRIMARY
        )
        
        # Estilo de los combobox
        self.style.configure(
            "TCombobox",
            fieldbackground=COLOR_SECONDARY,
            background=COLOR_SECONDARY,
            foreground="#ffffff",
            arrowcolor="#ffffff"
        )

    def build_ui(self):
        # --- Cabecera ---
        header_frame = tk.Frame(self.root, bg=COLOR_BG)
        header_frame.pack(fill=tk.X, padx=20, pady=15)
        
        lbl_title = tk.Label(
            header_frame, 
            text="🎬 UNIDOR DE VÍDEOS", 
            font=("Segoe UI", 16, "bold"), 
            fg="#ffffff", 
            bg=COLOR_BG
        )
        lbl_title.pack(anchor="w")
        
        lbl_subtitle = tk.Label(
            header_frame, 
            text="Une múltiples vídeos de cualquier formato en un solo archivo de forma robusta.", 
            font=("Segoe UI", 9), 
            fg=COLOR_TEXT_MUTED, 
            bg=COLOR_BG
        )
        lbl_subtitle.pack(anchor="w", pady=(2, 0))
        
        # --- Contenedor Principal (Cuerpo) ---
        main_frame = tk.Frame(self.root, bg=COLOR_BG)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))
        
        # Panel Izquierdo: Lista de vídeos y botones de control
        left_frame = tk.Frame(main_frame, bg=COLOR_BG)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Contenedor de la lista de vídeos (con scrollbar)
        list_container = tk.Frame(left_frame, bg=COLOR_CARD, bd=1, relief="flat")
        list_container.pack(fill=tk.BOTH, expand=True)
        
        lbl_list_title = tk.Label(
            list_container, 
            text="Vídeos a unir (el orden de la lista es el de unión):", 
            font=("Segoe UI", 9, "bold"), 
            fg=COLOR_TEXT, 
            bg=COLOR_CARD
        )
        lbl_list_title.pack(anchor="w", padx=10, pady=(10, 5))
        
        scrollbar = tk.Scrollbar(list_container, orient=tk.VERTICAL, bg=COLOR_SECONDARY)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.listbox = tk.Listbox(
            list_container,
            selectmode=tk.SINGLE,
            bg="#18181b",
            fg="#f4f4f5",
            selectbackground=COLOR_PRIMARY,
            selectforeground="#ffffff",
            highlightthickness=0,
            bd=0,
            font=("Segoe UI", 10),
            yscrollcommand=scrollbar.set
        )
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        scrollbar.config(command=self.listbox.yview)
        
        # Botones inferiores de la lista (Añadir / Eliminar / Limpiar)
        list_buttons_frame = tk.Frame(left_frame, bg=COLOR_BG)
        list_buttons_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.btn_add = self.create_button(
            list_buttons_frame, "➕ Añadir Vídeos", self.add_videos, COLOR_PRIMARY, COLOR_PRIMARY_HOVER
        )
        self.btn_add.pack(side=tk.LEFT, marginRight=5)
        
        self.btn_remove = self.create_button(
            list_buttons_frame, "➖ Eliminar", self.remove_selected, COLOR_SECONDARY, COLOR_SECONDARY_HOVER
        )
        self.btn_remove.pack(side=tk.LEFT, padx=5)
        
        self.btn_clear = self.create_button(
            list_buttons_frame, "🗑️ Limpiar", self.clear_list, COLOR_SECONDARY, COLOR_SECONDARY_HOVER
        )
        self.btn_clear.pack(side=tk.LEFT)
        
        # Panel Derecho: Botones de orden y Ajustes
        right_frame = tk.Frame(main_frame, bg=COLOR_BG, width=200)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        # Botones de Ordenar
        lbl_order = tk.Label(right_frame, text="Reordenar:", font=("Segoe UI", 9, "bold"), fg=COLOR_TEXT, bg=COLOR_BG)
        lbl_order.pack(anchor="w", pady=(0, 5))
        
        self.btn_up = self.create_button(
            right_frame, "▲ Subir", self.move_up, COLOR_SECONDARY, COLOR_SECONDARY_HOVER, width=15
        )
        self.btn_up.pack(fill=tk.X, pady=2)
        
        self.btn_down = self.create_button(
            right_frame, "▼ Bajar", self.move_down, COLOR_SECONDARY, COLOR_SECONDARY_HOVER, width=15
        )
        self.btn_down.pack(fill=tk.X, pady=2)
        
        # Separador
        separator = tk.Frame(right_frame, height=2, bg=COLOR_CARD, bd=0)
        separator.pack(fill=tk.X, pady=15)
        
        # Ajustes de Unión
        lbl_settings = tk.Label(right_frame, text="Ajustes de Salida:", font=("Segoe UI", 9, "bold"), fg=COLOR_TEXT, bg=COLOR_BG)
        lbl_settings.pack(anchor="w", pady=(0, 5))
        
        # Selección de resolución
        lbl_res = tk.Label(right_frame, text="Resolución final:", font=("Segoe UI", 9), fg=COLOR_TEXT_MUTED, bg=COLOR_BG)
        lbl_res.pack(anchor="w", pady=(2, 2))
        
        self.res_var = tk.StringVar(value="Auto (Primer Vídeo)")
        self.combo_res = ttk.Combobox(
            right_frame, 
            textvariable=self.res_var, 
            values=["Auto (Primer Vídeo)", "1920x1080 (1080p)", "1280x720 (720p)", "854x480 (480p)"],
            state="readonly"
        )
        self.combo_res.pack(fill=tk.X, pady=(0, 10))
        
        # Checkbox de Re-codificación
        self.reencode_var = tk.BooleanVar(value=True)
        self.chk_reencode = tk.Checkbutton(
            right_frame,
            text="Forzar Re-codificación\n(Recomendado si hay\nformatos diferentes)",
            variable=self.reencode_var,
            onvalue=True,
            offvalue=False,
            justify=tk.LEFT,
            bg=COLOR_BG,
            fg=COLOR_TEXT,
            activebackground=COLOR_BG,
            activeforeground="#ffffff",
            selectcolor=COLOR_CARD, # Color de la cajita de check en oscuro
            font=("Segoe UI", 8)
        )
        self.chk_reencode.pack(anchor="w", pady=5)
        
        # --- Panel de Progreso e Consola ---
        bottom_frame = tk.Frame(self.root, bg=COLOR_BG)
        bottom_frame.pack(fill=tk.X, padx=20, pady=(10, 20))
        
        # Consola de logs
        self.log_text = tk.Text(
            bottom_frame, 
            height=6, 
            bg="#09090b", 
            fg=COLOR_TEXT_MUTED, 
            insertbackground="#ffffff",
            relief="flat", 
            font=("Consolas", 8),
            state=tk.DISABLED
        )
        self.log_text.pack(fill=tk.X, pady=(0, 10))
        
        # Barra de progreso y etiqueta de estado
        progress_info_frame = tk.Frame(bottom_frame, bg=COLOR_BG)
        progress_info_frame.pack(fill=tk.X, pady=(0, 5))
        
        self.lbl_status = tk.Label(
            progress_info_frame, 
            text="Listo para añadir vídeos.", 
            font=("Segoe UI", 9, "italic"), 
            fg=COLOR_TEXT_MUTED, 
            bg=COLOR_BG
        )
        self.lbl_status.pack(side=tk.LEFT)
        
        self.lbl_percent = tk.Label(
            progress_info_frame, 
            text="0%", 
            font=("Segoe UI", 9, "bold"), 
            fg=COLOR_TEXT, 
            bg=COLOR_BG
        )
        self.lbl_percent.pack(side=tk.RIGHT)
        
        self.progress_bar = ttk.Progressbar(
            bottom_frame, 
            orient=tk.HORIZONTAL, 
            mode="determinate", 
            style="Custom.Horizontal.TProgressbar"
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 15))
        
        # Botones finales de Acción (Unir / Cancelar)
        action_buttons_frame = tk.Frame(bottom_frame, bg=COLOR_BG)
        action_buttons_frame.pack(fill=tk.X)
        
        self.btn_cancel = self.create_button(
            action_buttons_frame, "🚫 Cancelar", self.cancel_process, COLOR_DANGER, COLOR_DANGER_HOVER, state=tk.DISABLED
        )
        self.btn_cancel.pack(side=tk.RIGHT, padx=(10, 0))
        
        self.btn_merge = self.create_button(
            action_buttons_frame, "🎬 Unir Vídeos", self.start_merge_thread, COLOR_PRIMARY, COLOR_PRIMARY_HOVER, font=("Segoe UI", 10, "bold")
        )
        self.btn_merge.pack(side=tk.RIGHT, fill=tk.X, expand=True)

    def create_button(self, parent, text, command, bg, hover_bg, fg="#ffffff", state=tk.NORMAL, width=None, font=("Segoe UI", 9)):
        """Helper para crear botones planos y modernos con efectos hover."""
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief="flat",
            bd=0,
            state=state,
            font=font,
            padx=15,
            pady=6,
            cursor="hand2" if state == tk.NORMAL else "arrow"
        )
        if width:
            btn.config(width=width)
            
        # Efecto Hover
        def on_enter(e):
            if btn['state'] == tk.NORMAL:
                btn.config(bg=hover_bg)
        def on_leave(e):
            if btn['state'] == tk.NORMAL:
                btn.config(bg=bg)
                
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        
        # Extender objeto tkinter con propiedad pack modificada para añadir márgenes externos cómodamente
        orig_pack = btn.pack
        def custom_pack(*args, marginRight=0, **kwargs):
            if marginRight > 0:
                kwargs['padx'] = (0, marginRight)
            orig_pack(*args, **kwargs)
        btn.pack = custom_pack
        
        return btn

    def log(self, message):
        """Escribe un mensaje en la consola de log integrada."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def set_status(self, text, color=COLOR_TEXT_MUTED):
        """Actualiza el texto de estado."""
        self.lbl_status.config(text=text, fg=color)
        self.root.update_idletasks()

    def set_progress(self, percent):
        """Actualiza el progreso de la barra y el porcentaje de texto."""
        self.progress_bar["value"] = percent
        self.lbl_percent.config(text=f"{int(percent)}%")
        self.root.update_idletasks()

    # --- Lógica de la Lista de Vídeos ---
    def add_videos(self):
        filepaths = filedialog.askopenfilenames(
            title="Seleccionar Vídeos",
            filetypes=[
                ("Archivos de Vídeo", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm *.m4v *.mpeg *.mpg"),
                ("Todos los archivos", "*.*")
            ]
        )
        if filepaths:
            for fp in filepaths:
                normalized_path = os.path.abspath(fp)
                if normalized_path not in self.video_paths:
                    self.video_paths.append(normalized_path)
                    self.listbox.insert(tk.END, os.path.basename(normalized_path))
            self.log(f"Añadidos {len(filepaths)} vídeo(s). Total en lista: {len(self.video_paths)}")
            self.set_status(f"Vídeos listos: {len(self.video_paths)}")

    def remove_selected(self):
        selected_indices = self.listbox.curselection()
        if not selected_indices:
            return
        index = selected_indices[0]
        file_removed = self.video_paths.pop(index)
        self.listbox.delete(index)
        self.log(f"Eliminado de la lista: {os.path.basename(file_removed)}")
        self.set_status(f"Vídeos listos: {len(self.video_paths)}")
        
        # Mantener selección
        if len(self.video_paths) > 0:
            new_index = min(index, len(self.video_paths) - 1)
            self.listbox.select_set(new_index)
            self.listbox.activate(new_index)

    def clear_list(self):
        if not self.video_paths:
            return
        if messagebox.askyesno("Limpiar Lista", "¿Estás seguro de que deseas vaciar la lista de vídeos?"):
            self.video_paths.clear()
            self.listbox.delete(0, tk.END)
            self.log("Lista de vídeos vaciada.")
            self.set_status("Lista vacía.")
            self.set_progress(0)

    def move_up(self):
        selected_indices = self.listbox.curselection()
        if not selected_indices:
            return
        index = selected_indices[0]
        if index == 0:
            return  # Ya está al principio
            
        # Intercambiar en los arrays
        self.video_paths[index], self.video_paths[index - 1] = self.video_paths[index - 1], self.video_paths[index]
        
        # Intercambiar en el Listbox
        val = self.listbox.get(index)
        self.listbox.delete(index)
        self.listbox.insert(index - 1, val)
        self.listbox.select_set(index - 1)
        self.listbox.activate(index - 1)
        self.log(f"Subido: {val}")

    def move_down(self):
        selected_indices = self.listbox.curselection()
        if not selected_indices:
            return
        index = selected_indices[0]
        if index == len(self.video_paths) - 1:
            return  # Ya está al final
            
        # Intercambiar en los arrays
        self.video_paths[index], self.video_paths[index + 1] = self.video_paths[index + 1], self.video_paths[index]
        
        # Intercambiar en el Listbox
        val = self.listbox.get(index)
        self.listbox.delete(index)
        self.listbox.insert(index + 1, val)
        self.listbox.select_set(index + 1)
        self.listbox.activate(index + 1)
        self.log(f"Bajado: {val}")

    # --- Comprobación de FFmpeg ---
    def check_ffmpeg_initial(self):
        """Comprueba de forma no bloqueante si FFmpeg está en el PATH."""
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            self.log("FFmpeg detectado correctamente en el sistema.")
        except FileNotFoundError:
            self.log("⚠️ ATENCIÓN: No se detectó 'ffmpeg' en el PATH del sistema.")
            self.set_status("FFmpeg no encontrado. Por favor, configúralo.", COLOR_DANGER)
            # Preguntar si se quiere buscar manualmente
            if messagebox.askyesno(
                "FFmpeg No Detectado", 
                "No se ha encontrado FFmpeg en las variables de entorno (PATH) del sistema.\n\n"
                "¿Deseas buscar el ejecutable 'ffmpeg.exe' manualmente?"
            ):
                self.browse_ffmpeg()

    def browse_ffmpeg(self):
        filepath = filedialog.askopenfilename(
            title="Seleccionar ejecutable ffmpeg",
            filetypes=[("Ejecutables FFmpeg", "ffmpeg.exe ffmpeg"), ("Todos los archivos", "*.*")]
        )
        if filepath:
            self.ffmpeg_path = os.path.abspath(filepath)
            self.log(f"Ruta de FFmpeg configurada manualmente: {self.ffmpeg_path}")
            self.set_status("FFmpeg configurado manualmente.", COLOR_ACCENT)
            return True
        return False

    def check_ffmpeg_runtime(self):
        """Verificación antes de iniciar el procesamiento."""
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            return True
        except FileNotFoundError:
            return self.browse_ffmpeg()

    # --- Lógica de Procesamiento de FFmpeg ---
    def cancel_process(self):
        if self.is_processing:
            if messagebox.askyesno("Confirmar Cancelación", "¿Seguro que quieres detener el proceso actual?"):
                self.cancel_requested = True
                self.log("❌ Cancelación solicitada por el usuario. Deteniendo FFmpeg...")
                if self.current_process:
                    try:
                        self.current_process.kill()
                    except Exception:
                        pass
                self.btn_cancel.config(state=tk.DISABLED)

    def set_ui_processing_state(self, processing):
        self.is_processing = processing
        state = tk.DISABLED if processing else tk.NORMAL
        
        # Desactivar controles
        self.btn_add.config(state=state)
        self.btn_remove.config(state=state)
        self.btn_clear.config(state=state)
        self.btn_up.config(state=state)
        self.btn_down.config(state=state)
        self.combo_res.config(state=state)
        self.chk_reencode.config(state=state)
        self.btn_merge.config(state=state)
        
        # Activar cancelar
        self.btn_cancel.config(state=tk.NORMAL if processing else tk.DISABLED)
        
        # Cambiar cursor
        self.root.config(cursor="wait" if processing else "")
        self.root.update()

    def start_merge_thread(self):
        if not self.video_paths:
            messagebox.showwarning("Lista Vacía", "Por favor, añade al menos un vídeo a la lista.")
            return
        if len(self.video_paths) < 2:
            messagebox.showwarning("Insuficientes Vídeos", "Añade al menos dos vídeos para poder unirlos.")
            return
        if not self.check_ffmpeg_runtime():
            messagebox.showerror("Falta FFmpeg", "No se puede continuar sin el ejecutable de FFmpeg.")
            return
            
        # Pedir archivo de salida
        output_path = filedialog.asksaveasfilename(
            title="Guardar Vídeo Unido Como",
            defaultextension=".mp4",
            filetypes=[("Archivo MP4", "*.mp4"), ("Todos los archivos", "*.*")]
        )
        if not output_path:
            return
            
        # Reset de estados e iniciar hilo
        self.cancel_requested = False
        self.set_ui_processing_state(True)
        self.set_progress(0)
        
        threading.Thread(target=self.process_merge, args=(output_path,), daemon=True).start()

    def get_video_info(self, file_path):
        """Obtiene la resolución y si tiene audio usando FFmpeg."""
        cmd = [self.ffmpeg_path, "-i", file_path]
        result = subprocess.run(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True, 
            encoding='utf-8', 
            errors='ignore', 
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        output = result.stderr
        
        width, height = 1920, 1080
        for line in output.splitlines():
            if "Video:" in line:
                match = re.search(r'\b(\d{3,5})x(\d{3,5})\b', line)
                if match:
                    width = int(match.group(1))
                    height = int(match.group(2))
                    break
                    
        has_audio = "Audio:" in output
        return width, height, has_audio

    def get_video_duration(self, file_path):
        """Devuelve la duración en segundos del vídeo."""
        cmd = [self.ffmpeg_path, "-i", file_path]
        result = subprocess.run(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True, 
            encoding='utf-8', 
            errors='ignore', 
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        output = result.stderr
        match = re.search(r'Duration:\s*(\d+):(\d+):(\d+\.\d+)', output)
        if match:
            h = int(match.group(1))
            m = int(match.group(2))
            s = float(match.group(3))
            return h * 3600 + m * 60 + s
        return 0.0

    def run_ffmpeg_with_progress(self, cmd, desc, duration_segment, duration_accumulated, total_duration):
        """Ejecuta un comando FFmpeg y actualiza el progreso leyendo el tiempo procesado."""
        self.log(f"Ejecutando: {' '.join(cmd)}")
        
        self.current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='ignore',
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        
        # Hilo para leer stderr e ir actualizando el progreso
        while True:
            line = self.current_process.stderr.readline()
            if not line:
                break
                
            # Loguear líneas interesantes
            if "Error" in line or "error" in line or "failed" in line:
                self.log(f"  [FFmpeg] {line.strip()}")
                
            # Buscar 'time=00:00:05.20'
            match = re.search(r'time=(\d{2}:\d{2}:\d{2}\.\d+)', line)
            if match and total_duration > 0:
                time_str = match.group(1)
                parts = time_str.split(':')
                h = float(parts[0])
                m = float(parts[1])
                s = float(parts[2])
                current_time = h * 3600 + m * 60 + s
                
                # Calcular el porcentaje global
                # El progreso es el tiempo acumulado de los segmentos ya hechos + el actual
                segment_progress = min(current_time, duration_segment)
                global_progress = ((duration_accumulated + segment_progress) / total_duration) * 100
                global_progress = min(max(global_progress, 0.0), 99.0) # Guardar el 100% para el final
                
                self.set_progress(global_progress)
                self.set_status(f"{desc} ({int(segment_progress)}s / {int(duration_segment)}s)")
                
        self.current_process.wait()
        return self.current_process.returncode

    def process_merge(self, output_path):
        temp_dir = os.path.join(os.path.dirname(output_path), ".temp_unir_video")
        temp_files = []
        
        try:
            self.log("\n--- Iniciando Proceso de Unión ---")
            
            # Obtener duraciones e información de todos los vídeos
            durations = []
            info_list = []
            total_duration = 0.0
            
            for path in self.video_paths:
                if self.cancel_requested:
                    raise Exception("Proceso cancelado por el usuario.")
                dur = self.get_video_duration(path)
                w, h, has_aud = self.get_video_info(path)
                durations.append(dur)
                info_list.append((w, h, has_aud))
                total_duration += dur
                
            self.log(f"Duración total combinada: {total_duration:.2f} segundos")
            
            # Determinar resolución final
            res_choice = self.res_var.get()
            if "Auto" in res_choice:
                # Usar la del primer vídeo
                target_w, target_h = info_list[0][0], info_list[0][1]
                self.log(f"Resolución automática (del primer vídeo): {target_w}x{target_h}")
            elif "1080p" in res_choice:
                target_w, target_h = 1920, 1080
            elif "720p" in res_choice:
                target_w, target_h = 1280, 720
            else: # 480p
                target_w, target_h = 854, 480
                
            # Asegurar que sean números pares (requisito de H.264)
            target_w = (target_w // 2) * 2
            target_h = (target_h // 2) * 2
            
            # Crear directorio temporal
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
            os.makedirs(temp_dir, exist_ok=True)
            
            force_reencode = self.reencode_var.get()
            
            # Verificar si se puede hacer unión rápida sin re-codificar
            # Se puede si:
            # 1. El usuario desmarcó "Forzar re-codificación".
            # 2. Todos los vídeos tienen la misma resolución y todos tienen audio (o todos no lo tienen).
            can_fast_join = not force_reencode
            if can_fast_join:
                first_w, first_h, first_aud = info_list[0]
                for w, h, aud in info_list:
                    if w != first_w or h != first_h or aud != first_aud:
                        can_fast_join = False
                        self.log("Formatos o resoluciones distintas detectadas. Se forzará la re-codificación para compatibilidad.")
                        break
            
            if can_fast_join:
                self.log("⚡ Ejecutando Unión Rápida (sin re-codificación)...")
                self.set_status("Preparando unión rápida...")
                
                # Crear archivo de texto para la concatenación
                concat_list_path = os.path.join(temp_dir, "concat_list.txt")
                with open(concat_list_path, "w", encoding="utf-8") as f:
                    for path in self.video_paths:
                        # ffmpeg requiere barras inclinadas en el archivo de texto y escape de comillas sencillas
                        escaped_path = path.replace("'", "'\\''")
                        f.write(f"file '{escaped_path}'\n")
                
                # Comando de unión rápida
                cmd = [
                    self.ffmpeg_path, "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", concat_list_path,
                    "-c", "copy",
                    output_path
                ]
                
                # En la rápida el progreso no se puede medir igual por tiempo acumulado (es instantáneo),
                # así que simulamos progreso leyendo el log de FFmpeg o solo mostramos indeterminado/espera.
                ret = self.run_ffmpeg_with_progress(
                    cmd, "Uniendo vídeos...", total_duration, 0.0, total_duration
                )
                if ret != 0:
                    raise Exception(f"Fallo al unir los vídeos. FFmpeg retornó código {ret}")
                    
            else:
                self.log("🛠️ Iniciando Normalización y Unión (Re-codificación)...")
                # 1. Normalizar cada vídeo individualmente a archivos temporales uniformes
                accumulated_time = 0.0
                for idx, path in enumerate(self.video_paths):
                    if self.cancel_requested:
                        raise Exception("Proceso cancelado por el usuario.")
                        
                    temp_output = os.path.join(temp_dir, f"temp_{idx}.mp4")
                    temp_files.append(temp_output)
                    
                    dur_segment = durations[idx]
                    _, _, has_audio = info_list[idx]
                    
                    self.log(f"Normalizando vídeo {idx+1}/{len(self.video_paths)}: {os.path.basename(path)}")
                    
                    # Filtro de video: Redimensionar y rellenar con bandas negras manteniendo la relación de aspecto, forzar FPS a 30
                    video_filter = f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"
                    
                    if has_audio:
                        # Si tiene audio, re-codificamos vídeo e igualamos audio a AAC, 44100Hz, Stereo
                        cmd = [
                            self.ffmpeg_path, "-y",
                            "-i", path,
                            "-vf", video_filter,
                            "-c:v", "libx264",
                            "-preset", "fast",
                            "-crf", "23",
                            "-pix_fmt", "yuv420p",
                            "-c:a", "aac",
                            "-ar", "44100",
                            "-ac", "2",
                            temp_output
                        ]
                    else:
                        # Si no tiene audio, inyectamos una pista de audio en silencio de la misma duración
                        self.log("  (Vídeo sin audio detectado. Generando pista de silencio...)")
                        cmd = [
                            self.ffmpeg_path, "-y",
                            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-i", path,
                            "-map", "1:v:0", # Tomar video del archivo original
                            "-map", "0:a:0", # Tomar audio de anullsrc
                            "-vf", video_filter,
                            "-c:v", "libx264",
                            "-preset", "fast",
                            "-crf", "23",
                            "-pix_fmt", "yuv420p",
                            "-c:a", "aac",
                            "-shortest",     # Cortar el audio al finalizar el video
                            temp_output
                        ]
                    
                    ret = self.run_ffmpeg_with_progress(
                        cmd, f"Normalizando vídeo {idx+1}/{len(self.video_paths)}", dur_segment, accumulated_time, total_duration
                    )
                    
                    if ret != 0:
                        raise Exception(f"Fallo al normalizar {os.path.basename(path)}. Código de salida {ret}")
                        
                    accumulated_time += dur_segment
                
                # 2. Concatenar los archivos temporales normalizados (debería ser instantáneo)
                if self.cancel_requested:
                    raise Exception("Proceso cancelado por el usuario.")
                    
                self.log("🔗 Concatenando fragmentos normalizados...")
                self.set_status("Concatenando...")
                
                concat_list_path = os.path.join(temp_dir, "concat_list.txt")
                with open(concat_list_path, "w", encoding="utf-8") as f:
                    for temp_f in temp_files:
                        escaped_path = temp_f.replace("'", "'\\''")
                        f.write(f"file '{escaped_path}'\n")
                        
                cmd = [
                    self.ffmpeg_path, "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", concat_list_path,
                    "-c", "copy",
                    output_path
                ]
                
                # Ejecutar concat final
                self.current_process = subprocess.Popen(
                    cmd, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.PIPE, 
                    text=True,
                    encoding='utf-8',
                    errors='ignore',
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )
                stdout, stderr = self.current_process.communicate()
                if self.current_process.returncode != 0:
                    self.log(f"Error en concatenación:\n{stderr}")
                    raise Exception("Fallo en el paso de concatenación final.")
            
            # Operación completada con éxito
            self.set_progress(100)
            self.log(f"\n✅ ¡Éxito! Vídeo final guardado en:\n{output_path}")
            self.set_status("¡Proceso completado con éxito!", COLOR_ACCENT)
            messagebox.showinfo("Éxito", f"Los vídeos se han unido correctamente.\n\nGuardado en:\n{output_path}")
            
        except Exception as e:
            # Manejo de error o cancelación
            if self.cancel_requested:
                self.log("\n❌ Proceso cancelado.")
                self.set_status("Proceso cancelado.", COLOR_DANGER)
                messagebox.showwarning("Cancelado", "El proceso de unión fue cancelado por el usuario.")
            else:
                self.log(f"\n❌ Error: {str(e)}")
                self.set_status("Ocurrió un error en el proceso.", COLOR_DANGER)
                messagebox.showerror("Error de FFmpeg", f"Ocurrió un error al unir los vídeos:\n\n{str(e)}")
                
            # Eliminar archivo de salida incompleto si existe
            if os.path.exists(output_path):
                try:
                    os.remove(output_path)
                except Exception:
                    pass
                    
        finally:
            # Limpieza de archivos temporales
            self.log("🧹 Limpiando archivos temporales...")
            if os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir)
                except Exception as ex:
                    self.log(f"No se pudo eliminar la carpeta temporal: {str(ex)}")
            
            self.set_ui_processing_state(False)
            self.current_process = None


if __name__ == "__main__":
    # Ajustar para pantallas con alto DPI en Windows si está disponible
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
        
    root = tk.Tk()
    app = VideoMergerApp(root)
    root.mainloop()
