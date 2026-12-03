import subprocess,time,json,select,tempfile,os,shlex
from pathlib import Path
from PIL import Image

# Requires QEMU and Pillow; execute from the project root after make x64.
with tempfile.TemporaryDirectory() as tmp:
 log=Path(tmp)/'log'; shot=Path(tmp)/'screen.ppm'
 args=['qemu-system-x86_64','-accel','tcg','-display','none','-serial','none','-monitor','none','-nic','none','-no-reboot','-boot','d','-cdrom','dist/CastiOS-x64-preview.iso','-qmp','stdio','-debugcon','file:'+str(log)]+shlex.split(os.environ.get('QEMU_EXTRA_ARGS',''))
 p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 def qmp(cmd,args=None):
  p.stdin.write((json.dumps({'execute':cmd,'arguments':args or {}})+'\n').encode());p.stdin.flush()
  while True:
   line=json.loads(p.stdout.readline())
   if 'error' in line: raise Exception(line)
   if 'return' in line:return line['return']
 try:
  json.loads(p.stdout.readline());qmp('qmp_capabilities')
  for _ in range(300):
   if log.exists() and 'x64> ' in log.read_text(errors='replace'):break
   time.sleep(.1)
  else:raise Exception('No boot '+log.read_text(errors='replace'))
  def command(text):
   for key in text:
    qmp('human-monitor-command',{'command-line':f'sendkey {key} 20'})
    time.sleep(.04)
   qmp('human-monitor-command',{'command-line':'sendkey ret 20'})
   time.sleep(.4)
  command('syscheck')
  output=log.read_text(errors='replace')
  assert 'XYProceso CPL3 terminado con EAX=0' in output, output
  command('gfxdemo')
  qmp('screendump',{'filename':str(shot)})
  im=Image.open(shot).convert('RGB')
  assert im.size==(1024,768), im.size
  assert im.getpixel((105,105))==(0,128,128), im.getpixel((105,105))
  assert im.getpixel((399,199))==(0,128,128)
  ink=[im.getpixel((x,y)) for y in range(120,136) for x in range(110,142)]
  assert sum(p==(255,255,255) for p in ink)>30, 'missing text'
  assert all(p in ((255,255,255),(0,128,128)) for p in ink)
  qmp('human-monitor-command',{'command-line':'sendkey q 20'})
  time.sleep(.4)
  output=log.read_text(errors='replace')
  assert 'x64> gfxdemo\nProceso CPL3 terminado con EAX=0' in output, output
  print('CPL3 graphics: rectangle, text, cursor, invalid arguments and exit OK')
 finally:
  p.terminate();p.wait(timeout=5)
