# API gráfica de Castic: use desk

La biblioteca universal /lib/desk.cas envuelve las syscalls gráficas del
sistema. No hay que escribir sus números en las aplicaciones. Estas funciones
no tienen argumentos formales: leen y escriben variables compartidas.

| Función | Entradas | Salida | Syscall |
| --- | --- | --- | --- |
| rectangle() | posicion, tamano, color | resultado | 21 |
| text() | texto, posicion, color | resultado | 23 |
| mousex() | ninguna | mouse_x | 25, selector 0 |
| mousey() | ninguna | mouse_y | 25, selector 1 |
| cursor() | ninguna | cursor_position | 25, selector 4 |
| event() | ninguna; espera entrada | input_event | 26 |

## Ejemplo

```c
use desk;
int posicion = 6553700; // x=100, y=100
int tamano = 6553900;   // ancho=300, alto=100
int color = 12632256;
int resultado = 0;
int texto = 'Hola';
int input_event = 0;
rectangle();
posicion = 7864430; // x=110, y=120
color = 0;
text();
event();
return resultado;
```

La ISO incluye un ejemplo más completo en /gfxdemo.cas:

```text
castic /gfxdemo.cas /gfxdemo.app
exec /gfxdemo.app
```

Muestra un rectángulo y «Hola». Un clic cambia el texto a «Clic».
Q minúscula o Escape termina. Si el destino existe, compila con otro nombre.

## Nombres y formato

Declara con int las variables usadas antes de llamar a las funciones.
Con `use desk;` estos nombres son alias de los parámetros tradicionales:

| Nombre | Variable interna |
| --- | --- |
| posicion | p |
| tamano | s |
| color | c |
| texto | t |
| resultado | a |
| mouse_x | x |
| mouse_y | y |
| cursor_position | z |
| input_event | k |
| mouse_buttons | v |

Son la misma variable: no uses, por ejemplo, c como contador si color guarda
el color del dibujo. Sin use desk estos nombres son variables normales.
Las funciones anteriores frame(), label(), mouse(), button(), window() y
sus alias de una letra se mantienen. mouse() consulta x, y y botones;
cursor() no altera mouse_buttons.

- Posición: x + y * 65536. Tamaño: ancho + alto * 65536. Introduce el valor
  decimal ya calculado; esta entrega no añade expresiones ni argumentos formales.
- Color RGB: rojo * 65536 + verde * 256 + azul.
- Usa `tamano`, sin ñ: los identificadores de Castic son ASCII.
- texto admite literales empaquetados de 1 a 4 caracteres ASCII imprimibles,
  por ejemplo 'Hola'. No son cadenas dinámicas ni textos arbitrariamente largos.
  También se pueden asignar después: `texto = 'Clic';`.
- Dibujo: resultado=0 indica éxito. Los errores se conservan sin ocultarlos.
- cursor_position contiene x | (y << 16); cursor() solo consulta, no dibuja.
- event() bloquea: 137=clic izquierdo, 138=movimiento/liberación,
  otros valores=tecla. Se usa en primer plano; no es un callback.
- Ratón ausente: -19, visible como 4294967277 en uint32.
- Siguen los límites de 26 variables compartidas y 4000 bytes de código AX05.

## Instalar esta versión

Necesita tanto la biblioteca nueva como el compilador/módulo Castic nuevo.
Copiar únicamente desk.cas a una versión anterior no activa los alias ni los
literales en asignaciones. Prueba la ISO incluida con raíz Live nueva; no
necesitas instalar ni formatear el disco. Las instalaciones nuevas incluyen
/lib/desk.cas y /gfxdemo.cas. Los archivos existentes se conservan al arrancar.

## Pruebas

QEMU ejecuta las seis funciones, verifica coordenadas y eventos, los píxeles
del rectángulo y del texto, el cambio por clic, los alias y el rechazo de
literales de más de cuatro caracteres. Se mantienen los ejemplos anteriores.
