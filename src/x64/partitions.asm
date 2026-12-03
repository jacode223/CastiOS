; Scan the selected disk's primary MBR entries. Validate the whole table
; before exposing a writable volume. EAX/EDX outputs are sector counts.
part64_scan:
    mov eax, [hs6_base]
    push rax
    push qword [hs6_total]
    mov dword [hs6_base], 0
    mov qword [hs6_total], 0
    cmp byte [ahci64_active], 1
    je .sata
    mov byte [hs6_probe_only], 1
    call hs6_identify
    mov byte [hs6_probe_only], 0
    jmp .restore
.sata:
    mov rax, [ahci64_sectors]
    clc
.restore:
    pop qword [hs6_total]
    pop rdx
    mov [hs6_base], edx
    jc .bad
    cmp rax, 0x10000000
    jbe .bounded
    mov eax, 0x10000000
.bounded:
    mov [part64_cap], eax
    xor eax, eax
    mov rdi, part64_sector
    call ata_read64
    jc .bad
    cmp word [part64_sector+510], 0xaa55
    jne .bad
    lea rsi, [part64_sector+446]
    xor ecx, ecx
.entry:
    cmp byte [rsi+4], 0
    je .next
    cmp byte [rsi+4], 0xee
    je .bad
    mov eax, [rsi+8]
    test eax, eax
    jz .bad
    mov edx, [rsi+12]
    test edx, edx
    jz .bad
    add edx, eax
    jc .bad
    cmp edx, [part64_cap]
    ja .bad
    lea rdi, [part64_sector+446]
.overlap:
    cmp rdi, rsi
    je .next
    cmp byte [rdi+4], 0
    je .prev
    cmp edx, [rdi+8]
    jbe .prev
    mov r8d, [rdi+8]
    add r8d, [rdi+12]
    cmp eax, r8d
    jb .bad
.prev:
    add rdi, 16
    jmp .overlap
.next:
    add rsi, 16
    inc ecx
    cmp ecx, 4
    jb .entry
    clc
    ret
.bad:
    stc
    ret

; EBX = zero-based slot. Do not mount extended containers.
part64_entry:
    mov eax, ebx
    shl eax, 4
    lea rsi, [part64_sector+446+rax]
    mov cl, [rsi+4]
    test cl, cl
    jz .bad
    cmp cl, 0x05
    je .bad
    cmp cl, 0x0f
    je .bad
    cmp cl, 0x85
    je .bad
    mov eax, [rsi+8]
    mov edx, [rsi+12]
    clc
    ret
.bad:
    stc
    ret

part64_list:
    call part64_scan
    jc part64_error
    xor ebx, ebx
    xor r12d, r12d
.loop:
    call part64_entry
    jc .next
    mov r14d, eax
    mov r15d, edx
    mov rsi, part64_label
    call puts
    lea eax, [rbx+1]
    call decimal
    mov rsi, part64_lba
    call puts
    mov eax, r14d
    call decimal
    mov rsi, part64_length
    call puts
    mov eax, r15d
    call decimal
    mov al, 10
    call putc
    inc r12d
.next:
    inc ebx
    cmp ebx, 4
    jb .loop
    test r12d, r12d
    jz part64_error
    ret

; RSI points to the one-character slot number.
part64_mount:
    movzx ebx, byte [rsi]
    sub ebx, '1'
    cmp ebx, 3
    ja part64_error
    cmp byte [rsi+1], 0
    jne part64_error
    push rbx
    call part64_scan
    pop rbx
    jc part64_error
    call part64_entry
    jc part64_error
    cmp edx, 80
    jb part64_error
    jmp hs6_mount_partition
part64_error:
    mov rsi, part64_bad
    jmp puts
part64_label db '  particion ',0
part64_lba db ' LBA ',0
part64_length db ' sectores ',0
part64_bad db 'Particion MBR primaria ausente, invalida o inaccesible.',10,0
part64_cap dd 0
part64_sector times 512 db 0
