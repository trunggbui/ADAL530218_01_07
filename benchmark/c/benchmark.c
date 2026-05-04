#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <time.h>
#include <math.h>

#include "algorithms.h"

/* ═══════════════════════════════════════════════════════════════════════════
   Timing
   ═══════════════════════════════════════════════════════════════════════════ */

static double get_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}


/* ═══════════════════════════════════════════════════════════════════════════
   Data generation
   ═══════════════════════════════════════════════════════════════════════════ */

/* Box-Muller: standard Gaussian */
static double rand_gaussian(void) {
    double u1 = ((double)rand() + 1.0) / ((double)RAND_MAX + 2.0);
    double u2 = (double)rand() / (double)RAND_MAX;
    return sqrt(-2.0 * log(u1)) * cos(2.0 * 3.14159265358979323846 * u2);
}

static double rand_uniform(void) {
    return (double)rand() / (double)RAND_MAX * 30000000.0;
}

static void fill_gaussian(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = rand_gaussian();
}
static void fill_uniform(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = rand_uniform();
}
static void fill_reverse(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = (double)(n - i);
}
static void fill_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = (double)(i + 1);
}
static void fill_constant(double *arr, int n) {
    double v = (double)(rand() % 1000000 + 1);
    for (int i = 0; i < n; i++) arr[i] = v;
}
static void fill_asc_desc(double *arr, int n) {
    /* array = interleaving of one ascending + one descending sub-array */
    double *asc  = malloc(n * sizeof(double));
    double *desc = malloc(n * sizeof(double));
    int na = n / 2, nd = n - na;
    for (int i = 0; i < na; i++) asc[i]  = (double)(i + 1);
    for (int i = 0; i < nd; i++) desc[i] = (double)(2 * nd - i);
    /* interleave randomly */
    int ai = 0, di = 0;
    for (int i = 0; i < n; i++) {
        int pick_asc = (ai < na && (di >= nd || rand() % 2 == 0));
        arr[i] = pick_asc ? asc[ai++] : desc[di++];
    }
    free(asc); free(desc);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Binary data reader  (written by export_for_c.py)
   Format: [int32 n_arrays][int32 size][float64 * n_arrays * size]
   ═══════════════════════════════════════════════════════════════════════════ */

typedef struct {
    int     n_arrays;
    int     size;
    double *data;   /* [n_arrays * size] */
} DataFile;

static DataFile load_bin(const char *path) {
    DataFile df = {0, 0, NULL};
    FILE *f = fopen(path, "rb");
    if (!f) return df;
    fread(&df.n_arrays, sizeof(int), 1, f);
    fread(&df.size,     sizeof(int), 1, f);
    df.data = (double *)malloc((size_t)df.n_arrays * df.size * sizeof(double));
    fread(df.data, sizeof(double), (size_t)df.n_arrays * df.size, f);
    fclose(f);
    return df;
}

static void free_bin(DataFile *df) { free(df->data); df->data = NULL; }


/* ═══════════════════════════════════════════════════════════════════════════
   Benchmark helpers
   ═══════════════════════════════════════════════════════════════════════════ */

#define N_ALGOS 6
static const char *ALGO_NAMES[N_ALGOS] = {
    "Quicksort", "Mergesort", "Heapsort",
    "Algorithm 1", "Algorithm 2", "Algorithm 3"
};
typedef void (*SortFn)(double *, int);
static SortFn ALGOS[N_ALGOS] = {
    bm_quicksort, bm_mergesort, bm_heapsort,
    algorithm1, algorithm2, algorithm3
};

/* Paper reference values (Table 4 Gaussian, Table 5 Uniform).
   Rows: size 1k/10k/100k/1M/4M. Cols: QS/MS/HS/A1/A2/A3.             */
static const int   PAPER_SIZES_G[]   = {1000,10000,100000,1000000,4000000};
static const double PAPER_GAUSSIAN[][6] = {
    {0.000159,0.000202,0.000167,0.000182,0.000169,0.000148},
    {0.002130,0.002559,0.002330,0.002351,0.002176,0.001972},
    {0.027891,0.030714,0.031775,0.029373,0.027278,0.025555},
    {0.322790,0.345641,0.410155,0.327630,0.307932,0.285997},
    {1.396416,1.526262,2.298623,1.442417,1.363992,1.258511},
};
static const double PAPER_UNIFORM[][6] = {
    {0.000151,0.000196,0.000170,0.000179,0.000168,0.000149},
    {0.001945,0.002617,0.002268,0.002229,0.002147,0.001879},
    {0.024138,0.030326,0.029991,0.028586,0.026666,0.024379},
    {0.284771,0.373335,0.399644,0.324742,0.308354,0.289816},
    {1.339597,1.517415,2.207029,1.422698,1.342912,1.248776},
};

static int find_paper_row(const int *sizes, int n, int target) {
    for (int i = 0; i < n; i++) if (sizes[i] == target) return i;
    return -1;
}

/* Run one algorithm on `src` (length n), averaged over `reps` copies. */
static double time_algo(SortFn fn, const double *src, int n, int reps) {
    double *buf = (double *)malloc(n * sizeof(double));
    double total = 0.0;
    for (int r = 0; r < reps; r++) {
        memcpy(buf, src, n * sizeof(double));
        double t0 = get_time();
        fn(buf, n);
        total += get_time() - t0;
    }
    free(buf);
    return total / reps;
}

/* Verify one algorithm produces a sorted output. */
static int verify(SortFn fn, const double *src, int n) {
    double *buf = (double *)malloc(n * sizeof(double));
    memcpy(buf, src, n * sizeof(double));
    fn(buf, n);
    int ok = 1;
    for (int i = 0; i < n - 1; i++) {
        if (buf[i] > buf[i+1]) { ok = 0; break; }
    }
    free(buf);
    return ok;
}

/* Print a separator line */
static void sep(int w) { for (int i=0;i<w;i++) putchar('-'); putchar('\n'); }

/* ───────────────────────────────────────────────────────────────────────────
   JSON helpers  — write results in the same format as the Python benchmark
   {"1000": {"Quicksort": 0.001, ...}, "10000": {...}, ...}
   ─────────────────────────────────────────────────────────────────────────── */

/* Write a synthetic JSON file (keyed by integer size). */
static void json_write_synthetic(const char *path,
                                  const int *sizes, int ns,
                                  double results[][N_ALGOS]) {
    FILE *f = fopen(path, "w");
    if (!f) { fprintf(stderr, "Cannot write %s\n", path); return; }
    fprintf(f, "{\n");
    for (int si = 0; si < ns; si++) {
        fprintf(f, "  \"%d\": {\n", sizes[si]);
        for (int a = 0; a < N_ALGOS; a++) {
            fprintf(f, "    \"%s\": %.9f%s\n",
                    ALGO_NAMES[a], results[si][a],
                    (a < N_ALGOS - 1) ? "," : "");
        }
        fprintf(f, "  }%s\n", (si < ns - 1) ? "," : "");
    }
    fprintf(f, "}\n");
    fclose(f);
    printf("  [json] wrote %s\n", path);
}

/* Write a real-data JSON file (keyed by dataset label). */
static void json_write_real(const char *path,
                             const char **labels, int nf,
                             double results[][N_ALGOS]) {
    FILE *f = fopen(path, "w");
    if (!f) { fprintf(stderr, "Cannot write %s\n", path); return; }
    fprintf(f, "{\n");
    int written = 0;
    for (int fi = 0; fi < nf; fi++) {
        if (results[fi][1] < 0) continue;  /* dataset not found */
        if (written) fprintf(f, ",\n");
        fprintf(f, "  \"%s\": {\n", labels[fi]);
        for (int a = 0; a < N_ALGOS; a++) {
            double v = results[fi][a];
            if (v < 0)
                fprintf(f, "    \"%s\": null%s\n", ALGO_NAMES[a], (a < N_ALGOS-1)?",":"");
            else
                fprintf(f, "    \"%s\": %.9f%s\n", ALGO_NAMES[a], v, (a < N_ALGOS-1)?",":"");
        }
        fprintf(f, "  }");
        written++;
    }
    fprintf(f, "\n}\n");
    fclose(f);
    printf("  [json] wrote %s\n", path);
}

/* Write special-case JSON (keyed by integer size). Quicksort -1 → null. */
static void json_write_special(const char *path,
                                const int *sizes, int ns,
                                double results[][N_ALGOS]) {
    FILE *f = fopen(path, "w");
    if (!f) { fprintf(stderr, "Cannot write %s\n", path); return; }
    fprintf(f, "{\n");
    for (int si = 0; si < ns; si++) {
        fprintf(f, "  \"%d\": {\n", sizes[si]);
        for (int a = 0; a < N_ALGOS; a++) {
            double v = results[si][a];
            if (v < 0)
                fprintf(f, "    \"%s\": null%s\n", ALGO_NAMES[a], (a<N_ALGOS-1)?",":"");
            else
                fprintf(f, "    \"%s\": %.9f%s\n", ALGO_NAMES[a], v, (a<N_ALGOS-1)?",":"");
        }
        fprintf(f, "  }%s\n", (si < ns - 1) ? "," : "");
    }
    fprintf(f, "}\n");
    fclose(f);
    printf("  [json] wrote %s\n", path);
}


/* ═══════════════════════════════════════════════════════════════════════════
   Main
   ═══════════════════════════════════════════════════════════════════════════ */

int main(int argc, char **argv) {
    srand((unsigned)time(NULL));

    /* Parse arguments */
    int do_synthetic = 0, do_special = 0, do_real = 0, do_verify = 0;
    const char *bin_dir  = "../data/synthetic_bin";
    const char *json_dir = "../results";

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--synthetic") == 0) do_synthetic = 1;
        if (strcmp(argv[i], "--special")   == 0) do_special   = 1;
        if (strcmp(argv[i], "--real")      == 0) do_real      = 1;
        if (strcmp(argv[i], "--verify")    == 0) do_verify     = 1;
        if (strcmp(argv[i], "--all")       == 0) { do_synthetic=do_special=do_real=1; }
        if (strcmp(argv[i], "--bin-dir")   == 0 && i+1 < argc) bin_dir  = argv[++i];
        if (strcmp(argv[i], "--json-dir")  == 0 && i+1 < argc) json_dir = argv[++i];
    }
    if (!do_synthetic && !do_special && !do_real) do_synthetic = do_special = 1;

#define REPS_FOR(n) ((n) <= 10000 ? 20 : (n) <= 100000 ? 10 : 3)

    /* ── Correctness check ─────────────────────────────────────────── */
    if (do_verify) {
        printf("Verifying correctness on random arrays (n=10000)...\n");
        double *test = malloc(10000 * sizeof(double));
        fill_gaussian(test, 10000);
        for (int a = 0; a < N_ALGOS; a++) {
            int ok = verify(ALGOS[a], test, 10000);
            printf("  %-14s : %s\n", ALGO_NAMES[a], ok ? "OK" : "FAIL");
        }
        free(test);
    }

    /* ── Helper macro: run one size for synthetic (Gaussian or Uniform) ── */
#define RUN_SYNTH(fill_fn, bin_prefix, si, n_val, out_times)              \
    do {                                                                    \
        int _n = (n_val);                                                   \
        char _path[512];                                                    \
        snprintf(_path, sizeof(_path), "%s/%s_%d.bin", bin_dir,            \
                 (bin_prefix), _n);                                         \
        DataFile _df = load_bin(_path);                                     \
        double *_arr = NULL;                                                \
        int _ub = (_df.data != NULL);                                       \
        if (!_ub) { _arr = malloc((size_t)_n * sizeof(double));            \
                    fill_fn(_arr, _n); }                                    \
        for (int _a = 0; _a < N_ALGOS; _a++) {                            \
            if (_ub) {                                                      \
                double _tot = 0.0;                                          \
                double *_buf = malloc((size_t)_n * sizeof(double));        \
                int _reps = REPS_FOR(_n);                                   \
                int _r2 = (_df.n_arrays < _reps) ? _df.n_arrays : _reps;   \
                for (int _r = 0; _r < _r2; _r++) {                        \
                    memcpy(_buf, _df.data + (size_t)_r * _n,               \
                           (size_t)_n * sizeof(double));                    \
                    double _t0 = get_time(); ALGOS[_a](_buf, _n);          \
                    _tot += get_time() - _t0;                              \
                }                                                           \
                free(_buf); (out_times)[_a] = _tot / _r2;                  \
            } else {                                                        \
                (out_times)[_a] = time_algo(ALGOS[_a], _arr, _n, REPS_FOR(_n)); \
            }                                                               \
        }                                                                   \
        if (_ub) free_bin(&_df);                                            \
        if (_arr) free(_arr);                                               \
    } while(0)

    /* ── Synthetic ─────────────────────────────────────────────────── */
    if (do_synthetic) {
        int sizes[] = {1000, 5000, 10000, 20000, 50000,
                       100000, 250000, 500000, 1000000, 4000000};
        int ns = sizeof(sizes) / sizeof(sizes[0]);
        int np = sizeof(PAPER_SIZES_G) / sizeof(PAPER_SIZES_G[0]);

        double gauss_res[10][N_ALGOS];
        double unif_res [10][N_ALGOS];

        /* ── Gaussian ── */
        printf("\n%s\n", "════════════════════════════════════════════════════════════════");
        printf("  SYNTHETIC — GAUSSIAN DISTRIBUTION\n");
        printf("  Format: our_time (paper_time) for each algorithm\n");
        printf("  [QS=Quicksort MS=Mergesort HS=Heapsort A1 A2 A3]\n");
        printf("%s\n", "════════════════════════════════════════════════════════════════");
        printf("  %-10s  %-18s %-18s %-18s %-18s %-18s %-18s  Result\n",
               "Size","Quicksort","Mergesort","Heapsort","Algorithm 1","Algorithm 2","Algorithm 3");
        sep(140);
        for (int si = 0; si < ns; si++) {
            int n = sizes[si];
            RUN_SYNTH(fill_gaussian, "gaussian", si, n, gauss_res[si]);
            int pr = find_paper_row(PAPER_SIZES_G, np, n);
            double ms = gauss_res[si][1], a3 = gauss_res[si][5];
            double pct = (ms > 0) ? (ms - a3) / ms * 100.0 : 0.0;
            printf("  %-10d", n);
            for (int a = 0; a < N_ALGOS; a++) {
                if (pr >= 0) printf("  %7.5f(%7.5f)", gauss_res[si][a], PAPER_GAUSSIAN[pr][a]);
                else         printf("  %7.5f(   N/A  )", gauss_res[si][a]);
            }
            printf("   %+.1f%%\n", pct);
        }

        /* ── Uniform ── */
        printf("\n%s\n", "════════════════════════════════════════════════════════════════");
        printf("  SYNTHETIC — UNIFORM DISTRIBUTION\n");
        printf("%s\n", "════════════════════════════════════════════════════════════════");
        printf("  %-10s  %-18s %-18s %-18s %-18s %-18s %-18s  Result\n",
               "Size","Quicksort","Mergesort","Heapsort","Algorithm 1","Algorithm 2","Algorithm 3");
        sep(140);
        for (int si = 0; si < ns; si++) {
            int n = sizes[si];
            RUN_SYNTH(fill_uniform, "uniform", si, n, unif_res[si]);
            int pr = find_paper_row(PAPER_SIZES_G, np, n);
            double ms = unif_res[si][1];
            printf("  %-10d", n);
            for (int a = 0; a < N_ALGOS; a++) {
                if (pr >= 0) printf("  %7.5f(%7.5f)", unif_res[si][a], PAPER_UNIFORM[pr][a]);
                else         printf("  %7.5f(   N/A  )", unif_res[si][a]);
            }
            printf("   %+.1f%%\n", (ms > 0) ? (ms - unif_res[si][5])/ms*100.0 : 0.0);
        }

        /* Write JSON */
        char jpath[512];
        snprintf(jpath, sizeof(jpath), "%s/c_synthetic_gaussian.json", json_dir);
        json_write_synthetic(jpath, sizes, ns, gauss_res);
        snprintf(jpath, sizeof(jpath), "%s/c_synthetic_uniform.json", json_dir);
        json_write_synthetic(jpath, sizes, ns, unif_res);
    }
#undef RUN_SYNTH

    /* ── Special cases ─────────────────────────────────────────────── */
    if (do_special) {
        static const struct {
            const char *name;
            const char *json_key;
            void (*fill)(double*,int);
        } cases[] = {
            {"Reverse ordered", "reverse",  fill_reverse },
            {"Constant arrays", "constant", fill_constant},
            {"Sorted arrays",   "sorted",   fill_sorted  },
            {"Asc+Desc mix",    "asc_desc", fill_asc_desc},
        };
        int nc = sizeof(cases)/sizeof(cases[0]);
        int sizes[] = {1000, 5000, 10000, 20000, 50000, 100000, 250000, 500000};
        int ns = sizeof(sizes)/sizeof(sizes[0]);

        for (int ci = 0; ci < nc; ci++) {
            printf("\n%s\n","════════════════════════════════════════════════════════════════");
            printf("  SPECIAL: %s\n", cases[ci].name);
            printf("%s\n","════════════════════════════════════════════════════════════════");
            printf("  %-10s  %-12s %-12s %-12s %-12s %-12s %-12s\n",
                   "Size","Quicksort","Mergesort","Heapsort","Algo 1","Algo 2","Algo 3");
            sep(90);

            int qs_limit = (strcmp(cases[ci].name,"Constant arrays")==0
                         || strcmp(cases[ci].name,"Sorted arrays")==0) ? 10000 : INT_MAX;

            double spec_res[8][N_ALGOS];
            for (int si = 0; si < ns; si++) {
                int n = sizes[si];
                double *arr = malloc((size_t)n * sizeof(double));
                cases[ci].fill(arr, n);
                for (int a = 0; a < N_ALGOS; a++) {
                    if (a == 0 && n > qs_limit) { spec_res[si][a] = -1; continue; }
                    spec_res[si][a] = time_algo(ALGOS[a], arr, n, REPS_FOR(n));
                }
                free(arr);
                printf("  %-10d", n);
                for (int a = 0; a < N_ALGOS; a++) {
                    if (spec_res[si][a] < 0) printf("  %-12s", "  (skip O²)");
                    else                     printf("  %-12.6f", spec_res[si][a]);
                }
                double ms = spec_res[si][1], a3 = spec_res[si][5];
                printf("   A3 vs MS: %+.1f%%\n", (ms > 0) ? (ms - a3)/ms*100.0 : 0.0);
            }

            /* Write JSON */
            char jpath[512];
            snprintf(jpath, sizeof(jpath), "%s/c_special_%s.json",
                     json_dir, cases[ci].json_key);
            json_write_special(jpath, sizes, ns, spec_res);
        }
    }

    /* ── Real data ─────────────────────────────────────────────────── */
    if (do_real) {
        printf("\n%s\n","════════════════════════════════════════════════════════════════");
        printf("  REAL DATA\n");
        printf("%s\n","════════════════════════════════════════════════════════════════");

        static const char *real_files[] = {
            "../data/real_bin/TC_Wales.bin",
            "../data/real_bin/TC_West.bin",
            "../data/real_bin/TC_Midlands.bin",
            "../data/real_bin/NSPL_Longitude.bin",
            "../data/real_bin/CCFD_V1.bin",
            "../data/real_bin/CCFD_V2.bin",
            "../data/real_bin/CCFD_V8.bin",
        };
        static const char *real_labels[] = {
            "TC::Wales","TC::West","TC::Midlands",
            "NSPL::Long","CCFD::V1","CCFD::V2","CCFD::V8",
        };
        int nf = sizeof(real_files)/sizeof(real_files[0]);

        printf("  %-16s  %-8s  %-12s %-12s %-12s %-12s %-12s %-12s\n",
               "Dataset","Size","Quicksort","Mergesort","Heapsort","Algo 1","Algo 2","Algo 3");
        sep(110);

        double real_res[7][N_ALGOS];
        for (int fi = 0; fi < nf; fi++) {
            for (int a = 0; a < N_ALGOS; a++) real_res[fi][a] = -1;
        }

        for (int fi = 0; fi < nf; fi++) {
            DataFile df = load_bin(real_files[fi]);
            if (!df.data) {
                printf("  %-16s  [not found: run export_for_c.py first]\n", real_labels[fi]);
                continue;
            }
            int n = df.size;
            int qs_limit = 100000;
            for (int a = 0; a < N_ALGOS; a++) {
                if (a == 0 && n > qs_limit) { real_res[fi][a] = -1; continue; }
                double total = 0.0;
                double *buf = malloc((size_t)n * sizeof(double));
                int _rr = REPS_FOR(n);
                int reps2 = (df.n_arrays < _rr) ? df.n_arrays : _rr;
                for (int r = 0; r < reps2; r++) {
                    memcpy(buf, df.data + (size_t)r * n, (size_t)n * sizeof(double));
                    double t0 = get_time(); ALGOS[a](buf, n);
                    total += get_time() - t0;
                }
                free(buf);
                real_res[fi][a] = total / reps2;
            }
            free_bin(&df);

            printf("  %-16s  %-8d", real_labels[fi], n);
            for (int a = 0; a < N_ALGOS; a++) {
                if (real_res[fi][a] < 0) printf("  %-12s", "  (skipped)");
                else                     printf("  %-12.6f", real_res[fi][a]);
            }
            double ms = real_res[fi][1], a3 = real_res[fi][5];
            printf("   A3 vs MS: %+.1f%%\n", (ms > 0) ? (ms-a3)/ms*100.0 : 0.0);
        }

        /* Write JSON */
        char jpath[512];
        snprintf(jpath, sizeof(jpath), "%s/c_real_data.json", json_dir);
        json_write_real(jpath, real_labels, nf, real_res);
    }

    printf("\nDone.\n");
    return 0;
}
