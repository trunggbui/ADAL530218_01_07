# Mergesort New Approach — Benchmark

Tái tạo thực nghiệm từ bài báo:
> **"A new approach to Mergesort algorithm: Divide smart and conquer"**
> Amrahov et al., *Future Generation Computer Systems*, 2024

---

## Cấu trúc project

```
mergesort_new_approach/
├── main.py                          # 3 thuật toán đề xuất (Algorithm 1/2/3)
└── benchmark/
    ├── algorithms.py                # 6 thuật toán: Quicksort, Mergesort, Heapsort, Algo 1/2/3
    ├── paper_results.py             # Số liệu gốc từ bài báo (Table 4–8)
    ├── generate_synthetic.py        # Sinh dữ liệu Gaussian + Uniform
    ├── download_real_data.py        # Tải/xử lý 4 real dataset
    ├── run_benchmark.py             # Chạy benchmark đo thời gian (Python)
    ├── show_results.py              # Hiển thị bảng so sánh (không cần matplotlib)
    ├── plot_results.py              # Vẽ chart (cần matplotlib)
    ├── export_for_c.py              # Chuyển JSON data → binary cho C benchmark
    ├── c/
    │   ├── algorithms.h             # Header: khai báo 6 hàm sort
    │   ├── algorithms.c             # Triển khai C của 6 thuật toán
    │   ├── benchmark.c              # Chương trình benchmark C chính
    │   ├── Makefile                 # Build với clang -O2 -march=native
    │   └── run_benchmark.sh         # Script build + chạy + lưu kết quả
    ├── data/
    │   ├── synthetic/               # JSON arrays sinh ngẫu nhiên
    │   ├── synthetic_bin/           # Binary export cho C benchmark
    │   ├── real/                    # CSV + JSON real datasets
    │   └── real_bin/                # Binary export cho C benchmark
    └── results/                     # Kết quả benchmark (JSON + txt)
```

---

## Yêu cầu

- Python 3.8+
- Không cần thư viện ngoài để chạy benchmark
- `matplotlib` để vẽ chart (tuỳ chọn)

```bash
pip install matplotlib
```

---

## Bước 1 — Sinh dữ liệu tổng hợp

Dữ liệu Gaussian và Uniform, khớp với Section 4.1 của bài báo.

```bash
cd benchmark/

# Nhanh — chỉ size nhỏ (1k → 100k), dùng để test trước
python3 generate_synthetic.py --small

# Đầy đủ — đến 1 triệu phần tử (~5 phút)
python3 generate_synthetic.py
```

File output lưu tại `benchmark/data/synthetic/`, mỗi file là 3 mảng của cùng kích thước (paper chạy trung bình 3 lần).

---

## Bước 2 — Tải real data

Bài báo dùng 4 dataset thực (Section 4.2). Ba dataset đầu có thể tải từ trình duyệt, một dataset cần tài khoản Kaggle.

### Dataset [46] — RCL (Registered Common Land)

1. Vào link: https://www.data.gov.uk/dataset/05c61ecc-efa9-4b7f-8fe6-9911afb44e1a/database-of-registered-common-land-in-england
2. Tải file CSV
3. Lưu vào: `benchmark/data/real/RCL.csv`

Cột dùng trong bài báo: `Easting_coordinate` (int), `Northing_coordinate` (int), `Registered_area` (float) — 7,039 dòng.

### Dataset [47] — TC (Traffic Commissioners)

1. Vào link: https://www.data.gov.uk/dataset/2a67d1ee-8f1b-43a3-8bc6-e8772d162a3c/traffic-commissioners-goods-and-public-service-vehicle-operator-licence-records
2. Tải 3 file CSV cho 3 vùng: **Wales**, **West of England**, **Midlands**
3. Lưu vào:
   - `benchmark/data/real/TC_Wales.csv`
   - `benchmark/data/real/TC_West.csv`
   - `benchmark/data/real/TC_Midlands.csv`

Cột dùng: `LicenceNumber` — 11,913 / 20,997 / 27,822 dòng.

### Dataset [48] — NSPL (National Statistics Postcode Lookup)

