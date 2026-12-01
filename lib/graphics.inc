; Shared NASM source API. Select BITS 32 or BITS 64 before including.
; All coordinates use x|(y<<16); size uses width|(height<<16).
; Result in EAX/RAX. Other argument registers may change. Not Linux ABI.
%macro gfx_rectangle 3
%if __BITS__ = 64
 mov eax, 32
 mov edi, %1
 mov esi, %2
%else
 mov eax, 21
 mov ebx, %1
 mov ecx, %2
%endif
 mov edx, %3
 int 0x80
%endmacro
%macro gfx_text 3
%if __BITS__ = 64
 mov eax, 33
 mov edi, %1
 mov esi, %2
%else
 mov eax, 23
 mov ebx, %1
 mov ecx, %2
%endif
 mov edx, %3
 int 0x80
%endmacro
%macro gfx_cursor 0
%if __BITS__ = 64
 mov eax, 34
%else
 mov eax, 25
 mov ebx, 4
%endif
 int 0x80
%endmacro
