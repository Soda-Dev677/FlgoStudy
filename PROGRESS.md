# FLGo Study — Tiến độ TV1

Khảo sát framework FLGo, thiết lập môi trường và chạy thực nghiệm Federated Learning. Người phụ trách: **Duy**. Cập nhật **02/12/2026**, múi giờ Asia/Bangkok.

Đã chạy FedAvg, FedAsync và FedBuff trên MNIST, lưu kết quả và cập nhật [slide báo cáo](evidence/slides/FLGo_TV1_DayDu.pptx). LargeST và thực nghiệm Byzantine chưa triển khai. Benchmark theo tiêu chí của Bảo mới có phép đo bước đầu cho K1, K2, K4, K8.

## Môi trường đã sử dụng

- Python 3.11.9, môi trường riêng `.venv`.
- PyTorch 2.12.0+cu126, torchvision 0.27.0+cu126.
- FLGo v0.4.3, import từ mã nguồn local.
- GPU NVIDIA RTX 3050 Laptop, VRAM 6 GB.

## Cấu trúc phần thực nghiệm

```text
FLGo/
├── flgo/                         # Mã nguồn framework gốc
├── configs/                      # Cấu hình baseline và bộ so sánh
├── run_baseline.py               # Chạy thử FedAvg, xuất biểu đồ
├── run_benchmark.py              # FedAvg có độ trễ, đo thời gian tới mục tiêu
├── run_comparison.py             # Chạy FedAvg / FedAsync / FedBuff
├── summarize_comparison.py       # Kiểm tra kết quả, xuất bảng và ảnh so sánh
├── tasks/
│   ├── mnist_iid_10clients/       # Baseline nhỏ
│   └── mnist_iid_100clients_readme/
│       ├── analysis/             # Summary và trace benchmark FedAvg ban đầu
│       └── comparison/           # Kết quả ba thuật toán, trace và log
├── evidence/
│   ├── images/                   # Ảnh nguồn và biểu đồ kết quả
│   ├── references/               # Workbook tiêu chí của Bảo
│   └── slides/                   # Chỉ giữ bản PowerPoint mới nhất
└── PROGRESS.md                   # Trạng thái công việc và cách chạy lại
```

## Đang ở đâu?

| Hạng mục | Trạng thái |
|---|---|
| Môi trường FLGo và GPU | Đã chạy được |
| Kiến trúc và execution flow | Đã khảo sát, đưa vào slide |
| FedAvg baseline 10 / 100 client | Đã chạy |
| FedAvg / FedAsync / FedBuff | Đã chạy 400 lượt client mỗi thuật toán |
| Tiêu chí Bảo | Có phép đo bước đầu K1, K2, K4, K8 |
| LargeST | Chưa tải, chưa tích hợp |
| Byzantine | Mới khảo sát điểm tích hợp |
| Technical Report / tái lập độc lập | Chưa hoàn tất |

**Mở nhanh:**

- [Slide chính — 31 trang, 9 mục](evidence/slides/FLGo_TV1_DayDu.pptx)
- [Bảng kết quả CSV](tasks/mnist_iid_100clients_readme/comparison/comparison.csv)
- [Ảnh so sánh](evidence/images/mnist_async_comparison/)
- [Workbook tiêu chí của Bảo](evidence/references/bao_evaluation_criteria.xlsx)

**Git:** đã commit `5ad82155`, chưa push trong phiên làm việc. Bản chỉnh trình bày tài liệu này chưa commit.

## Kết quả mới nhất

Điều kiện chung: **MNIST IID, 100 client, seed 0, 400 lượt huấn luyện/thuật toán**, cùng profile độ trễ. Mỗi lượt 1 epoch, tổng 3.600 bước tối ưu, tối đa 20 lượt đang xử lý.

### Chất lượng cuối

| Thuật toán | Test accuracy | Test loss |
|---|---:|---:|
| FedAvg | 97,15% | 0,0925 |
| FedAsync | 96,20% | 0,1170 |
| FedBuff | 97,03% | 0,0944 |

### Thời gian — K1

| Thuật toán | Tổng giây thực | Tổng đơn vị mô phỏng | Đạt 90%: mô phỏng / giây thực |
|---|---:|---:|---:|
| FedAvg | 143,89 | 120 | 30 / 37,98 |
| FedAsync | 136,47 | 85 | 25 / 41,60 |
| FedBuff | 95,36 | 88 | 22 / 37,03 |

