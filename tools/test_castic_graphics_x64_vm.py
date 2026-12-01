"""Boot a writable HSFS6 disk and create, run and recover CPL3 shells."""
import json, os, select, shlex, subprocess, tempfile, time
from pathlib import Path
from PIL import Image
from hsfs6 import mkfs, put
ROOT = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp); image = temp/'disk.img'; log = temp/'debug.log'
    mkfs(image, 32*1024*1024)
    cases = {
        'gfx': 'print demo;rect(100,100,300,100,32896);waitkey();print listo',
        'overflow': 'rect(4294967296,0,1,1,0);',
        'zero': 'rect(0,0,0,1,0);',
        'color': 'rect(0,0,1,1,16777216);',
        'missing': 'rect(0,0,1,1,0)',
        'trailing': 'rect(0,0,1,1,0);garbage',
        'huge': 'rect(0,0,1,1,0);'*15,
        'clip': 'rect(1020,760,65535,65535,16711680);waitkey();',
        'outside': 'rect(65535,65535,1,1,0);print NO_CONTINUAR',
    }
    for name, text in cases.items():
        (temp/name).write_text(text)
        put(image, '/'+name, temp/name)
    args=['qemu-system-x86_64','-m','256','-accel','tcg','-display','none',
          '-serial','none','-monitor','none','-nic','none','-no-reboot','-boot','d',
          '-cdrom',str(ROOT/'dist/CastiOS-x64-preview.iso'),
          '-drive',f'file={image},format=raw,if=ide,index=0',
          '-qmp','stdio','-debugcon','file:'+str(log)]
    args += shlex.split(os.environ.get('QEMU_EXTRA_ARGS',''))
    vm=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
    def qmp(cmd, args=None):
        vm.stdin.write((json.dumps({'execute':cmd,'arguments':args or {}})+'\n').encode())
        while True:
            assert select.select([vm.stdout],[],[],15)[0], 'QMP timeout'
            answer=json.loads(vm.stdout.readline())
            assert 'error' not in answer, answer
            if 'return' in answer: return answer['return']
    def wait(needle,start=0):
        for _ in range(1200):
            data=log.read_text(errors='replace') if log.exists() else ''
            if needle in data[start:]: return data[start:]
            time.sleep(.02)
        raise AssertionError((needle,data[-2000:]))
    def command(line, expected):
        start=len(log.read_text())
        for ch in line:
            key={' ':'spc','/':'slash','.':'dot','-':'minus','>':'shift-dot'}.get(ch,ch)
            qmp('human-monitor-command',{'command-line':f'sendkey {key} 35'})
            time.sleep(.025)
        qmp('human-monitor-command',{'command-line':'sendkey ret 35'})
        return wait(expected,start)
    try:
        assert select.select([vm.stdout],[],[],15)[0]
        json.loads(vm.stdout.readline()); qmp('qmp_capabilities'); wait('x64> ')
        command('mount','HSFS6 montado')
        for name in ('overflow','zero','color','missing','trailing'):
            out=command(f'castic /{name} /reject', 'x64> ')
            assert 'sintaxis invalida' in out, out
            assert 'No se puede cargar' in command('shell run /reject','x64> ')
        assert 'excede 511' in command('castic /huge /reject','x64> ')
        assert 'No se puede cargar' in command('shell run /reject','x64> ')
        assert 'compilado' in command('castic /gfx /paint','x64> ')
        command('shell run /paint','demo\n')
        time.sleep(.2)
        shot=temp/'screen.ppm'
        qmp('screendump',{'filename':str(shot)})
        im=Image.open(shot).convert('RGB')
        assert im.getpixel((105,105))==(0,128,128)
        start=log.stat().st_size
        qmp('human-monitor-command',{'command-line':'sendkey q 35'})
        assert 'listo' in wait('x64> ',start)
        assert 'compilado' in command('castic /clip /edge','x64> ')
        # No debug output until a key is pressed; launch without waiting for shell.
        start=log.stat().st_size
        for key in ['s','h','e','l','l','spc','r','u','n','spc','slash','e','d','g','e','ret']:
            qmp('human-monitor-command',{'command-line':f'sendkey {key} 35'})
            time.sleep(.15)
        wait('shell run /edge\n',start)
        time.sleep(.2)
        qmp('screendump',{'filename':str(shot)})
        im=Image.open(shot).convert('RGB')
        assert im.getpixel((1023,767))==(255,0,0), (im.size,im.getpixel((1023,767)),log.read_text()[-1500:])
        qmp('human-monitor-command',{'command-line':'sendkey q 35'})
        wait('x64> ',start)
        assert 'compilado' in command('castic /outside /bounds','x64> ')
        out=command('shell run /bounds','x64> ')
        assert 'recuperada' in out and 'NO_CONTINUAR' not in out, out
        print('Castic x64: graphics, input, clipping, errors and atomic compilation OK')
    finally:
        vm.terminate()
        try: vm.wait(timeout=5)
        except subprocess.TimeoutExpired: vm.kill(); vm.wait()
