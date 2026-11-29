"""Boot the actual compiler and exercise the Win95 desktop."""
import tempfile,time
from pathlib import Path
from fs_format import fresh,put,seal
from vm_harness import VM, ROOT
from PIL import Image
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);fs=fresh()
 put(fs,61,'vars.cas',b'// comment\nint counter = 0; int Total = 7; while(counter < 3) { counter += 1; } syscall(0,0,0,0,Total); return counter;')
 seal(fs);disk=p/'disk.img'
 with disk.open('wb') as f:
  f.truncate(32*1024*1024);f.write(fs);f.seek(8192*512);f.write(fs)
 v=VM(p,disk,memory=256)
 try:
  v.cmd('castic vars.cas vars.app','compilado')
  v.cmd('exec vars.app','EAX=3')
  v.cmd('castic desk.cas desk.app','compilado')
  off=len(v.out());v.type('exec desk.app');v.key('ret');time.sleep(.6)
  def shot(name):
   out=ROOT/'build'/name;v.qmp('screendump',{'filename':str(out.with_suffix('.ppm'))})
   im=Image.open(out.with_suffix('.ppm'));im.save(out.with_suffix('.png'));return im
  im=shot('desktop95');assert im.getpixel((200,300))==(0,128,128),im.getpixel((200,300))
  assert im.getpixel((240,110))==(0,0,128)
  position=[480,300]
  def click(x,y):
   while position != [x,y]:
    dx=max(-80,min(80,x-position[0]));dy=max(-80,min(80,y-position[1]))
    v.qmp('input-send-event',{'events':[{'type':'rel','data':{'axis':'x','value':dx}},{'type':'rel','data':{'axis':'y','value':dy}}]})
    position[0]+=dx;position[1]+=dy;time.sleep(.07)
   for down in (True,False):
    v.qmp('input-send-event',{'events':[{'type':'btn','data':{'down':down,'button':'left'}}]});time.sleep(.15)
  click(50,580)
  im=shot('desktop95-mouse-menu');assert im.getpixel((10,430))==(0,0,128)
  click(50,580)
  im=shot('desktop95-mouse-toggle');assert im.getpixel((10,430))==(0,128,128)
  click(660,116)
  im=shot('desktop95-mouse-close');assert im.getpixel((240,110))==(0,128,128)
  click(50,50)
  im=shot('desktop95-mouse-icon');assert im.getpixel((240,110))==(0,0,128)
  click(660,116);click(50,580);click(80,447)
  im=shot('desktop95-mouse-open');assert im.getpixel((240,110))==(0,0,128)
  assert im.getpixel((10,430))==(0,128,128)
  click(50,580);click(80,540)
  v.wait('EAX=0',off)
 finally:v.close()
print('OK: mouse-only Start toggle, close, icon, menu open and exit')