Thời gian mô phỏng **chưa quy đổi sang giây**. Mốc 90% là lần đầu quan sát trong record, phụ thuộc lịch đánh giá.

### Staleness và buffer — K2

| Thuật toán | Median / p95 | Đã áp dụng | Còn trong buffer |
|---|---:|---:|---:|
| FedAvg | 0 / 0 | 400 | 0 |
| FedAsync | 3 / 5 | 400 | 0 |
| FedBuff | 1 / 2 | 396 | 4 |

Staleness tính bằng **chênh lệch phiên bản mô hình**, trên cập nhật đã áp dụng. FedBuff giữ nguyên 4 cập nhật dư theo cơ chế gốc.

**Giới hạn:** một seed, một profile độ trễ tổng hợp, tham số mặc định, chưa tuning. Chưa thể kết luận ưu thế chung của thuật toán hoặc đã xong K1–K10.

### Cấu hình chi tiết, cách đo và bằng chứng

Mỗi thuật toán dùng cùng task MNIST IID 100 client, CNN, seed 0, batch 64, LR 0,1, 1 epoch/lượt và cùng profile độ trễ cố định 1–5 đơn vị/client. Ngân sách **400 lượt client huấn luyện**, tương đương **3.600 bước tối ưu**, tối đa **20 lượt đang xử lý**. Đã xác nhận task, profile và mã harness có cùng SHA-256 giữa ba lượt.

Đã kiểm tra 400 lượt dispatch/train/receive cho mỗi thuật toán, không còn công việc đang xử lý. Số lần tổng hợp khác nhau theo cơ chế gốc. FedAsync dùng α=0,6, μ=0,005 và trọng số `poly`; FedBuff dùng `buffer_ratio=0,1` (ngưỡng 10 cập nhật), η=1,0. Không sửa thuật toán gốc, không ép xả buffer cuối. Staleness là chênh lệch phiên bản server lúc gửi/lúc áp dụng, không phải giây, và chỉ thống kê phần đã áp dụng.

Đánh giá tại trạng thái mô hình đầu tiên sau mỗi mốc 20 cập nhật nhận được và trạng thái cuối. Vì vậy thời điểm đạt 90% là **lần đầu quan sát trong record**, chưa phải thời điểm hội tụ chính xác. Thời gian thực đo vòng chạy, gồm đánh giá nhưng không gồm khởi tạo hoặc xuất ảnh. PyTorch bật deterministic; đây là bộ chạy mới, không thay thời gian bằng 87,47 giây của benchmark FedAvg cũ.

Đây là kết quả một seed/profile với tham số native mặc định, chưa tuning. FedAsync dùng mục tiêu local có proximal term, FedBuff dùng delta và luật tổng hợp native; không quy mọi khác biệt cho cơ chế lập lịch. Không suy ra hiệu năng triển khai thật từ thời gian mô phỏng. Chưa hoàn tất toàn bộ K1–K10, chưa tái lập độc lập một paper.

- [Bảng CSV](tasks/mnist_iid_100clients_readme/comparison/comparison.csv), [bản JSON](tasks/mnist_iid_100clients_readme/comparison/comparison.json), [cấu hình chung](configs/mnist_async_comparison.json).
- [FedAvg](tasks/mnist_iid_100clients_readme/comparison/fedavg/summary.json), [FedAsync](tasks/mnist_iid_100clients_readme/comparison/fedasync/summary.json), [FedBuff](tasks/mnist_iid_100clients_readme/comparison/fedbuff/summary.json). Mỗi thư mục có record, trace và log tương ứng.
- [Ảnh kết quả so sánh](evidence/images/mnist_async_comparison/). Lúc chạy: HEAD `8be3fe1` cộng harness/config chưa commit, SHA harness ghi trong từng summary. Sau đó code và bằng chứng đã được lưu trong commit `5ad82155`.

## Việc còn lại

- [ ] Mở rộng benchmark: nhiều seed, mức trễ và dropout.
- [ ] Thiết kế thêm phép đo tài nguyên/công bằng nếu nhóm chọn các tiêu chí tương ứng.
- [ ] Chốt nguồn, phiên bản và subset LargeST.
- [ ] Tích hợp loader, model, task và chạy baseline LargeST trên subset.
- [ ] Thiết kế threat model và thực nghiệm Byzantine.
- [ ] Hoàn thiện Technical Report, kiểm tra tái lập độc lập.

## Tiêu chí của Bảo

Sheet **EVALUATION FRAMEWORK**: cột C là tên, cột D là định nghĩa/cách đánh giá. **K1, K2, K4, K8 mới có bằng chứng bước đầu.**

