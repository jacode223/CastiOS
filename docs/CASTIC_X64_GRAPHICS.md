# Castic x64: primera aplicación gráfica compilada dentro del sistema

Esta ampliación del compilador x64 mantiene `print texto` e incorpora dos
instrucciones. No equivale todavía al Castic i386 ni a un compilador C completo.

```text
print Pulsa una tecla para salir
rect(100,100,300,100,32896);
waitkey();
print Fin
```

`rect(x,y,ancho,alto,color);` dibuja mediante la syscall 32 desde CPL3.
Acepta cinco constantes decimales sin signo: coordenadas y tamaños de 0 a
65535, pero ancho y alto deben ser mayores que cero. Color es RGB24 decimal
(0 a 16777215): 32896 = verde azulado, 16777215 = blanco, 16711680 = rojo.
No admite hexadecimal, variables o expresiones en estos argumentos.
El punto y coma es obligatorio. Admite espacios y saltos de línea entre argumentos.
La extensión se recorta al framebuffer; un origen fuera de pantalla causa
un error en ejecución. Ante un error de syscall, el programa termina con
el valor positivo del error y no ejecuta las instrucciones restantes.

`waitkey();` espera una tecla ASCII a través de la syscall 31. Usa sondeo,
no suspende el proceso ni implementa eventos. Durante la espera también se
procesan paquetes PS/2. No incorpora entrada USB al kernel x64.

## Probarlo sin herramientas externas

Arranca la entrada x64 de la ISO y monta un volumen HSFS6 preparado para pruebas:

```text
mount
echo rect(100,100,300,100,32896);waitkey(); > /demo.cas
castic /demo.cas /demo.app
shell run /demo.app
```

Pulsa una tecla para volver a la shell. `shell run` es el cargador CSH1
existente: el nombre no obliga a que el programa sea una shell.
La imagen live por sí sola no proporciona un volumen HSFS6 escribible.
El compilador requiere fuente de hasta 256 bytes y salida de hasta 511 bytes.
Rechaza un destino existente. Valida todo el programa antes de escribir;
esto evita archivos parciales por errores de compilación, pero no garantiza
atomicidad ante cortes de energía o fallos de disco durante la escritura.

Ejemplo: `examples/castic64/graphics.cas`. Prueba automatizada:
`python3 tools/test_castic_graphics_x64_vm.py`, después de `make multiarch`.
La prueba crea un disco temporal, compila dentro de QEMU, comprueba los píxeles,
el recorte, la vuelta a la shell y el rechazo de entradas inválidas.
