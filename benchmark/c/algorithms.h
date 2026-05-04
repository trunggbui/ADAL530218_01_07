#ifndef ALGORITHMS_H
#define ALGORITHMS_H

/* All functions sort arr[0..n-1] in-place (ascending).
   Prefixed with bm_ to avoid conflicts with macOS stdlib mergesort/heapsort. */

void bm_quicksort  (double *arr, int n);
void bm_mergesort  (double *arr, int n);
void bm_heapsort   (double *arr, int n);
void algorithm1    (double *arr, int n);
void algorithm2    (double *arr, int n);
void algorithm3    (double *arr, int n);

#endif
