import math


def merge_m(A, p, q, r, B):
    """
    Merge 2 consecutive sorted runs:
      left  = A[B[p] + 1 ... B[q]]
      right = A[B[q] + 1 ... B[r]]
    """
    n1 = B[q] - B[p]
    n2 = B[r] - B[q]

    L = [0] * (n1 + 1)
    R = [0] * (n2 + 1)

    for i in range(n1):
        L[i] = A[B[p] + i + 1]

    for i in range(n2):
        R[i] = A[B[q] + i + 1]

    L[n1] = float("inf")
    R[n2] = float("inf")

    i = 0
    j = 0

    for k in range(n1 + n2):
        if L[i] <= R[j]:
            A[B[p] + k + 1] = L[i]
            i += 1
        else:
            A[B[p] + k + 1] = R[j]
            j += 1

    return A


def sort_first_approach(A):
    n = len(A)
    if n <= 1:
        return A

    B = [-1] * (n + 1)

    # Step 1: find boundaries of increasing runs
    t = 0
    for i in range(n - 1):
        if A[i + 1] < A[i]:
            t += 1
            B[t] = i

    # Step 2: number of runs
    k = t + 1
    B[t + 1] = n - 1

    # Step 3: iteratively merge runs
    while k > 1:
        t = 0
        i = 0

        for i in range(0, k - 1, 2):
            merge_m(A, i, i + 1, i + 2, B)
            t += 1
            B[t] = B[i + 2]

        B[t + 1] = n - 1
        k = math.ceil(k / 2)

    return A

def merge_m2(A, p, q, r, B):
    """
    Merge two consecutive runs:
      left  run = A[B[p] + 1 ... B[q]]
      right run = A[B[q] + 1 ... B[r]]

    Each run may be ascending or descending.
    We copy each run into L/R in ascending order, then merge.
    """
    n1 = B[q] - B[p]
    n2 = B[r] - B[q]

    # Detect direction of left run
    # cc = A[B[q]] - A[B[p] + 1]
    cc = A[B[q]] - A[B[p] + 1]
    contL = 1 if cc > 0 else -1

    # Detect direction of right run
    # ct = A[B[r]] - A[B[q] + 1]
    ct = A[B[r]] - A[B[q] + 1]
    contR = 1 if ct > 0 else -1

    L = [0] * (n1 + 1)
    R = [0] * (n2 + 1)

    # Copy left run into L in ascending order
    if contL == 1:
        for i in range(n1):
            L[i] = A[B[p] + i + 1]
    else:
        for i in range(n1):
            L[i] = A[B[q] - i]

    # Copy right run into R in ascending order
    if contR == 1:
        for i in range(n2):
            R[i] = A[B[q] + i + 1]
    else:
        for i in range(n2):
            R[i] = A[B[r] - i]

    L[n1] = float("inf")
    R[n2] = float("inf")

    i = 0
    j = 0

    # Standard merge back into A
    for k in range(n1 + n2):
        if L[i] <= R[j]:
            A[B[p] + k + 1] = L[i]
            i += 1
        else:
            A[B[p] + k + 1] = R[j]
            j += 1

    return A


def sort_second_approach(A):
    """
    Sort according to approach 2 pseudocode:
    - Detect maximal monotonic runs (ascending or descending)
    - Store run boundaries in B
    - Merge neighboring runs using merge_m2
    """
    n = len(A)
    if n <= 1:
        return A

    B = [-1] * (n + 1)

    t = 0
    cont = -1
    if A[0] <= A[1]:
        cont = 1

    # Detect boundaries of monotonic runs
    for i in range(n - 2):
        if cont * A[i + 1] < cont * A[i]:
            t += 1
            B[t] = i
            cont = -1
            if A[i + 1] <= A[i + 2]:
                cont = 1

    # Check final boundary
    if cont * A[n - 1] < cont * A[n - 2]:
        t += 1
        B[t] = n - 2

    k = t + 1
    B[t + 1] = n - 1

    # Merge runs until one run remains
    while k > 1:
        t = 0
        i = 0

        while i < k - 1:
            merge_m2(A, i, i + 1, i + 2, B)
            t += 1
            B[t] = B[i + 2]
            i += 2

        # If odd number of runs, keep the last one
        if i < k:
            t += 1
            B[t] = B[i + 1]

        B[t + 1] = n - 1
        k = math.ceil(k / 2)

    return A


def merge_inv(L, R, A, B, t):
    """
    Merge_Inv(L, R, A, B, t) from pseudocode.

    L stores increasing part in ascending order.
    R stores decreasing part in descending order.
    To merge into ascending order, compare L from left to right
    with R from right to left.
    """
    il = 0
    ir = 0
    left_end = len(L)
    right_end = len(R)

    start = B[t - 1] + 1
    end = B[t]

    for j in range(start, end + 1):
        left_val = L[il] if il < left_end else float("inf")
        right_val = R[right_end - 1 - ir] if ir < right_end else float("inf")

        if left_val <= right_val:
            A[j] = left_val
            il += 1
        else:
            A[j] = right_val
            ir += 1

    return A


def sort_third_approach(A):
    """
    Sorting algorithm according to the third approach
    (Main Proposed Sorting Algorithm).
    """
    n = len(A)
    if n <= 1:
        return A

    B = [-1] * (n + 1)

    t = 0
    inc = float("-inf")
    dec = float("inf")

    L = []
    R = []

    i = 0
    while i <= n - 2:
        x = A[i]

        if inc <= x and x <= dec:
            if x <= A[i + 1]:
                inc = x
                L.append(x)
            else:
                dec = x
                R.append(x)
            i += 1
        else:
            if inc <= x:
                inc = x
                L.append(x)
                i += 1
            elif dec >= x:
                dec = x
                R.append(x)
                i += 1
            else:
                # close current block
                t += 1
                B[t] = i - 1
                merge_inv(L, R, A, B, t)

                # reset and reprocess A[i]
                L = []
                R = []
                inc = float("-inf")
                dec = float("inf")

    # handle last element A[n-1]
    t += 1
    B[t] = n - 2

    last = A[n - 1]
    placed = False

    if len(L) > 0 and last >= L[-1]:
        L.append(last)
        B[t] = n - 1
        placed = True
    elif len(R) > 0 and last <= R[-1]:
        R.append(last)
        B[t] = n - 1
        placed = True
    elif len(L) == 0:
        L.append(last)
        B[t] = n - 1
        placed = True
    elif len(R) == 0:
        R.append(last)
        B[t] = n - 1
        placed = True

    merge_inv(L, R, A, B, t)

    if B[t] == n - 2:
        B[t + 1] = n - 1
        k = t + 1
    else:
        k = t

    # final pairwise merges, same as approach 1
    while k > 1:
        t = 0
        i = 0

        while i < k - 1:
            merge_m(A, i, i + 1, i + 2, B)
            t += 1
            B[t] = B[i + 2]
            i += 2

        if i < k:
            t += 1
            B[t] = B[i + 1]

        B[t + 1] = n - 1
        k = math.ceil(k / 2)

    return A



if __name__ == '__main__':
    # Example
    arr = [3, 10, 7, 4, 6, 1, 5, 8, 9, 2, 12, 11]
    print(sort_first_approach(arr.copy()))
    print(sort_second_approach(arr.copy()))
    print(sort_third_approach(arr.copy()))