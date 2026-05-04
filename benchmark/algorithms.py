"""
All 6 sorting algorithms from the paper.
  - Quicksort  : pivot = element closest to arithmetic mean
  - Mergesort  : standard bottom-up iterative
  - Heapsort   : standard
  - Algorithm 1: first approach (ascending runs)
  - Algorithm 2: second approach (monotonic runs)
  - Algorithm 3: third approach (main proposed algorithm)
"""

import math
import sys

sys.setrecursionlimit(10_000_000)


# ──────────────────────────────────────────────
# Quicksort  (pivot = closest element to mean)
# ──────────────────────────────────────────────

def _partition(arr, lo, hi, pivot_val):
    # Move the pivot element to end first
    pivot_idx = lo
    for i in range(lo, hi + 1):
        if arr[i] == pivot_val:
            pivot_idx = i
            break
    arr[pivot_idx], arr[hi] = arr[hi], arr[pivot_idx]
    pivot = arr[hi]
    i = lo - 1
    for j in range(lo, hi):
        if arr[j] <= pivot:
            i += 1
            arr[i], arr[j] = arr[j], arr[i]
    arr[i + 1], arr[hi] = arr[hi], arr[i + 1]
    return i + 1


def _quicksort(arr, lo, hi):
    stack = [(lo, hi)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        mean = sum(arr[lo:hi + 1]) / (hi - lo + 1)
        pivot_val = min(arr[lo:hi + 1], key=lambda x: abs(x - mean))
        p = _partition(arr, lo, hi, pivot_val)
        stack.append((lo, p - 1))
        stack.append((p + 1, hi))


def quicksort(arr):
    a = arr[:]
    _quicksort(a, 0, len(a) - 1)
    return a


# ──────────────────────────────────────────────
# Mergesort  (bottom-up iterative)
# ──────────────────────────────────────────────

def mergesort(arr):
    a = arr[:]
    n = len(a)
    width = 1
    while width < n:
        for i in range(0, n, 2 * width):
            lo = i
            mid = min(i + width, n)
            hi = min(i + 2 * width, n)
            left = a[lo:mid]
            right = a[mid:hi]
            li = ri = 0
            for k in range(lo, hi):
                if li < len(left) and (ri >= len(right) or left[li] <= right[ri]):
                    a[k] = left[li]; li += 1
                else:
                    a[k] = right[ri]; ri += 1
        width *= 2
    return a


# ──────────────────────────────────────────────
# Heapsort
# ──────────────────────────────────────────────

def _heapify(arr, n, i):
    while True:
        largest = i
        l, r = 2 * i + 1, 2 * i + 2
        if l < n and arr[l] > arr[largest]:
            largest = l
        if r < n and arr[r] > arr[largest]:
            largest = r
        if largest == i:
            break
        arr[i], arr[largest] = arr[largest], arr[i]
        i = largest


def heapsort(arr):
    a = arr[:]
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        _heapify(a, n, i)
    for i in range(n - 1, 0, -1):
        a[0], a[i] = a[i], a[0]
        _heapify(a, i, 0)
    return a


# ──────────────────────────────────────────────
# Shared helpers (Merge_M, Merge_M2, Merge_Inv)
# ──────────────────────────────────────────────

def _merge_m(A, p, q, r, B):
    n1 = B[q] - B[p]
    n2 = B[r] - B[q]
    L = [A[B[p] + i + 1] for i in range(n1)] + [float("inf")]
    R = [A[B[q] + i + 1] for i in range(n2)] + [float("inf")]
    i = j = 0
    for k in range(n1 + n2):
        if L[i] <= R[j]:
            A[B[p] + k + 1] = L[i]; i += 1
        else:
            A[B[p] + k + 1] = R[j]; j += 1


def _merge_m2(A, p, q, r, B):
    n1 = B[q] - B[p]
    n2 = B[r] - B[q]
    cc = A[B[q]] - A[B[p] + 1]
    ct = A[B[r]] - A[B[q] + 1]
    contL = 1 if cc > 0 else -1
    contR = 1 if ct > 0 else -1
    if contL == 1:
        L = [A[B[p] + i + 1] for i in range(n1)] + [float("inf")]
    else:
        L = [A[B[q] - i] for i in range(n1)] + [float("inf")]
    if contR == 1:
        R = [A[B[q] + i + 1] for i in range(n2)] + [float("inf")]
    else:
        R = [A[B[r] - i] for i in range(n2)] + [float("inf")]
    i = j = 0
    for k in range(n1 + n2):
        if L[i] <= R[j]:
            A[B[p] + k + 1] = L[i]; i += 1
        else:
            A[B[p] + k + 1] = R[j]; j += 1


def _merge_inv(L, R, A, B, t):
    left_end = len(L)
    right_end = len(R)
    il = ir = 0
    for j in range(B[t - 1] + 1, B[t] + 1):
        lv = L[il] if il < left_end else float("inf")
        rv = R[right_end - 1 - ir] if ir < right_end else float("inf")
        if lv <= rv:
            A[j] = lv; il += 1
        else:
            A[j] = rv; ir += 1


# ──────────────────────────────────────────────
# Algorithm 1  (first approach)
# ──────────────────────────────────────────────

def algorithm1(arr):
    A = arr[:]
    n = len(A)
    if n <= 1:
        return A
    B = [-1] * (n + 1)
    t = 0
    for i in range(n - 1):
        if A[i + 1] < A[i]:
            t += 1; B[t] = i
    k = t + 1
    B[t + 1] = n - 1
    while k > 1:
        t = 0
        for i in range(0, k - 1, 2):
            _merge_m(A, i, i + 1, i + 2, B)
            t += 1; B[t] = B[i + 2]
        B[t + 1] = n - 1
        k = math.ceil(k / 2)
    return A


# ──────────────────────────────────────────────
# Algorithm 2  (second approach)
# ──────────────────────────────────────────────

def algorithm2(arr):
    A = arr[:]
    n = len(A)
    if n <= 1:
        return A
    B = [-1] * (n + 1)
    t = 0
    cont = -1
    if A[0] <= A[1]:
        cont = 1
    for i in range(n - 2):
        if cont * A[i + 1] < cont * A[i]:
            t += 1; B[t] = i
            cont = -1
            if A[i + 1] <= A[i + 2]:
                cont = 1
    if cont * A[n - 1] < cont * A[n - 2]:
        t += 1; B[t] = n - 2
    k = t + 1
    B[t + 1] = n - 1
    while k > 1:
        t = 0
        i = 0
        while i < k - 1:
            _merge_m2(A, i, i + 1, i + 2, B)
            t += 1; B[t] = B[i + 2]; i += 2
        if i < k:
            t += 1; B[t] = B[i + 1]
        B[t + 1] = n - 1
        k = math.ceil(k / 2)
    return A


# ──────────────────────────────────────────────
# Algorithm 3  (main proposed algorithm)
# ──────────────────────────────────────────────

def algorithm3(arr):
    A = arr[:]
    n = len(A)
    if n <= 1:
        return A
    B = [-1] * (n + 1)
    t = 0
    inc = float("-inf")
    dec = float("inf")
    L, R = [], []
    i = 0
    while i <= n - 2:
        x = A[i]
        if inc <= x <= dec:
            if x <= A[i + 1]:
                inc = x; L.append(x)
            else:
                dec = x; R.append(x)
            i += 1
        else:
            if inc <= x:
                inc = x; L.append(x); i += 1
            elif dec >= x:
                dec = x; R.append(x); i += 1
            else:
                t += 1; B[t] = i - 1
                _merge_inv(L, R, A, B, t)
                L, R = [], []
                inc, dec = float("-inf"), float("inf")
    t += 1
    B[t] = n - 2
    last = A[n - 1]
    if L and last >= L[-1]:
        L.append(last); B[t] = n - 1
    elif R and last <= R[-1]:
        R.append(last); B[t] = n - 1
    elif not L:
        L.append(last); B[t] = n - 1
    elif not R:
        R.append(last); B[t] = n - 1
    _merge_inv(L, R, A, B, t)
    k = t
    if B[t] == n - 2:
        B[t + 1] = n - 1; k = t + 1
    while k > 1:
        t = 0; i = 0
        while i < k - 1:
            _merge_m(A, i, i + 1, i + 2, B)
            t += 1; B[t] = B[i + 2]; i += 2
        if i < k:
            t += 1; B[t] = B[i + 1]
        B[t + 1] = n - 1
        k = math.ceil(k / 2)
    return A


ALGORITHMS = {
    "Quicksort":   quicksort,
    "Mergesort":   mergesort,
    "Heapsort":    heapsort,
    "Algorithm 1": algorithm1,
    "Algorithm 2": algorithm2,
    "Algorithm 3": algorithm3,
}