| Tiêu chí | Vị trí | Tiến độ |
|---|---|---|
| K1 — Thời gian đạt chất lượng | C4 / D4 | Đã đo mốc 90% |
| K2 — Staleness | C5 / D5 | Đã có trace, median/p95 |
| K3 — Nhạy với trễ/dropout | C6 / D6 | Chưa, mới một profile |
| K4 — So sánh sync/async/buffered | C7 / D7 | Đã có lượt đầu tiên |
| K5 — Mở rộng ở tài nguyên cố định | C8 / D8 | Chưa, chưa đo peak RAM |
| K6 — Chi phí và năng lượng | C9 / D9 | Chưa đo đầy đủ |
| K7 — Độ sát với hệ thống thật | C10 / D10 | Chưa có ground truth |
| K8 — Công bằng tham gia | C11 / D11 | Đã phân tích theo 5 mức trễ trên 4 seed, giữ cùng profile |
| K9 — Khả năng tùy biến | C12 / D12 | Có script/logger, chưa rubric |
| K10 — Khả năng tái lập | C13 / D13 | Có artifact, chưa tái lập độc lập |

### K8 — Tần suất tham gia theo độ trễ

Tính số lượt dispatch theo từng mức trễ client (1–5 đơn vị mô phỏng). Giữ nguyên task, data split, latency profile và ngân sách 400 lượt; chạy thêm seed 1–3, giữ lại seed 0 ban đầu. `representation_ratio` = tỷ lệ dispatch của nhóm / tỷ lệ client thuộc nhóm; dưới 1 nghĩa là nhóm nhận ít lượt dispatch hơn tỷ trọng dân số client.

| Thuật toán | Lượt/client trung bình, latency 5 | Representation ratio trung bình ± SD mẫu | Khoảng qua 4 seed | Seed dưới 1 |
|---|---:|---:|---:|---:|
| FedAvg | 3,9706 | 0,9926 ± 0,1345 | 0,8088–1,1324 | 1 / 4 |
| FedAsync | 3,7206 | 0,9301 ± 0,0800 | 0,8676–1,0441 | 3 / 4 |
| FedBuff | 3,6912 | 0,9228 ± 0,1083 | 0,7941–1,0588 | 3 / 4 |

Chi tiết từng seed và cả 5 mức trễ: [CSV participation fairness](tasks/mnist_iid_100clients_readme/comparison/participation_fairness.csv); JSON có tổng hợp ratio và độ lệch chuẩn nằm trong [comparison.json](tasks/mnist_iid_100clients_readme/comparison/comparison.json). FedAsync và FedBuff có ratio trung bình dưới 1 ở latency 5, nhưng khoảng qua seed chứa 1 và mới có 4 seed; đây là tín hiệu cần theo dõi, **chưa đủ căn cứ sửa thuật toán hoặc khẳng định thiên lệch ổn định**. Dispatch frequency không đo lượng dữ liệu/gradient đóng góp hay ảnh hưởng lên mô hình.

### Nguồn workbook và cách đọc các cột

Giữ bản XLSX gốc, không sửa nội dung nghiên cứu khi chạy benchmark:

- Bản dùng trong repo: [evidence/references/bao_evaluation_criteria.xlsx](evidence/references/bao_evaluation_criteria.xlsx).
- Tên file nguồn: `Thiên Bảo.report.xlsx`. Bản trong repo được sao chép nguyên trạng từ file người dùng cung cấp.
- SHA-256 bản đã sao chép: `C453A0252AFD677F3366789D0D38D0AD107E759577AE56CEB7FCD0122E6AD7F2`.
- Tab chính: **EVALUATION FRAMEWORK**. Cột **C** là tên tiêu chí, **D** là định nghĩa/cách đánh giá, **G** là mức ưu tiên, **H** là bằng chứng cần ghi. Cột **E** liên kết ID nguồn, **F** ghi attribution, **I–J** ghi nguồn tổng hợp và lý do lựa chọn.
- Các tab `PAPERS`, `LITERATURE MATRIX`, `CROSS-STUDY COMPARISON` dùng để truy xuất nguồn nghiên cứu và đối chiếu ý nghĩa các phép đo.

Đây là bộ tiêu chí tổng hợp của nhóm từ nghiên cứu, **không phải chương trình hoặc thuật toán chạy riêng**. Thực nghiệm FedAvg/FedAsync/FedBuff phải được cấu hình và thu thập chỉ số theo các tiêu chí đã chọn. Phân biệt phép đo gốc trong paper với phần nhóm đề xuất; chưa gán điểm nếu chưa có rubric.

