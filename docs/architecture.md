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
| `experiments/collect_env.py` | Thu cấu hình máy và phiên bản thư viện qua lệnh `collect-env` |
| `experiments/benchmarks/mnist/` | Baseline FedAvg, benchmark latency và giao thức so sánh MNIST |
| `experiments/benchmarks/largest/` | Tìm giao sensor, loader/model/logger, tạo benchmark/task, kiểm tra đầu vào và chạy có đo chỉ số |
| `experiments/suite.py` | Điều phối grid kịch bản, seed và thuật toán bằng subprocess tuần tự |
| `experiments/analysis/` | Đọc và kiểm tra artifact, tổng hợp thống kê và xuất biểu đồ |
| `scripts/` | Công cụ bảo trì repo, không phải vòng chạy thí nghiệm |

`flgo/` không phụ thuộc vào `experiments/`. Các module thí nghiệm gọi framework và
kế thừa logger/server khi cần; không chỉnh lõi trong lần tổ chức lại này.
LargeST có công cụ chuẩn bị sensor dưới `experiments/benchmarks/largest/`.
Lệnh `sensor-intersection` đã được người dùng gọi nhưng dừng do thiếu `sensor_ids.npy`.
`largest-setup` sinh benchmark/task; `largest-run` đã có adapter FLGo và logger
việc 2. Loader/model được lấy từ code Khang, giữ logic nhóm và GRU. Các thay
đổi này đã được người dùng kiểm tra config và chạy 7/7 test đạt trên code commit
`2eaefbf2`; chưa nghiệm thu dữ liệu thật. Agent không tự chạy chương trình.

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
│   ├── collect_env.py
│   ├── suite.py
│   ├── benchmarks/largest/
│   │   ├── sensor_intersection.py
│   │   ├── config_largest.py       # Code dataset/model của Khang, không phải config đầu vào
│   │   ├── metrics_logger.py
│   │   ├── inputs.py               # Schema, hash dữ liệu, cache và task
│   │   ├── runtime.py              # RSS và timing
│   │   ├── setup_flgo.py
│   │   ├── run_experiment.py
│   │   └── generated/              # Package benchmark do largest-setup sinh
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
python -m experiments collect-env --output evidence/environments/duy/env.json
python -m experiments sensor-intersection --config configs/largest.json
python -m experiments largest-run --config configs/largest.json --check-config
python -m experiments largest-setup --config configs/largest.json
python -m experiments largest-run --config configs/largest.json --check-inputs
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

Quy tắc tạo code mới và quyền thực thi nằm trong [AGENTS.md](../AGENTS.md).
Không tạo thêm script thực thi ở gốc repo. Thông tin máy do `collect-env` thu thập
mặc định ghi vào `evidence/environments/env.json`; dùng `--output` để chọn bản
riêng cho máy hoặc bộ thí nghiệm. Phải chạy trên chính máy dùng cho thí nghiệm.

## Benchmark và trình chạy LargeST — code chưa nghiệm thu

Config chung: `configs/largest.json`, mục `experiment`.
Module chạy: `experiments/benchmarks/largest/run_experiment.py`.
Module tạo benchmark/task: `experiments/benchmarks/largest/setup_flgo.py`.
Mọi lệnh do người dùng tự chạy từ gốc repo; agent chưa chạy các lệnh dưới đây.
Các lệnh PowerShell dùng `.venv` được tập hợp trong `AGENTS.md`.
Không cần dữ liệu để kiểm tra cấu trúc config:

```powershell
python -m experiments largest-run --config configs/largest.json --check-config
```

Lệnh này không import Torch/FLGo hoặc đọc dữ liệu. Mỗi lần gọi ghi một dòng
`mode: config_check`, `training_started: false` vào `tasks/largest/runs.jsonl`.
Không tính các dòng kiểm tra là thí nghiệm huấn luyện. Đổi file bằng `--runs-file`.

Đầu vào dữ liệu sạch gồm đủ **7 file** theo sơ đồ Khang:
`his.npz`, ba `idx_train/val/test.npy`, `report.json`, `sensor_ids.npy`,
`miss_ratio.npy`. Không có dữ liệu trong ZIP; người dùng có thể tự tải và
chuẩn bị theo code Khang, hoặc trỏ `data_dir` tới bộ sạch có sẵn. Việc viết
benchmark/chỉ số không phụ thuộc Khang gửi dữ liệu; chỉ nghiệm thu cần đầu vào.
Code tiền xử lý thô không được chạy hoặc tích hợp trong lần bổ sung này.