1. Vào link: https://geoportal.statistics.gov.uk/datasets/9ac0331178b0435e839f62f41cc61c16/about
2. Tải file CSV (~464k dòng)
3. Lưu vào: `benchmark/data/real/NSPL.csv`

Cột dùng: `long` (Longitude, float).

### Dataset [49] — CCFD (Credit Card Fraud Detection 2023) — cần Kaggle

**Option A — Kaggle CLI:**

```bash
pip install kaggle
# Đặt API key tại ~/.kaggle/kaggle.json (lấy từ kaggle.com/settings)
kaggle datasets download nelgiriyewithana/credit-card-fraud-detection-dataset-2023
unzip credit-card-fraud-detection-dataset-2023.zip -d benchmark/data/real/
# Rename file CSV thành:
mv benchmark/data/real/*.csv benchmark/data/real/creditcard_2023.csv
```

**Option B — Trình duyệt:**

1. Vào link: https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023
2. Đăng nhập Kaggle → Download
3. Lưu vào: `benchmark/data/real/creditcard_2023.csv`

Cột dùng: `V1`, `V2`, `V8` (float) — 568,630 dòng.

### Xử lý real data sau khi tải

Sau khi đặt file CSV đúng chỗ, chạy:

```bash
cd benchmark/
python3 download_real_data.py        # xử lý RCL + TC + NSPL
python3 download_real_data.py --all  # xử lý thêm CCFD (nếu đã tải)
python3 download_real_data.py --check  # kiểm tra dataset nào đã sẵn sàng
```

---

## Bước 3 — Chạy benchmark

```bash
cd benchmark/

# Chỉ synthetic (Gaussian + Uniform)
python3 run_benchmark.py --synthetic

# Chỉ synthetic, size nhỏ — nhanh hơn để test
python3 run_benchmark.py --synthetic --small

# Chỉ special cases (reverse-ordered, constant arrays, sorted)
python3 run_benchmark.py --special

# Chỉ real data (phải có ít nhất 1 dataset đã xử lý)
python3 run_benchmark.py --real

# Chạy tất cả
python3 run_benchmark.py
```

Kết quả lưu tại `benchmark/results/` dạng JSON.

> **Lưu ý thời gian ước tính (Python, MacBook i5):**
> - `--synthetic --small` (đến 100k): ~3–5 phút
> - `--synthetic` (đến 1M): ~30–60 phút
> - `--special --small`: ~5–10 phút
> - `--real`: tuỳ kích thước dataset, CCFD (~568k) mất ~5 phút

---

## Bước 4 — Xem kết quả

### Không cần matplotlib (ASCII report):

```bash
cd benchmark/

# So sánh đầy đủ: Gaussian + Uniform + bảng cải tiến so bài báo
python3 show_results.py

# Chỉ Gaussian
python3 show_results.py --dist gaussian

# Chỉ Uniform
python3 show_results.py --dist uniform

# Special cases
python3 show_results.py --special
```

### Có matplotlib (chart PNG):

```bash
pip install matplotlib

cd benchmark/
python3 plot_results.py           # lưu PNG vào results/charts/
python3 plot_results.py --show    # mở chart trực tiếp
```

Chart được lưu tại `benchmark/results/charts/`.

---

## Số liệu tham chiếu từ bài báo

Môi trường bài báo: **Linux Ubuntu 16.04, Intel i5 8th Gen 1.60 GHz, 8 GB DDR4 RAM, C + g++ 5.4.0**

### Table 4 — Gaussian Distribution (giây)

| Size | Quicksort | Mergesort | Heapsort | Algo 1 | Algo 2 | **Algo 3** |
|------|-----------|-----------|----------|--------|--------|------------|
| 1,000 | 0.000159 | 0.000202 | 0.000167 | 0.000182 | 0.000169 | **0.000148** |
| 10,000 | 0.002130 | 0.002559 | 0.002330 | 0.002351 | 0.002176 | **0.001972** |
| 100,000 | 0.027891 | 0.030714 | 0.031775 | 0.029373 | 0.027278 | **0.025555** |
| 1,000,000 | 0.322790 | 0.345641 | 0.410155 | 0.327630 | 0.307932 | **0.285997** |
| 4,000,000 | 1.396416 | 1.526262 | 2.298623 | 1.442417 | 1.363992 | **1.258511** |

