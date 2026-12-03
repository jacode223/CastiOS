import json,os,shlex,subprocess,tempfile,time,select
from pathlib import Path
root=Path(__file__).resolve().parent.parent
for cpu,entry,prompt in [('qemu64',0,'CastiOS> '),('qemu64',1,'x64> '),('pentium3',0,'CastiOS> ')]:
 with tempfile.TemporaryDirectory() as tmp:
  log=Path(tmp)/'log'
  p=subprocess.Popen(['qemu-system-x86_64','-cpu',cpu,'-m','256','-display','none','-serial','none','-nic','none','-boot','d','-cdrom',str(root/'dist/CastiOS-Multiarch.iso'),'-qmp','stdio','-debugcon','file:'+str(log)]+shlex.split(os.environ.get('QEMU_EXTRA_ARGS','')),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  def read():
   assert select.select([p.stdout],[],[],10)[0],'QMP timeout'
   return json.loads(p.stdout.readline())
  def qmp(cmd,args={}):
   p.stdin.write((json.dumps({'execute':cmd,'arguments':args})+'\n').encode());p.stdin.flush()
   while True:
    r=read()
    assert 'error' not in r,r
    if 'return' in r:return r['return']
  try:
   read();qmp('qmp_capabilities');time.sleep(3)
   if entry:qmp('human-monitor-command',{'command-line':'sendkey down 50'});time.sleep(.2)
   qmp('human-monitor-command',{'command-line':'sendkey ret 50'})
   for _ in range(250):
    if prompt in log.read_text(errors='replace'):break
    time.sleep(.1)
   else:raise AssertionError(log.read_text(errors='replace'))
   regs=qmp('human-monitor-command',{'command-line':'info registers'})
   assert ('CS64' in regs)==bool(entry),regs
   print('OK',cpu,prompt,flush=True)
  finally:p.terminate();p.wait(timeout=5)
