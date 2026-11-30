"""Named graphics API parameters, all requested wrappers and text literals."""
import tempfile,time
from pathlib import Path
from fs_format import fresh,put,seal
from vm_harness import VM,ROOT
from PIL import Image
cases={
 'coords': 'use desk; int mouse_x = 0; int mouse_y = 0; int cursor_position = 0; mousex(); mousey(); cursor(); return cursor_position;',
 'x': 'use desk; int mouse_x = 0; mousex(); return mouse_x;',
 'y': 'use desk; int mouse_y = 0; mousey(); return mouse_y;',
 'literal': "int value = 'Hola'; return value;",
 'long': "int value = '12345'; return value;",
 'plain': 'int color = 42; int a = 1; return color;',
 'event': 'use desk; int input_event = 0; event(); return input_event;',
 'aliases': 'use desk; int color = 42; int c = 9; return color;',
}
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);fs=fresh()
 for i,(name,body) in enumerate(cases.items(),60):put(fs,i,name+'.cas',body.encode())
 seal(fs);disk=p/'disk.img'
 with disk.open('wb') as f:f.truncate(32*1024*1024);f.write(fs);f.seek(8192*512);f.write(fs)
 v=VM(p,disk,memory=256)
 try:
  for name in cases:v.cmd('castic '+name+'.cas '+name+'.app','sintaxis invalida' if name=='long' else 'compilado')
  for name,value in [('coords',19661280),('x',480),('y',300),('literal',1634496328),('plain',42),('aliases',9)]:v.cmd('exec '+name+'.app','EAX='+str(value))
  off=len(v.out());v.type('exec event.app');v.key('ret');v.key('q');v.wait('EAX=113',off)
  v.cmd('castic gfxdemo.cas api.app','compilado')
  off=len(v.out());v.type('exec api.app');v.key('ret');time.sleep(.4)
  pic=ROOT/'build/graphics-api.ppm';v.qmp('screendump',{'filename':str(pic)})
  im=Image.open(pic);assert im.getpixel((105,105))==(192,192,192)
  assert any(rgb==(0,0,0) for _,rgb in im.crop((110,120,142,136)).getcolors())
  v.qmp('input-send-event',{'events':[{'type':'btn','data':{'down':True,'button':'left'}}]});time.sleep(.2)
  v.qmp('screendump',{'filename':str(pic)})
  im2=Image.open(pic);assert im.crop((110,120,142,136)).tobytes()!=im2.crop((110,120,142,136)).tobytes()
  v.key('q');v.wait('EAX=0',off)
 finally:v.close()
print('OK: rectangle, text, mousex/y, cursor, event, named aliases and packed text literals')

# Exercise the assembly seeding path, independently of fs_format.fresh().
with tempfile.TemporaryDirectory() as tmp:
 v=VM(Path(tmp),memory=256)
 try:v.cmd('castic /gfxdemo.cas /demo.app','compilado')
 finally:v.close()
print('OK: new Live root includes the library and gfxdemo.cas')
