# CastiOS: i386 y x86-64

Una compilación genera los dos kernels y una ISO BIOS/GRUB con menú:

```sh
make multiarch
qemu-system-x86_64 -m 256 -cdrom dist/CastiOS-Multiarch.iso -boot d
```

- i386: opción predeterminada, con la API Castic, escritorio y USB HID recientes.
- x86-64: rama experimental, arranque en long mode y su shell independiente.
  GRUB solo ofrece esta entrada cuando CPUID indica soporte de long mode.

También siguen disponibles `make i386` y `make x64`.
La construcción respeta GRUB_DIR para localizar los módulos BIOS de GRUB.
Requiere GCC multilib, binutils, NASM, GRUB y xorriso, igual que las ramas
individuales. build/nasm32 sigue siendo necesario para la rama i386.

## Alcance real

Es un medio multiarquitectura con dos kernels separados. No es un kernel
único portable ni una migración completa a 64 bits. No ejecuta aplicaciones
AX05 de i386 bajo x86-64, ni unifica todavía las syscalls, los drivers o los
formatos de disco: i386 mantiene HSFS5 y x86-64 mantiene su ruta HSFS6.1.
No se deben intercambiar sus herramientas de instalación/actualización
suponiendo que los discos y las aplicaciones son compatibles.

El instalador de cada opción recibe su propia imagen original, sin alterar
la distribución interna de sectores de esa imagen. Esta entrega verifica
el arranque de ambas opciones; no afirma haber validado instalaciones desde
el medio combinado en hardware físico. Prueba primero en QEMU con discos
virtuales independientes. El medio combinado es BIOS, no añade UEFI.

## Organización

- src/kernel.asm y src/extensions: implementación i386.
- src/x64: implementación x86-64.
- tools/build_multiarch.py: construye ambas ramas y el menú común.
- tools/test_multiarch.py: arranque i386 en CPU de 64 bits, arranque x86-64
  con comprobación CS64 y arranque i386 con CPU Pentium III emulada.

La ISO escoge i386 por defecto después de ocho segundos. Selecciona x86-64
con las flechas y Enter para probar la rama experimental.
