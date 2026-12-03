# Gráficos desde aplicaciones de 32 y 64 bits

`lib/graphics.inc` ofrece macros NASM para compartir código fuente. No hace
compatibles los binarios ni convierte Castic i386 en un compilador x64.
Seleccione `bits 32` o `bits 64` antes de incluirlo. Use argumentos inmediatos
(o memoria que no dependa de los registros modificados): las macros cargan
registros en orden y no conservan sus argumentos.

```nasm
bits 64
%include "lib/graphics.inc"
gfx_rectangle (100 | (100 << 16)), (300 | (100 << 16)), 0x008080
gfx_text 'Hola', (110 | (120 << 16)), 0xffffff
gfx_cursor
; EAX: x en los 16 bits bajos, y en los 16 altos; o error negativo.
```

La aplicación debe añadir su propio formato ejecutable y salida. Las macros
no generan una cabecera ejecutable. En i386 usan las syscalls existentes
21, 23 y 25/selector 4; en x64 usan 32, 33 y 34. No use los números de una
arquitectura en la otra. Se comparten nombres y empaquetado, no todos los
comportamientos de validación.

## Contrato x64

- Posición: `x | (y << 16)`; tamaño: `ancho | (alto << 16)`.
- Color RGB24: `0xRRGGBB`. Argumentos tratados como uint32.
- Rectángulos: tamaño no nulo; origen dentro de pantalla; extensión recortada.
- Texto: 1–4 ASCII imprimibles (32–126), empaquetados en orden little endian,
  terminados por cero si hay menos de cuatro. Fuente 8×16; solo pinta tinta,
  sin borrar el fondo. Debe caber completo en pantalla.
- Dibujo: devuelve 0 o -22 (argumento inválido), -19 (sin framebuffer),
  -16 (sesión multitarea activa). No acepta punteros a memoria de usuario.
- Cursor: última posición PS/2, -19 sin ratón. `keyboard_poll` (31) procesa
  los paquetes pendientes; consultar posición no los consume por sí solo.
- El framebuffer permanece en páginas supervisor. Todavía no hay ventanas,
  compositor, propiedad exclusiva de pantalla ni dibujo simultáneo de tareas.

En la shell x64 ejecute `gfxdemo`. Dibuja un rectángulo y «Hola» desde CPL3;
pulse **q** para salir. `syscheck` comprueba argumentos inválidos y cursor.

Castic x64 admite `print`, `rect(...)` y `waitkey()`; véase [la guía](CASTIC_X64_GRAPHICS.md). Estas macros son para NASM. Las librerías
Castic del escritorio i386 aún no pueden ejecutarse en x64. La entrada x64
sigue siendo PS/2; esto no incorpora el driver USB HID i386 a x64.

Prueba: `python3 tools/test_graphics_x64_vm.py` después de `make multiarch`.