Khi commit minh chứng, có thể đưa bản XLSX này cùng `PROGRESS.md` lên repo. Mọi thay đổi trong file tiêu chí cần được ghi lại, không tự thay nội dung khoa học để khớp kết quả thực nghiệm. Việc tạo tài liệu/bản sao local không có nghĩa là đã push.

## Lệnh chạy lại

Tại thư mục gốc repo, trong **PowerShell**. Cần `.venv`, MNIST, task và profile độ trễ đã lưu.

**Huấn luyện lần lượt ba thuật toán:**

```powershell
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedavg
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedasync
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedbuff
```

**Chỉ kiểm tra kết quả và xuất lại bảng/ảnh, không huấn luyện:**

```powershell
.\.venv\Scripts\python.exe summarize_comparison.py
```

**Chạy K8 qua seed bổ sung** (giữ seed 0 gốc; mỗi seed/thuật toán ghi vào thư mục riêng):

```powershell
foreach ($seed in @(1, 2, 3)) {
    foreach ($algorithm in @("fedavg", "fedasync", "fedbuff")) {
        .\.venv\Scripts\python.exe -u run_comparison.py --algorithm $algorithm --seed $seed
        if ($LASTEXITCODE -ne 0) { throw "Run failed: seed=$seed algorithm=$algorithm" }
    }
}
.\.venv\Scripts\python.exe summarize_comparison.py --repeat-seeds 1 2 3
```

Runner từ chối ghi đè thư mục seed đã có dữ liệu. Summarizer xác nhận cùng task, profile trễ, ngân sách và cấu hình; CSV K8 ghi từng seed, JSON có tổng hợp ratio theo độ trễ.

`--budget` dùng cho smoke test và ghi đè kết quả cùng thuật toán. Chưa có lệnh chạy LargeST.

### Kết quả và lệnh baseline FedAvg trước đó

### Kết quả đã ghi nhận

| Cấu hình | Test accuracy cuối | Test loss cuối | Thời gian thực của `runner.run()` |
|---|---:|---:|---:|
| 10 client, 5 vòng, 5 bước local, không thêm trễ | 81,34% | 0,8343 | 19,16 giây |
| 100 client, chọn 20/vòng, 20 vòng, 1 epoch local, không thêm trễ | 97,15% | 0,0927 | 111,13 giây |
| 100 client, 20 vòng, 1 epoch local, độ trễ cố định 1–5 đơn vị/client | 97,14% | 0,0923 | 87,47 giây |

Lượt có độ trễ đạt ngưỡng **90% test accuracy lần đầu ở vòng 5**, tại **30 đơn vị mô phỏng**, khoảng **28,70 giây thực**. Kết thúc ở **120 đơn vị mô phỏng**. Đơn vị mô phỏng chưa quy đổi sang giây.

Các giá trị thời gian là của những lần chạy đã lưu, không phải thời gian bảo đảm cho mọi máy/lần chạy. Các cấu hình khác nhau và chỉ có một seed; không dùng bảng trên để kết luận riêng tác động của số client, độ trễ hoặc ưu thế thuật toán. Không khẳng định đã tái lập chính xác một paper hoặc toàn bộ kết quả README.

Bằng chứng:

- [Cấu hình baseline nhỏ](configs/fedavg_mnist.json), [Quick Start](configs/fedavg_mnist_readme.json), [benchmark có độ trễ](configs/fedavg_mnist_latency.json).
- [Summary 10 client](tasks/mnist_iid_10clients/analysis/fedavg_mnist_summary.json).
- [Summary Quick Start 100 client](tasks/mnist_iid_100clients_readme/analysis/fedavg_mnist_readme_summary.json).
- [Summary benchmark có độ trễ](tasks/mnist_iid_100clients_readme/analysis/fedavg_mnist_latency_summary.json) và [trace](tasks/mnist_iid_100clients_readme/analysis/fedavg_mnist_latency_trace.json).
- [Ảnh baseline nhỏ](evidence/images/fedavg_mnist/), [ảnh Quick Start](evidence/images/fedavg_mnist_readme/), [ảnh benchmark](evidence/images/fedavg_mnist_latency/).

Chạy tại thư mục gốc repo bằng PowerShell:

```powershell
# Baseline nhỏ: 10 client, 5 vòng
.\.venv\Scripts\python.exe -u run_baseline.py

# Quick Start: 100 client, 20 vòng, 1 epoch local
.\.venv\Scripts\python.exe -u run_baseline.py --config configs/fedavg_mnist_readme.json

# Vẽ lại kết quả Quick Start đã lưu, không huấn luyện lại
.\.venv\Scripts\python.exe run_baseline.py --config configs/fedavg_mnist_readme.json --plot-only

# Benchmark FedAvg có độ trễ; dùng task 100 client đã tạo ở bước Quick Start
.\.venv\Scripts\python.exe -u run_benchmark.py

```

Các lệnh so sánh dùng [configs/mnist_async_comparison.json](configs/mnist_async_comparison.json), cần task MNIST và profile latency đã lưu. `--budget` chỉ dùng smoke test và sẽ ghi đè kết quả cùng thuật toán; tránh dùng sau khi đã lưu lượt đầy đủ. Chưa có lệnh chạy LargeST. Không dùng `run_baseline.py --plot-only` để thay thế bước xuất báo cáo timing/trace của `run_benchmark.py`.

## Dataset và quy tắc bàn giao

**Git giữ code, config, task/index và bằng chứng cần thiết. Raw dataset và file tạm để ngoài Git.**

### MNIST đang lưu ở đâu? LargeST sẽ đưa lên thế nào?

### MNIST đang dùng

- Dữ liệu thô được benchmark tải qua `torchvision.datasets.MNIST(..., download=True)` trong [config.py](flgo/benchmark/mnist_classification/config.py).
- Workspace hiện lưu dưới `flgo/benchmark/RAW_DATA/MNIST/`; `flgo/benchmark/RAW_DATA/` đã nằm trong `.gitignore`, không đưa dữ liệu thô lên Git.
- `tasks/<task>/data.json` lưu thông tin phân chia/index dữ liệu, không phải toàn bộ ảnh MNIST. Có thể đưa task `info`, `data.json`, seed và config lên repo để dùng lại cùng cách chia.
- Máy mới vẫn cần tải dữ liệu thô; clone repo không có nghĩa là đã có toàn bộ dataset.

### LargeST – kế hoạch, chưa triển khai

1. Xác minh nguồn tải chính thức, quyền sử dụng, phiên bản và phần dữ liệu sẽ dùng. Hiện chưa chốt URL/phiên bản/subset; không tự điền một nguồn chưa kiểm tra.
2. Lưu dữ liệu thô ngoài Git. Đường dẫn dự kiến là `data/largest/` hoặc thư mục dùng chung trên server; **trước khi tải phải thêm đường dẫn thực tế vào `.gitignore`**. Thư mục này hiện chưa được tạo hoặc cấu hình.
3. Nếu nguồn chính thức cho phép tải trực tiếp, ghi URL và hướng dẫn tải. Nếu nhóm cần bản dùng chung, chọn kho lưu trữ ngoài Git theo dung lượng/quyền truy cập, rồi ghi link; chưa upload dataset lên dịch vụ nào trong phiên làm việc này.
4. Đưa vào Git: loader/adapter, model/task code cần thiết, config, script tải/tiền xử lý và manifest mô tả dữ liệu. Tên/vị trí các file này sẽ chốt khi bắt đầu tích hợp; hiện chưa có.
5. Manifest cần ghi nguồn, phiên bản/subset, tên file/checksum, biến mục tiêu, input window, forecast horizon, cách chia train/validation/test, chuẩn hóa và cách chia client.
6. Với dữ liệu chuỗi thời gian, thiết kế tách tập theo thời gian và chỉ fit bước chuẩn hóa từ tập train để tránh rò rỉ dữ liệu. Đây là yêu cầu thiết kế dự kiến, cần đối chiếu với paper/phương án nhóm chọn.
7. Chạy thử loader và một baseline trên phần dữ liệu đã chọn trước khi chạy bộ benchmark đầy đủ. Chỉ ghi “đã tích hợp LargeST” khi có cấu hình chạy được, log và kết quả kiểm tra dữ liệu/mô hình.

| Loại file | Đưa lên GitHub? |
|---|---|
| File tiêu chí XLSX, Markdown tiến độ | Có, sau khi review và commit |
| Code, config, hướng dẫn tải và manifest dataset | Có |
| Task chia dữ liệu, record JSON, summary, trace và log cần thiết | Có thể đưa các artifact đã chọn, tránh bản dư và kiểm tra nội dung trước |
| Ảnh dùng trong slide/kết quả và bản PPTX mới nhất | Có thể đưa bản cần bàn giao |
| Dữ liệu thô MNIST/LargeST, checkpoint lớn | Không đưa trực tiếp theo quy tắc hiện tại của repo; lưu ngoài Git và ghi cách lấy |
| File tạm, archive, bản slide cũ, file khóa `~$...` | Không đưa lên |

