# Particiones en CastiOS

| Versión | Volúmenes compatibles | Ejemplo |
| --- | --- | --- |
| i386 | FAT32 de solo lectura en MBR primario, MBR lógico y GPT | `castctl mount hdb6 /mnt/datos` |
| x86-64 | HSFS6/6.1 en una partición primaria MBR. Lectura y escritura en IDE hda. AHCI admite lectura. | `mount 2` |

Usa `castctl volumes` en i386 y `volumes` en x64 para listar las particiones. En i386
las primarias conservan los números 1 a 4 y las lógicas empiezan en 5.
El recorrido de la cadena EBR se limita al número 32. Por ejemplo, la
segunda partición lógica del segundo disco IDE es `hdb6`.

En x64, `mount 2` selecciona la segunda entrada de la tabla MBR del
disco activo. Usa `ahciscan` antes de `volumes` para seleccionar AHCI.
El volumen HSFS debe estar formateado previamente dentro de la partición.
CastiOS valida que cada cabecera HSFS declare un tamaño que quepa en esa
partición y conserva su LBA inicial para leer y escribir archivos. La
selección explícita rechaza tablas protectoras GPT y entradas solapadas.
`mount` sin número conserva la detección de los formatos de disco anteriores.

El instalador i386 utiliza el disco entero. CastiOS no crea particiones
ni modifica la configuración de un GRUB existente.

Pruebas con discos virtuales después de `make multiarch`:

- `EXT_MODE=logical python3 tools/test_external.py`
- `python3 tools/test_partitions_x64_vm.py`

La instalación de disco entero sigue disponible. El modo
x64 también ofrece `install pN borrar` para una partición primaria MBR
preparada. Consulta [cómo instalar en una partición](INSTALAR_EN_PARTICION.md).
