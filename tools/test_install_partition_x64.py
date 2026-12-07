"""Install from live x64, load from the destination partition, and verify isolation."""
import json, os, select, shlex, struct, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def boot(image, cdrom, log, commands):
    args=['qemu-system-x86_64','-m','256','-accel','tcg','-display','none',
          '-serial','none','-monitor','none','-nic','none','-no-reboot','-boot','d',
          '-cdrom',str(cdrom),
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
            time.sleep(.04)
        qmp('human-monitor-command',{'command-line':'sendkey ret 35'})
        return wait(expected,start)
    try:
        assert select.select([vm.stdout], [], [], 15)[0], 'QMP greeting timeout'
        json.loads(vm.stdout.readline())
        qmp('qmp_capabilities')
        wait('x64> ')
        for line, expected in commands:
            out = command(line, 'x64> ')
            assert expected in out, out
    finally:
        vm.terminate()
        try: vm.wait(timeout=5)
        except subprocess.TimeoutExpired: vm.kill(); vm.wait()

def main():
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        image = temp/'disk.img'
        start, span = 4096, 65536
        end = start + span
        before = bytearray(b'Z' * (start * 512))
        before[:512] = bytes(512)
        before[510:512] = b'\x55\xaa'
        for slot, kind, lba, sectors in (
            (0, 0x07, 2048, 128),
            (1, 0x83, start, span),
            (2, 0x07, end, 128),
        ):
            struct.pack_into('<B3xII', before, 450 + 16 * slot, kind, lba, sectors)
        after = b'neighbor' * (128 * 512 // 8)
        with image.open('wb') as disk:
            disk.write(before)
            disk.seek(end * 512)
            disk.write(after)
        live = ROOT/'dist/CastiOS-x64-preview.iso'
        boot(image, live, temp/'install.log', [
            ('install p1 borrar', 'minimo 17 MiB'),
            ('install p2', 'Particion IDE MBR'),
            ('install p2 borrar', 'Particion instalada'),
            ('mount 2', 'HSFS6 montado'),
            ('echo persistente > prueba.txt', 'archivo guardado'),
        ])
        # This disc contains only GRUB, so the kernel must load from the hard disk.
        stage = temp/'grub-root'
        config = stage/'boot/grub/grub.cfg'
        config.parent.mkdir(parents=True)
        config.write_text(
            'insmod part_msdos\ninsmod iso9660\ninsmod multiboot\n'
            'set root=(hd0,msdos2)\nmultiboot /boot/kernel64.bin\nboot\n'
        )
        loader = temp/'loader.iso'
        args = ['grub-mkrescue', '-o', str(loader)]
        if os.environ.get('GRUB_DIR'):
            args += ['-d', os.environ['GRUB_DIR']]
        subprocess.run(args + [str(stage)], check=True)
        boot(image, loader, temp/'installed.log', [
            ('mount 2', 'HSFS6 montado'),
            ('cat prueba.txt', 'persistente'),
        ])
        with image.open('rb') as disk:
            assert disk.read(start * 512) == before
            disk.seek(start * 512 + 16 * 2048)
            assert disk.read(7) == b'\x01CD001\x01'
            disk.seek(end * 512)
            assert disk.read() == after
        print('Partition installation, GRUB boot, persistence and neighboring sectors OK')

if __name__ == '__main__':
    main()
