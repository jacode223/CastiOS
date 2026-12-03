"""One BIOS GRUB medium, two independent kernels and installer payloads."""
from pathlib import Path
import os,shutil,subprocess
root=Path(__file__).resolve().parent.parent
os.chdir(root)
def run(*args,**kw):subprocess.run(args,check=True,**kw)
run('bash','build.sh',env={**os.environ,'CASTIOS_I386_ONLY':'1'})
run('python3','tools/build_x64.py')
stage=root/'build/multiarch/iso'
if stage.exists():shutil.rmtree(stage)
shutil.copytree(root/'build/grub-live',stage)
x64=stage/'boot/x64';x64.mkdir()
shutil.copyfile(root/'build/x64/kernel64.bin',x64/'kernel64.bin')
shutil.copyfile(root/'build/x64/install-payload.iso',x64/'install.img')
config='''set timeout=8
set default=0
menuentry "CastiOS i386 - 32 bits" {
    set gfxpayload=1024x768x32
    source /boot/drive.cfg
    multiboot /boot/kernel.bin disk=$asmdisk
    module /boot/installer.iso
    module /boot/nasm32 nasm
    module /boot/zzcastic.bin castic
    module /boot/setup.bin setup
}
if cpuid -l; then
    menuentry "CastiOS x86-64 - experimental" {
        set gfxmode=1024x768x32
        set gfxpayload=keep
        multiboot /boot/x64/kernel64.bin
        module /boot/x64/install.img installer
    }
fi
'''
(stage/'boot/grub/grub.cfg').write_text(config)
bootstrap=root/'build/multiarch/bootstrap.cfg';bootstrap.write_text('search --file --set=root /boot/multiarch.tag\nnormal\n')
(stage/'boot/multiarch.tag').write_text('CastiOS i386 + x86-64\n')
g=Path(os.environ.get('GRUB_DIR','/usr/lib/grub/i386-pc'))
run('grub-mkimage','-d',str(g),'-O','i386-pc-eltorito','-p','/boot/grub','-c',str(bootstrap),'-o',str(stage/'boot/grub/eltorito.img'),'biosdisk','iso9660','multiboot','normal','search','search_fs_file','configfile','all_video','cpuid')
(root/'dist').mkdir(exist_ok=True)
run('xorriso','-as','mkisofs','-quiet','-R','-b','boot/grub/eltorito.img','-no-emul-boot','-boot-load-size','4','-boot-info-table','--grub2-boot-info','--grub2-mbr',str(g/'boot_hybrid.img'),'-o',str(root/'dist/CastiOS-Multiarch.iso'),str(stage))
print('Created dist/CastiOS-Multiarch.iso')