`inputs.py` đọc header ma trận trong NPZ, chỉ nạp các mảng nhỏ vào RAM,
kiểm tra float32 `[T,N,1]`, sensor/order, scaler, timestamp 15 phút và anchor
int64 đúng giới hạn. Ánh xạ trường report cũ `cols_raw/nodes_kept/num_*`
sang tên mới `n_sensors_raw/n_sensors_kept/n_*`. Hash SHA-256 cả 7 file tạo
fingerprint; có thể mất thời gian đọc đĩa, được tính vào `total_seconds`.
Cache cũ được đối chiếu payload với dữ liệu nguồn bằng streaming và memmap,
bao gồm timestamp, scaler và ma trận sensor đánh giá; cache sai/thiếu thì dừng,
không tự xóa hoặc ghi đè. Cache mới do config Khang tạo như bản gốc.

Khi có bộ sạch, người dùng tạo benchmark/task bằng:

```powershell
python -m experiments largest-setup --config configs/largest.json
```

Mặc định Y1 tạo package
`experiments.benchmarks.largest.generated.largest_ca_2017_g50`
và `tasks/task_ca_2017_g50`. `--data-dir`, `--years`, `--group-size`,
`--bmk-name`, `--task-path` ghi đè riêng cho setup. Tên benchmark phải chứa
mã năm và g<size>; có thể thêm hậu tố để tạo một phiên bản khác.
Không ghi đè task hoặc benchmark đã khác source. Benchmark cũ cùng source
có thể dùng để sinh task mới. Không xóa kết quả lịch sử.

Task mới có `largest_manifest.json` ràng buộc fingerprint, group size,
eval_nodes, protocol và hash 4 file benchmark; `gen_stats.json` ghi thời gian
sinh task, kích thước `data.json` và RSS đỉnh lấy mẫu. Số client tính bằng
`ceil(N/group_size)`, không ép 158. Mỗi lệnh setup, kể cả lỗi, ghi một dòng
`tasks/largest/setup_runs.jsonl`. Y5 dưới 5.000 sensor dừng; 5.000–6.999 cũng
dừng chờ quyết định Khang; không tự bỏ qua ngưỡng trong phân công.

Kiểm tra đầu vào không huấn luyện:

```powershell
python -m experiments largest-run --config configs/largest.json --check-inputs
```

Chế độ này ghi `mode: input_check`; không import FLGo/Torch. Kiểm tra số client,
từng khối chỉ số mẫu, manifest, cache và `gen_stats.json` trước init. Task cũ
không có manifest không được chạy qua adapter mới; sinh task mới để giữ bản cũ.
`env_file` phải là cấu hình thu trên máy chạy. Khi huấn luyện, adapter kiểm tra
lại phiên bản Python/Torch/NumPy/FLGo so với env.json; cần chạy `collect-env`
lại nếu môi trường thay đổi. Kiểm tra config/đầu vào không xác nhận tốc độ hay
chất lượng và không thay nghiệm thu 3 vòng.

Chạy 3 vòng theo tùy chọn record gốc của Khang:

```powershell
python -m experiments largest-run --config configs/largest.json --run-id Y1_logger_check --rounds 3 --proportion 0.05 --num-steps 5 --batch-size 16 --eval-interval 1
```

Các override `--task`, `--data-dir`, `--years`, `--env-file`, `--group-size`,
`--eval-nodes`, `--algorithm`, `--seed`, `--threads`, `--lr`, `--optimizer`,
`--test-batch-size`, `--machine-idle true|false`, `--group`, `--note` được ghi
lại trong config của record; đường dẫn tương đối tính từ gốc repo.
Mặc định `machine_idle=false`, không tự khai máy rảnh. Hỗ trợ adapter đồng bộ
`fedavg`, `fedprox`, `scaffold`; async/Byzantine chưa thuộc phần này.
Simulator dùng 4 trường `sim_*` trong config, mặc định IDL. Đặt mọi biến môi
trường dataset/model trước import, luôn chạy mỗi thí nghiệm trong Python mới.

Adapter kế thừa Server/Client và logger, không sửa framework hoặc module thuật
toán gốc. `code_hash` băm nội dung config_largest, metrics_logger, run_experiment,
setup_flgo nối theo thứ tự ghi trong record; `source_manifest` băm thêm helper,
benchmark và framework/thuật toán được dùng. `series` nhúng đúng record FLGo của
lần chạy; tên file có run_id và UUID để không đè record cũ hoặc chọn nhầm file
bằng glob. Có snapshot `.partial.json` khi lỗi. NaN/Inf gây lỗi; snapshot JSONL
chuyển chúng thành null để vẫn giữ được dòng thất bại.

