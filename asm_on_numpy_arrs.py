import ctypes
import numpy as np
import os
import time


class AssemblyFunc:
    def __init__(self, func, supported_types=None, use_cache=False):
        self.func = func
        self.supported_types = supported_types  # for some validation
        self.cache_on = use_cache  # flag for benching stuff without python overhead (same args will be used until turned off)
        self.cache = None

    def __call__(self, *args: np.ndarray):
        """args need to be numpy arrays"""
        if self.cache_on and self.cache is not None:
            self.func(*self.cache)  # Removes python overhead in benching small arrays
            return
        # [some validation here]
        pointers = [ctypes.c_void_p(arg.ctypes.data) for arg in args]
        lengths = [arg.size for arg in args]

        if self.cache_on: self.cache = pointers + lengths  # Cache args
        self.func(*(pointers + lengths))       # Passing the pointers to arrays and their lengths

def bench(func, *args: np.ndarray, how_many_times=50):
    times = []
    for _ in range(5): func(*args)  # warmup
    for _ in range(how_many_times):
        start = time.perf_counter()
        func(*args)
        times.append(time.perf_counter() - start)

    return np.min(times)*1000, np.mean(times)*1000  # in miliseconds


if __name__ == "__main__":
    SCRIPT_PATH = os.path.dirname(os.path.abspath(__file__))
    dll_path = os.path.join(SCRIPT_PATH, "example_functions.DLL")

    dll_with_funcs = ctypes.windll.LoadLibrary(dll_path)
    dll_with_funcs._multUint32s.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]
    dll_with_funcs._multUint32sSIMD.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]

    n = 10**5
    arr1 = np.random.randint(1, 65000, n, dtype=np.uint32)
    arr2 = np.random.randint(1, 65000, n, dtype=np.uint32)
    result_asm = np.zeros(n, dtype=np.uint32)

    mult_uint32s_asm = AssemblyFunc(dll_with_funcs._multUint32s, use_cache=False)  # Very simple asm loop
    mult_uint32s_simd = AssemblyFunc(dll_with_funcs._multUint32sSIMD, use_cache=False)  # An attempt at some optimisation

    # Assert result
    mult_uint32s_asm(arr1, arr2, result_asm)
    assert(np.all(result_asm == arr1*arr2))

    result_asm[:] = 0
    mult_uint32s_simd(arr1, arr2, result_asm)
    assert(np.all(result_asm == arr1*arr2))

    np_times = bench(lambda a, b: a * b, arr1, arr2)  # bench() returns minimum and average time of a couple of runs of a given function
    simple_loop_times = bench(mult_uint32s_asm, arr1, arr2, result_asm)
    simd_times = bench(mult_uint32s_simd, arr1, arr2, result_asm)
    print("Arrays' size:", n)
    print(f"Numpy          min: {np_times[0]:.4f} ms, avg: {np_times[1]:.4f}")
    print(f"Assembly       min: {simple_loop_times[0]:.4f} ms, avg: {simple_loop_times[1]:.4f}")
    print(f"Assembly simd  min: {simd_times[0]:.4f} ms, avg: {simd_times[1]:.4f}")

    # Not a fair test, just one showing that there is some room for custom functions (use_cache=True to exclude python overhead)
