import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import math
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import time
import random

class Carga:
    """Clase para representar una carga eléctrica"""
    def __init__(self, carga, x, y, z):
        self.carga = float(carga)
        self.posicion = [float(x), float(y), float(z)]
        self.fuerza = [0, 0, 0]

    def __str__(self):
        return f"{self.carga:.2e} C en ({self.posicion[0]:.2f}, {self.posicion[1]:.2f}, {self.posicion[2]:.2f})"

class ParticulaPrueba:
    """Punto de medición (partícula de prueba).

    Se usa para medir el campo eléctrico E en un punto arbitrario del espacio
    (por defecto el origen) sin alterar las cargas fuente. Opcionalmente se le
    puede asignar una carga para que también calcule la fuerza F = q*E que
    sentiría una partícula real colocada allí.
    """
    def __init__(self, x=0.0, y=0.0, z=0.0, carga=None):
        self.posicion = [float(x), float(y), float(z)]
        self.carga = carga  # None => solo mide campo; float => también mide fuerza
        self.campo = [0.0, 0.0, 0.0]
        self.fuerza = [0.0, 0.0, 0.0]

    def tiene_carga(self):
        return self.carga is not None

    def __str__(self):
        base = f"Punto de medición en ({self.posicion[0]:.2f}, {self.posicion[1]:.2f}, {self.posicion[2]:.2f})"
        if self.tiene_carga():
            base += f" con carga {self.carga:.2e} C"
        return base

class CalculadorFuerzas:
    """Calcula fuerzas y campos eléctricos optimizado"""
    def __init__(self):
        self.k_e = 8.99e9
        self.cache_campo = {}
        self.cache_fuerza = {}

    def calcular_fuerza(self, q1, q2, r1, r2):
        """Fuerza sobre la carga q1 (ubicada en r1) debida a la carga q2 (ubicada en r2).

        F = k*q1*q2 * (r1 - r2) / |r1 - r2|^3

        Con esta convención, si q1*q2 > 0 (mismo signo) el vector apunta en la
        dirección r1-r2, es decir, alejando a q1 de q2 (repulsión), y si
        q1*q2 < 0 apunta hacia q2 (atracción). La versión anterior usaba
        r2-r1, lo que invertía el signo de toda fuerza calculada.
        """
        key = (q1, q2, tuple(r1), tuple(r2))
        if key in self.cache_fuerza:
            return self.cache_fuerza[key]

        r = [r1[i] - r2[i] for i in range(3)]
        distancia = math.sqrt(sum(d**2 for d in r))
        if distancia < 1e-10:
            return [0, 0, 0]
        magnitud = self.k_e * q1 * q2 / distancia**2
        resultado = [magnitud * r[i] / distancia for i in range(3)]
        self.cache_fuerza[key] = resultado
        return resultado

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
        key = (tuple(c.carga for c in cargas),
               tuple(tuple(c.posicion) for c in cargas),
               tuple(punto))

        if key in self.cache_campo:
            return self.cache_campo[key]

        campo = [0, 0, 0]
        for carga in cargas:
            r = [punto[i] - carga.posicion[i] for i in range(3)]
            distancia = math.sqrt(sum(d**2 for d in r))
            if distancia < 1e-10:
                continue
            magnitud = self.k_e * carga.carga / distancia**2
            campo = [campo[i] + magnitud * r[i] / distancia for i in range(3)]

        self.cache_campo[key] = campo
        return campo

    def limpiar_cache(self):
        self.cache_campo.clear()
        self.cache_fuerza.clear()

    def calcular_linea_campo(self, cargas, punto_inicial, carga_origen, n_pasos=80, paso=0.06):
        """Traza una línea de flujo del campo eléctrico partiendo de 'carga_origen'."""
        puntos = [punto_inicial.copy()]
        punto_actual = punto_inicial.copy()
        direccion = 1.0 if carga_origen.carga >= 0 else -1.0

        for _ in range(n_pasos):
            campo = self.calcular_campo_electrico(cargas, punto_actual)
            magnitud = math.sqrt(sum(c**2 for c in campo))

            if magnitud < 1e-10:
                break

            paso_vector = [direccion * campo[i] / magnitud * paso for i in range(3)]
            punto_actual = [punto_actual[i] + paso_vector[i] for i in range(3)]

            cerca = False
            for carga in cargas:
                if carga is not carga_origen:
                    r = [punto_actual[i] - carga.posicion[i] for i in range(3)]
                    distancia = math.sqrt(sum(d**2 for d in r))
                    if distancia < 0.2:
                        cerca = True
                        break

            if cerca:
                puntos.append(punto_actual.copy())
                break

            puntos.append(punto_actual.copy())

        return puntos

