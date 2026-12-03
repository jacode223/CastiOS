"""UHCI keyboard interrupt schedule survives FAT32 bulk reads."""
import os,tempfile,time
from pathlib import Path
from test_external import fat_image
from vm_harness import VM
old=os.environ.get('QEMU_EXTRA_ARGS','')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);fat,_=fat_image(p,False)
 os.environ['QEMU_EXTRA_ARGS']=old+f' -device piix3-usb-uhci,id=uhci -device usb-kbd,id=uk,bus=uhci.0,port=1 -drive file={fat},format=raw,if=none,id=ud -device usb-storage,drive=ud,bus=uhci.0,port=2'
 v=VM(p,memory=256)
 # Hold emulated keys longer than the HID endpoint polling interval.
 def key(name):
  v.qmp('human-monitor-command',{'command-line':f'sendkey {name} 40'});time.sleep(.06)
 v.key=key
 try:
  v.cmd('castctl usbkbd','UHCI HID activos: 1')
  v.cmd('mount usb0 /mnt/usb','Montado')
  v.cmd('cat /mnt/usb/HELLO.TXT','FAT32 externo')
  v.cmd('echo keyboard-after-read','keyboard-after-read')
 finally:v.close();os.environ['QEMU_EXTRA_ARGS']=old
print('OK: UHCI boot keyboard and USB FAT32 storage coexist')
