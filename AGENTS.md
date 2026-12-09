# Quy tắc bắt buộc khi làm việc trong repository

## Đọc trước khi sửa

- Đọc `docs/architecture.md` và `CONTRIBUTING.md` trước khi tạo hoặc di chuyển code.
- Kiểm tra module và lệnh hiện có trước khi thêm chức năng tương tự.
- Nếu thay đổi cấu trúc, cập nhật tài liệu kiến trúc và lệnh trong `PROGRESS.md`.

## Vị trí code và dữ liệu

- Không tạo script thực thi Python mới ở gốc repository.
- Code thí nghiệm dùng chung đặt trong `experiments/`.
- Code riêng MNIST đặt trong `experiments/benchmarks/mnist/`.
- Code riêng LargeST đặt trong `experiments/benchmarks/largest/` khi triển khai.
- Phân tích kết quả đặt trong `experiments/analysis/`.
- `scripts/` chỉ dành cho công cụ bảo trì repository.
- Config đầu vào đặt trong `configs/`; không trộn config với artifact đầu ra.
- Task, log, record và kết quả từng lượt đặt trong `tasks/`.
- Bằng chứng môi trường máy đặt trong `evidence/environments/`.
- Không di chuyển artifact lịch sử hoặc sửa metadata cũ để khớp cấu trúc mới.
- Không sửa lõi `flgo/` hoặc `site-packages/flgo/` để thực hiện phần setup LargeST.
- Không đưa dataset lớn, môi trường Python hoặc cache lên Git.

## Console chung

- Đăng ký lệnh mới trong `experiments/runner.py`.
- Module nhận tham số qua `main(argv=None)` và trả mã thoát khi có lỗi.
- Người dùng chạy từ gốc repo bằng `python -m experiments COMMAND`.
- Không tạo một entry point riêng ở gốc hoặc thêm repo vào `sys.path` để né cấu trúc package.

## Quyền chạy chương trình

- Người dùng tự thực thi lệnh chạy; agent chỉ sửa code, tài liệu và cung cấp lệnh.
- Không tự chạy chương trình, import module để thực thi, smoke test, test suite,
  benchmark, huấn luyện hoặc tác vụ nền khi chưa được người dùng cho phép rõ ràng.
- Có thể đọc/tìm file, sửa/di chuyển file được yêu cầu và xem Git diff/status.
- Không đánh dấu phiên bản code mới đã chạy thành công nếu người dùng chưa chạy
  hoặc chưa cung cấp kết quả. Phân biệt lần kiểm tra cũ với phiên bản sau khi sửa.

## Lệnh chạy LargeST

Các lệnh dưới đây do người dùng tự chạy trong PowerShell từ `D:\FlgoStudy\FLGo`.
Dùng trực tiếp Python của `.venv`, không bắt buộc kích hoạt môi trường.
Danh sách lệnh này không cấp quyền cho agent tự thực thi chương trình.

### Kiểm tra không cần dataset

```powershell
.\.venv\Scripts\python.exe -m experiments largest-run --config configs/largest.json --check-config
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_largest.py -v
```

Người dùng đã cung cấp kết quả của phiên bản code tại commit `2eaefbf2`:
config hợp lệ và **7/7 test đạt**. Dòng lỗi `missing_env.json` trong test là
tình huống cố ý để kiểm tra ghi nhận thất bại, không phải lỗi nghiệm thu.
Kết quả này chưa xác nhận logger, huấn luyện hoặc đo tài nguyên trên dữ liệu thật.

### Ghi cấu hình máy

Chạy trên chính máy dùng cho thí nghiệm; chạy lại nếu môi trường thay đổi:

```powershell
.\.venv\Scripts\python.exe -m experiments collect-env --output evidence/environments/duy/env.json
```

### Tạo task và chạy thử khi có dữ liệu sạch

Chỉnh `experiment.data_dir`, `years`, `env_file` và `task` trong
`configs/largest.json` theo đầu vào thực tế. Mặc định Y1 dùng
`data/ca/2017_full` và `tasks/task_ca_2017_g50`. Thư mục dữ liệu phải có đủ:
`his.npz`, `idx_train.npy`, `idx_val.npy`, `idx_test.npy`, `report.json`,
`sensor_ids.npy`, `miss_ratio.npy`.

Chạy lần lượt, chỉ tiếp tục khi lệnh trước thành công:

```powershell
.\.venv\Scripts\python.exe -m experiments largest-setup --config configs/largest.json
.\.venv\Scripts\python.exe -m experiments largest-run --config configs/largest.json --check-inputs
.\.venv\Scripts\python.exe -m experiments largest-run --config configs/largest.json --run-id Y1_logger_check --rounds 3 --proportion 0.05 --num-steps 5 --batch-size 16 --eval-interval 1
```

`largest-setup` từ chối ghi đè task; không chạy lại lệnh tạo nếu đã có đúng task
và manifest. Muốn tạo bộ mới, dùng `--task-path tasks/<ten-moi>` và cập nhật
`experiment.task` tương ứng; nếu benchmark khác source thì dùng tên mới qua
`--bmk-name`. `--check-inputs` không huấn luyện.

Nghiệm thu logger: record 3 vòng có 4 điểm (gồm vòng 0) cho `virtual_time`,
`mae_h3`, `mae_h6`, `mae_h12`; `virtual_time` trùng `time`. Đối chiếu
`test_mae_real` với logger gốc cùng dữ liệu, model, seed và môi trường.
Record FLGo nằm trong `<task>/record/`; bảng từng lượt ở `tasks/largest/runs.jsonl`;
thống kê tạo task nằm trong `<task>/gen_stats.json`.

Sau khi nghiệm thu, chạy cấu hình đầy đủ trong JSON bằng:

```powershell
.\.venv\Scripts\python.exe -m experiments largest-run --config configs/largest.json
```

### Tìm sensor chung (khi có sensor_ids.npy)

```powershell
.\.venv\Scripts\python.exe -m experiments sensor-intersection --config configs/largest.json
```

Chỉnh `sensor_intersection.dirs` theo thư mục các năm đã nhận. Hướng dẫn chi tiết
và phạm vi phép đo: `docs/architecture.md`; trạng thái nghiệm thu: `PROGRESS.md`.
