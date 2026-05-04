#include "algorithms.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <float.h>

/* ═══════════════════════════════════════════════════════════════════════════
   Shared utilities
   ═══════════════════════════════════════════════════════════════════════════ */

static inline void swap(double *a, double *b) {
    double t = *a; *a = *b; *b = t;
}

static inline int ceil_div2(int k) { return (k + 1) / 2; }


/* ═══════════════════════════════════════════════════════════════════════════
   Quicksort  — pivot = element closest to arithmetic mean of sub-array
   (iterative, explicit stack)
   ═══════════════════════════════════════════════════════════════════════════ */

static int partition_mean(double *arr, int lo, int hi) {
    double sum = 0.0;
    for (int i = lo; i <= hi; i++) sum += arr[i];
    double mean = sum / (hi - lo + 1);

    int    pivot_idx  = lo;
    double min_diff   = fabs(arr[lo] - mean);
    for (int i = lo + 1; i <= hi; i++) {
        double d = fabs(arr[i] - mean);
        if (d < min_diff) { min_diff = d; pivot_idx = i; }
    }

    swap(&arr[pivot_idx], &arr[hi]);
    double pivot = arr[hi];
    int i = lo - 1;
    for (int j = lo; j < hi; j++) {
        if (arr[j] <= pivot) { i++; swap(&arr[i], &arr[j]); }
    }
    swap(&arr[i + 1], &arr[hi]);
    return i + 1;
}

