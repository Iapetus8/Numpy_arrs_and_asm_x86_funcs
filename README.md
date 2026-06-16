## Running x86-64 assembly directly on NumPy arrays (Win64)

A simple way of getting extra access to numpy arrays by compiling asm into a dll.\
Requires: python, numpy.
Examples use fasm and Microsoft x64 calling convention
```
numpy array
    ↓
pointer through ctypes
    ↓
x86-64 function on shared memory ← load dll in python
    ↓
result written directly where np array is defined
```
Accessing the function from python
```
arr = np.ones(10, dtype=np.int64)
dll_with_funcs = ctypes.windll.LoadLibrary(DLL_PATH)

args = (ctypes.c_void_p(arr.ctypes.data), arr.size)  # passing length for convenience

dll_with_funcs.some_func(*args)  # operations...

print(arr)  # now arr is different
```

Making a dll in fasm:
```asm
format PE64 DLL
entry DllEntryPoint

include 'win64a.inc'

proc DllEntryPoint
    ...
endp
```

A simple example loop in fasm (with 4 arguments this time).
```asm
;super simple function
;equivalent to "for(int i = 0; i < length; i++) {result[i] = arr1[i]*arr2[i]}"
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
```
Export the function:
```asm
section '.edata' export data readable
  export  'example_functions.dll', multUint32s, 'multUint32s'
```
And a basic avx2 version in the file.

