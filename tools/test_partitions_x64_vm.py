"""Verify HSFS6 partition boundaries against actual IDE writes in QEMU."""
import json, os, select, shlex, subprocess, tempfile, time
from pathlib import Path
from hsfs6 import mkfs
ROOT = Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp); image = temp/'disk.img'; log = temp/'debug.log'
    mkfs(image, 32*1024*1024)
    # Two HSFS volumes and one unrelated partition, all on the same disk.
    from struct import pack_into
    raw = image.read_bytes()
    sectors = len(raw) // 512
    invalid_start, valid_start = 2048, 4096
    sibling_start = valid_start + sectors
    mbr = bytearray(512)
    mbr[510:] = b'\x55\xaa'
    for slot, kind, start, count in (
        (0, 0x83, invalid_start, 80),
        (1, 0x83, valid_start, sectors),
        (2, 0x07, sibling_start, 128),
    ):
        entry = 446 + 16 * slot
        mbr[entry+4] = kind
        pack_into('<II', mbr, entry+8, start, count)
    sibling = b'sibling!' * (128 * 512 // 8)
    with image.open('wb') as disk:
        disk.write(mbr)
        disk.seek(invalid_start * 512)
        disk.write(raw[:80 * 512])
        disk.seek(valid_start * 512)
        disk.write(raw)
        disk.write(sibling)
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
        out = command('volumes', 'x64> ')
        assert 'particion 2 LBA 4096 sectores 65536' in out, out
        out = command('mount 1', 'x64> ')
        assert 'ninguna copia valida' in out, out
        out = command('mount 2', 'x64> ')
        assert 'HSFS6 montado' in out, out
        out = command('echo persistente > /prueba', 'x64> ')
        assert 'guardado' in out, out
        assert 'HSFS6 montado' in command('mount 2', 'x64> ')
        assert 'persistente' in command('cat /prueba', 'x64> ')
    finally:
        vm.terminate()
        try: vm.wait(timeout=5)
        except subprocess.TimeoutExpired: vm.kill(); vm.wait()
    with image.open('rb') as disk:
        assert disk.read(512) == mbr
        disk.seek(invalid_start * 512)
        assert disk.read(80 * 512) == raw[:80 * 512]
        disk.seek(sibling_start * 512)
        assert disk.read() == sibling
    print('MBR x64: HSFS6 bounded mount, persistent write and neighboring sectors OK')
