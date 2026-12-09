# FLGo Study — Tiến độ của Duy

Cập nhật: **09/12/2026** · Múi giờ: Asia/Bangkok

## Tổng quan

- **MNIST:** đã chạy 84 lượt benchmark và 3 lượt chạy lại.
- **LargeST:** xong việc 1; đã viết logger, adapter chạy FLGo và lệnh sinh benchmark/task cho việc 2/4/6. Người dùng đã kiểm tra config và chạy 7/7 test đạt trên code `2eaefbf2`; chưa nghiệm thu với dataset. Việc 3 chờ dữ liệu sensor.
- **Byzantine:** chưa triển khai.
- **Technical Report và tái lập độc lập:** chưa hoàn tất.

## Việc Duy cần làm — LargeST

Theo `PHAN_CONG_SETUP.md`. **Đã xong việc 1**; việc 2/3/4/6 có code nhưng chưa nghiệm thu.
Khang đã làm rõ: phần giao hiện tại là setup benchmark và các chỉ số; nếu muốn
test thì người thực hiện tự tải dataset. Không cần chờ Khang gửi dữ liệu để
viết code. Các mục 3/5/7 trong phân công gốc chưa có xác nhận bị hủy.
Thời gian dự kiến: **5–7 ngày**, chưa chốt ngày bắt đầu.

Mục tiêu: chuẩn bị hạ tầng cho 3 bộ thí nghiệm:

- **Y1:** năm 2017 — đối chiếu kết quả đã có.
- **Y3:** năm 2017–2019.
- **Y5:** năm 2017–2021 — phụ thuộc số sensor chung.

Ba bộ này làm nền cho 24 lần chạy tiếp theo của nhóm.

### Làm trước bằng dữ liệu 2017

- [x] **1. Ghi cấu hình máy** — `experiments/collect_env.py` (09/12/2026)
  - Xuất `env.json`: CPU, số nhân, RAM, OS, phiên bản thư viện, CUDA, thời điểm.
  - Chạy: `.\.venv\Scripts\python.exe -m experiments collect-env --output evidence/environments/duy/env.json`.
  - Đổi nơi lưu: thêm `--output <duong-dan>/env.json`.
  - Đã chạy trên máy Duy, kiểm tra JSON đủ trường; không thay cho cấu hình máy Khang.
  - Windows dùng CIM, không cần cài thêm thư viện; hệ điều hành khác cần `psutil`.
  - Đã chuyển vào package và đăng ký console chung. Người dùng đã chạy thành công
    phiên bản sau khi chuyển; console báo lưu JSON lúc 17:14:32 ngày 09/12/2026 (+07:00).
  - Quy tắc vị trí code và quyền chạy chương trình: xem `AGENTS.md`.

