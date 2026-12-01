; Bounded, pointer-free graphics ABI. Arguments RDI, RSI, RDX are uint32.
%macro gfx_save 0
 push rbx
 push rcx
 push rdx
 push rsi
 push rdi
 push r8
 push r9
 push r10
 push r11
 push r12
 push r13
 push r14
 push r15
%endmacro
%macro gfx_restore 0
 pop r15
 pop r14
 pop r13
 pop r12
 pop r11
 pop r10
 pop r9
 pop r8
 pop rdi
 pop rsi
 pop rdx
 pop rcx
 pop rbx
 iretq
%endmacro
gfx64_rect_sys:
 gfx_save
 call gfx64_rect
 gfx_restore
gfx64_text_sys:
 gfx_save
 call gfx64_text
 gfx_restore
gfx64_cursor_sys:
 cmp byte [mouse64_ready], 1
 jne gfx64_no_mouse
 mov eax, [mouse64_y]
 shl eax, 16
 or eax, [mouse64_x]
 iretq
gfx64_no_mouse:
 mov rax, -19
 iretq
; Encode RGB24 according to the framebuffer masks supplied by GRUB.
gfx64_color:
 mov r11d, edx
 mov r10d, edx
 shr r10d, 16
 and r10d, 255
 mov ecx, [boot_info]
 movzx ecx, byte [rcx+112]
 shl r10d, cl
 mov eax, r11d
 shr eax, 8
 and eax, 255
 mov ecx, [boot_info]
 movzx ecx, byte [rcx+114]
 shl eax, cl
 or r10d, eax
 and r11d, 255
 mov ecx, [boot_info]
 movzx ecx, byte [rcx+116]
 shl r11d, cl
 or r10d, r11d
 mov edx, r10d
 ret
gfx64_rect:
 cmp byte [fb64_active], 1
 jne gfx64_nodev
 cmp byte [multi_active], 0
 jne gfx64_busy
 movzx r8d, di
 shr edi, 16
 mov r9d, edi
 movzx r12d, si
 shr esi, 16
 mov r13d, esi
 test r12d, r12d
 jz gfx64_invalid
 test r13d, r13d
 jz gfx64_invalid
 mov eax, [fb64_width]
 sub eax, r8d
 jbe gfx64_invalid
 cmp r12d, eax
 cmova r12d, eax
 mov eax, [fb64_height]
 sub eax, r9d
 jbe gfx64_invalid
 cmp r13d, eax
 cmova r13d, eax
 call gfx64_color
 mov eax, r9d
 imul rax, [fb64_pitch]
 lea rax, [rax+r8*4]
 add rax, [fb64_base]
 mov rdi, rax
.row:
 push rdi
 mov ecx, r12d
 mov eax, edx
 cld
 rep stosd
 pop rdi
 add rdi, [fb64_pitch]
 dec r13d
 jnz .row
 xor eax, eax
 ret
gfx64_text:
 cmp byte [fb64_active], 1
 jne gfx64_nodev
 cmp byte [multi_active], 0
 jne gfx64_busy
 mov r14d, edi
 mov eax, edi
 xor r12d, r12d
.validate:
 test al, al
 jz .checked
 cmp al, 32
 jb gfx64_invalid
 cmp al, 126
 ja gfx64_invalid
 inc r12d
 shr eax, 8
 jmp .validate
.checked:
 test r12d, r12d
 jz gfx64_invalid
 movzx r8d, si
 shr esi, 16
 mov r9d, esi
 lea eax, [r8+r12*8]
 cmp eax, [fb64_width]
 ja gfx64_invalid
 lea eax, [r9+16]
 cmp eax, [fb64_height]
 ja gfx64_invalid
 call gfx64_color
 mov eax, r9d
 imul rax, [fb64_pitch]
 lea rax, [rax+r8*4]
 add rax, [fb64_base]
 mov r15, rax
.char:
 movzx ebx, r14b
 shl ebx, 4
 add rbx, fb64_font
 mov rdi, r15
 mov r13d, 16
.row:
 movzx r11d, byte [rbx]
 xor ecx, ecx
.pixel:
 test r11b, 128
 jz .skip
 mov [rdi+rcx*4], edx
.skip:
 shl r11b, 1
 inc ecx
 cmp ecx, 8
 jb .pixel
 inc rbx
 add rdi, [fb64_pitch]
 dec r13d
 jnz .row
 add r15, 32
 shr r14d, 8
 dec r12d
 jnz .char
 xor eax, eax
 ret
gfx64_invalid:
 mov rax, -22
 ret
gfx64_nodev:
 mov rax, -19
 ret
gfx64_busy:
 mov rax, -16
 ret
