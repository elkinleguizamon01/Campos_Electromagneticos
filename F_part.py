import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import math
import numpy as np
from mpl_toolkits.mplot3d import Axes3D

class Carga:
    """Clase para representar una carga eléctrica"""
    def __init__(self, carga, x, y, z):
        self.carga = float(carga)
        self.posicion = [float(x), float(y), float(z)]
        self.fuerza = [0, 0, 0]
    
    def __str__(self):
        return f"{self.carga:.2e} C en ({self.posicion[0]:.2f}, {self.posicion[1]:.2f}, {self.posicion[2]:.2f})"

class CalculadorFuerzas:
    """Calcula fuerzas y campos eléctricos"""
    def __init__(self):
        self.k_e = 8.99e9
        
    def calcular_fuerza(self, q1, q2, r1, r2):
        r = [r2[i] - r1[i] for i in range(3)]
        distancia = math.sqrt(sum(d**2 for d in r))
        if distancia < 1e-10:
            return [0, 0, 0]
        magnitud = self.k_e * q1 * q2 / distancia**2
        return [magnitud * r[i] / distancia for i in range(3)]
    
    def calcular_fuerza_total(self, cargas, indice):
        fuerza_total = [0, 0, 0]
        q1 = cargas[indice].carga
        r1 = cargas[indice].posicion
        
        for i, carga in enumerate(cargas):
            if i != indice:
                q2 = carga.carga
                r2 = carga.posicion
                fuerza = self.calcular_fuerza(q1, q2, r1, r2)
                fuerza_total = [fuerza_total[j] + fuerza[j] for j in range(3)]
        
        cargas[indice].fuerza = fuerza_total
        return fuerza_total
    
    def calcular_campo_electrico(self, cargas, punto):
        campo = [0, 0, 0]
        for carga in cargas:
            r = [punto[i] - carga.posicion[i] for i in range(3)]
            distancia = math.sqrt(sum(d**2 for d in r))
            if distancia < 1e-10:
                continue
            magnitud = self.k_e * carga.carga / distancia**2
            campo = [campo[i] + magnitud * r[i] / distancia for i in range(3)]
        return campo

class SimuladorCargasGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulador Electrostático - Fuerzas y Campo Eléctrico")
        self.root.geometry("1600x950")
        self.root.configure(bg='#1a1a2e')
        
        # Variables
        self.cargas = []
        self.calculador = CalculadorFuerzas()
        
        # Variables de control de visualización
        self.mostrar_fuerzas = tk.BooleanVar(value=True)
        self.mostrar_campo = tk.BooleanVar(value=True)
        self.mostrar_etiquetas = tk.BooleanVar(value=True)
        self.escala_fuerzas = tk.DoubleVar(value=0.5)
        self.escala_campo = tk.DoubleVar(value=0.3)
        
        # Variables de entrada
        self.carga_entrada = tk.StringVar(value="1e-6")
        self.pos_x_entrada = tk.StringVar(value="0")
        self.pos_y_entrada = tk.StringVar(value="0")
        self.pos_z_entrada = tk.StringVar(value="0")
        
        # Crear interfaz
        self.crear_widgets()
        
        # Crear figura para gráficas
        self.fig = Figure(figsize=(12, 8), facecolor='#1a1a2e')
        self.fig.subplots_adjust(hspace=0.3, wspace=0.3)
        
        # Gráfica principal 3D
        self.ax1 = self.fig.add_subplot(121, projection='3d')
        self.ax1.set_facecolor('#1a1a2e')
        self.ax1.set_title('Visualización 3D - Cargas, Fuerzas y Campo', 
                          fontsize=12, fontweight='bold', color='white')
        self.ax1.set_xlabel('X (m)', color='white')
        self.ax1.set_ylabel('Y (m)', color='white')
        self.ax1.set_zlabel('Z (m)', color='white')
        self.ax1.tick_params(colors='white')
        
        # Gráfica de fuerzas (barras)
        self.ax2 = self.fig.add_subplot(222)
        self.ax2.set_facecolor('#1a1a2e')
        self.ax2.set_title('Magnitud de Fuerzas sobre cada carga', 
                          fontsize=11, fontweight='bold', color='white')
        self.ax2.set_xlabel('Carga #', color='white')
        self.ax2.set_ylabel('|F| (N)', color='white')
        self.ax2.tick_params(colors='white')
        self.ax2.grid(True, alpha=0.2)
        
        # Gráfica de energía potencial
        self.ax3 = self.fig.add_subplot(224)
        self.ax3.set_facecolor('#1a1a2e')
        self.ax3.set_title('Energía Potencial del Sistema', 
                          fontsize=11, fontweight='bold', color='white')
        self.ax3.set_xlabel('Carga #', color='white')
        self.ax3.set_ylabel('Energía (J)', color='white')
        self.ax3.tick_params(colors='white')
        self.ax3.grid(True, alpha=0.2)
        
        # Canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.panel_graficas)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Cargar ejemplo inicial
        self.cargar_ejemplo_inicial()
        
    def cargar_ejemplo_inicial(self):
        """Carga un ejemplo para mostrar"""
        ejemplo = [
            (3e-6, 0, 0, 0),
            (-2e-6, 2, 0, 0),
            (1e-6, 0, 2, 0),
            (-1e-6, 0, 0, 2)
        ]
        
        for carga, x, y, z in ejemplo:
            nueva_carga = Carga(carga, x, y, z)
            self.cargas.append(nueva_carga)
            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")
        
        self.calcular_todas_fuerzas()
        self.actualizar_grafica()
        self.actualizar_info()
        
    def crear_widgets(self):
        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Panel izquierdo
        panel_control = ttk.LabelFrame(main_frame, text="CONTROLES", padding=10)
        panel_control.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10), ipadx=5)
        
        # ===== SECCIÓN 1: AGREGAR CARGAS =====
        frame1 = ttk.LabelFrame(panel_control, text="Agregar Carga", padding=10)
        frame1.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(frame1, text="Carga (C):").grid(row=0, column=0, sticky='w', pady=2)
        ttk.Entry(frame1, textvariable=self.carga_entrada, width=12).grid(row=0, column=1, pady=2)
        
        ttk.Label(frame1, text="X (m):").grid(row=1, column=0, sticky='w', pady=2)
        ttk.Entry(frame1, textvariable=self.pos_x_entrada, width=12).grid(row=1, column=1, pady=2)
        
        ttk.Label(frame1, text="Y (m):").grid(row=2, column=0, sticky='w', pady=2)
        ttk.Entry(frame1, textvariable=self.pos_y_entrada, width=12).grid(row=2, column=1, pady=2)
        
        ttk.Label(frame1, text="Z (m):").grid(row=3, column=0, sticky='w', pady=2)
        ttk.Entry(frame1, textvariable=self.pos_z_entrada, width=12).grid(row=3, column=1, pady=2)
        
        ttk.Button(frame1, text="➕ Agregar Carga", 
                  command=self.agregar_carga).grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Label(frame1, text="Ejemplo: 3e-6  1 2 3", 
                 font=('Arial', 8), foreground='gray').grid(row=5, column=0, columnspan=2)
        
        # ===== SECCIÓN 2: CARGAR ARCHIVO =====
        frame2 = ttk.LabelFrame(panel_control, text="Cargar desde Archivo", padding=10)
        frame2.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(frame2, text="📂 Cargar Archivo", 
                  command=self.cargar_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(frame2, text="📝 Ingresar Múltiple", 
                  command=self.ingresar_multiple).pack(fill=tk.X, pady=2)
        
        # ===== SECCIÓN 3: BOTONES DE VISUALIZACIÓN =====
        frame3 = ttk.LabelFrame(panel_control, text="Visualización", padding=10)
        frame3.pack(fill=tk.X, pady=(0, 10))
        
        # Botones para activar/desactivar
        btn_frame = ttk.Frame(frame3)
        btn_frame.pack(fill=tk.X, pady=2)
        
        ttk.Button(btn_frame, text="🟢 Fuerzas", 
                  command=self.toggle_fuerzas).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_frame, text="🟠 Campo", 
                  command=self.toggle_campo).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        
        btn_frame2 = ttk.Frame(frame3)
        btn_frame2.pack(fill=tk.X, pady=2)
        
        ttk.Button(btn_frame2, text="🏷️ Etiquetas", 
                  command=self.toggle_etiquetas).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_frame2, text="🔄 Resetear Vista", 
                  command=self.resetear_vista).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        
        # ===== SECCIÓN 4: ESCALA DE VECTORES =====
        frame4 = ttk.LabelFrame(panel_control, text="Escala de Vectores", padding=10)
        frame4.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(frame4, text="Fuerzas:").pack(anchor='w')
        escala_f = ttk.Scale(frame4, from_=0.1, to=2.0, orient='horizontal',
                            variable=self.escala_fuerzas, command=self.actualizar_grafica)
        escala_f.pack(fill=tk.X, pady=2)
        ttk.Label(frame4, textvariable=self.escala_fuerzas).pack()
        
        ttk.Label(frame4, text="Campo:").pack(anchor='w', pady=(5,0))
        escala_c = ttk.Scale(frame4, from_=0.1, to=2.0, orient='horizontal',
                            variable=self.escala_campo, command=self.actualizar_grafica)
        escala_c.pack(fill=tk.X, pady=2)
        ttk.Label(frame4, textvariable=self.escala_campo).pack()
        
        # ===== SECCIÓN 5: LISTA DE CARGAS =====
        frame5 = ttk.LabelFrame(panel_control, text="Lista de Cargas", padding=10)
        frame5.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        scroll_frame = ttk.Frame(frame5)
        scroll_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(scroll_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.lista_cargas = tk.Listbox(scroll_frame, height=5, yscrollcommand=scrollbar.set,
                                      font=('Courier', 8), bg='#2d2d44', fg='white')
        self.lista_cargas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.lista_cargas.yview)
        
        btn_frame3 = ttk.Frame(frame5)
        btn_frame3.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame3, text="🗑️ Eliminar", 
                  command=self.eliminar_carga).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_frame3, text="🧹 Limpiar", 
                  command=self.limpiar_todo).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        
        # ===== SECCIÓN 6: ACCIONES =====
        frame6 = ttk.LabelFrame(panel_control, text="Acciones", padding=10)
        frame6.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(frame6, text="🔍 Calcular Fuerzas", 
                  command=self.calcular_fuerzas).pack(fill=tk.X, pady=2)
        ttk.Button(frame6, text="📊 Calcular Campo en Punto", 
                  command=self.calcular_campo).pack(fill=tk.X, pady=2)
        
        # ===== SECCIÓN 7: INFORMACIÓN =====
        frame7 = ttk.LabelFrame(panel_control, text="Información", padding=10)
        frame7.pack(fill=tk.X, pady=(0, 10))
        
        self.info_text = tk.Text(frame7, height=5, width=28, 
                                bg='#2d2d44', fg='white', font=('Courier', 8))
        self.info_text.pack(fill=tk.BOTH, expand=True)
        
        scroll2 = ttk.Scrollbar(frame7, orient='vertical', command=self.info_text.yview)
        scroll2.pack(side=tk.RIGHT, fill=tk.Y)
        self.info_text.configure(yscrollcommand=scroll2.set)
        
        # ===== SECCIÓN 8: LEYENDA =====
        frame8 = ttk.LabelFrame(panel_control, text="Leyenda", padding=10)
        frame8.pack(fill=tk.X, pady=(0, 10))
        
        leyenda = """🔵 Carga positiva
🔴 Carga negativa
🟢 Vector de fuerza
🟠 Vector de campo"""
        ttk.Label(frame8, text=leyenda, font=('Arial', 9)).pack(anchor='w')
        
        # Panel derecho - Gráficas
        self.panel_graficas = ttk.Frame(main_frame)
        self.panel_graficas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
    
    def toggle_fuerzas(self):
        """Activa/Desactiva la visualización de fuerzas"""
        self.mostrar_fuerzas.set(not self.mostrar_fuerzas.get())
        self.actualizar_grafica()
    
    def toggle_campo(self):
        """Activa/Desactiva la visualización del campo"""
        self.mostrar_campo.set(not self.mostrar_campo.get())
        self.actualizar_grafica()
    
    def toggle_etiquetas(self):
        """Activa/Desactiva las etiquetas"""
        self.mostrar_etiquetas.set(not self.mostrar_etiquetas.get())
        self.actualizar_grafica()
    
    def resetear_vista(self):
        """Resetea la vista 3D"""
        self.ax1.view_init(elev=30, azim=45)
        self.canvas.draw()
    
    def agregar_carga(self):
        try:
            carga = float(self.carga_entrada.get())
            x = float(self.pos_x_entrada.get())
            y = float(self.pos_y_entrada.get())
            z = float(self.pos_z_entrada.get())
            
            nueva_carga = Carga(carga, x, y, z)
            self.cargas.append(nueva_carga)
            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")
            
            self.calcular_todas_fuerzas()
            self.actualizar_grafica()
            self.actualizar_info()
            
            self.pos_x_entrada.set("0")
            self.pos_y_entrada.set("0")
            self.pos_z_entrada.set("0")
            
        except ValueError:
            messagebox.showerror("Error", "Ingresa valores numéricos válidos")
    
    def cargar_archivo(self):
        archivo = filedialog.askopenfilename(
            title="Seleccionar archivo de cargas",
            filetypes=[("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")]
        )
        
        if not archivo:
            return
        
        try:
            with open(archivo, 'r') as f:
                lineas = f.readlines()
            
            for linea in lineas:
                linea = linea.strip()
                if linea and not linea.startswith('#'):
                    partes = linea.split()
                    if len(partes) >= 4:
                        carga = float(partes[0])
                        x = float(partes[1])
                        y = float(partes[2])
                        z = float(partes[3])
                        
                        nueva_carga = Carga(carga, x, y, z)
                        self.cargas.append(nueva_carga)
                        self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")
            
            self.calcular_todas_fuerzas()
            self.actualizar_grafica()
            self.actualizar_info()
            messagebox.showinfo("Éxito", "Cargas cargadas correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar archivo: {e}")
    
    def ingresar_multiple(self):
        ventana = tk.Toplevel(self.root)
        ventana.title("Ingresar Múltiples Cargas")
        ventana.geometry("500x450")
        ventana.configure(bg='#1a1a2e')
        
        ttk.Label(ventana, text="Ingresa las cargas (formato: carga x y z)", 
                 font=('Arial', 10)).pack(pady=10)
        ttk.Label(ventana, text="Cada carga en una línea", 
                 font=('Arial', 9), foreground='gray').pack()
        
        text_frame = ttk.Frame(ventana)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll = ttk.Scrollbar(text_frame)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        texto = tk.Text(text_frame, yscrollcommand=scroll.set, 
                       font=('Courier', 10), bg='#2d2d44', fg='white', height=15)
        texto.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=texto.yview)
        
        ejemplo = """# Ejemplo de cargas
3e-6 0 0 0
-2e-6 2 0 0
1e-6 0 2 0
-1e-6 0 0 2"""
        texto.insert('1.0', ejemplo)
        
        def procesar():
            contenido = texto.get('1.0', tk.END)
            lineas = contenido.strip().split('\n')
            
            for linea in lineas:
                linea = linea.strip()
                if linea and not linea.startswith('#'):
                    partes = linea.split()
                    if len(partes) >= 4:
                        try:
                            carga = float(partes[0])
                            x = float(partes[1])
                            y = float(partes[2])
                            z = float(partes[3])
                            
                            nueva_carga = Carga(carga, x, y, z)
                            self.cargas.append(nueva_carga)
                            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")
                        except:
                            pass
            
            self.calcular_todas_fuerzas()
            self.actualizar_grafica()
            self.actualizar_info()
            ventana.destroy()
            messagebox.showinfo("Éxito", "Cargas agregadas correctamente")
        
        ttk.Button(ventana, text="Agregar Cargas", command=procesar).pack(pady=10)
    
    def eliminar_carga(self):
        seleccion = self.lista_cargas.curselection()
        if seleccion:
            indice = seleccion[0]
            self.lista_cargas.delete(indice)
            del self.cargas[indice]
            self.calcular_todas_fuerzas()
            self.actualizar_grafica()
            self.actualizar_info()
    
    def limpiar_todo(self):
        if messagebox.askyesno("Confirmar", "¿Eliminar todas las cargas?"):
            self.cargas.clear()
            self.lista_cargas.delete(0, tk.END)
            self.actualizar_grafica()
            self.actualizar_info()
    
    def calcular_todas_fuerzas(self):
        for i in range(len(self.cargas)):
            self.calculador.calcular_fuerza_total(self.cargas, i)
    
    def calcular_fuerzas(self):
        if len(self.cargas) < 2:
            messagebox.showwarning("Advertencia", "Se necesitan al menos 2 cargas")
            return
        
        self.calcular_todas_fuerzas()
        
        info = "=== FUERZAS ENTRE CARGAS ===\n\n"
        for i, carga in enumerate(self.cargas):
            fuerza = carga.fuerza
            magnitud = math.sqrt(sum(f**2 for f in fuerza))
            info += f"Carga {i+1} ({carga.carga:.2e} C):\n"
            if magnitud < 1e-10:
                info += "  Fuerza neta ≈ 0 N\n"
            else:
                info += f"  F = ({fuerza[0]:.3e}, {fuerza[1]:.3e}, {fuerza[2]:.3e}) N\n"
                info += f"  |F| = {magnitud:.3e} N\n"
            info += "\n"
        
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)
        self.actualizar_grafica()
    
    def calcular_campo(self):
        if not self.cargas:
            messagebox.showwarning("Advertencia", "No hay cargas para calcular el campo")
            return
        
        ventana = tk.Toplevel(self.root)
        ventana.title("Calcular Campo Eléctrico")
        ventana.geometry("350x280")
        ventana.configure(bg='#1a1a2e')
        
        ttk.Label(ventana, text="Calcular campo en un punto", 
                 font=('Arial', 10)).pack(pady=10)
        
        frame = ttk.Frame(ventana)
        frame.pack(pady=10)
        
        ttk.Label(frame, text="X:").grid(row=0, column=0, padx=5)
        x_var = tk.StringVar(value="0")
        ttk.Entry(frame, textvariable=x_var, width=10).grid(row=0, column=1)
        
        ttk.Label(frame, text="Y:").grid(row=1, column=0, padx=5)
        y_var = tk.StringVar(value="0")
        ttk.Entry(frame, textvariable=y_var, width=10).grid(row=1, column=1)
        
        ttk.Label(frame, text="Z:").grid(row=2, column=0, padx=5)
        z_var = tk.StringVar(value="0")
        ttk.Entry(frame, textvariable=z_var, width=10).grid(row=2, column=1)
        
        def calcular():
            try:
                punto = [float(x_var.get()), float(y_var.get()), float(z_var.get())]
                campo = self.calculador.calcular_campo_electrico(self.cargas, punto)
                magnitud = math.sqrt(sum(c**2 for c in campo))
                
                info = f"=== CAMPO ELÉCTRICO ===\n\n"
                info += f"Punto: ({punto[0]:.2f}, {punto[1]:.2f}, {punto[2]:.2f}) m\n\n"
                info += f"E = ({campo[0]:.3e}, {campo[1]:.3e}, {campo[2]:.3e}) N/C\n"
                info += f"|E| = {magnitud:.3e} N/C\n"
                
                self.info_text.delete(1.0, tk.END)
                self.info_text.insert(1.0, info)
                ventana.destroy()
                
            except ValueError:
                messagebox.showerror("Error", "Ingresa valores numéricos válidos")
        
        ttk.Button(ventana, text="Calcular", command=calcular).pack(pady=10)
    
    def dibujar_vector(self, ax, origen, vector, color, escala=1.0, label=None, alpha=0.9):
        """Dibuja un vector con flecha en 3D de forma visible"""
        x, y, z = origen
        u, v, w = vector
        
        magnitud = math.sqrt(u**2 + v**2 + w**2)
        if magnitud < 1e-10:
            return
        
        # Escala el vector para que sea visible
        escala_final = escala * 0.3 / (magnitud + 1e-10)
        if magnitud > 1000:
            escala_final = 0.3 / (magnitud + 1e-10)
        
        u_final = u * escala_final
        v_final = v * escala_final
        w_final = w * escala_final
        
        # Dibujar la flecha
        ax.quiver(x, y, z, u_final, v_final, w_final, 
                 color=color, arrow_length_ratio=0.3, 
                 linewidth=3, alpha=alpha, zorder=20)
        
        # Agregar texto con la magnitud si está activado
        if self.mostrar_etiquetas.get() and magnitud > 1e-10:
            ax.text(x + u_final*1.3, y + v_final*1.3, z + w_final*1.3,
                   f'{magnitud:.2e}', fontsize=7, color=color, 
                   bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.8),
                   zorder=25)
    
    def actualizar_grafica(self, *args):
        """Actualiza todas las gráficas con vectores visibles"""
        # Limpiar gráficas
        self.ax1.clear()
        self.ax2.clear()
        self.ax3.clear()
        
        # Configurar fondo oscuro
        self.ax1.set_facecolor('#1a1a2e')
        self.ax2.set_facecolor('#1a1a2e')
        self.ax3.set_facecolor('#1a1a2e')
        
        if not self.cargas:
            self.ax1.set_title('Visualización 3D', fontsize=12, fontweight='bold', color='white')
            self.ax1.set_xlabel('X (m)', color='white')
            self.ax1.set_ylabel('Y (m)', color='white')
            self.ax1.set_zlabel('Z (m)', color='white')
            self.ax1.tick_params(colors='white')
            self.ax1.text(0, 0, 0, 'No hay cargas', ha='center', color='white')
            
            self.ax2.set_title('Magnitud de Fuerzas', fontsize=11, fontweight='bold', color='white')
            self.ax2.set_xlabel('Carga #', color='white')
            self.ax2.set_ylabel('|F| (N)', color='white')
            self.ax2.tick_params(colors='white')
            self.ax2.text(0.5, 0.5, 'No hay cargas', ha='center', 
                         transform=self.ax2.transAxes, color='white')
            
            self.ax3.set_title('Energía Potencial', fontsize=11, fontweight='bold', color='white')
            self.ax3.set_xlabel('Carga #', color='white')
            self.ax3.set_ylabel('Energía (J)', color='white')
            self.ax3.tick_params(colors='white')
            self.ax3.text(0.5, 0.5, 'No hay cargas', ha='center', 
                         transform=self.ax3.transAxes, color='white')
            
            self.canvas.draw()
            return
        
        # Extraer datos
        x = [c.posicion[0] for c in self.cargas]
        y = [c.posicion[1] for c in self.cargas]
        z = [c.posicion[2] for c in self.cargas]
        cargas = [c.carga for c in self.cargas]
        
        # Colores según signo
        colores = ['#ff4444' if c < 0 else '#4444ff' for c in cargas]
        tamaños = [abs(c) * 300 + 200 for c in cargas]
        
        # ===== GRÁFICA 3D =====
        
        # Dibujar cargas
        self.ax1.scatter(x, y, z, c=colores, s=tamaños, alpha=0.9, 
                        edgecolors='white', linewidth=2, zorder=10)
        
        # Etiquetas de cargas
        for i, carga in enumerate(cargas):
            if self.mostrar_etiquetas.get():
                self.ax1.text(x[i], y[i], z[i], f'{carga:.2e}', fontsize=9, 
                             color='white', 
                             bbox=dict(boxstyle='round,pad=0.3', facecolor='#2d2d44', alpha=0.9),
                             zorder=11)
        
        # ===== VECTORES DE FUERZA (verdes) =====
        if self.mostrar_fuerzas.get() and len(self.cargas) >= 2:
            self.calcular_todas_fuerzas()
            
            for i, carga in enumerate(self.cargas):
                fuerza = carga.fuerza
                magnitud = math.sqrt(sum(f**2 for f in fuerza))
                
                if magnitud > 1e-10:
                    self.dibujar_vector(
                        self.ax1, 
                        [x[i], y[i], z[i]], 
                        fuerza, 
                        color='#00ff44',
                        escala=self.escala_fuerzas.get(),
                        alpha=0.9
                    )
        
        # ===== CAMPO ELÉCTRICO (naranja) =====
        if self.mostrar_campo.get() and len(self.cargas) >= 1:
            # Crear puntos alrededor de las cargas
            puntos_campo = []
            for xi in np.linspace(-4, 4, 8):
                for yi in np.linspace(-4, 4, 8):
                    punto = [xi, yi, 0]
                    # Verificar que no esté sobre una carga
                    cerca = False
                    for carga in self.cargas:
                        r = [punto[i] - carga.posicion[i] for i in range(3)]
                        if math.sqrt(sum(d**2 for d in r)) < 0.3:
                            cerca = True
                            break
                    if not cerca:
                        puntos_campo.append(punto)
            
            for punto in puntos_campo:
                campo = self.calculador.calcular_campo_electrico(self.cargas, punto)
                magnitud = math.sqrt(sum(c**2 for c in campo))
                
                if magnitud > 1e-10:
                    self.dibujar_vector(
                        self.ax1,
                        punto,
                        campo,
                        color='#ff8800',
                        escala=self.escala_campo.get(),
                        alpha=0.6
                    )
        
        # Configurar gráfica 3D
        self.ax1.set_title('Cargas, Fuerzas (verde) y Campo (naranja)', 
                          fontsize=12, fontweight='bold', color='white')
        self.ax1.set_xlabel('X (m)', color='white')
        self.ax1.set_ylabel('Y (m)', color='white')
        self.ax1.set_zlabel('Z (m)', color='white')
        self.ax1.tick_params(colors='white')
        
        # Ajustar límites
        if self.cargas:
            margen = 2.5
            x_min = min(c.posicion[0] for c in self.cargas) - margen
            x_max = max(c.posicion[0] for c in self.cargas) + margen
            y_min = min(c.posicion[1] for c in self.cargas) - margen
            y_max = max(c.posicion[1] for c in self.cargas) + margen
            z_min = min(c.posicion[2] for c in self.cargas) - margen
            z_max = max(c.posicion[2] for c in self.cargas) + margen
            
            self.ax1.set_xlim([x_min, x_max])
            self.ax1.set_ylim([y_min, y_max])
            self.ax1.set_zlim([z_min, z_max])
        
        # ===== GRÁFICA 2: Magnitud de fuerzas =====
        self.calcular_todas_fuerzas()
        magnitudes = [math.sqrt(sum(f**2 for f in c.fuerza)) for c in self.cargas]
        
        indices = list(range(1, len(self.cargas) + 1))
        bars = self.ax2.bar(indices, magnitudes, color='#00ff44', alpha=0.7)
        
        for i, bar in enumerate(bars):
            height = bar.get_height()
            if height > 0:
                self.ax2.text(bar.get_x() + bar.get_width()/2., height,
                             f'{height:.2e}', ha='center', va='bottom', 
                             fontsize=8, color='white')
        
        self.ax2.set_title('Magnitud de Fuerzas sobre cada carga', 
                          fontsize=11, fontweight='bold', color='white')
        self.ax2.set_xlabel('Carga #', color='white')
        self.ax2.set_ylabel('|F| (N)', color='white')
        self.ax2.tick_params(colors='white')
        self.ax2.grid(True, alpha=0.2, color='white')
        
        # ===== GRÁFICA 3: Energía potencial =====
        energias = []
        for i in range(len(self.cargas)):
            e_total = 0
            q1 = self.cargas[i].carga
            r1 = self.cargas[i].posicion
            for j in range(len(self.cargas)):
                if i != j:
                    q2 = self.cargas[j].carga
                    r2 = self.cargas[j].posicion
                    r = math.sqrt(sum((r2[k] - r1[k])**2 for k in range(3)))
                    if r > 1e-10:
                        e_total += self.calculador.k_e * q1 * q2 / r
            energias.append(e_total)
        
        colores_energia = ['#00ff44' if e > 0 else '#ff4444' for e in energias]
        bars_e = self.ax3.bar(indices, energias, color=colores_energia, alpha=0.7)
        
        for i, bar in enumerate(bars_e):
            height = bar.get_height()
            self.ax3.text(bar.get_x() + bar.get_width()/2., height,
                         f'{height:.2e}', ha='center', 
                         va='bottom' if height > 0 else 'top', 
                         fontsize=8, color='white')
        
        self.ax3.set_title('Energía Potencial del Sistema', 
                          fontsize=11, fontweight='bold', color='white')
        self.ax3.set_xlabel('Carga #', color='white')
        self.ax3.set_ylabel('Energía (J)', color='white')
        self.ax3.tick_params(colors='white')
        self.ax3.grid(True, alpha=0.2, color='white')
        
        self.fig.tight_layout()
        self.canvas.draw()
    
    def actualizar_info(self):
        info = f"Total de cargas: {len(self.cargas)}\n\n"
        
        if self.cargas:
            cargas_pos = sum(1 for c in self.cargas if c.carga > 0)
            cargas_neg = sum(1 for c in self.cargas if c.carga < 0)
            info += f"Positivas: {cargas_pos}\n"
            info += f"Negativas: {cargas_neg}\n\n"
            
            carga_total = sum(c.carga for c in self.cargas)
            info += f"Carga total: {carga_total:.2e} C\n"
            
            if len(self.cargas) > 0:
                x_prom = sum(c.posicion[0] for c in self.cargas) / len(self.cargas)
                y_prom = sum(c.posicion[1] for c in self.cargas) / len(self.cargas)
                z_prom = sum(c.posicion[2] for c in self.cargas) / len(self.cargas)
                info += f"Centro: ({x_prom:.2f}, {y_prom:.2f}, {z_prom:.2f}) m"
        
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)

def main():
    root = tk.Tk()
    app = SimuladorCargasGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