- [ ] **2. Bổ sung logger** — `metrics_logger.py`
  - Ghi `virtual_time`, `mae_h3`, `mae_h6`, `mae_h12`.
  - Chạy thử 3 vòng; MAE cũ phải giữ nguyên.
  - Đã nhận `metrics_logger.py`, `config_largest.py`, `run_fedavg.py` trong
    `C:\Users\duypd\Downloads\result.zip`; đã đọc và đối chiếu ngày 09/12/2026.
  - Đã bổ sung code ngày 09/12/2026 tại
    `experiments/benchmarks/largest/metrics_logger.py`, kế thừa `BasicLogger`.
    Giữ `time` và các phép tính chỉ số tổng của Khang; thêm `virtual_time` và
    ba khóa MAE test không tiền tố `mae_h3`, `mae_h6`, `mae_h12`.
    Mỗi horizon dùng tổng số phần tử thực tế, xử lý đúng batch cuối ngắn;
    MAE không áp dụng mask MAPE. Validation dùng khóa `val_mae_h*` riêng.
  - Module thư viện chưa có command riêng. Runner khi nối FLGo cần import:
    `from experiments.benchmarks.largest.metrics_logger import RealUnitLogger`
    rồi truyền `Logger=RealUnitLogger` vào `flgo.init`.
    Đặt `LARGEST_DIR` đúng dữ liệu trước khi import, như bản gốc Khang.
  - Chỉ rà soát tĩnh; chưa import, chạy test hoặc huấn luyện. Đã nối logger
    vào `largest-run` (việc 4). Thiếu dữ liệu sạch để nghiệm thu 3 vòng
    và chưa xác nhận thực nghiệm MAE cũ không đổi; vì vậy chưa đánh dấu xong.
  - Hướng dẫn kiểm tra record bằng PowerShell và điều kiện đối chiếu bản gốc
    nằm ở [kiến trúc — Logger LargeST](docs/architecture.md#logger-largest--việc-2).

- [ ] **4. Viết trình chạy** — `experiments/benchmarks/largest/run_experiment.py`
  - Kiểm tra số client, số mẫu và file dữ liệu; sai thì dừng trước khi chạy.
  - Ghi cấu hình, môi trường, hash code, RAM đỉnh và toàn bộ chuỗi chất lượng.
  - Ghi thời gian từng vòng vào `seconds_per_round_list`.
  - Mỗi lần chạy ghi một dòng `runs.jsonl`, kể cả khi lỗi.
  - `rounds_to_reach_40`: vòng đánh giá đầu có MAE < 40; chưa đạt ghi `null`.
  - Đã bổ sung adapter ngày 09/12/2026: dùng code dataset/model của Khang,
    truyền logger việc 2 vào FLGo; hỗ trợ đồng bộ FedAvg/FedProx/Scaffold.
    Đã viết kiểm tra 7 file dữ liệu, report cũ/mới, cache, số client và từng
    khối chỉ số mẫu; ràng buộc task với fingerprint và source benchmark.
    Task cũ thiếu manifest phải được sinh thành task mới, không sửa artifact cũ.
  - Đã bổ sung hash 4 file, manifest nguồn, env.json và phiên bản runtime,
    RAM lấy mẫu, thời gian init/từng vòng/đánh giá, series và chỉ số tóm tắt.
    Record từng run có UUID; lỗi/Ctrl+C vẫn ghi JSONL và snapshot khi có logger.
    NaN/Inf được ghi null trong snapshot thất bại, không giả chất lượng hữu hạn.
  - Người dùng kiểm tra khung, không cần dữ liệu:
    `python -m experiments largest-run --config configs/largest.json --check-config`.
  - File đầu ra mặc định `tasks/largest/runs.jsonl`; record kiểm tra có
    `mode: config_check`, không tính là thí nghiệm huấn luyện.
  - Khi có dữ liệu sạch và task tạo từ `largest-setup`, kiểm tra đầu vào:
    `python -m experiments largest-run --config configs/largest.json --check-inputs`.
    Chế độ này không init FLGo/huấn luyện và ghi `mode: input_check`.
  - Lệnh chạy 3 vòng đối chiếu logger gốc (người dùng tự chạy khi có đầu vào):
    `python -m experiments largest-run --config configs/largest.json --run-id Y1_logger_check --rounds 3 --proportion 0.05 --num-steps 5 --batch-size 16 --eval-interval 1`.
  - Người dùng đã chạy thành công trên code commit `2eaefbf2`:
    `largest-run --config configs/largest.json --check-config` báo
    `Config structure OK`, ghi `config_check / ok` vào `tasks/largest/runs.jsonl`.
    **7/7 test đạt** (`Ran 7 tests in 0.037s`, `OK`) với lệnh:
    `python -m unittest discover -s tests -p test_largest.py -v`.
    Test `missing_env.json` cố tình gây lỗi để kiểm tra một dòng JSONL thất bại.
    Đây là bằng chứng kiểm tra config/task sai/kế toán kết quả; chưa chứng minh
    logger, huấn luyện hoặc tài nguyên trên dữ liệu thật. Agent không tự chạy.
  - Các lệnh PowerShell đã được tập hợp trong `AGENTS.md`, gồm điều kiện đầu
    vào, tạo task, kiểm tra đầu vào, chạy 3 vòng và chạy cấu hình đầy đủ.

- [ ] **7. Tính baseline persistence** — `baseline_persistence.py`
  - Dùng giá trị hiện tại dự báo 12 bước tiếp theo.
  - Dùng đúng 100 sensor và tập test của model.
  - Ghi MAE, RMSE, MAPE và MAE bước 3/6/12 vào `runs.jsonl`.

Số thứ tự giữ theo file phân công. Đã nhận code trong `result.zip`; nghiệm thu
cần dữ liệu sạch 2017, người thực hiện có thể tự tải/chuẩn bị theo Khang.
ZIP không kèm dữ liệu; không phụ thuộc Khang gửi dữ liệu để tiếp tục viết code.

### Khi có dữ liệu các năm còn lại

- [ ] **3. Tìm sensor chung** — `experiments/benchmarks/largest/sensor_intersection.py`
  - Xuất `intersection_report.json` và danh sách sensor chung 3/5 năm.
  - Kiểm thử riêng 2017 phải ra 7.883 sensor.
  - Báo trưởng nhóm kết quả trước khi ghép dữ liệu.
  - Đã viết code ngày 09/12/2026, đăng ký lệnh `sensor-intersection`.
  - Config chung: `configs/largest.json`, hiện khai báo thư mục mẫu `data/ca/2017_full`.
  - Người dùng chỉnh đường dẫn tới dữ liệu thật rồi chạy:
    `python -m experiments sensor-intersection --config configs/largest.json`.
  - Kết quả mặc định: `tasks/largest/sensors/`; từ chối ghi đè nếu chưa có `--overwrite`.
  - Chỉ đọc `sensor_ids.npy`; không phụ thuộc ba file Python của Khang.
  - Người dùng đã gọi console; chương trình báo thiếu `sensor_ids.npy`
    tại `data/ca/2017_full/`. Chưa kiểm tra 7.883 sensor trên dữ liệu thật.

- [ ] **5. Ghép dữ liệu nhiều năm** — `prepare_multiyear.py`
  - Giữ sensor chung, sắp xếp năm, ghép bằng memmap để tiết kiệm RAM.
  - Kiểm tra các mốc liên tiếp cách nhau đúng 15 phút.
  - Tính lại mean/std trên train; chia train/val/test theo thời gian 60/20/20.
  - Kiểm thử riêng 2017 phải khớp bộ cũ.

- [ ] **6. Sinh benchmark và task** — mở rộng `setup_flgo.py`
  - Thêm `--bmk-name`, `--task-path`, `--group-size`.
  - Ghi thời gian sinh task, kích thước JSON và RAM vào `gen_stats.json`.
  - Tạo các bộ được duyệt; chạy thử mỗi bộ 3 vòng.
  - Đã viết `experiments/benchmarks/largest/setup_flgo.py` và đăng ký console:
    `python -m experiments largest-setup --config configs/largest.json`.
    Hỗ trợ `--bmk-name`, `--task-path`, `--group-size`, `--data-dir`, `--years`.
  - Benchmark được sinh dưới package `experiments/benchmarks/largest/generated/`;
    task mặc định `tasks/task_ca_2017_g50`. Không ghi đè task hoặc source benchmark
    đã khác. Hash 7 file nguồn dữ liệu và 4 file benchmark vào manifest task.
    `gen_stats.json` ghi thời gian sinh task, data_json_bytes và peak_ram_mb.
    Mỗi lần setup (kể cả lỗi) ghi `tasks/largest/setup_runs.jsonl`.
  - Số client tính từ dữ liệu, không mặc định 158. Y5 <7.000 sensor dừng:
    <5.000 không tạo Y5; 5.000–6.999 chờ Khang chốt. Chưa có dữ liệu để
    áp dụng phần giao hoặc nghiệm thu bộ Y1/Y3/Y5. Chưa chạy lệnh mới.

**Quyết định Y5 theo số sensor chung:**

- Từ 7.000 trở lên: làm Y5.
- Từ 5.000 đến dưới 7.000: báo trưởng nhóm cân nhắc.
- Dưới 5.000: dừng Y5 và báo lại.

### Ai phụ trách và bàn giao khi nào?

**Duy:** viết hạ tầng đo/ghi số liệu, ghép dữ liệu đã làm sạch,
tạo benchmark/task và kiểm thử.

**Trưởng nhóm:** tải dữ liệu thô, làm sạch từng năm,
chạy thí nghiệm chính thức, theo dõi và thu kết quả.

Lịch tương đối trong file phân công:

- **Ngày 1:** việc 1 và 2 — cấu hình máy, logger.
- **Ngày 2–3:** việc 4 — trình chạy; ngày 3 thêm việc 7 — baseline.
- **Ngày 4:** việc 3 — báo cáo sensor chung, khi có dữ liệu các năm.
- **Ngày 5–6:** việc 5 — ghép dữ liệu.
- **Ngày 7:** việc 6 — benchmark/task đã chạy thử.

## Khang đã làm — theo tài liệu bàn giao

Khang báo cáo đã hoàn thành thử nghiệm **LargeST CA 2017**:

- Làm sạch dữ liệu: giữ **7.883 / 8.600 sensor**.
- Đóng gói dữ liệu `(35040, 7883, 1)`, bước thời gian 15 phút.
- Chia **21.010 train / 7.003 val / 7.004 test**.
- Tích hợp dataset, benchmark, logger và script sinh task/chạy FedAvg.
- Dùng **158 client**: 157 nhóm có 50 sensor, nhóm cuối có 33.
- Dùng GRU 2 lớp, **38.988 tham số**, trọng số dùng chung giữa sensor.
- Chạy FedAvg **200 vòng**, CPU, seed 0, 4 luồng PyTorch.
- Đánh giá trên **100 sensor**, mỗi 5 vòng và trước khi học.
- Tối ưu bài thử 3 vòng: **235,1 → 44,7 giây**.

Các file nền được báo cáo:

- `config_largest.py` — cấu hình benchmark/model/dataset.
- `metrics_logger.py` — logger chỉ số theo đơn vị thật.
- `setup_flgo.py` — sinh benchmark và task.
- `run_fedavg.py` — chạy FedAvg.
- Các script tiền xử lý dữ liệu.

### Kết quả được báo cáo

- **MAE cuối:** 34,37 — vòng 200.
- **MAE tốt nhất:** 33,92 — vòng 190.
- **RMSE cuối:** 53,15.
- **MAPE cuối:** 22,14%.
- **Lần đánh giá đầu có MAE < 40:** vòng 30.
- **Tổng thời gian:** 3.183,54 giây, khoảng 53,1 phút.

MAE/RMSE được báo cáo theo đơn vị xe/15 phút.
Thời gian mỗi vòng giữa hai lần chạy chênh **2,18 lần**;
cần cấu hình máy và đo lặp để so sánh hiệu năng.

Chưa có baseline persistence/tập trung, thuật toán khác hoặc thử simulator
trong bộ tài liệu này. Báo cáo khẳng định không sửa lõi FLGo.

**Phạm vi xác nhận:** đã đọc code, kiểm tra nội dung task và đối chiếu record/log
trong ZIP ngày 09/12/2026; chưa có dữ liệu sạch và chưa chạy lại.
Kết quả Khang gửi chưa tính là thí nghiệm Duy hoàn thành.

### Rà soát `result.zip` — 09/12/2026

Nguồn: `C:\Users\duypd\Downloads\result.zip`.
SHA-256: `353a44f959bc94d814bb8dc5f96c1485b80dc9f17c1733fa0ccf67e5b491082b`.
Chỉ đọc nội dung ZIP và file trong repo; không thực thi code Khang, không giải nén
đè artifact, không chạy test hoặc huấn luyện trong lần rà soát này.

**Đã đối chiếu được từ artifact:**

- Có code config/dataset/model, logger, setup, runner, hai bản chuẩn bị dữ liệu;
  có benchmark `largest_ca_forecasting`, task, 5 log và 3 record JSON.
- `config_largest.py` và `largest_ca_forecasting/config.py` có nội dung giống nhau.
- `task_largest_158/data.json`: 158 client, mỗi client 21.010 chỉ số;
  chỉ số client thứ i đúng khối liên tục `[i*21010, (i+1)*21010)`.
- Record chính có 41 điểm tại 0, 5, ..., 200. Toàn bộ 5 chuỗi MAE, RMSE, MAPE,
  MSE chuẩn hoá và MAE chuẩn hoá trong `bao_cao_so_lieu.json` khớp record sau
  làm tròn theo độ chính xác của bảng. MAE cuối 34,3701249150; tốt nhất
  33,9207448831 tại vòng 190; lần đầu MAE < 40 tại vòng 30.
- Log chính kết thúc vòng 200, tổng 3.183,5424 giây; tổng 41 lần đánh giá
  443,6720 giây, phù hợp số tổng hợp. Phần thời gian còn lại không phải phép
  đo riêng chi phí tính gradient; nó còn có điều phối và chi phí ngoài đánh giá.
- Hai log 3 vòng của RealUnitLogger cho số in ra trùng nhau, tổng thời gian
  235,0664 và 44,7067 giây. ZIP chỉ giữ một record JSON của cấu hình này,
  nên không có hai record đầy đủ để chứng minh trùng mọi chữ số.
- Log lần chạy dở có dấu vòng 54 và vòng 55; dừng trong lần đánh giá vòng 55.
  Mô tả "dừng ở vòng 53" trong báo cáo không khớp artifact này. Chưa xác định
  nguyên nhân dừng vì log không có thông báo ngoại lệ hoặc kết thúc.

**Thiếu đầu vào:** ZIP không có `his.npz`, `idx_train.npy`, `idx_val.npy`,
`idx_test.npy`, `report.json`, `miss_ratio.npy`, `sensor_ids.npy`, hoặc `env.json`
máy Khang. Repo cũng chưa có `data/ca/2017_full`. `data.json` chỉ là chỉ số mẫu,
không chứa lưu lượng, mốc thời gian hay danh sách mã sensor. Không dùng nó để
thay dữ liệu sạch hoặc suy ra phần giao sensor. `env.json` của Duy đã có, nhưng
không mô tả máy Khang và không xác nhận môi trường tái lập của Khang.

**Các điểm cần xử lý khi viết code:**

1. Việc 2: logger đã lưu `self.clock.current_time` vào `time`; thêm
   `virtual_time` song song, giữ khóa cũ. Trong `_evaluate`, cộng tổng sai số
   tuyệt đối riêng h=3/6/12 và chia đúng số phần tử từng horizon, nhân STD.
   Không đổi phép cộng/chia MAE tổng cũ. `log_once` hiện tự thêm tiền tố
   `test_`, nên cần chủ động ghi đúng các khóa nghiệm thu `mae_h3/h6/h12`,
   không vô tình chỉ tạo `test_mae_h3/h6/h12`. Ghi thêm `round` thực tế để
   không suy số vòng từ thời gian ảo khi bật Simulator.
2. Việc 4: `report.json` do `prepare_largest_full.py` sinh dùng `cols_raw`,
   `nodes_kept`, `num_train`, `num_val`, `num_test`; không phải các tên
   `n_sensors_raw`, `n_sensors_kept`, `n_train`, `n_val`, `n_test` trong yêu cầu.
   Cần ánh xạ và đối chiếu với các mảng; trường `years` chưa có ở bản cũ.
   Không đọc thẳng tên mới rồi coi dữ liệu Khang là sai.
3. Việc 4: kiểm tra cả khối chỉ số client, group size, sensor order và dữ liệu
   nguồn; chỉ so số client/số mẫu chưa phát hiện hai bộ khác nhau cùng kích thước.
   Cần manifest ở task mới. Tên record FLGo không chứa mọi tùy chọn và có thể
   trùng giữa hai lần chạy; phải bảo toàn record từng run và lấy đúng file vừa sinh.
4. Việc 4: code FLGo local tính `clients_per_round` bằng
   `max(int(n_clients * proportion), 1)` khi uniform/IDL; 158 × 0,1 cho 15,
   khác 16 trong báo cáo. ZIP không kèm phiên bản/source FLGo đã cài ở máy Khang,
   nên chưa xác nhận quy tắc của môi trường đó. Không chép cố định 16 hoặc
   lượng mẫu 5.120/vòng vào runner mới; lấy cấu hình/hành vi thực của framework.
5. Việc 5: `his.npz['data']` đã chuẩn hoá riêng từng năm. Không nối trực tiếp
   rồi tính thống kê như thể là dữ liệu thô; phải đảo chuẩn hoá theo năm,
   ánh xạ cột theo mã sensor, rồi tính scaler mới trên train tập ghép.
   Bản cũ dùng `train_end = idx_val[0] - seq_x`, thống kê float32 và làm tròn
   sau gộp thời gian. Nghiệm thu khớp riêng 2017 cần giữ rõ quy tắc cũ và
   sai số cho phép; không tự thay chuẩn hoá/chia tập rồi gọi là tái lập.
6. Việc 6: `setup_flgo.py --task-too` hiện cho phép ghi đè task; không dùng
   nguyên trạng lên task lịch sử. Benchmark sinh mới đặt dưới package LargeST,
   task dưới `tasks/`, không đặt script/benchmark thực thi mới ở gốc repo.
7. Việc 7: baseline phải lấy đúng
   `unique(linspace(0, N-1, min(100,N)).astype(int64))` như config,
   cùng `idx_test`, anchor t, dự báo `DATA[t]` cho nhãn t+1 tới t+12,
   cùng scaler và mask MAPE `abs(y_real) >= 10`. Không dùng 100 cột đầu.
8. Cache của config chỉ kiểm tra sự tồn tại của file; chưa ràng buộc với
   hash dữ liệu/sensor. Không tái sử dụng cache cũ sau khi thay nội dung
   thư mục dữ liệu. `LARGEST_DIR` cần được xác nhận trước khi import config
   và logger vì cả hai đọc dữ liệu ngay lúc import.

**Các yêu cầu/kết luận chưa đủ cơ sở để áp dụng máy móc:**

- Tài liệu nói 5 file nhưng liệt kê 7. Schema thực tế cần được ghi rõ;
  không tự bỏ `sensor_ids.npy` vì phần giao phụ thuộc nó.
- g50 tạo `ceil(N_common/50)` client; 158 chỉ đúng khi số sensor nằm trong
  khoảng 7.851–7.900, không được ép 158 cho Y3/Y5 khi phần giao giảm.
- Có hai cách diễn đạt ngưỡng <5.000: dừng Y5 và dừng cả việc 5/6.
  Cần Khang chốt phạm vi trước khi dùng kết quả phần giao để ghép/sinh task.
- Code lấy trung bình ba mốc 5 phút, không cộng tổng. Không đổi nhãn đơn vị
  thành số xe cộng dồn trong 15 phút hoặc nhân chỉ số với 3 nếu chưa chốt
  định nghĩa; cần giữ số gốc khi đối chiếu kết quả cũ.
- MSE vòng 0 gần 1 và RMSE gần STD là kiểm tra tham khảo; RMSE được tính
  trực tiếp bằng `sqrt(MSE)*STD`, nên đây không phải hai bằng chứng độc lập.
  Chúng không chứng minh nhãn và đầu vào đã căn chỉnh đúng.
- `make_indices` chia anchor liên tiếp; các nhãn ở hai tập liền kề có thể
  dùng chung 11 mốc tương lai. Cần nêu rõ cách chia cũ; sửa để tách nhãn
  hoàn toàn sẽ tạo protocol mới, không còn đối chiếu nguyên xi baseline cũ.
- RUNBOOK đề nghị Y5 đánh giá 50 sensor mỗi 10 vòng, khác phân công giữ
  cùng cấu hình Y1/Y3/Y5. Kế hoạch paper có Y5 1.000 vòng, trong khi phân
  công setup ưu tiên Y1/Y3/Y5. Phạm vi hiện tại bám 7 việc setup; không tự
  mở rộng sang toàn bộ ma trận paper hoặc đổi tập đánh giá.
- RAM 1–2 GB, persistence MAE 40–80 và thời gian <1 phút là kỳ vọng;
  phải báo số đo thật, không coi chúng là bằng chứng đúng/sai tự động.

**Thứ tự triển khai sau rà soát:** việc 2 → hoàn thiện việc 4 → việc 7;
song song về phụ thuộc dữ liệu là việc 3 → chốt phần giao → việc 5 → việc 6.
Việc 1 giữ kết quả đã có. Có thể viết code trước khi nhận dữ liệu, nhưng tất
cả nghiệm thu trên dữ liệu thật vẫn chưa thực hiện. Người dùng tự chạy lệnh;
agent không tự chạy theo `AGENTS.md`.

## LargeST — quy tắc và điểm cần chốt

### Quy tắc bắt buộc

- Không sửa `site-packages/flgo/`; mở rộng bằng kế thừa và tham số.
- Không đổi tên hoặc xoá file cũ.
- Chỉ thêm tham số vào `config_largest.py`, giữ logic chia client cũ.
- Không sửa tay mean/std, không xoá lần chạy lỗi.
- Không đưa dữ liệu lớn lên Git.
- Benchmark: `largest_ca_<years>_g<groupsize>`.
- Task: `task_ca_<years>_g<groupsize>`.
- Mã năm: `2017`, `1719`, `1721`.

### Cần thống nhất trước khi triển khai phần liên quan

- **Danh sách file:** tài liệu ghi 5 file nhưng sơ đồ liệt kê 7.
- **Số client:** yêu cầu 158 cho cả ba bộ có thể thay đổi khi sensor chung giảm.
- **Phạm vi dừng:** giao 5 năm dưới 5.000 thì dừng Y5 hay cả việc ghép/tạo task Y3?
- **Đơn vị:** báo cáo ghi gộp ba mốc bằng trung bình nhưng gọi đơn vị xe/15 phút.
- **Nghiệm thu:** MSE vòng 0 ≈ 1 và RAM 1–2 GB là mức kỳ vọng;
  cần kiểm tra dữ liệu/nhãn để xác nhận tính đúng đắn.

### Ba file nguồn

Hiện ở `C:\Users\duypd\Downloads\`:

- `PHAN_CONG_SETUP.md` — phần việc của Duy và trưởng nhóm.
- `BAO_CAO_FLGO_LARGEST.md` — báo cáo của Khang ngày 07/12/2026.
- `bao_cao_so_lieu.json` — số liệu đi kèm báo cáo.

---

## Kết quả MNIST và tài liệu trước bàn giao

Các mục dưới giữ kết quả, lệnh chạy và bằng chứng MNIST đã có.
Các đoạn kế hoạch LargeST cũ mô tả trạng thái trước bàn giao từ Khang;
phân công hiện tại nằm ở đầu file. Các lệnh LargeST đã được bổ sung ở phần đầu;
chưa thực thi hoặc nghiệm thu phiên bản code mới.

## Benchmark mở rộng theo tiêu chí của Bảo

Đã hoàn tất **84 lượt chính và 3 lượt chạy lại cùng seed**. Mỗi lượt có 400 lượt client huấn luyện hoàn tất (3.600 bước tối ưu), dùng cùng task MNIST IID 100 client. Có 4 seed (0–3), ba thuật toán FedAvg/FedAsync/FedBuff và 7 cấu hình:

| Cấu hình | Độ trễ | Khả dụng | Dropout trước huấn luyện | Concurrency |
|---|---|---:|---:|---:|
| Cơ sở | Profile 1–5 | 100% | 0% | 20 |
| Trễ ×3 | Profile 3–15 | 100% | 0% | 20 |
| Khả dụng 50% | Profile 1–5 | 50% | 0% | 20 |
| Dropout 20% | Profile 1–5 | 100% | 20% | 20 |
| Kết hợp | Profile 3–15 | 50% | 20% | 20 |
| Concurrency 5 | Profile 1–5 | 100% | 0% | 5 |
| Concurrency 40 | Profile 1–5 | 100% | 0% | 40 |

Chạy tuần tự trên cùng một GPU. Ngân sách đếm lượt huấn luyện **hoàn tất**; lượt bị dropout được thử lại nên số lần thử gửi khác nhau. FLGo mô phỏng dropout trước local training. Harness giải phóng slot async của lượt gửi thất bại để tránh giữ slot mãi, giữ nguyên luật tổng hợp của thuật toán. Concurrency mô phỏng không tương đương chạy local training song song trên nhiều GPU.

### Cấu hình cơ sở qua 4 seed

| Thuật toán | Test accuracy TB ± SD mẫu | Đạt 90% | Thời gian mô phỏng tới 90% TB | Giây thực TB |
|---|---:|---:|---:|---:|
| fedavg | 97.13% ± 0.05 điểm % | 4/4 | 27.00 | 146.69 |
| fedasync | 96.35% ± 0.16 điểm % | 4/4 | 25.25 | 166.15 |
| fedbuff | 97.21% ± 0.14 điểm % | 4/4 | 20.00 | 154.67 |

Thời gian đạt 90% là lần đầu record quan sát đạt ngưỡng. Khi có seed chưa đạt, trung bình thời gian tới ngưỡng chỉ tính các seed đạt và phải đọc cùng cột số seed đạt. Giây thực gồm đánh giá trong vòng chạy, chưa gồm khởi tạo và đánh giá riêng từng nhóm sau cùng. Đồng hồ mô phỏng chưa hiệu chỉnh theo thời gian hệ thống thật.

### Phạm vi bằng chứng K1–K10

| Tiêu chí | Bằng chứng / giới hạn |
|---|---|
| K1 | Thời gian mô phỏng và thực tới 90%, tỷ lệ seed đạt, accuracy/loss cuối. |
| K2 | Median/p95 staleness lúc nhận và áp dụng, kèm trace và buffer dư. |
| K3 | So sánh trễ, khả dụng, dropout và cấu hình kết hợp trong grid trên. |
| K4 | Ba thuật toán, task/seed/ngân sách khớp nhau; khác biệt mục tiêu local và luật tổng hợp vẫn tồn tại. |
| K5 | Đo thời gian, throughput, RAM và CUDA ở concurrency 5/20/40. Chưa khảo sát tăng tổng số client. |
| K6 | Đếm lần thử gửi/round-trip, ước tính payload tensor, đo thời gian tính toán và công suất GPU lấy mẫu. Chưa đo traffic mạng thực hoặc điện năng toàn máy. |
| K7 | **Chưa đánh giá:** chưa có trace thực hoặc triển khai vật lý cùng workload làm ground truth. Không gán điểm fidelity. |
| K8 | Tỷ lệ dispatch thành công và accuracy validation theo nhóm trễ, có tổng hợp qua seed. |
| K9 | Code chạy được dùng clock, biến trạng thái, sampling subclass, module aggregation và logger. Minh chứng chức năng, chưa gán điểm rubric. |
| K10 | Lưu split/config/seed/manifest mã/log/trace và chạy lại cùng môi trường. Chưa tái lập độc lập trên máy khác. |

RAM dùng peak working set suốt vòng đời tiến trình, gồm khởi tạo. CUDA peaks đặt lại ở đầu vòng chạy. Payload tính từ kích thước tensor mô hình nhân số lượt gửi/nhận, chưa gồm serialization/protocol/retry bytes thực. Điện năng GPU là tích phân hình thang telemetry `power.draw` khoảng một giây/mẫu, tính giữa mẫu đầu và cuối, gồm người dùng GPU khác và chưa gồm CPU/host. Đây là ước lượng có phạm vi đo cụ thể.

### Kiểm tra chạy lại cùng seed

| Thuật toán | Hash mô hình cuối | Metric curves | Virtual trace |
|---|---|---|---|
| fedasync | Trùng | Trùng | Trùng |
| fedavg | Trùng | Trùng | Trùng |
| fedbuff | Trùng | Trùng | Trùng |

**Artifact:** [báo cáo JSON](tasks/mnist_iid_100clients_readme/bao_benchmark/full/report.json), [từng lượt chạy](tasks/mnist_iid_100clients_readme/bao_benchmark/full/runs.csv), [thống kê qua seed](tasks/mnist_iid_100clients_readme/bao_benchmark/full/aggregates.csv), [nhóm client](tasks/mnist_iid_100clients_readme/bao_benchmark/full/participation_groups.csv), [ảnh đầu ra](evidence/images/bao_benchmark/). Mỗi lượt có config, log, record, summary, trace và manifest SHA-256 mã đã chạy.

Đầu vào console mới là `python -m experiments`. Phân tích bộ lịch sử bằng `python -m experiments summarize-suite`. Sau khi chuyển cấu trúc, hash code khác bản đã chạy nên suite không tiếp tục bộ lịch sử; dùng `python -m experiments suite --smoke --output-dir tasks/mnist_iid_100clients_readme/structure_smoke` để chạy thử vào thư mục mới. Xem [kiến trúc và hướng dẫn chuyển lệnh](docs/architecture.md).

**Giới hạn chung:** bộ đánh giá hữu hạn trên MNIST IID, một máy và profile trễ tổng hợp. Không suy ra ưu thế thuật toán hoặc tính sát thực toàn diện của FLGo. LargeST và Byzantine chưa triển khai trong đợt này. Kết quả seed 0 trước đây ở các mục phía dưới là bộ chạy lịch sử, không thay thế thống kê mới.

## Môi trường đã sử dụng

- Python 3.11.9, môi trường riêng `.venv`.
- PyTorch 2.12.0+cu126, torchvision 0.27.0+cu126.
- FLGo v0.4.3, import từ mã nguồn local.
- GPU NVIDIA RTX 3050 Laptop, VRAM 6 GB.

## Cấu trúc phần thực nghiệm

```text
FLGo/
├── flgo/                         # Framework hiện có
├── experiments/                  # Package thí nghiệm của nhóm
│   ├── benchmarks/mnist/         # Baseline, latency và so sánh thuật toán
│   ├── analysis/                # Kiểm tra, tổng hợp và xuất biểu đồ
│   ├── config.py                # Đọc config, xác định gốc dự án
│   ├── recording.py             # Lưu summary và trace
│   ├── monitoring.py            # Đo tài nguyên
│   └── suite.py                 # Chạy grid kịch bản/seed
├── configs/                      # Giữ nguyên config đã sử dụng
├── scripts/                      # Công cụ hỗ trợ tiến độ
├── tasks/                        # Giữ nguyên task, log, record và kết quả
├── evidence/                     # Giữ nguyên hình, workbook và slide
└── docs/architecture.md          # Kiến trúc và lệnh chạy
```

## Đang ở đâu?

| Hạng mục | Trạng thái |
|---|---|
| Môi trường FLGo và GPU | Đã chạy được |
| Kiến trúc và execution flow | Đã khảo sát, đưa vào slide |
| FedAvg baseline 10 / 100 client | Đã chạy |
| FedAvg / FedAsync / FedBuff | 84 lượt benchmark chính và 3 lượt chạy lại, 400 lượt client mỗi lần |
| Tiêu chí Bảo | K1–K6, K8 có phép đo; K9–K10 có minh chứng; K7 chưa đánh giá |
| LargeST | Đã viết code logger, runner và setup benchmark/task; chưa chạy kiểm tra/nghiệm thu, xem mục bàn giao ở trên |
| Byzantine | Mới khảo sát điểm tích hợp |
| Technical Report / tái lập độc lập | Chưa hoàn tất |

**Mở nhanh:**

- [Slide chính — 40 trang, 9 mục](evidence/slides/FLGo_TV1_DayDu.pptx)
- [Bảng kết quả CSV](tasks/mnist_iid_100clients_readme/comparison/comparison.csv)
- [Ảnh so sánh](evidence/images/mnist_async_comparison/)
- [Workbook tiêu chí của Bảo](evidence/references/bao_evaluation_criteria.xlsx)

**Git:** bộ so sánh trước đã gộp vào `dev` và push tại `144cc230`. Code benchmark mở rộng đã commit tại `b0420ddb` trên nhánh `exp/duy/bao-mnist-benchmark`. Kết quả, biểu đồ và tài liệu này được bàn giao trong commit bằng chứng tiếp theo trên cùng nhánh.

## Bộ so sánh ban đầu (seed 0)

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

- [x] Chạy grid benchmark mở rộng: 4 seed, trễ/khả dụng/dropout và concurrency. Phạm vi cụ thể ở mục benchmark mở rộng.
- [x] Bổ sung phép đo RAM/CUDA, compute/payload/GPU power và chất lượng theo nhóm trễ, với giới hạn phép đo đã nêu.
- [ ] Nhận và đối chiếu code/dữ liệu LargeST 2017 từ Khang; xác nhận nguồn, phiên bản, cách xử lý và đơn vị dữ liệu.
- [ ] Hoàn thành 7 việc setup LargeST Y1/Y3/Y5 theo mục bàn giao từ Khang ở trên; kiểm thử trên 2017 trước khi mở rộng.
- [ ] Thiết kế threat model và thực nghiệm Byzantine.
- [ ] Hoàn thiện Technical Report, kiểm tra tái lập độc lập.

## Tiêu chí của Bảo

Sheet **EVALUATION FRAMEWORK**: cột C là tên, cột D là định nghĩa/cách đánh giá. **Bộ benchmark mở rộng ở đầu tài liệu là trạng thái mới nhất. Bảng dưới tóm tắt phạm vi bằng chứng hiện có.**

| Tiêu chí | Vị trí | Tiến độ |
|---|---|---|
| K1 — Thời gian đạt chất lượng | C4 / D4 | Đã đo qua 4 seed và grid cấu hình, có số seed đạt 90% |
| K2 — Staleness | C5 / D5 | Đã có trace và median/p95 lúc nhận, lúc áp dụng |
| K3 — Nhạy với trễ/dropout | C6 / D6 | Đã chạy trễ ×1/×3, khả dụng 100%/50%, dropout 0%/20% và kết hợp |
| K4 — So sánh sync/async/buffered | C7 / D7 | Đã chạy ba thuật toán theo cùng task/seed/ngân sách trong grid |
| K5 — Mở rộng ở tài nguyên cố định | C8 / D8 | Đã đo concurrency 5/20/40, thời gian/RAM/CUDA; chưa tăng tổng số client |
| K6 — Chi phí và năng lượng | C9 / D9 | Đã đo compute, ước tính payload, đếm trips và telemetry GPU; chưa đo mạng thực/toàn máy |
| K7 — Độ sát với hệ thống thật | C10 / D10 | Chưa có ground truth cùng workload để tính sai số |
| K8 — Công bằng tham gia | C11 / D11 | Đã đo tham gia và validation theo nhóm trễ qua 4 seed |
| K9 — Khả năng tùy biến | C12 / D12 | Có code minh chứng các điểm mở rộng chạy được, chưa chấm điểm rubric |
| K10 — Khả năng tái lập | C13 / D13 | Có artifact và kiểm tra chạy lại cùng môi trường, chưa tái lập độc lập |

### K8 — Tần suất tham gia theo độ trễ (bộ chạy trước)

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
.\.venv\Scripts\python.exe -u -m experiments compare --algorithm fedavg
.\.venv\Scripts\python.exe -u -m experiments compare --algorithm fedasync
.\.venv\Scripts\python.exe -u -m experiments compare --algorithm fedbuff
```

**Chỉ kiểm tra kết quả và xuất lại bảng/ảnh, không huấn luyện:**

```powershell
.\.venv\Scripts\python.exe -m experiments summarize-comparison
```

**Chạy K8 qua seed bổ sung** (giữ seed 0 gốc; mỗi seed/thuật toán ghi vào thư mục riêng):

```powershell
foreach ($seed in @(1, 2, 3)) {
    foreach ($algorithm in @("fedavg", "fedasync", "fedbuff")) {
        .\.venv\Scripts\python.exe -u -m experiments compare --algorithm $algorithm --seed $seed
        if ($LASTEXITCODE -ne 0) { throw "Run failed: seed=$seed algorithm=$algorithm" }
    }
}
.\.venv\Scripts\python.exe -m experiments summarize-comparison --repeat-seeds 1 2 3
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
.\.venv\Scripts\python.exe -u -m experiments baseline

# Quick Start: 100 client, 20 vòng, 1 epoch local
.\.venv\Scripts\python.exe -u -m experiments baseline --config configs/fedavg_mnist_readme.json

# Vẽ lại kết quả Quick Start đã lưu, không huấn luyện lại
.\.venv\Scripts\python.exe -m experiments baseline --config configs/fedavg_mnist_readme.json --plot-only

# Benchmark FedAvg có độ trễ; dùng task 100 client đã tạo ở bước Quick Start
.\.venv\Scripts\python.exe -u -m experiments latency

```

Các lệnh so sánh dùng [configs/mnist_async_comparison.json](configs/mnist_async_comparison.json), cần task MNIST và profile latency đã lưu. `--budget` chỉ dùng smoke test và sẽ ghi đè kết quả cùng thuật toán; tránh dùng sau khi đã lưu lượt đầy đủ. Chưa có lệnh chạy LargeST. Không dùng `python -m experiments baseline --plot-only` để thay thế bước xuất báo cáo timing/trace của `python -m experiments latency`.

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

- Hiện có **40 trang**, gồm **9 trang phân mục và 31 trang nội dung**, theo thứ tự 9 mục đã thống nhất: mục tiêu/phạm vi; tổng quan; kiến trúc/execution flow; môi trường; code/lỗi; thiết kế baseline; kết quả; async/Byzantine; kết luận/hướng tiếp theo.
- Mỗi lần làm slide: đọc bản chính, sửa và kiểm tra bản mới trong thư mục tạm; sau khi kiểm tra thành công thì thay thế **cùng tên file chính**.
- **Xóa bản cũ và file tạm, không giữ archive, không tạo nhiều bản `final`, `v2`, `updated` để bàn giao.** Nếu file đang bị PowerPoint khóa, cần đóng file rồi thay thế; chưa thay được thì phải báo rõ.
- Giữ trang phân mục và thiết kế phân cấp. Phần chưa chạy phải ghi là đang khảo sát/kế hoạch, không trình bày như kết quả hoàn tất.
- Ảnh ở `evidence/images/`: giữ ảnh nguồn đang dùng trong slide hoặc được summary kết quả tham chiếu. Xóa ảnh preview, bản trùng hoặc không còn dùng sau khi kiểm tra tham chiếu.
- Log: giữ 3 log gốc cho baseline/benchmark FedAvg và thêm 3 log đầy đủ của bộ so sánh trong `tasks/mnist_iid_100clients_readme/comparison/<algorithm>/log/`. Đây là thư mục riêng do logger của bộ so sánh khai báo, để tránh ghi đè các record cũ. Đã xóa log smoke test sau khi có kết quả đầy đủ. Log cũ/archive đã xóa theo yêu cầu. Khi chạy lại, chọn log gắn với record/summary dùng cho báo cáo trước khi dọn bản cũ.
- Không xóa task phân chia, record, summary hoặc trace dùng làm bằng chứng chỉ để giảm số lượng file. Không chỉnh sửa log thô để làm đẹp kết quả.

### Git và lịch sử bàn giao

- Code `run_baseline.py`, `run_benchmark.py` và hai config mới đã nằm trong commit **`1e036f3`**, đã được push lên `dev` trong phiên làm việc.
- Tài liệu tiến độ và workbook tiêu chí đã có trong commit `8be3fe1`. Commit bàn giao `5ad82155` bao gồm `run_comparison.py`, `summarize_comparison.py`, config, kết quả, ảnh, slide và việc dọn log cũ. Đã gộp bộ bàn giao trước vào `dev` và push tại `144cc230`. File khóa PowerPoint `~$...` và thay đổi kết thúc dòng của ví dụ gốc không đưa vào commit.
- Đã đưa 12 file ví dụ gốc trở lại `example/`, xóa thư mục `evidence/example/` rỗng. `git diff` hiện không có thay đổi nội dung `example/realworld_case/server_process.py`, dù status còn báo M do khác kết thúc dòng. Các ví dụ gốc không phải code benchmark mới.
- Trước khi bàn giao: xem `git status`, stage đúng file cần gửi, kiểm tra diff; không dùng `git add .` khi còn file tạm hoặc thay đổi chưa phân loại.
- Quy trình nhóm nằm trong [CONTRIBUTING.md](CONTRIBUTING.md). Việc commit/push thêm phải theo yêu cầu hiện tại của người dùng, không suy ra từ việc đã tạo file local.

Code và bằng chứng benchmark mở rộng được bàn giao trên nhánh `exp/duy/bao-mnist-benchmark`; tích hợp vào `dev` qua PR theo `CONTRIBUTING.md`.

---

**Khi cập nhật:** Sau mỗi công việc, ghi ngày, config/lệnh đã chạy, commit hoặc trạng thái source, đường dẫn kết quả, tiêu chí đã đo và phần còn thiếu. Khi sửa/tạo slide, áp dụng mục 6 và cập nhật số trang nếu thay đổi. Không giữ các con số cũ nếu record đang dùng đã được thay bởi một lượt chạy mới.
