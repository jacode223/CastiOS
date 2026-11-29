# Teclado y ratón USB HID — i386 experimental

Esta entrega añade transporte HID por UHCI al soporte EHCI existente.
Los informes se incorporan a la cola de teclado y al estado del ratón que
usan la shell y las syscalls de Castic. La interfaz sigue usando nombres
como mouse_x y mouse_y; no necesita otro escritorio.

## Soporte

| Ruta | Dispositivos | Límites |
| --- | --- | --- |
| UHCI | Teclado y ratón HID boot low/full-speed | Una controladora activa, dos interfaces, puertos raíz |
| EHCI | Teclado y ratón HID boot high-speed | Ruta existente; un teclado y un ratón activos |
| xHCI / OHCI | Sin HID en esta entrega | El soporte xHCI de almacenamiento es independiente |

Teclado: letras, números, Shift, Ctrl y teclas básicas, distribución US.
No hay repetición automática al mantener una tecla en esta ruta HID.
Ratón: desplazamiento relativo y tres botones. El escritorio usa clic izquierdo.
No incluye rueda, tablet USB absoluta, hubs, NKRO, LEDs ni parser genérico de
report descriptors. Un conector USB 2.0 gestionado por xHCI tampoco sirve
con la ruta UHCI: importa la controladora, no solo el conector.

## Uso

Conecta los dispositivos antes de arrancar la ISO: se buscan automáticamente.

```text
castctl usbkbd
castctl usbinfo
castic /desk.cas /desk.app
exec /desk.app
```

`usbkbd` muestra interfaces HID, puerto, velocidad y estado UHCI, junto al
estado EHCI. En UHCI se vuelve a enumerar una conexión nueva en la misma
controladora cuando no lleva almacenamiento USB. Se liberan modificadores
y botones al retirar el dispositivo. La retirada se procesa mientras se
espera entrada, como en la shell o el escritorio; no es un servicio global
independiente del planificador.

Para buscar manualmente: `castctl usbscan`. Desmonta antes los discos USB:
ese comando invalida montajes. En EHCI o si UHCI lleva almacenamiento,
usa un teclado PS/2 para el escaneo manual o conecta antes del arranque.

## QEMU, teclado y ratón USB

```sh
qemu-system-i386 -m 256 -cdrom CastiOS-USB-HID.iso \
  -device piix3-usb-uhci,id=uhci \
  -device usb-kbd,id=teclado,bus=uhci.0,port=1 \
  -device usb-mouse,id=raton,bus=uhci.0,port=2
```

Usa usb-mouse, no usb-tablet. Haz clic dentro de la ventana para capturar
el ratón. Ctrl+Alt libera la captura en las interfaces GTK/SDL habituales.

## Implementación

- Descriptores UHCI con bit low-speed en transferencias de control y entrada.
- SET_CONFIGURATION, SET_PROTOCOL boot y SET_IDLE opcional.
- Dos colas interrupt IN con buffers separados de las transferencias bulk.
- Intervalo común redondeado hacia arriba a potencia de dos, tomando el mayor
  intervalo solicitado. Puede ser más lento que un dispositivo individual.
- NAK conserva el TD pendiente; DATA0/DATA1 cambia tras completarlo.
- Límites de longitud, comprobación de errores y espera acotada al detener DMA.
- El controlador se detiene antes de liberar sus páginas. Sin reinicio
  automático del controlador cuando contiene almacenamiento.
- La disponibilidad de ratón USB se publica por separado de PS/2 y se tiene
  en cuenta en syscall 25 y mousestat.

El estado C sin inicializar se reserva en 0x6e000..0x70000 y se limpia al
arrancar. El linker comprueba que no invade el instalador. El módulo Castic
queda limitado a 0x6e000 para evitar solapamientos. Esta reorganización deja
espacio para los drivers sin superar el kernel de 128 KiB.

Código de transporte escrito para CastiOS. Referencia de registros y bits:
[definiciones UHCI de Linux](https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux-stable/+/master/drivers/usb/host/uhci-hcd.h).

## Pruebas

- tools/test_usb_hid_host.c: traducción de teclas, Shift, rollover y ratón.
- tools/test_usb_uhci_hid.py: autodetección, escritura, Shift, menú Inicio
  y salida por ratón, retirada y reconexión. USB_ONLY=1 desactiva i8042.
- tools/test_usb_mouse_i386.py: teclado y ratón EHCI simultáneos.
- tools/test_usb_hid_storage.py: teclado EHCI mientras se lee FAT32.
- tools/test_usb_uhci_storage.py: teclado UHCI durante lectura FAT32.
- tools/test_graphical_install.py: instalación en imagen temporal y arranque.

Los dispositivos HID de estas pruebas QEMU se enumeran como full-speed
en UHCI; low-speed está implementado pero no validado en hardware.
Validación en QEMU; aún no se afirma compatibilidad con un equipo físico
concreto. Usa la ISO completa para probarlo. No copies solo kernel.bin a
una instalación antigua: esta rama utiliza también el módulo Castic/GRUB.
