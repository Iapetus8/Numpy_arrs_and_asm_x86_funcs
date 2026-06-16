format PE64 DLL
entry DllEntryPoint

include 'win64a.inc'


section '.text' code readable executable

proc DllEntryPoint hinstDLL,fdwReason,lpvReserved
        mov     eax,TRUE
        ret
endp



;super simple function, equivallent to "for(int i = 0; i < length; i++) {result[i] = arr1[i]*arr2[i]}"
proc multUint32s
    ; Windows x64 calling convention   RCX = arr1, RDX = arr2, R8 = result, R9 = length
    mov     r10, rdx    ; preserve arr2 pointer, mul overwrites rdx

.loop:
    mov     eax, [rcx]
    mul     dword [r10]
    mov     [r8], eax

    add     rcx, 4
    add     r10, 4
    add     r8, 4

    dec     r9
    jnz     .loop

    ret
endp



; AVX2 optimisation attempt at the insane task of multiplying (it's actually memory bound)
proc multUint32sSIMD
    mov   r10, rdx    ; rdx is sometimes clobbered
    align 32
    xor r11, r11   ; r11 - byte offset for all arrays
    cmp r9, 16
    jb .remainders

.bigloop:  ; process 16 values 4 bytes each (i guess it could be unrolled more)
    ;prefetcht0 [rcx + r11 + 256]   ; these make no difference
    ;prefetcht0 [r10 + r11 + 256]   ; the os is probably good at prefetching already

    vmovdqu  ymm0, [rcx + r11]  ; works with the non-aligned numpy memory alignment
    vmovdqu  ymm1, [r10 + r11]
    vpmulld  ymm2, ymm0, ymm1  ; 8 parallel uint32 multiplications
    vmovdqu  [r8 + r11], ymm2
    vmovdqu  ymm3, [rcx + r11 + 32]
    vmovdqu  ymm4, [r10 + r11 + 32]
    vpmulld  ymm5, ymm3, ymm4
    vmovdqu  [r8 + r11 + 32], ymm5

    add r11, 64
    sub r9, 16
    cmp r9, 16
    jge .bigloop

.remainders:  ; deal with the remainders (less than 16)
    test    r9, r9
    jz      .done

    mov     eax, [rcx + r11]
    imul    eax, [r10 + r11]
    mov     [r8 + r11], eax

    add     r11, 4
    dec     r9
    jmp     .remainders

.done:
    vzeroupper   ; Saving overhead from transition AVX2 to SSE
    ret
endp


section '.edata' export data readable
                          ; !!In order to export a function under a name it's got to be included here
  export  'example_functions.dll', multUint32s, '_multUint32s', multUint32sSIMD, '_multUint32sSIMD'



; Relocation section, the PE format needs it apparently, it's copied from elsewhere
section '.reloc' fixups data readable discardable

  if $=$$
    dd 0,8              ; if there are no fixups, generate dummy entry
  end if