RSS lấy mẫu 2 giây trong luồng cùng console, dừng khi lệnh thoát; Windows dùng
helper native hiện có, Unix cần psutil. `total_seconds` bao gồm cả preflight;
`init_seconds` bao gồm import benchmark và `flgo.init`; `run_seconds` đo
`runner.run`. `seconds_per_round_list` đo `iterate` (chọn client, local train,
giao tiếp mô phỏng và tổng hợp), loại thời gian đánh giá. Retry không cập nhật
model được cộng vào vòng đang chờ, từng lần thử vẫn nằm trong `round_attempts`.
`train_seconds` là tổng chi phí iterate, không phải thời gian gradient thuần.
`eval_seconds_list` đo logger, gồm cả validation nếu bật. `failed_phase` và
`uncompleted_round_seconds` giữ chi phí dở; danh sách timing chỉ chứa pha hoàn tất.
Median/p25/p75 dùng nội suy tuyến tính; `rounds_to_reach_40` lấy vòng thực đầu
tiên có MAE <40, không dùng virtual_time để suy vòng. Cải thiện 50 vòng chỉ
tính khi có đúng điểm đối chiếu, nếu thiếu ghi null.

Lỗi ghi `status`, `error_type`, `error_message`, `failed_at_round`; Ctrl+C là
`aborted`. `--timeout-seconds` là timeout hợp tác ở ranh giới init/vòng/đánh giá,
không thể ngắt cứng một lời gọi đang treo. Không thể bảo đảm ghi JSONL khi bị
kill/mất điện; lỗi ghi file được báo và trả mã lỗi. Chi phí task trên đĩa lấy
trước lần chạy, gồm log/record cũ nếu task đã được dùng.

Các test kiểm tra task sai số client, sai nhóm cùng kích thước, sai fingerprint,
ngưỡng MAE theo vòng thực và JSONL khi lỗi đầu vào. Người dùng đã cung cấp
kết quả **7/7 test đạt** trên code `2eaefbf2`; kiểm tra config cũng thành công.
Chưa chạy tạo task hoặc huấn luyện với dữ liệu thật. Lệnh test từ gốc repo,
không cần dữ liệu/FLGo:

```powershell
python -m unittest discover -s tests -p test_largest.py -v
```

## Logger LargeST — việc 2

Module thư viện: `experiments/benchmarks/largest/metrics_logger.py`.
Nguồn là `metrics_logger.py` trong `result.zip` của Khang, bổ sung chỉ số;
không sửa `flgo/` hoặc benchmark/task/record lịch sử. Đây là class truyền vào
FLGo, không phải một lệnh console mới nên không đăng ký command riêng.

Runner khi tích hợp phải đặt `LARGEST_DIR` trước khi import logger và dùng:

```python
from experiments.benchmarks.largest.metrics_logger import RealUnitLogger

runner = flgo.init(task, fedavg, option, Logger=RealUnitLogger)
```

Giữ cách tìm scaler của bản Khang: `cache_meta.json` (`mean`, `std`) trước,
rồi `report.json` (`scaler_mean`, `scaler_std`). Module đọc scaler ngay khi
import; phải dùng đúng thư mục dữ liệu và cache của lần chạy. `LARGEST_MAPE_MIN`
mặc định 10; `LARGEST_EVAL_VAL=1` bật đánh giá thêm validation như bản cũ.

Các chỉ số cũ vẫn dùng cùng phép cộng/chia trên cùng thứ tự batch, cùng
`test_batch_size`, cùng cách đảo chuẩn hoá và mask MAPE. Bốn khóa mới ở cấp
cao nhất của record FLGo:

- `virtual_time`: bản ghi song song của `time`, cùng `self.clock.current_time`;
  giữ nguyên khóa `time` cho code phân tích cũ.
- `mae_h3`, `mae_h6`, `mae_h12`: MAE **test** riêng horizon 3, 6, 12, đơn vị
  dữ liệu gốc; cộng sai số tuyệt đối trên mọi batch/sensor rồi chia tổng số
  phần tử của đúng horizon và nhân STD. Không dùng mask MAPE cho MAE.

Khi bật validation, các khóa tương ứng là `val_mae_h3`, `val_mae_h6`,
`val_mae_h12`; không ghi đè các chuỗi test không tiền tố. Logger từ chối nhãn
khác `[batch, 12, K, 1]` hoặc shape dự báo không khớp để tránh broadcast âm thầm.
Model được trả lại chế độ train nếu trước đó đang train, kể cả khi đánh giá lỗi.

