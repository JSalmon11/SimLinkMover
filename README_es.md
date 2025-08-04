<a href="/README.md">English Readme</a>

# SymlinkMover

### Recupera espacio en tu disco principal sin romper tus programas

---

## ¿Cuál es el problema?

¿Tu disco principal (C:) se llena rápido con programas, juegos o archivos temporales? Muchos programas no dejan elegir ubicación y fallan si intentas mover sus carpetas manualmente.

---

## La Solución: ¿Qué son los Enlaces Simbólicos?

Un **enlace simbólico** es como un _acceso directo superpotente_: parece que la carpeta sigue en su lugar, pero realmente está en otro disco. Así, Windows y tus programas funcionan igual, ¡aunque liberaste espacio moviendo carpetas grandes!

---

## Características Principales

- **¡Mover y Enlazar!**  
  Mueve carpetas grandes y crea automáticamente el enlace simbólico.

- **Sólo Crear Enlace**  
  Crea el enlace simbólico si ya moviste la carpeta manualmente.

---

## Cómo Usar

### 1. **¡Mover y Enlazar!**

- **Ruta de Origen:** Carpeta que quieres mover (ejemplo: `C:\Program Files\GranJuego`)
- **Ruta de Destino:** Carpeta donde guardarás el contenido (ejemplo: `D:\Juegos`)

**Pasos:**
1. Selecciona la *Ruta de Origen*.
2. Selecciona la *Ruta de Destino*.
3. Haz clic en **¡Mover y Enlazar!**
4. Espera a que Windows termine la transferencia.
5. ¡Listo! Todo funciona como antes.

---

### 2. **Sólo Crear Enlace**

- **Ruta de Origen:** Dónde irá el enlace (ejemplo: `C:\Program Files\GranJuego`)  
  _Esta ruta NO debe existir._
- **Ruta de Destino:** Carpeta ya movida (ejemplo: `D:\Juegos\GranJuego`)

**Pasos:**
1. Asegúrate de que la *Ruta de Origen* no existe.
2. Pon la *Ruta de Origen* y la *Ruta de Destino*.
3. Haz clic en **Sólo Crear Enlace**.

---

## ⚠️ ¡MUY IMPORTANTE!

**Nota:** Esta aplicación ha sido diseñada específicamente para **Windows**.

**SymlinkMover debe ejecutarse como Administrador.**  
Haz clic derecho en el archivo y selecciona `Ejecutar como administrador`.  
Es necesario para que Windows permita crear enlaces simbólicos.  
Si olvidas este paso, la aplicación no podrá funcionar correctamente.