### Quy tắc giữ một bản slide, ảnh và log

**File chính duy nhất:** [evidence/slides/FLGo_TV1_DayDu.pptx](evidence/slides/FLGo_TV1_DayDu.pptx).

- Hiện có **31 trang**, gồm **9 trang phân mục và 22 trang nội dung**, theo thứ tự 9 mục đã thống nhất: mục tiêu/phạm vi; tổng quan; kiến trúc/execution flow; môi trường; code/lỗi; thiết kế baseline; kết quả; async/Byzantine; kết luận/hướng tiếp theo.
- Mỗi lần làm slide: đọc bản chính, sửa và kiểm tra bản mới trong thư mục tạm; sau khi kiểm tra thành công thì thay thế **cùng tên file chính**.
- **Xóa bản cũ và file tạm, không giữ archive, không tạo nhiều bản `final`, `v2`, `updated` để bàn giao.** Nếu file đang bị PowerPoint khóa, cần đóng file rồi thay thế; chưa thay được thì phải báo rõ.
- Giữ trang phân mục và thiết kế phân cấp. Phần chưa chạy phải ghi là đang khảo sát/kế hoạch, không trình bày như kết quả hoàn tất.
- Ảnh ở `evidence/images/`: giữ ảnh nguồn đang dùng trong slide hoặc được summary kết quả tham chiếu. Xóa ảnh preview, bản trùng hoặc không còn dùng sau khi kiểm tra tham chiếu.
- Log: giữ 3 log gốc cho baseline/benchmark FedAvg và thêm 3 log đầy đủ của bộ so sánh trong `tasks/mnist_iid_100clients_readme/comparison/<algorithm>/log/`. Đây là thư mục riêng do logger của bộ so sánh khai báo, để tránh ghi đè các record cũ. Đã xóa log smoke test sau khi có kết quả đầy đủ. Log cũ/archive đã xóa theo yêu cầu. Khi chạy lại, chọn log gắn với record/summary dùng cho báo cáo trước khi dọn bản cũ.
- Không xóa task phân chia, record, summary hoặc trace dùng làm bằng chứng chỉ để giảm số lượng file. Không chỉnh sửa log thô để làm đẹp kết quả.

### Git và lịch sử bàn giao

- Code `run_baseline.py`, `run_benchmark.py` và hai config mới đã nằm trong commit **`1e036f3`**, đã được push lên `dev` trong phiên làm việc.
- Tài liệu tiến độ và workbook tiêu chí đã có trong commit `8be3fe1`. Commit bàn giao `5ad82155` bao gồm `run_comparison.py`, `summarize_comparison.py`, config, kết quả, ảnh, slide và việc dọn log cũ. Chưa push commit bàn giao này. File khóa PowerPoint `~$...` và thay đổi kết thúc dòng của ví dụ gốc không đưa vào commit.
- Đã đưa 12 file ví dụ gốc trở lại `example/`, xóa thư mục `evidence/example/` rỗng. `git diff` hiện không có thay đổi nội dung `example/realworld_case/server_process.py`, dù status còn báo M do khác kết thúc dòng. Các ví dụ gốc không phải code benchmark mới.
- Trước khi bàn giao: xem `git status`, stage đúng file cần gửi, kiểm tra diff; không dùng `git add .` khi còn file tạm hoặc thay đổi chưa phân loại.
- Quy trình nhóm nằm trong [CONTRIBUTING.md](CONTRIBUTING.md). Việc commit/push thêm phải theo yêu cầu hiện tại của người dùng, không suy ra từ việc đã tạo file local.

Bản chỉnh bố cục PROGRESS.md hiện tại chưa commit. Trạng thái push ở đây phản ánh lần kiểm tra trong phiên, cần kiểm tra remote khi bàn giao.

---

**Khi cập nhật:** Sau mỗi công việc, ghi ngày, config/lệnh đã chạy, commit hoặc trạng thái source, đường dẫn kết quả, tiêu chí đã đo và phần còn thiếu. Khi sửa/tạo slide, áp dụng mục 6 và cập nhật số trang nếu thay đổi. Không giữ các con số cũ nếu record đang dùng đã được thay bởi một lượt chạy mới.
