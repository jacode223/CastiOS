# Instalar CastiOS x64 junto a otro sistema

El instalador experimental admite una partición **primaria MBR existente**
en el disco **IDE hda**, de al menos **17 MiB**, con sectores de 512 bytes.
El destino debe estar reservado para CastiOS. Su contenido se pierde al instalar
y el instalador no lo respalda. Las demás particiones y el MBR quedan fuera de
los límites de escritura. La opción de partición requiere BIOS y un GRUB
existente para arrancar. La instalación i386 todavía usa el disco completo.

Desde la ISO instaladora, entra en CastiOS **x86-64** y ejecuta `volumes`.
Comprueba el número de la partición, su LBA y su tamaño. Si has reservado
la segunda, ejecuta:

```text
install p2 borrar
```

El comando `install hda borrar` es la opción de disco entero y reemplaza el MBR.
Si falla la instalación, la partición elegida puede quedar incompleta.

En el GRUB del otro sistema, añade una entrada equivalente a esta. Ajusta el
disco y el número según el orden que ve **ese GRUB**. En este ejemplo,
`(hd0,msdos2)` es la segunda partición MBR del primer disco.

```text
menuentry "CastiOS x64" {
    insmod part_msdos
    insmod iso9660
    insmod multiboot
    set root=(hd0,msdos2)
    multiboot /boot/kernel64.bin
}
```

Una vez en CastiOS, `mount 2` abre HSFS6 dentro de la partición instalada.
El área ISO9660 y el volumen HSFS6 se guardan en la misma partición.
No montes la zona ISO9660 para guardar archivos desde otro sistema.

Verificación de integración (necesita QEMU, GRUB y xorriso):
`make x64` y `python3 tools/test_install_partition_x64.py`.
