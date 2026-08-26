# Campos Electromagnéticos

Simulador electrostático interactivo en 3D, escrito en Python con Tkinter y Matplotlib. Permite colocar cargas puntuales en el espacio, calcular las fuerzas de Coulomb entre ellas, el campo eléctrico en cualquier punto, y visualizar las **líneas de flujo del campo** que emanan de una carga seleccionada.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## Características

- **Cargas puntuales 3D** — agrega cargas indicando su valor (C) y posición (x, y, z), o cárgalas desde un archivo de texto.
- **Cálculo de fuerzas** — fuerza de Coulomb neta sobre cada carga, considerando todas las demás.
- **Cálculo de campo eléctrico** — magnitud y componentes del campo **E** en cualquier punto del espacio.
- **Líneas de flujo del campo** — trazado numérico de las líneas de campo que salen (carga positiva) o llegan (carga negativa) desde la carga seleccionada.
- **Visualización 3D interactiva**:
  - Rotación con clic + arrastre.
  - Zoom con la rueda del mouse (persiste entre frames de animación).
  - Vectores de fuerza y de campo eléctrico, con animación pulsante opcional.
  - Etiquetas de valor de carga, leyenda de colores.
- **Control de calidad** (Baja / Media / Alta) que ajusta número de líneas y precisión del trazado, para balancear detalle vs. rendimiento.
- **Caché de cálculo** de fuerzas y campos para evitar recomputar valores repetidos.

## Requisitos

- Python 3.8 o superior
- Dependencias:
  ```bash
  pip install matplotlib numpy
  ```
  (`tkinter` viene incluido en la mayoría de las distribuciones de Python; en Linux puede requerir instalarse aparte: `sudo apt install python3-tk`)

## Uso

```bash
python simulador_cargas.py
```

Al abrir, se carga un ejemplo con tres cargas de muestra. Desde el panel izquierdo puedes:

1. **Agregar Carga** — indica el valor en Coulombs (notación científica admitida, ej. `3e-6`) y la posición X, Y, Z.
2. **Líneas de Flujo** — elige la carga de origen y el número de líneas a trazar.
3. **Animación** — activa/desactiva la animación y ajusta su velocidad.
4. **Calidad** — Baja/Media/Alta, afecta número de líneas y precisión del trazado.
5. **Visualización** — muestra/oculta líneas de flujo, vectores de fuerza, vectores de campo y etiquetas.
6. **Escala** — ajusta el tamaño visual de los vectores de fuerza y campo.
7. **Lista de Cargas** — elimina una carga seleccionada o limpia todas.
8. **Acciones**:
   - **Cargar Archivo**: importa cargas desde un `.txt` (ver formato abajo).
   - **Calcular Fuerzas**: muestra la fuerza neta sobre cada carga.
   - **Calcular Campo**: calcula **E** en un punto arbitrario que ingreses.

### Formato del archivo de cargas

Un archivo de texto plano, una carga por línea: `carga  x  y  z`

```
# Comentarios opcionales con '#'
3e-6   0   0   0
-2e-6  3   0   0
1e-6   0   3   0
```

### Controles del gráfico 3D

| Acción                  | Control                          |
|--------------------------|-----------------------------------|
| Rotar vista               | Clic izquierdo + arrastrar        |
| Zoom in / out              | Rueda del mouse                   |
| Reencuadrar automáticamente | Botón "🔄 Resetear Vista"         |

## Física implementada

- **Ley de Coulomb**: `F = k·q₁·q₂ / r²`, con `k = 8.99×10⁹ N·m²/C²`.
- **Campo eléctrico** de una carga puntual: `E = k·q / r²`, superpuesto vectorialmente sobre todas las cargas del sistema.
- **Líneas de flujo**: se trazan por integración numérica siguiendo la dirección de **E** paso a paso; el signo de la carga de origen determina el sentido de avance (las líneas salen de cargas positivas y llegan a las negativas).

## Estructura del código

```
simulador_cargas.py
├── Carga                # Modelo de una carga puntual (valor, posición, fuerza)
├── CalculadorFuerzas     # Cálculo de fuerzas, campos y trazado de líneas (con caché)
└── SimuladorCargasGUI    # Interfaz Tkinter + gráfica 3D con Matplotlib
```

## Limitaciones conocidas

- Los vectores de fuerza y campo se normalizan visualmente a un largo similar entre sí; no representan magnitud relativa real (se prioriza legibilidad sobre precisión de escala).
- El sistema no simula dinámica temporal (las cargas son estáticas); solo se anima la representación visual.
- Pensado para un número moderado de cargas (decenas); con muchas cargas el trazado de líneas de flujo puede volverse lento.

## Licencia

MIT — libre para usar, modificar y distribuir.
