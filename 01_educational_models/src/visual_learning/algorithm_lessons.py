"""Teaching notes for the deterministic sorting traces."""
SORT_NOTES={
 "bubble":("Compare adjacent items and swap those out of order on each pass.",
 """for end from n-1 down to 1:
    for j from 0 to end-1:
        if a[j] and a[j+1] are out of order: swap them""","O(n²)","O(1)"),
 "selection":("Select the next smallest or largest item and put it in place.",
 """for i from 0 to n-2:
    best = index of the next item in order within a[i:n]
    swap a[i] and a[best]""","O(n²)","O(1)"),
 "insertion":("Insert each next item into the already ordered prefix.",
 """for i from 1 to n-1:
    value = a[i]
    shift preceding out-of-order items right
    insert value into the gap""","O(n²)","O(1)"),
 "merge":("Merge adjacent ordered runs into larger ordered runs.",
 """width = 1
while width < n:
    merge each adjacent pair of runs of width
    width = 2 * width""","O(n log n)","O(n)"),
 "quick":("Partition around the final item, then sort each side.",
 """quicksort(lo, hi):
    if lo >= hi: return
    p = partition around a[hi]
    quicksort(lo, p-1)
    quicksort(p+1, hi)""","average O(n log n), worst O(n²)","average O(log n), worst O(n) stack"),
}
