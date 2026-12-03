"""UHCI boot HID keyboard+mouse, real USB transfers and desktop input."""
import os,tempfile,time
from pathlib import Path
from vm_harness import VM,ROOT
from PIL import Image
old=os.environ.get('QEMU_EXTRA_ARGS','')
os.environ['QEMU_EXTRA_ARGS']=old+(' -machine pc,i8042=off' if os.environ.get('USB_ONLY') else '')+' -device piix3-usb-uhci,id=uhci -device usb-kbd,id=uk,bus=uhci.0,port=1 -device usb-mouse,id=um,bus=uhci.0,port=2'
with tempfile.TemporaryDirectory() as tmp:
 v=VM(Path(tmp),memory=256)
 # Hold emulated keys longer than the HID endpoint polling interval.
 def key(name):
  v.qmp('human-monitor-command',{'command-line':f'sendkey {name} 40'});time.sleep(.06)
 v.key=key
 try:
  assert 'HID: 2 interfaz(es)' in v.out(),v.out()
  v.cmd('echo usb-ok','usb-ok')
  v.cmd('echo SHIFT','SHIFT')
  v.cmd('castctl usbkbd','UHCI HID activos: 2')
  v.cmd('castic /desk.cas /desk.app','compilado')
  off=len(v.out());v.type('exec /desk.app');v.key('ret');time.sleep(.4)
  pos=[480,300]
  def click(x,y):
   while pos!=[x,y]:
    dx=max(-70,min(70,x-pos[0]));dy=max(-70,min(70,y-pos[1]))
    v.qmp('human-monitor-command',{'command-line':f'mouse_move {dx} {dy}'})
    pos[0]+=dx;pos[1]+=dy;time.sleep(.08)
   for b in (1,0):v.qmp('human-monitor-command',{'command-line':f'mouse_button {b}'});time.sleep(.15)
  click(50,580)
  pic=ROOT/'build/usb-hid-desktop.ppm';v.qmp('screendump',{'filename':str(pic)})
  im=Image.open(pic);assert im.getpixel((10,430))==(0,0,128)
  click(80,540);v.wait('EAX=0',off)
  v.qmp('device_del',{'id':'um'});time.sleep(.3)
  v.cmd('echo mouse-gone','mouse-gone')
  v.qmp('input-send-event',{'events':[{'type':'key','data':{'down':True,'key':{'type':'qcode','data':'shift'}}}]})
  time.sleep(.15)
  v.qmp('device_del',{'id':'uk'});time.sleep(.3)
  if not os.environ.get('USB_ONLY'):
   v.cmd('echo ps2-back','ps2-back')
   v.cmd('castctl usbscan','HID: 0 interfaz(es)')
  v.qmp('device_add',{'driver':'usb-kbd','id':'uk2','bus':'uhci.0','port':'1'})
  v.qmp('device_add',{'driver':'usb-mouse','id':'um2','bus':'uhci.0','port':'2'})
  time.sleep(1)
  v.cmd('castctl usbkbd','UHCI HID activos: 2')
  v.cmd('echo reconnect-ok','reconnect-ok')
 finally:
  (ROOT/'build/usb-uhci-test.log').write_text(v.out());v.close();os.environ['QEMU_EXTRA_ARGS']=old
print('OK: UHCI auto detection, keyboard, Shift, USB desktop mouse, unplug, rescan and reconnect')