void bm_quicksort(double *arr, int n) {
    if (n <= 1) return;
    int *stk = (int *)malloc(2 * (size_t)n * sizeof(int));
    int  top = -1;
    stk[++top] = 0;
    stk[++top] = n - 1;
    while (top >= 0) {
        int hi = stk[top--];
        int lo = stk[top--];
        if (lo >= hi) continue;
        int p = partition_mean(arr, lo, hi);
        if (p - 1 > lo) { stk[++top] = lo;    stk[++top] = p - 1; }
        if (p + 1 < hi) { stk[++top] = p + 1; stk[++top] = hi;    }
    }
    free(stk);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Mergesort  — bottom-up iterative (standard)
   ═══════════════════════════════════════════════════════════════════════════ */

void bm_mergesort(double *arr, int n) {
    double *tmp = (double *)malloc(n * sizeof(double));
    for (int w = 1; w < n; w *= 2) {
        for (int i = 0; i < n; i += 2 * w) {
            int lo  = i;
            int mid = (i + w     < n) ? i + w     : n;
            int hi  = (i + 2 * w < n) ? i + 2 * w : n;
            int li  = lo, ri = mid, ki = lo;
            while (li < mid && ri < hi)
                tmp[ki++] = (arr[li] <= arr[ri]) ? arr[li++] : arr[ri++];
            while (li < mid) tmp[ki++] = arr[li++];
            while (ri < hi)  tmp[ki++] = arr[ri++];
            memcpy(arr + lo, tmp + lo, (hi - lo) * sizeof(double));
        }
    }
    free(tmp);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Heapsort
   ═══════════════════════════════════════════════════════════════════════════ */

static void heapify(double *arr, int n, int i) {
    for (;;) {
        int lg = i, l = 2*i+1, r = 2*i+2;
        if (l < n && arr[l] > arr[lg]) lg = l;
        if (r < n && arr[r] > arr[lg]) lg = r;
        if (lg == i) break;
        swap(&arr[i], &arr[lg]);
        i = lg;
    }
}

void bm_heapsort(double *arr, int n) {
    for (int i = n/2 - 1; i >= 0; i--) heapify(arr, n, i);
    for (int i = n - 1;   i > 0;   i--) { swap(&arr[0], &arr[i]); heapify(arr, i, 0); }
}


/* ═══════════════════════════════════════════════════════════════════════════
   Internal helpers: Merge_M, Merge_M2, Merge_Inv
   (all take a pre-allocated scratch buffer `tmp` of size >= n+2)
   ═══════════════════════════════════════════════════════════════════════════ */

/* Merge_M: merges two consecutive ascending runs using boundary array B.
   Left run:  A[B[p]+1 .. B[q]]
   Right run: A[B[q]+1 .. B[r]]                                            */
static void merge_m(double *A, int p, int q, int r, int *B, double *tmp) {
    int n1 = B[q] - B[p];
    int n2 = B[r] - B[q];
    double *L = tmp;
    double *R = tmp + n1 + 1;
    for (int i = 0; i < n1; i++) L[i] = A[B[p] + i + 1];
    for (int i = 0; i < n2; i++) R[i] = A[B[q] + i + 1];
    L[n1] = R[n2] = DBL_MAX;
    int i = 0, j = 0;
    for (int k = 0; k < n1 + n2; k++)
        A[B[p] + k + 1] = (L[i] <= R[j]) ? L[i++] : R[j++];
}

/* Merge_M2: like Merge_M but each run may be ascending or descending.
   Direction detected by comparing first and last element of each run.     */
static void merge_m2(double *A, int p, int q, int r, int *B, double *tmp) {
    int n1 = B[q] - B[p];
    int n2 = B[r] - B[q];
    double *L = tmp;
    double *R = tmp + n1 + 1;
    int contL = (A[B[q]] - A[B[p] + 1] > 0) ? 1 : -1;
    int contR = (A[B[r]] - A[B[q] + 1] > 0) ? 1 : -1;
    if (contL ==  1) for (int i = 0; i < n1; i++) L[i] = A[B[p] + i + 1];
    else             for (int i = 0; i < n1; i++) L[i] = A[B[q] - i];
    if (contR ==  1) for (int i = 0; i < n2; i++) R[i] = A[B[q] + i + 1];
    else             for (int i = 0; i < n2; i++) R[i] = A[B[r] - i];
    L[n1] = R[n2] = DBL_MAX;
    int i = 0, j = 0;
    for (int k = 0; k < n1 + n2; k++)
        A[B[p] + k + 1] = (L[i] <= R[j]) ? L[i++] : R[j++];
}

/* Merge_Inv: merge ascending L[0..k-1] with descending R[1..kk-1] into A.
   R is stored descending so R[kk-1] is smallest; traverse from kk-1 down.
   Sentinels: L[k] = +inf, R[0] = +inf (set here).
   Output region: A[B[t-1]+1 .. B[t]].                                    */
static void merge_inv(double *L, double *R, double *A, int k, int kk, int *B, int t) {
    L[k] = DBL_MAX;
    R[0] = DBL_MAX;
    int il = 0, ir = 0;
    for (int j = B[t-1] + 1; j <= B[t]; j++) {
        double lv = L[il];
        double rv = R[kk - 1 - ir];
        if (lv <= rv) { A[j] = lv; il++; }
        else          { A[j] = rv; ir++; }
    }
}


/* ═══════════════════════════════════════════════════════════════════════════
   Algorithm 1  — split into ascending runs, merge with tournament method
   ═══════════════════════════════════════════════════════════════════════════ */

void algorithm1(double *arr, int n) {
    if (n <= 1) return;
    double *tmp = (double *)malloc((n + 2) * sizeof(double));
    int    *B   = (int    *)malloc((n + 1) * sizeof(int));
    B[0] = -1;
    int t = 0;
    for (int i = 0; i < n - 1; i++)
        if (arr[i+1] < arr[i]) B[++t] = i;
    int k = t + 1;
    B[t+1] = n - 1;
    while (k > 1) {
        t = 0;
        for (int i = 0; i <= k - 2; i += 2) {
            merge_m(arr, i, i+1, i+2, B, tmp);
            B[++t] = B[i+2];
        }
        B[t+1] = n - 1;
        k = ceil_div2(k);
    }
    free(tmp); free(B);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Algorithm 2  — split into monotonic (asc/desc) runs, merge with Merge_M2
   ═══════════════════════════════════════════════════════════════════════════ */

void algorithm2(double *arr, int n) {
    if (n <= 1) return;
    double *tmp = (double *)malloc((n + 2) * sizeof(double));
    int    *B   = (int    *)malloc((n + 1) * sizeof(int));
    B[0] = -1;
    int t    = 0;
    int cont = (arr[0] <= arr[1]) ? 1 : -1;
    for (int i = 0; i <= n - 3; i++) {
        if ((double)cont * arr[i+1] < (double)cont * arr[i]) {
            B[++t] = i;
            cont = (arr[i+1] <= arr[i+2]) ? 1 : -1;
        }
    }
    if ((double)cont * arr[n-1] < (double)cont * arr[n-2]) B[++t] = n - 2;
    int k = t + 1;
    B[t+1] = n - 1;
    while (k > 1) {
        t = 0;
        int i = 0;
        while (i <= k - 2) {
            merge_m2(arr, i, i+1, i+2, B, tmp);
            B[++t] = B[i+2];
            i += 2;
        }
        if (i < k) B[++t] = B[i+1];
        B[t+1] = n - 1;
        k = ceil_div2(k);
    }
    free(tmp); free(B);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Algorithm 3  — main proposed algorithm
   Divides into alternating ascending (L) and descending (R) sub-arrays,
   merges each pair with Merge_Inv, then merges all blocks with tournament.
   ═══════════════════════════════════════════════════════════════════════════ */

void algorithm3(double *arr, int n) {
    if (n <= 1) return;
    double *tmp = (double *)malloc((n + 2) * sizeof(double));
    int    *B   = (int    *)malloc((n + 1) * sizeof(int));
    /* L[0..k-1] ascending; R[0] = sentinel, R[1..kk-1] descending */
    double *L   = (double *)malloc((n + 1) * sizeof(double));
    double *R   = (double *)malloc((n + 1) * sizeof(double));

    B[0] = -1;
    int    t   = 0;
    int    k   = 0;
    int    kk  = 1;
    double inc = -DBL_MAX;
    double dec =  DBL_MAX;

    int i = 0;
    while (i <= n - 2) {
        double x = arr[i];
        if (inc <= x && x <= dec) {
            if (x <= arr[i+1]) { inc = x; L[k++] = x; }
            else               { dec = x; R[kk++] = x; }
            i++;
        } else if (inc <= x) {
            inc = x; L[k++] = x; i++;
        } else if (dec >= x) {
            dec = x; R[kk++] = x; i++;
        } else {
            /* close block, merge, reset */
            t++; B[t] = i - 1;
            merge_inv(L, R, arr, k, kk, B, t);
            k = 0; kk = 1; inc = -DBL_MAX; dec = DBL_MAX;
            /* reprocess arr[i] — do NOT increment i */
        }
    }

    /* handle last element */
    t++; B[t] = n - 2;
    double last = arr[n-1];
    if      (k  > 0  && last >= L[k-1])  { L[k++] = last;  B[t] = n - 1; }
    else if (kk > 1  && last <= R[kk-1]) { R[kk++] = last; B[t] = n - 1; }
    else if (k  == 0)                    { L[k++] = last;  B[t] = n - 1; }
    else if (kk == 1)                    { R[kk++] = last; B[t] = n - 1; }
    merge_inv(L, R, arr, k, kk, B, t);

    int num_runs = (B[t] == n - 2) ? (B[t+1] = n - 1, t + 1) : t;

    /* tournament merge */
    while (num_runs > 1) {
        t = 0; i = 0;
        while (i <= num_runs - 2) {
            merge_m(arr, i, i+1, i+2, B, tmp);
            B[++t] = B[i+2];
            i += 2;
        }
        if (i < num_runs) B[++t] = B[i+1];
        B[t+1] = n - 1;
        num_runs = ceil_div2(num_runs);
    }

    free(tmp); free(B); free(L); free(R);
}