class SimuladorCargasGUI:
    # Parámetros de trazado de líneas de flujo por nivel de calidad:
    PARAMETROS_CALIDAD = {
        "Baja":  (6,  50, 0.08),
        "Media": (10, 70, 0.06),
        "Alta":  (14, 90, 0.045),
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Simulador Electrostático 3D - Líneas de Flujo")
        self.root.geometry("1600x950")
        self.root.configure(bg='#1a1a2e')

        # Variables
        self.cargas = []
        self.calculador = CalculadorFuerzas()
        self.lineas_flujo = []
        self.carga_seleccionada = None
        self.frame_count = 0
        self._autoescalar_vista = True

        # Variables de control de visualización
        self.mostrar_fuerzas = tk.BooleanVar(value=False)
        self.mostrar_campo = tk.BooleanVar(value=False)
        self.mostrar_etiquetas = tk.BooleanVar(value=True)
        self.mostrar_lineas_flujo = tk.BooleanVar(value=True)
        self.animacion_activa = tk.BooleanVar(value=True)
        self.escala_fuerzas = tk.DoubleVar(value=0.5)
        self.escala_campo = tk.DoubleVar(value=0.3)
        self.velocidad_animacion = tk.DoubleVar(value=1.0)
        self.num_lineas = tk.IntVar(value=10)
        self.calidad_grafica = tk.StringVar(value="Alta")
        self.densidad_campo = tk.IntVar(value=4)  # Nueva variable para densidad del campo

        # Variables de entrada
        self.carga_entrada = tk.StringVar(value="1e-6")
        self.pos_x_entrada = tk.StringVar(value="0")
        self.pos_y_entrada = tk.StringVar(value="0")
        self.pos_z_entrada = tk.StringVar(value="0")

        # Punto de medición / partícula de prueba (por defecto en el origen, sin carga)
        self.particula_prueba = ParticulaPrueba(0.0, 0.0, 0.0, carga=None)
        self.mostrar_particula = tk.BooleanVar(value=True)
        self.particula_asignar_carga = tk.BooleanVar(value=False)
        self.particula_x_entrada = tk.StringVar(value="0")
        self.particula_y_entrada = tk.StringVar(value="0")
        self.particula_z_entrada = tk.StringVar(value="0")
        self.particula_carga_entrada = tk.StringVar(value="1e-9")

        # Fuerza entre un par específico de cargas (para resaltar en la gráfica)
        self.fuerza_par_info = None  # (posA, fuerza_sobre_A, posB, fuerza_sobre_B)

        # Crear interfaz
        self.crear_widgets()

        # Crear figura para gráfica 3D
        self.fig = Figure(figsize=(14, 9), facecolor='#1a1a2e', dpi=80)

        self.ax1 = self.fig.add_subplot(111, projection='3d')
        self.ax1.set_facecolor('#1a1a2e')
        self.ax1.set_title('Visualización 3D - Líneas de Flujo del Campo Eléctrico',
                          fontsize=14, fontweight='bold', color='white', pad=20)
        self.ax1.set_xlabel('X (m)', color='white', fontsize=11)
        self.ax1.set_ylabel('Y (m)', color='white', fontsize=11)
        self.ax1.set_zlabel('Z (m)', color='white', fontsize=11)
        self.ax1.tick_params(colors='white', labelsize=10)

        # Canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.panel_graficas)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Conectar eventos de mouse
        self.canvas.mpl_connect('scroll_event', self.on_scroll)

        # Cargar ejemplo inicial
        self.cargar_ejemplo_inicial()
        self.resetear_vista()

        # Iniciar animación
        self.animar()

    def cargar_ejemplo_inicial(self):
        ejemplo = [
            (3e-6, 0, 0, 0),
            (-2e-6, 3, 0, 0),
            (1e-6, 0, 3, 0),
            (-1e-6, 0, 0, 3)  # Carga adicional en 3D
        ]

        for carga, x, y, z in ejemplo:
            nueva_carga = Carga(carga, x, y, z)
            self.cargas.append(nueva_carga)
            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")

        self.calcular_todas_fuerzas()
        self.actualizar_lista_selector()
        self.generar_lineas_flujo()
        self.actualizar_particula_prueba()
        self.actualizar_grafica()
        self.actualizar_info()

    def actualizar_lista_selector(self, seleccionar_ultima=False):
        self.selector_carga['values'] = [f"Carga {i+1}: {c.carga:.2e} C" for i, c in enumerate(self.cargas)]
        if self.cargas:
            indice = len(self.cargas) - 1 if seleccionar_ultima else 0
            self.selector_carga.current(indice)
            self.carga_seleccionada = self.cargas[indice]
        else:
            self.selector_carga.set('')
            self.carga_seleccionada = None

        self.actualizar_selectores_par()

    def actualizar_selectores_par(self):
        etiquetas = [f"Carga {i+1}: {c.carga:.2e} C" for i, c in enumerate(self.cargas)]
        self.selector_carga_par_a['values'] = etiquetas
        self.selector_carga_par_b['values'] = etiquetas

        if len(self.cargas) >= 2:
            self.selector_carga_par_a.current(0)
            self.selector_carga_par_b.current(1)
        elif len(self.cargas) == 1:
            self.selector_carga_par_a.current(0)
            self.selector_carga_par_b.set('')
        else:
            self.selector_carga_par_a.set('')
            self.selector_carga_par_b.set('')

        self.fuerza_par_info = None

    def on_scroll(self, event):
        if event.inaxes == self.ax1:
            xlim = self.ax1.get_xlim()
            ylim = self.ax1.get_ylim()
            zlim = self.ax1.get_zlim()

            x_center = (xlim[0] + xlim[1]) / 2
            y_center = (ylim[0] + ylim[1]) / 2
            z_center = (zlim[0] + zlim[1]) / 2

            if event.button == 'up':
                factor = 0.9
            else:
                factor = 1.1

            x_range = (xlim[1] - xlim[0]) * factor / 2
            y_range = (ylim[1] - ylim[0]) * factor / 2
            z_range = (zlim[1] - zlim[0]) * factor / 2

            self.ax1.set_xlim([x_center - x_range, x_center + x_range])
            self.ax1.set_ylim([y_center - y_range, y_center + y_range])
            self.ax1.set_zlim([z_center - z_range, z_center + z_range])

            self._autoescalar_vista = False
            self.canvas.draw_idle()

    def crear_widgets(self):
        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Panel izquierdo con scrollbar
        panel_container = ttk.Frame(main_frame)
        panel_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Crear canvas y scrollbar para el panel izquierdo
        canvas_panel = tk.Canvas(panel_container, bg='#1a1a2e', highlightthickness=0)
        scrollbar = ttk.Scrollbar(panel_container, orient="vertical", command=canvas_panel.yview)

        # Frame que contendrá todos los controles (dentro del canvas)
        self.panel_control = ttk.Frame(canvas_panel)
        self.panel_control.bind(
            "<Configure>",
            lambda e: canvas_panel.configure(scrollregion=canvas_panel.bbox("all"))
        )

        # Crear ventana dentro del canvas
        canvas_panel.create_window((0, 0), window=self.panel_control, anchor="nw", width=280)
        canvas_panel.configure(yscrollcommand=scrollbar.set)

        # Empaquetar canvas y scrollbar
        canvas_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Configurar eventos de scroll
        def _on_mousewheel(event):
            if str(event.widget).startswith(str(panel_container)):
                canvas_panel.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas_panel.bind_all("<MouseWheel>", _on_mousewheel)

        # ===== CONTENIDO DEL PANEL =====

        # ===== SECCIÓN 1: AGREGAR CARGAS =====
        frame1 = ttk.LabelFrame(self.panel_control, text="Agregar Carga", padding=10)
        frame1.pack(fill=tk.X, pady=(0, 10), padx=5)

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

        # ===== SECCIÓN 1B: PUNTO DE MEDICIÓN (PARTÍCULA DE PRUEBA) =====
        frame_med = ttk.LabelFrame(self.panel_control, text="Punto de Medición (Partícula de Prueba)", padding=10)
        frame_med.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Label(frame_med, text="X (m):").grid(row=0, column=0, sticky='w', pady=2)
        ttk.Entry(frame_med, textvariable=self.particula_x_entrada, width=12).grid(row=0, column=1, pady=2)

        ttk.Label(frame_med, text="Y (m):").grid(row=1, column=0, sticky='w', pady=2)
        ttk.Entry(frame_med, textvariable=self.particula_y_entrada, width=12).grid(row=1, column=1, pady=2)

        ttk.Label(frame_med, text="Z (m):").grid(row=2, column=0, sticky='w', pady=2)
        ttk.Entry(frame_med, textvariable=self.particula_z_entrada, width=12).grid(row=2, column=1, pady=2)

        ttk.Checkbutton(frame_med, text="Asignar carga a la partícula",
                       variable=self.particula_asignar_carga).grid(row=3, column=0, columnspan=2, sticky='w', pady=(8, 2))

        ttk.Label(frame_med, text="Carga (C):").grid(row=4, column=0, sticky='w', pady=2)
        ttk.Entry(frame_med, textvariable=self.particula_carga_entrada, width=12).grid(row=4, column=1, pady=2)

        btn_med_frame = ttk.Frame(frame_med)
        btn_med_frame.grid(row=5, column=0, columnspan=2, pady=(8, 2), sticky='we')
        ttk.Button(btn_med_frame, text="📍 Origen",
                  command=self.colocar_particula_origen).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_med_frame, text="🎯 Medir aquí",
                  command=self.actualizar_particula_prueba).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        ttk.Checkbutton(frame_med, text="Mostrar en la gráfica 3D",
                       variable=self.mostrar_particula,
                       command=self.actualizar_grafica).grid(row=6, column=0, columnspan=2, sticky='w', pady=(6, 0))

        # ===== SECCIÓN 2: LÍNEAS DE FLUJO =====
        frame2 = ttk.LabelFrame(self.panel_control, text="Líneas de Flujo", padding=10)
        frame2.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Label(frame2, text="Carga origen:").pack(anchor='w')
        self.selector_carga = ttk.Combobox(frame2, state='readonly', width=25)
        self.selector_carga.pack(fill=tk.X, pady=2)
        self.selector_carga.bind('<<ComboboxSelected>>', self.cambio_carga_origen)

        ttk.Label(frame2, text="Número de líneas:").pack(anchor='w', pady=(5,0))
        lineas_scale = ttk.Scale(frame2, from_=4, to=16, orient='horizontal',
                                variable=self.num_lineas, command=self.actualizar_lineas)
        lineas_scale.pack(fill=tk.X, pady=2)
        ttk.Label(frame2, textvariable=self.num_lineas).pack()

        ttk.Button(frame2, text="🔄 Generar Líneas",
                  command=self.generar_lineas_flujo).pack(fill=tk.X, pady=5)

        # ===== SECCIÓN 2B: FUERZA ENTRE CARGAS ESPECÍFICAS =====
        frame_par = ttk.LabelFrame(self.panel_control, text="Fuerza entre Cargas Específicas", padding=10)
        frame_par.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Label(frame_par, text="Carga A:").pack(anchor='w')
        self.selector_carga_par_a = ttk.Combobox(frame_par, state='readonly', width=25)
        self.selector_carga_par_a.pack(fill=tk.X, pady=2)

        ttk.Label(frame_par, text="Carga B:").pack(anchor='w', pady=(4, 0))
        self.selector_carga_par_b = ttk.Combobox(frame_par, state='readonly', width=25)
        self.selector_carga_par_b.pack(fill=tk.X, pady=2)

        ttk.Button(frame_par, text="⚡ Calcular Fuerza A ↔ B",
                  command=self.calcular_fuerza_par).pack(fill=tk.X, pady=5)

        # ===== SECCIÓN 3: ANIMACIÓN =====
        frame3 = ttk.LabelFrame(self.panel_control, text="Animación", padding=10)
        frame3.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Checkbutton(frame3, text="Activar Animación",
                       variable=self.animacion_activa).pack(anchor='w')

        ttk.Label(frame3, text="Velocidad:").pack(anchor='w')
        velocidad_scale = ttk.Scale(frame3, from_=0.1, to=2.0, orient='horizontal',
                                   variable=self.velocidad_animacion)
        velocidad_scale.pack(fill=tk.X, pady=2)
        ttk.Label(frame3, textvariable=self.velocidad_animacion).pack()

        # ===== SECCIÓN 4: CALIDAD =====
        frame4 = ttk.LabelFrame(self.panel_control, text="Calidad", padding=10)
        frame4.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Radiobutton(frame4, text="Alta", variable=self.calidad_grafica,
                       value="Alta", command=self.cambiar_calidad).pack(anchor='w')
        ttk.Radiobutton(frame4, text="Media", variable=self.calidad_grafica,
                       value="Media", command=self.cambiar_calidad).pack(anchor='w')
        ttk.Radiobutton(frame4, text="Baja", variable=self.calidad_grafica,
                       value="Baja", command=self.cambiar_calidad).pack(anchor='w')

        # ===== SECCIÓN 5: VISUALIZACIÓN =====
        frame5 = ttk.LabelFrame(self.panel_control, text="Visualización", padding=10)
        frame5.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Checkbutton(frame5, text="Mostrar Líneas de Flujo",
                       variable=self.mostrar_lineas_flujo,
                       command=self.actualizar_grafica).pack(anchor='w')
        ttk.Checkbutton(frame5, text="Mostrar Fuerzas",
                       variable=self.mostrar_fuerzas,
                       command=self.actualizar_grafica).pack(anchor='w')
        ttk.Checkbutton(frame5, text="Mostrar Campo 3D",
                       variable=self.mostrar_campo,
                       command=self.actualizar_grafica).pack(anchor='w')
        ttk.Checkbutton(frame5, text="Mostrar Etiquetas",
                       variable=self.mostrar_etiquetas,
                       command=self.actualizar_grafica).pack(anchor='w')

        # Control de densidad del campo
        ttk.Label(frame5, text="Densidad campo 3D:").pack(anchor='w', pady=(5,0))
        densidad_scale = ttk.Scale(frame5, from_=2, to=8, orient='horizontal',
                                   variable=self.densidad_campo, command=self.actualizar_grafica)
        densidad_scale.pack(fill=tk.X, pady=2)
        ttk.Label(frame5, textvariable=self.densidad_campo).pack()

        # Botones de vista
        btn_vista_frame = ttk.Frame(frame5)
        btn_vista_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_vista_frame, text="XY", command=lambda: self.cambiar_vista("xy")).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_vista_frame, text="XZ", command=lambda: self.cambiar_vista("xz")).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_vista_frame, text="YZ", command=lambda: self.cambiar_vista("yz")).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_vista_frame, text="3D", command=lambda: self.cambiar_vista("3d")).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        btn_frame = ttk.Frame(frame5)
        btn_frame.pack(fill=tk.X, pady=5)

        ttk.Button(btn_frame, text="🔄 Resetear Vista",
                  command=self.resetear_vista).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        # ===== SECCIÓN 6: ESCALA =====
        frame6 = ttk.LabelFrame(self.panel_control, text="Escala", padding=10)
        frame6.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Label(frame6, text="Fuerzas:").pack(anchor='w')
        escala_f = ttk.Scale(frame6, from_=0.1, to=2.0, orient='horizontal',
                            variable=self.escala_fuerzas, command=self.actualizar_grafica)
        escala_f.pack(fill=tk.X, pady=2)
        ttk.Label(frame6, textvariable=self.escala_fuerzas).pack()

        ttk.Label(frame6, text="Campo:").pack(anchor='w', pady=(5,0))
        escala_c = ttk.Scale(frame6, from_=0.1, to=2.0, orient='horizontal',
                            variable=self.escala_campo, command=self.actualizar_grafica)
        escala_c.pack(fill=tk.X, pady=2)
        ttk.Label(frame6, textvariable=self.escala_campo).pack()

        # ===== SECCIÓN 7: LISTA DE CARGAS =====
        frame7 = ttk.LabelFrame(self.panel_control, text="Lista de Cargas", padding=10)
        frame7.pack(fill=tk.X, pady=(0, 10), padx=5)

        scroll_frame = ttk.Frame(frame7)
        scroll_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar_lista = ttk.Scrollbar(scroll_frame)
        scrollbar_lista.pack(side=tk.RIGHT, fill=tk.Y)

        self.lista_cargas = tk.Listbox(scroll_frame, height=4, yscrollcommand=scrollbar_lista.set,
                                      font=('Courier', 8), bg='#2d2d44', fg='white')
        self.lista_cargas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_lista.config(command=self.lista_cargas.yview)

        btn_frame3 = ttk.Frame(frame7)
        btn_frame3.pack(fill=tk.X, pady=5)

        ttk.Button(btn_frame3, text="🗑️ Eliminar",
                  command=self.eliminar_carga).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)
        ttk.Button(btn_frame3, text="🧹 Limpiar",
                  command=self.limpiar_todo).pack(side=tk.LEFT, padx=2, fill=tk.X, expand=True)

        # ===== SECCIÓN 8: ACCIONES =====
        frame8 = ttk.LabelFrame(self.panel_control, text="Acciones", padding=10)
        frame8.pack(fill=tk.X, pady=(0, 10), padx=5)

        ttk.Button(frame8, text="📂 Cargar Archivo",
                  command=self.cargar_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(frame8, text="🔍 Calcular Fuerzas 3D",
                  command=self.calcular_fuerzas).pack(fill=tk.X, pady=2)
        ttk.Button(frame8, text="📊 Calcular Campo",
                  command=self.calcular_campo).pack(fill=tk.X, pady=2)

        # ===== SECCIÓN 9: INFORMACIÓN =====
        frame9 = ttk.LabelFrame(self.panel_control, text="Información", padding=10)
        frame9.pack(fill=tk.X, pady=(0, 10), padx=5)

        self.info_text = tk.Text(frame9, height=4, width=28,
                                bg='#2d2d44', fg='white', font=('Courier', 8))
        self.info_text.pack(fill=tk.BOTH, expand=True)

        scroll_info = ttk.Scrollbar(frame9, orient='vertical', command=self.info_text.yview)
        scroll_info.pack(side=tk.RIGHT, fill=tk.Y)
        self.info_text.configure(yscrollcommand=scroll_info.set)

        # ===== SECCIÓN 10: LEYENDA =====
        frame10 = ttk.LabelFrame(self.panel_control, text="Leyenda", padding=10)
        frame10.pack(fill=tk.X, pady=(0, 10), padx=5)

        leyenda = """🔵 Carga positiva
🔴 Carga negativa
🟣 Líneas de flujo
🟠 Campo eléctrico 3D
🟢 Fuerzas 3D
◇ Punto de medición
🩵 Campo en el punto
🟪 Fuerza sobre partícula
🟡 Fuerza entre par A/B
🔄 Zoom: Rueda del mouse"""
        ttk.Label(frame10, text=leyenda, font=('Arial', 9)).pack(anchor='w')

        # Panel derecho - Gráfica 3D
        self.panel_graficas = ttk.Frame(main_frame)
        self.panel_graficas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def cambiar_vista(self, vista):
        """Cambia la vista de la gráfica 3D"""
        if vista == "xy":
            self.ax1.view_init(elev=90, azim=-90)
        elif vista == "xz":
            self.ax1.view_init(elev=0, azim=0)
        elif vista == "yz":
            self.ax1.view_init(elev=0, azim=90)
        else:  # 3D
            self.ax1.view_init(elev=30, azim=45)
        self._autoescalar_vista = False
        self.canvas.draw_idle()

    def cambiar_calidad(self):
        n_lineas, _, _ = self.PARAMETROS_CALIDAD[self.calidad_grafica.get()]
        self.num_lineas.set(n_lineas)
        self.generar_lineas_flujo()

    def cambio_carga_origen(self, event):
        if self.selector_carga.current() >= 0 and self.selector_carga.current() < len(self.cargas):
            self.carga_seleccionada = self.cargas[self.selector_carga.current()]
            self.generar_lineas_flujo()

    def actualizar_lineas(self, *args):
        if self.carga_seleccionada is not None:
            self.generar_lineas_flujo()

    def generar_lineas_flujo(self):
        if not self.cargas or self.carga_seleccionada is None:
            self.lineas_flujo = []
            self.actualizar_grafica()
            return

        self.lineas_flujo = []
        n_lineas = int(self.num_lineas.get())
        radio = 0.3

        puntos_iniciales = []
        if n_lineas == 1:
            puntos_iniciales = [[radio, 0, 0]]
        else:
            for i in range(n_lineas):
                theta = 2 * math.pi * i / n_lineas
                phi = math.acos(1 - 2 * (i + 0.5) / n_lineas) if n_lineas > 1 else 0

                dx = radio * math.sin(phi) * math.cos(theta)
                dy = radio * math.sin(phi) * math.sin(theta)
                dz = radio * math.cos(phi)

                punto = [
                    self.carga_seleccionada.posicion[0] + dx,
                    self.carga_seleccionada.posicion[1] + dy,
                    self.carga_seleccionada.posicion[2] + dz
                ]
                puntos_iniciales.append(punto)

        _, n_pasos, paso = self.PARAMETROS_CALIDAD.get(self.calidad_grafica.get(), (10, 80, 0.05))

        for punto_inicial in puntos_iniciales:
            linea = self.calculador.calcular_linea_campo(
                self.cargas, punto_inicial, self.carga_seleccionada,
                n_pasos=n_pasos, paso=paso
            )
            if len(linea) > 5:
                self.lineas_flujo.append(linea)

        self.actualizar_grafica()

    def resetear_vista(self):
        self.ax1.view_init(elev=30, azim=45)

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

        self._autoescalar_vista = False
        self.canvas.draw_idle()

    def agregar_carga(self):
        try:
            carga = float(self.carga_entrada.get())
            x = float(self.pos_x_entrada.get())
            y = float(self.pos_y_entrada.get())
            z = float(self.pos_z_entrada.get())

            if carga == 0:
                messagebox.showerror("Error", "La carga no puede ser 0 C")
                return

            nueva_carga = Carga(carga, x, y, z)
            self.cargas.append(nueva_carga)
            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")

            self.calculador.limpiar_cache()
            self.calcular_todas_fuerzas()
            self.actualizar_lista_selector(seleccionar_ultima=True)
            self.generar_lineas_flujo()
            self._autoescalar_vista = True
            self.actualizar_particula_prueba()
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
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir el archivo: {e}")
            return

        cargadas = 0
        omitidas = 0
        for linea in lineas:
            linea = linea.strip()
            if not linea or linea.startswith('#'):
                continue

            partes = linea.split()
            if len(partes) < 4:
                omitidas += 1
                continue

            try:
                carga = float(partes[0])
                x = float(partes[1])
                y = float(partes[2])
                z = float(partes[3])
            except ValueError:
                omitidas += 1
                continue

            if carga == 0:
                omitidas += 1
                continue

            nueva_carga = Carga(carga, x, y, z)
            self.cargas.append(nueva_carga)
            self.lista_cargas.insert(tk.END, f"{carga:.2e}  ({x:.2f}, {y:.2f}, {z:.2f})")
            cargadas += 1

        self.calculador.limpiar_cache()
        self.calcular_todas_fuerzas()
        self.actualizar_lista_selector()
        self.generar_lineas_flujo()
        self._autoescalar_vista = True
        self.actualizar_particula_prueba()
        self.actualizar_grafica()
        self.actualizar_info()

        if cargadas == 0:
            messagebox.showwarning("Sin cambios", "No se encontró ninguna carga válida en el archivo")
        elif omitidas:
            messagebox.showwarning(
                "Carga parcial",
                f"{cargadas} cargas cargadas correctamente.\n{omitidas} líneas se omitieron por formato inválido."
            )
        else:
            messagebox.showinfo("Éxito", f"{cargadas} cargas cargadas correctamente")

    def eliminar_carga(self):
        seleccion = self.lista_cargas.curselection()
        if seleccion:
            indice = seleccion[0]
            self.lista_cargas.delete(indice)
            del self.cargas[indice]
            self.calculador.limpiar_cache()
            self.calcular_todas_fuerzas()
            self.actualizar_lista_selector()
            self.generar_lineas_flujo()
            self._autoescalar_vista = True
            self.actualizar_particula_prueba()
            self.actualizar_grafica()
            self.actualizar_info()

    def limpiar_todo(self):
        if messagebox.askyesno("Confirmar", "¿Eliminar todas las cargas?"):
            self.cargas.clear()
            self.lineas_flujo.clear()
            self.fuerza_par_info = None
            self.lista_cargas.delete(0, tk.END)
            self.calculador.limpiar_cache()
            self.actualizar_lista_selector()
            self._autoescalar_vista = True
            self.actualizar_particula_prueba()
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

        info = "=== FUERZAS EN 3D ===\n\n"
        for i, carga in enumerate(self.cargas):
            fuerza = carga.fuerza
            magnitud = math.sqrt(sum(f**2 for f in fuerza))
            info += f"Carga {i+1} ({carga.carga:.2e} C) en ({carga.posicion[0]:.2f}, {carga.posicion[1]:.2f}, {carga.posicion[2]:.2f}):\n"
            if magnitud < 1e-10:
                info += "  Fuerza neta ≈ 0 N\n"
            else:
                info += f"  F = ({fuerza[0]:.3e}, {fuerza[1]:.3e}, {fuerza[2]:.3e}) N\n"
                info += f"  |F| = {magnitud:.3e} N\n"
                # Mostrar dirección en términos de ángulos
                if magnitud > 1e-10:
                    ang_x = math.degrees(math.acos(fuerza[0]/magnitud))
                    ang_y = math.degrees(math.acos(fuerza[1]/magnitud))
                    ang_z = math.degrees(math.acos(fuerza[2]/magnitud))
                    info += f"  Ángulos: ({ang_x:.1f}°, {ang_y:.1f}°, {ang_z:.1f}°)\n"
            info += "\n"

        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)
        self.actualizar_grafica()

    def calcular_campo(self):
        if not self.cargas:
            messagebox.showwarning("Advertencia", "No hay cargas para calcular el campo")
            return

        ventana = tk.Toplevel(self.root)
        ventana.title("Calcular Campo Eléctrico 3D")
        ventana.geometry("350x280")
        ventana.configure(bg='#1a1a2e')

        ttk.Label(ventana, text="Calcular campo en un punto 3D",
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

                info = f"=== CAMPO ELÉCTRICO 3D ===\n\n"
                info += f"Punto: ({punto[0]:.2f}, {punto[1]:.2f}, {punto[2]:.2f}) m\n\n"
                info += f"E = ({campo[0]:.3e}, {campo[1]:.3e}, {campo[2]:.3e}) N/C\n"
                info += f"|E| = {magnitud:.3e} N/C\n"
                if magnitud > 1e-10:
                    ang_x = math.degrees(math.acos(campo[0]/magnitud))
                    ang_y = math.degrees(math.acos(campo[1]/magnitud))
                    ang_z = math.degrees(math.acos(campo[2]/magnitud))
                    info += f"Dirección: ({ang_x:.1f}°, {ang_y:.1f}°, {ang_z:.1f}°)"

                self.info_text.delete(1.0, tk.END)
                self.info_text.insert(1.0, info)
                ventana.destroy()

            except ValueError:
                messagebox.showerror("Error", "Ingresa valores numéricos válidos")

        ttk.Button(ventana, text="Calcular", command=calcular).pack(pady=10)

    def colocar_particula_origen(self):
        """Regresa el punto de medición al origen (0,0,0), su valor por defecto."""
        self.particula_x_entrada.set("0")
        self.particula_y_entrada.set("0")
        self.particula_z_entrada.set("0")
        self.actualizar_particula_prueba()

    def actualizar_particula_prueba(self):
        """Lee las coordenadas (y opcionalmente la carga) del punto de medición,
        calcula el campo eléctrico allí y, si tiene carga asignada, la fuerza
        F = q*E, y refleja todo en el panel de información y la gráfica 3D."""
        try:
            x = float(self.particula_x_entrada.get())
            y = float(self.particula_y_entrada.get())
            z = float(self.particula_z_entrada.get())
        except ValueError:
            messagebox.showerror("Error", "Ingresa coordenadas numéricas válidas para el punto de medición")
            return

        self.particula_prueba.posicion = [x, y, z]

        if self.particula_asignar_carga.get():
            try:
                q = float(self.particula_carga_entrada.get())
            except ValueError:
                messagebox.showerror("Error", "Ingresa una carga numérica válida para la partícula")
                return
            self.particula_prueba.carga = q
        else:
            self.particula_prueba.carga = None

        info = "=== PUNTO DE MEDICIÓN ===\n\n"
        info += f"Posición: ({x:.3f}, {y:.3f}, {z:.3f}) m\n\n"

        if not self.cargas:
            info += "No hay cargas fuente en la escena.\n"
            self.particula_prueba.campo = [0.0, 0.0, 0.0]
            self.particula_prueba.fuerza = [0.0, 0.0, 0.0]
        else:
            campo = self.calculador.calcular_campo_electrico(self.cargas, self.particula_prueba.posicion)
            self.particula_prueba.campo = campo
            mag_e = math.sqrt(sum(c**2 for c in campo))
            info += f"E = ({campo[0]:.3e}, {campo[1]:.3e}, {campo[2]:.3e}) N/C\n"
            info += f"|E| = {mag_e:.3e} N/C\n\n"

            if self.particula_prueba.tiene_carga():
                fuerza = [self.particula_prueba.carga * c for c in campo]
                self.particula_prueba.fuerza = fuerza
                mag_f = math.sqrt(sum(f**2 for f in fuerza))
                info += f"Carga asignada: {self.particula_prueba.carga:.3e} C\n"
                info += f"F = q·E = ({fuerza[0]:.3e}, {fuerza[1]:.3e}, {fuerza[2]:.3e}) N\n"
                info += f"|F| = {mag_f:.3e} N\n"
            else:
                self.particula_prueba.fuerza = [0.0, 0.0, 0.0]
                info += "Sin carga asignada: solo se mide el campo E.\n"
                info += "(Marca 'Asignar carga a la partícula' para también medir la fuerza F=qE)\n"

        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)
        self.actualizar_grafica()

    def calcular_fuerza_par(self):
        """Calcula la fuerza de interacción entre dos cargas específicas
        seleccionadas por el usuario (no la fuerza neta sobre todas las cargas)."""
        ia = self.selector_carga_par_a.current()
        ib = self.selector_carga_par_b.current()

        if ia < 0 or ib < 0 or ia >= len(self.cargas) or ib >= len(self.cargas):
            messagebox.showwarning("Advertencia", "Selecciona la Carga A y la Carga B")
            return
        if ia == ib:
            messagebox.showwarning("Advertencia", "Selecciona dos cargas distintas")
            return

        carga_a = self.cargas[ia]
        carga_b = self.cargas[ib]

        fuerza_sobre_a = self.calculador.calcular_fuerza(
            carga_a.carga, carga_b.carga, carga_a.posicion, carga_b.posicion
        )
        fuerza_sobre_b = [-f for f in fuerza_sobre_a]

        magnitud = math.sqrt(sum(f**2 for f in fuerza_sobre_a))
        r_vec = [carga_b.posicion[i] - carga_a.posicion[i] for i in range(3)]
        distancia = math.sqrt(sum(d**2 for d in r_vec))
        tipo = "atractiva" if carga_a.carga * carga_b.carga < 0 else "repulsiva"

        info = "=== FUERZA ENTRE CARGAS ESPECÍFICAS ===\n\n"
        info += f"Carga A: {carga_a.carga:.3e} C en ({carga_a.posicion[0]:.2f}, {carga_a.posicion[1]:.2f}, {carga_a.posicion[2]:.2f})\n"
        info += f"Carga B: {carga_b.carga:.3e} C en ({carga_b.posicion[0]:.2f}, {carga_b.posicion[1]:.2f}, {carga_b.posicion[2]:.2f})\n\n"
        info += f"Distancia entre A y B: {distancia:.3f} m\n"
        info += f"Interacción: {tipo}\n\n"
        info += f"F sobre A = ({fuerza_sobre_a[0]:.3e}, {fuerza_sobre_a[1]:.3e}, {fuerza_sobre_a[2]:.3e}) N\n"
        info += f"F sobre B = ({fuerza_sobre_b[0]:.3e}, {fuerza_sobre_b[1]:.3e}, {fuerza_sobre_b[2]:.3e}) N\n"
        info += f"|F| = {magnitud:.3e} N\n"

        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)

        self.fuerza_par_info = (list(carga_a.posicion), fuerza_sobre_a, list(carga_b.posicion), fuerza_sobre_b)
        self.actualizar_grafica()

    def dibujar_vector_animado(self, ax, origen, vector, color, escala=1.0, alpha=0.9, tiempo=0):
        x, y, z = origen
        u, v, w = vector

        magnitud = math.sqrt(u**2 + v**2 + w**2)
        if magnitud < 1e-10:
            return

        if self.animacion_activa.get():
            pulso = 0.7 + 0.3 * math.sin(tiempo * self.velocidad_animacion.get() + sum(origen))
            escala_final = escala * pulso * 0.3 / (magnitud + 1e-10)
        else:
            escala_final = escala * 0.3 / (magnitud + 1e-10)

        if magnitud > 1000:
            escala_final = 0.3 / (magnitud + 1e-10)

        u_final = u * escala_final
        v_final = v * escala_final
        w_final = w * escala_final

        ax.quiver(x, y, z, u_final, v_final, w_final,
                 color=color, arrow_length_ratio=0.3,
                 linewidth=2, alpha=alpha, zorder=20)

    def animar(self):
        self.frame_count += 1

        if self.animacion_activa.get() and self.frame_count % 2 == 0:
            self.actualizar_grafica()

        self.root.after(30, self.animar)

    def actualizar_grafica(self, *args):
        # Guardar vista previa
        try:
            vista_previa = (
                self.ax1.get_xlim(), self.ax1.get_ylim(), self.ax1.get_zlim(),
                self.ax1.elev, self.ax1.azim
            )
        except Exception:
            vista_previa = None

        self.ax1.clear()
        self.ax1.set_facecolor('#1a1a2e')

        if not self.cargas:
            self.ax1.set_title('Visualización 3D', fontsize=14, fontweight='bold', color='white')
            self.ax1.set_xlabel('X (m)', color='white')
            self.ax1.set_ylabel('Y (m)', color='white')
            self.ax1.set_zlabel('Z (m)', color='white')
            self.ax1.tick_params(colors='white')
            self.ax1.text(0, 0, 0, 'No hay cargas', ha='center', color='white', fontsize=12)
            self.canvas.draw_idle()
            return

        tiempo = time.time()

        x = [c.posicion[0] for c in self.cargas]
        y = [c.posicion[1] for c in self.cargas]
        z = [c.posicion[2] for c in self.cargas]
        cargas = [c.carga for c in self.cargas]

        colores = ['#ff4444' if c < 0 else '#4444ff' for c in cargas]
        tamaños = [abs(c) * 200 + 150 for c in cargas]

        self.ax1.scatter(x, y, z, c=colores, s=tamaños, alpha=0.9,
                        edgecolors='white', linewidth=1.5, zorder=10)

        if self.carga_seleccionada is not None and self.carga_seleccionada in self.cargas:
            idx = self.cargas.index(self.carga_seleccionada)
            self.ax1.scatter([x[idx]], [y[idx]], [z[idx]],
                           s=tamaños[idx] * 1.3, c='yellow', alpha=0.3,
                           edgecolors='yellow', linewidth=2, zorder=5)

        if self.mostrar_etiquetas.get():
            for i, carga in enumerate(cargas):
                self.ax1.text(x[i], y[i], z[i], f'{carga:.2e}', fontsize=8,
                             color='white',
                             bbox=dict(boxstyle='round,pad=0.2', facecolor='#2d2d44', alpha=0.8),
                             zorder=11)

        if self.mostrar_lineas_flujo.get() and self.lineas_flujo:
            for linea in self.lineas_flujo:
                lx = [p[0] for p in linea]
                ly = [p[1] for p in linea]
                lz = [p[2] for p in linea]

                if self.animacion_activa.get():
                    alpha = 0.6 + 0.2 * (0.7 + 0.3 * math.sin(tiempo * self.velocidad_animacion.get()))
                else:
                    alpha = 0.8

                self.ax1.plot(lx, ly, lz, color='#cc44ff', linewidth=2,
                            alpha=alpha, zorder=15)

        if self.mostrar_fuerzas.get() and len(self.cargas) >= 2:
            self.calcular_todas_fuerzas()

            for i, carga in enumerate(self.cargas):
                fuerza = carga.fuerza
                magnitud = math.sqrt(sum(f**2 for f in fuerza))

                if magnitud > 1e-10:
                    self.dibujar_vector_animado(
                        self.ax1,
                        [x[i], y[i], z[i]],
                        fuerza,
                        color='#00ff44',
                        escala=self.escala_fuerzas.get(),
                        alpha=0.7,
                        tiempo=tiempo
                    )

        # CAMPO ELÉCTRICO EN 3D - MODIFICACIÓN PRINCIPAL
        if self.mostrar_campo.get() and len(self.cargas) >= 1:
            # Generar puntos en una malla 3D completa
            puntos_campo = []
            
            # Obtener los límites de la escena
            x_min = min(c.posicion[0] for c in self.cargas)
            x_max = max(c.posicion[0] for c in self.cargas)
            y_min = min(c.posicion[1] for c in self.cargas)
            y_max = max(c.posicion[1] for c in self.cargas)
            z_min = min(c.posicion[2] for c in self.cargas)
            z_max = max(c.posicion[2] for c in self.cargas)
            
            # Añadir margen
            margen = 1.5
            x_min -= margen
            x_max += margen
            y_min -= margen
            y_max += margen
            z_min -= margen
            z_max += margen
            
            # Crear malla 3D con densidad ajustable
            n_puntos = self.densidad_campo.get()
            for xi in np.linspace(x_min, x_max, n_puntos):
                for yi in np.linspace(y_min, y_max, n_puntos):
                    for zi in np.linspace(z_min, z_max, n_puntos):
                        punto = [xi, yi, zi]
                        
                        # Verificar si el punto está cerca de alguna carga
                        cerca = False
                        for carga in self.cargas:
                            r = [punto[i] - carga.posicion[i] for i in range(3)]
                            if math.sqrt(sum(d**2 for d in r)) < 0.5:
                                cerca = True
                                break
                        if not cerca:
                            puntos_campo.append(punto)
            
            # Limitar el número de puntos para rendimiento
            max_puntos = 300
            if len(puntos_campo) > max_puntos:
                puntos_campo = random.sample(puntos_campo, max_puntos)
            
            for punto in puntos_campo:
                campo = self.calculador.calcular_campo_electrico(self.cargas, punto)
                magnitud = math.sqrt(sum(c**2 for c in campo))
                
                if magnitud > 1e-10:
                    self.dibujar_vector_animado(
                        self.ax1,
                        punto,
                        campo,
                        color='#ff8800',
                        escala=self.escala_campo.get(),
                        alpha=0.3,
                        tiempo=tiempo
                    )

        # PARTÍCULA DE PRUEBA / PUNTO DE MEDICIÓN
        if self.mostrar_particula.get():
            px, py, pz = self.particula_prueba.posicion
            self.ax1.scatter([px], [py], [pz], marker='D', s=120,
                            c='white', edgecolors='black', linewidth=1.2,
                            alpha=0.95, zorder=12)
            if self.mostrar_etiquetas.get():
                etiqueta_p = "Punto de medición" if not self.particula_prueba.tiene_carga() else f"q={self.particula_prueba.carga:.1e} C"
                self.ax1.text(px, py, pz, f'  {etiqueta_p}', fontsize=8, color='white',
                             bbox=dict(boxstyle='round,pad=0.2', facecolor='#2d2d44', alpha=0.8),
                             zorder=13)

            if self.cargas:
                magnitud_e = math.sqrt(sum(c**2 for c in self.particula_prueba.campo))
                if magnitud_e > 1e-10:
                    self.dibujar_vector_animado(
                        self.ax1, [px, py, pz], self.particula_prueba.campo,
                        color='#00e5ff', escala=self.escala_campo.get(),
                        alpha=0.9, tiempo=tiempo
                    )
                if self.particula_prueba.tiene_carga():
                    magnitud_f = math.sqrt(sum(f**2 for f in self.particula_prueba.fuerza))
                    if magnitud_f > 1e-10:
                        self.dibujar_vector_animado(
                            self.ax1, [px, py, pz], self.particula_prueba.fuerza,
                            color='#ff00ff', escala=self.escala_fuerzas.get(),
                            alpha=0.9, tiempo=tiempo
                        )

        # FUERZA ENTRE UN PAR ESPECÍFICO DE CARGAS (resaltada)
        if self.fuerza_par_info is not None:
            pos_a, fuerza_a, pos_b, fuerza_b = self.fuerza_par_info
            for pos in (pos_a, pos_b):
                self.ax1.scatter([pos[0]], [pos[1]], [pos[2]], s=260, c='yellow',
                                alpha=0.25, edgecolors='yellow', linewidth=2, zorder=6)
            self.dibujar_vector_animado(self.ax1, pos_a, fuerza_a, color='#ffff00',
                                        escala=self.escala_fuerzas.get(), alpha=0.95, tiempo=tiempo)
            self.dibujar_vector_animado(self.ax1, pos_b, fuerza_b, color='#ffff00',
                                        escala=self.escala_fuerzas.get(), alpha=0.95, tiempo=tiempo)

        self.ax1.set_title('Líneas de Flujo (morado) desde carga seleccionada (amarillo)',
                          fontsize=14, fontweight='bold', color='white', pad=20)
        self.ax1.set_xlabel('X (m)', color='white', fontsize=11)
        self.ax1.set_ylabel('Y (m)', color='white', fontsize=11)
        self.ax1.set_zlabel('Z (m)', color='white', fontsize=11)
        self.ax1.tick_params(colors='white', labelsize=10)

        # Restaurar o ajustar vista
        if self._autoescalar_vista or vista_previa is None:
            margen = 2.5
            xs = [c.posicion[0] for c in self.cargas]
            ys = [c.posicion[1] for c in self.cargas]
            zs = [c.posicion[2] for c in self.cargas]
            if self.mostrar_particula.get():
                xs.append(self.particula_prueba.posicion[0])
                ys.append(self.particula_prueba.posicion[1])
                zs.append(self.particula_prueba.posicion[2])

            x_min = min(xs) - margen
            x_max = max(xs) + margen
            y_min = min(ys) - margen
            y_max = max(ys) + margen
            z_min = min(zs) - margen
            z_max = max(zs) + margen

            self.ax1.set_xlim([x_min, x_max])
            self.ax1.set_ylim([y_min, y_max])
            self.ax1.set_zlim([z_min, z_max])
            self._autoescalar_vista = False
        else:
            xlim_prev, ylim_prev, zlim_prev, elev_prev, azim_prev = vista_previa
            self.ax1.set_xlim(xlim_prev)
            self.ax1.set_ylim(ylim_prev)
            self.ax1.set_zlim(zlim_prev)
            self.ax1.view_init(elev=elev_prev, azim=azim_prev)

        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='#4444ff', alpha=0.8, label='Carga positiva'),
            Patch(facecolor='#ff4444', alpha=0.8, label='Carga negativa'),
            Patch(facecolor='#cc44ff', alpha=0.8, label='Líneas de flujo'),
            Patch(facecolor='#ff8800', alpha=0.8, label='Campo eléctrico 3D')
        ]
        if self.mostrar_fuerzas.get():
            legend_elements.append(Patch(facecolor='#00ff44', alpha=0.8, label='Fuerzas 3D'))
        if self.mostrar_particula.get() and self.cargas:
            legend_elements.append(Patch(facecolor='#00e5ff', alpha=0.8, label='Campo en punto de medición'))
            if self.particula_prueba.tiene_carga():
                legend_elements.append(Patch(facecolor='#ff00ff', alpha=0.8, label='Fuerza sobre partícula'))
        if self.fuerza_par_info is not None:
            legend_elements.append(Patch(facecolor='#ffff00', alpha=0.8, label='Fuerza entre par A/B'))

        self.ax1.legend(handles=legend_elements, loc='upper right',
                        fontsize=9, facecolor='#1a1a2e', edgecolor='white')

        self.fig.tight_layout()
        self.canvas.draw_idle()

    def actualizar_info(self):
        info = f"Total: {len(self.cargas)} cargas\n"

        if self.cargas:
            cargas_pos = sum(1 for c in self.cargas if c.carga > 0)
            cargas_neg = sum(1 for c in self.cargas if c.carga < 0)
            info += f"Pos: {cargas_pos}  Neg: {cargas_neg}\n"

            if self.carga_seleccionada is not None:
                info += f"\nOrigen: {self.carga_seleccionada.carga:.2e} C"

        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info)

def main():
    root = tk.Tk()
    app = SimuladorCargasGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