### Table 5 — Uniform Distribution (giây)

| Size | Quicksort | Mergesort | Heapsort | Algo 1 | Algo 2 | **Algo 3** |
|------|-----------|-----------|----------|--------|--------|------------|
| 1,000 | 0.000151 | 0.000196 | 0.000170 | 0.000179 | 0.000168 | **0.000149** |
| 10,000 | 0.001945 | 0.002617 | 0.002268 | 0.002229 | 0.002147 | **0.001879** |
| 100,000 | 0.024138 | 0.030326 | 0.029991 | 0.028586 | 0.026666 | **0.024379** |
| 1,000,000 | 0.284771 | 0.373335 | 0.399644 | 0.324742 | 0.308354 | **0.289816** |
| 4,000,000 | 1.339597 | 1.517415 | 2.207029 | 1.422698 | 1.342912 | **1.248776** |

### Table 7 — Reverse Ordered (giây)

| Size | Quicksort | Mergesort | Heapsort | Algo 1 | Algo 2 | **Algo 3** |
|------|-----------|-----------|----------|--------|--------|------------|
| 1,000 | 0.00009 | 0.00014 | 0.000141 | 0.000164 | **0.000008** | 0.000015 |
| 10,000 | 0.00125 | 0.00170 | 0.001762 | 0.001990 | **0.000032** | 0.000132 |
| 100,000 | 0.01511 | 0.02098 | 0.021520 | 0.024502 | **0.000385** | 0.001335 |
| 4,000,000 | 0.78468 | 0.99601 | 1.174221 | 1.128898 | **0.009684** | 0.049067 |

> Algo 2 nhanh nhất trên mảng giảm dần vì phát hiện ngay 1 run duy nhất → O(n).

### Claim chính của bài báo

- Gaussian 4M: Algo 3 cải thiện **~17.5%** so với Mergesort, **~9.9%** so với Quicksort
- Uniform 4M: Algo 3 cải thiện **~17.7%** so với Mergesort, **~6.8%** so với Quicksort

---

## Tại sao kết quả Python khác bài báo?

Bài báo dùng **C với g++ compiler** — Python chậm hơn khoảng **10–15×**.

Tuy nhiên, khi chạy Python sẽ thấy một hiện tượng đáng chú ý: ở size nhỏ (≤20k), Algo 3 vẫn nhanh hơn Mergesort ~1–4%, nhưng ở size lớn hơn (≥50k) Algo 3 lại **chậm hơn** Mergesort ~4%.

**Lý do:** Algo 3 có nhiều thao tác Python-level hơn (append list, kiểm tra điều kiện, vòng lặp phức tạp) so với Mergesort đơn giản. Overhead này trong Python rất đắt, "nuốt" mất lợi thế về số lần merge ít hơn. Trong C, những thao tác đó gần như miễn phí, nên lợi thế giải thuật mới bộc lộ rõ ở size lớn.

Để kiểm chứng trung thực hơn, nên:
1. Dùng **PyPy** thay CPython (nhanh hơn ~5–10×)
2. Implement lại bằng **C** (khớp với bài báo nhất)

---

## Tóm tắt lệnh

```bash
cd benchmark/

# Sinh data + chạy + xem kết quả (nhanh, để test)
python3 generate_synthetic.py --small
python3 run_benchmark.py --synthetic --small
python3 show_results.py

# Special cases
python3 run_benchmark.py --special --small
python3 show_results.py --special

# Real data (sau khi tải CSV về đúng thư mục)
python3 download_real_data.py
python3 run_benchmark.py --real

# Chart (cần matplotlib)
pip install matplotlib
python3 plot_results.py --show
```

---

## Phần C — Benchmark trên Apple M1 Pro

Đây là phiên bản C của toàn bộ benchmark, khớp với môi trường bài báo gốc (C compiler, tối ưu native).

### Yêu cầu

- macOS với Apple Clang (đã cài sẵn qua Xcode Command Line Tools)
- Không cần thư viện ngoài (chỉ dùng `math.h`, `time.h`)

