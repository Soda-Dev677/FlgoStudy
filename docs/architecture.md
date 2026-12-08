# Kiến trúc phần thí nghiệm FLGo

Phần thí nghiệm của nhóm là package Python `experiments`, sử dụng framework local
trong `flgo/`. Tổ chức này giữ riêng code, cấu hình đầu vào và artifact sinh ra.
Thay đổi cấu trúc không thay đổi thuật toán, ngân sách học, seed hoặc cách chia dữ liệu.

## Trách nhiệm và hướng phụ thuộc

```text
python -m experiments COMMAND [options]
    -> runner.py chọn module theo command
    -> module đọc config, kiểm tra task/protocol
    -> flgo.init(...) và vòng chạy hiện có
    -> logger / monitoring thu số liệu
    -> record, trace, summary
    -> analysis kiểm tra và tạo bảng / biểu đồ
```

| Thành phần | Trách nhiệm |
|---|---|
| `experiments/__main__.py`, `runner.py` | Nhận lệnh và chuyển tham số đến module; không chứa logic học |
| `experiments/config.py` | Xác định gốc repo, đọc config JSON; module nghiệp vụ kiểm tra các trường cần dùng |
| `experiments/recording.py` | Ghi JSON chung cho summary, trace và báo cáo |
| `experiments/monitoring.py` | Đo tài nguyên; giữ nguyên phạm vi phép đo hiện có |
| `experiments/benchmarks/mnist/` | Baseline FedAvg, benchmark latency và giao thức so sánh MNIST |
| `experiments/suite.py` | Điều phối grid kịch bản, seed và thuật toán bằng subprocess tuần tự |
| `experiments/analysis/` | Đọc và kiểm tra artifact, tổng hợp thống kê và xuất biểu đồ |
| `scripts/` | Công cụ bảo trì repo, không phải vòng chạy thí nghiệm |

`flgo/` không phụ thuộc vào `experiments/`. Các module thí nghiệm gọi framework và
kế thừa logger/server khi cần; không chỉnh lõi trong lần tổ chức lại này.
LargeST chưa có code trong repo nên chưa tạo package rỗng. Khi tích hợp, đặt phần
riêng cho nó dưới `experiments/benchmarks/largest/` và đăng ký lệnh sau khi chạy được.

## Bố trí file

```text
FLGo/
├── flgo/                         # Framework hiện có
├── experiments/
│   ├── __init__.py
│   ├── __main__.py
│   ├── runner.py
│   ├── config.py
│   ├── recording.py
│   ├── monitoring.py
│   ├── suite.py
│   ├── benchmarks/mnist/
│   │   ├── baseline.py
│   │   ├── latency.py
│   │   └── comparison.py
│   └── analysis/
│       ├── comparison.py
│       └── suite.py
├── configs/                      # Giữ nguyên tên và nội dung config đã sử dụng
├── scripts/update_progress.py
├── tests/test_experiments.py
├── tasks/                        # Task, log, record, summary và trace hiện có
├── evidence/                     # Hình, workbook, slide đã bàn giao
├── docs/architecture.md
└── PROGRESS.md
```

Các thư mục framework như `example/`, `resources/`, `tutorial/`, `docker/` giữ nguyên.
Dataset lớn nằm ngoài Git; môi trường `.venv/` và cache cũng không commit.

## Lệnh console

Chạy từ gốc repo bằng Python trong môi trường đã cài dependencies. Không chạy trực
tiếp các file sâu trong package. Dùng `--help` sau mỗi command để xem tham số riêng.

```powershell
python -m experiments --help
python -m experiments baseline --config configs/fedavg_mnist.json
python -m experiments baseline --config configs/fedavg_mnist_readme.json --plot-only
python -m experiments latency --config configs/fedavg_mnist_latency.json
python -m experiments compare --algorithm fedavg --config configs/mnist_async_comparison.json
python -m experiments compare --algorithm fedasync --seed 1
python -m experiments compare --algorithm fedbuff --seed 1
python -m experiments summarize-comparison --repeat-seeds 1 2 3
python -m experiments suite --smoke --output-dir tasks/mnist_iid_100clients_readme/structure_smoke
python -m experiments suite --config configs/mnist_async_comparison.json --output-dir tasks/mnist_iid_100clients_readme/new_suite
python -m experiments summarize-suite --partial
python -m scripts.update_progress --help
python -m unittest discover -s tests -v
```

`summarize-suite` mặc định phân tích bộ lịch sử `bao_benchmark/full`. `--partial`
ghi bản xem trước vào `.benchmark-slide-build/partial`; không sửa báo cáo chính.
`scripts.update_progress` là tiện ích chèn phần tiến độ một lần; nó từ chối chèn
trùng phần đã có, không cần chạy lại khi chỉ sử dụng package.

Đường dẫn tương đối trong config vẫn tính từ gốc repo, không từ vị trí module.
Config JSON và thư mục đầu ra cũ giữ nguyên để các liên kết bằng chứng còn đúng.
Package không tự thêm repo khác vào `sys.path`; chạy tại đúng checkout muốn dùng.

## Chuyển tên file

| File cũ ở gốc repo | File mới | Lệnh thay thế |
|---|---|---|
| `run_baseline.py` | `experiments/benchmarks/mnist/baseline.py` | `python -m experiments baseline` |
| `run_benchmark.py` | `experiments/benchmarks/mnist/latency.py` | `python -m experiments latency` |
| `run_comparison.py` | `experiments/benchmarks/mnist/comparison.py` | `python -m experiments compare` |
| `run_bao_suite.py` | `experiments/suite.py` | `python -m experiments suite` |
| `benchmark_resources.py` | `experiments/monitoring.py` | Import `ResourceMonitor` từ module mới |
| `summarize_comparison.py` | `experiments/analysis/comparison.py` | `python -m experiments summarize-comparison` |
| `summarize_bao_suite.py` | `experiments/analysis/suite.py` | `python -m experiments summarize-suite` |
| `update_bao_progress.py` | `scripts/update_progress.py` | `python -m scripts.update_progress` |

## Bảo toàn bằng chứng

Không di chuyển hoặc sửa config, task, log, record, trace, slide và hình lịch sử.
Tên file cũ trong metadata lịch sử mô tả code tại thời điểm chạy, không viết lại.
Lần chạy mới ghi đường dẫn mới của code vào `source_manifest`, gồm cả module
config/recording dùng chung. Hash code thay đổi sau refactor là điều dự kiến.

Suite chỉ bỏ qua lượt đã hoàn tất nếu protocol và hash nguồn vẫn khớp. Vì code đã
chuyển vị trí, không tiếp tục suite lịch sử bằng cách bỏ qua kiểm tra hash. Dùng
`--output-dir` mới cho lần chạy mới; bộ artifact lịch sử vẫn đọc và phân tích được.
Lệnh `compare` cũng từ chối thư mục kết quả đã có nội dung. Baseline/latency giữ
hành vi lưu của FLGo; dùng task/config riêng khi cần bảo toàn record trùng tên.