Đã có đường chạy FLGo (việc 4), nghiệm thu còn chờ dữ liệu sạch: người dùng chạy
3 vòng, `eval_interval=1`, cùng task, seed, batch, số luồng, model và các tùy
chọn của bản gốc; lưu record mới riêng, không ghi đè record đối chiếu.
So sánh toàn bộ `test_mae_real` với lần chạy logger gốc cùng môi trường.
Record 3 vòng trong ZIP dùng `proportion=0.05`, `num_steps=5`, `batch_size=16`,
`test_batch_size=32`, Adam, lr=0.01, CPU, 4 luồng và seed 0; không dùng mặc định
200 vòng/p0.1 của `configs/largest.json` để đối chiếu record đó.

Sau khi có record mới, người dùng kiểm tra nhanh trong PowerShell:

```powershell
$record = Get-Content -LiteralPath '<duong-dan-record-moi.json>' -Raw | ConvertFrom-Json
'time', 'virtual_time', 'test_mae_real', 'mae_h3', 'mae_h6', 'mae_h12' | ForEach-Object {
    [pscustomobject]@{ Key = $_; Count = @($record.$_).Count; Values = $record.$_ }
}
```

Với 3 vòng và đánh giá mỗi vòng, mỗi chuỗi phải có **4 phần tử**, gồm vòng 0.
`virtual_time` phải trùng `time`; `test_mae_real` phải trùng lần chạy gốc cùng
điều kiện. Chưa có kết quả chạy thì chưa đánh dấu việc 2 đã nghiệm thu.
`largest-run --check-config` chỉ kiểm tra config và không kiểm tra logger này;
không dùng lệnh đó làm bằng chứng việc 2 đã chạy thành công.

## Tìm sensor chung LargeST

Module: `experiments/benchmarks/largest/sensor_intersection.py`.
Không import FLGo hoặc đọc `his.npz`; mỗi đầu vào chỉ cần `sensor_ids.npy`.
File này phải là mảng NumPy một chiều kiểu chuỗi, không rỗng, không trùng mã.
Không bật pickle, không tự đổi mã số thành chuỗi hoặc sửa khoảng trắng trong mã.

Chỉnh `sensor_intersection.dirs` trong `configs/largest.json` để trỏ tới dữ liệu
thực tế, rồi người dùng tự chạy:

```powershell
python -m experiments sensor-intersection --config configs/largest.json
```

Config mẫu chỉ có năm 2017. Khi nhận các năm khác, thêm thư mục từng năm vào
`dirs`. Tự nhận năm từ tên `2017_full` hoặc `2017`; tên khác cần trường `years`
là danh sách số nguyên tương ứng từng phần tử `dirs`. Đường dẫn tương đối tính
từ gốc repo. Có thể dùng trực tiếp CLI để kiểm tra một năm:

```powershell
python -m experiments sensor-intersection --dirs data/ca/2017_full --output-dir tasks/largest/sensors_2017
```

Đầu ra tại `output_dir`:

- `intersection_report.json`: số sensor từng năm, số sensor các phần giao,
  đường dẫn nguồn và quyết định Y5 theo ngưỡng trong phân công.
- `sensor_common_all.npy`: phần giao mọi năm đã truyền, kể cả khi chỉ có một năm.
- `sensor_common_1719.npy`: chỉ sinh khi có đủ 2017, 2018, 2019.
- `sensor_common_1721.npy`: chỉ sinh khi có đủ 2017–2021.

Các mảng giữ thứ tự mã sensor của năm sớm nhất; không coi vị trí cột ở các năm
khác là giống nhau. Bước ghép sau này phải ánh xạ cột theo mã sensor.
Thiếu năm cho Y5 thì ghi `pending_data`, không suy ra quyết định từ phần giao thiếu năm.
Ngưỡng Y5: ≥7.000 `proceed`; 5.000–6.999 `review_with_leader`; <5.000 `stop_y5`.

Script từ chối ghi đè file đã có. Chọn thư mục đầu ra mới hoặc truyền `--overwrite`
nếu chủ động thay kết quả. Một lần chạy mới trong cùng thư mục chỉ cập nhật các
file thuộc đầu vào hiện tại, không xoá file khác; đọc danh sách file trong báo cáo
mới nhất để tránh dùng nhầm mảng của lần chạy trước.

Nghiệm thu dữ liệu thật: riêng 2017 phải có 7.883 sensor trong nguồn và phần giao.
Code chưa chạy kiểm tra; chưa có bằng chứng kết quả này trên dữ liệu của Khang.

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