Kiểm tra clang:
```bash
clang --version
# Apple clang version 15.x.x ...
```

### Bước C-1 — Build

```bash
cd benchmark/c/
make
# → tạo ra file thực thi: benchmark/c/benchmark
```

### Bước C-2 — Chạy nhanh (không cần data JSON)

C benchmark tự sinh dữ liệu nếu không tìm thấy file binary. Chạy ngay sau khi build:

```bash
cd benchmark/c/
./run_benchmark.sh                  # mặc định: --synthetic --special
./run_benchmark.sh --all            # synthetic + special + real
./run_benchmark.sh --verify         # kiểm tra correctness trước
```

Kết quả lưu tại `benchmark/results/c_results.txt`.

### Bước C-3 — Dùng cùng data với Python benchmark (tuỳ chọn)

Để C và Python chạy trên **đúng cùng một mảng số**, xuất dữ liệu JSON sang binary:

```bash
# Từ thư mục gốc của project:
python3 benchmark/export_for_c.py           # xuất tất cả
python3 benchmark/export_for_c.py --synthetic  # chỉ synthetic
python3 benchmark/export_for_c.py --real       # chỉ real data

# Sau đó chạy C benchmark với binary dir:
cd benchmark/c/
./benchmark --bin-dir ../data/synthetic_bin --synthetic
./benchmark --all --bin-dir ../data/synthetic_bin
```

Binary format: `[int32 n_arrays][int32 size][float64 * n_arrays * size]` (little-endian).

### Bước C-4 — Chạy từng flag riêng lẻ

```bash
cd benchmark/c/
./benchmark --verify                # correctness check trên n=10000
./benchmark --synthetic             # Gaussian + Uniform, size 1k → 4M
./benchmark --special               # Reverse/Constant/Sorted/AscDesc
./benchmark --real                  # Real datasets (cần export_for_c.py trước)
./benchmark --all                   # Tất cả
```

### Output mẫu

```
════════════════════════════════════════════════════════════════
  SYNTHETIC — GAUSSIAN DISTRIBUTION
  Format: our_time (paper_time) for each algorithm
  [QS=Quicksort MS=Mergesort HS=Heapsort A1 A2 A3]
════════════════════════════════════════════════════════════════
  Size        Quicksort          Mergesort          ...  Result
──────────────────────────────────────────────────────────────
  1000        0.00015(0.00016)   0.00020(0.00020)   ...  +3.2%
  10000       0.00210(0.00213)   0.00256(0.00256)   ...  +5.4%
  ...
```

Cột `(paper_time)` là giá trị từ bài báo (chỉ có ở size 1k/10k/100k/1M/4M). Cột `Result` = % cải thiện của Algo 3 so với Mergesort.

### So sánh M1 Pro vs bài báo (Intel i5 8th Gen)

| Môi trường | CPU | Compiler | O2 |
|---|---|---|---|
| Bài báo | Intel i5-8250U 1.6GHz | g++ 5.4.0 | Không rõ |
| M1 Pro | Apple M1 Pro 3.2GHz | clang 15+ | `-O2 -march=native -ffast-math` |

M1 Pro nhanh hơn bài báo khoảng **2–3×** nhờ kiến trúc ARM64 + Clang tối ưu tốt hơn. Tỷ lệ tương đối giữa các thuật toán (Algo 3 vs Mergesort) vẫn giữ nguyên.

### Lưu ý về Quicksort

Quicksort dùng **pivot = phần tử gần nhất với trung bình** (như bài báo). Điều này gây ra O(n²) khi mảng có nhiều phần tử bằng nhau (constant array, sorted array). C benchmark tự động **bỏ qua** Quicksort ở những case này khi n > 10,000.

### Tóm tắt lệnh C

```bash
cd benchmark/c/

# Build
make

# Chạy mặc định (synthetic + special)
./run_benchmark.sh

# Chạy tất cả
./run_benchmark.sh --all

# Export data từ Python JSON (tuỳ chọn)
cd ..
python3 export_for_c.py
cd c/
./benchmark --all --bin-dir ../data/synthetic_bin
```
