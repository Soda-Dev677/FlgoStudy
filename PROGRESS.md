# Tiến độ TV1, tiêu chí đánh giá và quản lý dữ liệu

Cập nhật: **02/12/2026**, múi giờ Asia/Bangkok. Người phụ trách TV1: **Duy**.

Tài liệu này ghi trạng thái đã có bằng chứng trong workspace. Cập nhật lại sau mỗi công việc hoàn tất; không đổi trạng thái thành “đã làm” chỉ vì có source hoặc kế hoạch.

## 1. Đang làm tới đâu?

**Đã setup và chạy FedAvg/MNIST; đang ở bước đầu benchmark FLGo theo tiêu chí của Bảo. Đã chạy thêm FedAsync/FedBuff theo cùng ngân sách huấn luyện; chưa tích hợp LargeST hoặc Byzantine extension.**

| Giai đoạn | Trạng thái và bằng chứng |
|---|---|
| Thiết lập môi trường | Đã chạy source local với Python 3.11.9, PyTorch 2.12.0+cu126, torchvision 0.27.0+cu126, FLGo v0.4.3 và RTX 3050 Laptop 6 GB |
| Khảo sát framework | Đã tổng hợp module, luồng FedAvg, code liên quan và điểm mở rộng vào slide; chưa kiểm thử toàn bộ repo |
| Baseline FedAvg | Đã chạy MNIST IID với 10 client/5 vòng và 100 client/20 vòng |
| Benchmark theo tiêu chí Bảo | Đã có phép đo bước đầu cho K1 (thời gian tới 90%), K2 (staleness), K4 (so sánh sync/async/buffered); chưa hoàn tất K1–K10 |
| So sánh sync/async/buffered | Đã chạy FedAvg/FedAsync/FedBuff, mỗi thuật toán 400 lượt client; đã kiểm tra trace và xuất bảng so sánh một seed |
| LargeST | Chưa có loader, model/task/config tích hợp hoặc kết quả thực nghiệm; chưa tải dữ liệu LargeST vào workspace này |
| Byzantine | Mới khảo sát điểm tích hợp. Source có ví dụ backdoor nhưng chưa kiểm chứng kịch bản tấn công/phòng vệ của đề tài |
| Báo cáo | Có slide đầy đủ; Technical Report và kiểm tra tái lập độc lập chưa hoàn tất |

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

### Bộ so sánh chung ngân sách, hoàn tất ngày 02/12/2026

Mỗi thuật toán dùng cùng task MNIST IID 100 client, CNN, seed 0, batch 64, LR 0,1, 1 epoch/lượt và cùng profile độ trễ cố định 1–5 đơn vị/client. Ngân sách **400 lượt client huấn luyện**, tương đương **3.600 bước tối ưu**, tối đa **20 lượt đang xử lý**. Đã xác nhận task, profile và mã harness có cùng SHA-256 giữa ba lượt.

| Thuật toán | Test accuracy | Test loss | Tổng thời gian mô phỏng | Tổng thời gian thực (s) | Lần đầu thấy ≥90% (mô phỏng / giây thực) | Staleness áp dụng median / p95 | Áp dụng / còn buffer |
|---|---:|---:|---:|---:|---|---:|---:|
| fedavg | 97,15% | 0,0925 | 120 | 143,89 | 30 / 37,98 | 0,0 / 0,0 | 400 / 0 |
| fedasync | 96,20% | 0,1170 | 85 | 136,47 | 25 / 41,60 | 3,0 / 5,0 | 400 / 0 |
| fedbuff | 97,03% | 0,0944 | 88 | 95,36 | 22 / 37,03 | 1,0 / 2,0 | 396 / 4 |

Đã kiểm tra 400 lượt dispatch/train/receive cho mỗi thuật toán, không còn công việc đang xử lý. Số lần tổng hợp khác nhau theo cơ chế gốc. FedAsync dùng α=0,6, μ=0,005 và trọng số `poly`; FedBuff dùng `buffer_ratio=0,1` (ngưỡng 10 cập nhật), η=1,0. Không sửa thuật toán gốc, không ép xả buffer cuối. Staleness là chênh lệch phiên bản server lúc gửi/lúc áp dụng, không phải giây, và chỉ thống kê phần đã áp dụng.

Đánh giá tại trạng thái mô hình đầu tiên sau mỗi mốc 20 cập nhật nhận được và trạng thái cuối. Vì vậy thời điểm đạt 90% là **lần đầu quan sát trong record**, chưa phải thời điểm hội tụ chính xác. Thời gian thực đo vòng chạy, gồm đánh giá nhưng không gồm khởi tạo hoặc xuất ảnh. PyTorch bật deterministic; đây là bộ chạy mới, không thay thời gian bằng 87,47 giây của benchmark FedAvg cũ.

Đây là kết quả một seed/profile với tham số native mặc định, chưa tuning. FedAsync dùng mục tiêu local có proximal term, FedBuff dùng delta và luật tổng hợp native; không quy mọi khác biệt cho cơ chế lập lịch. Không suy ra hiệu năng triển khai thật từ thời gian mô phỏng. Chưa hoàn tất toàn bộ K1–K10, chưa tái lập độc lập một paper.

- [Bảng CSV](tasks/mnist_iid_100clients_readme/comparison/comparison.csv), [bản JSON](tasks/mnist_iid_100clients_readme/comparison/comparison.json), [cấu hình chung](configs/mnist_async_comparison.json).
- [FedAvg](tasks/mnist_iid_100clients_readme/comparison/fedavg/summary.json), [FedAsync](tasks/mnist_iid_100clients_readme/comparison/fedasync/summary.json), [FedBuff](tasks/mnist_iid_100clients_readme/comparison/fedbuff/summary.json). Mỗi thư mục có record, trace và log tương ứng.
- [Ảnh kết quả so sánh](evidence/images/mnist_async_comparison/). Nguồn code chạy: HEAD `8be3fe1` cộng harness/config chưa commit, SHA harness ghi trong từng summary.

## 2. File tiêu chí của Bảo nằm ở đâu và đưa lên repo thế nào?

Giữ bản XLSX gốc, không sửa nội dung nghiên cứu khi chạy benchmark:

- Bản dùng trong repo: [evidence/references/bao_evaluation_criteria.xlsx](evidence/references/bao_evaluation_criteria.xlsx).
- Tên file nguồn: `Thiên Bảo.report.xlsx`. Bản trong repo được sao chép nguyên trạng từ file người dùng cung cấp.
- SHA-256 bản đã sao chép: `C453A0252AFD677F3366789D0D38D0AD107E759577AE56CEB7FCD0122E6AD7F2`.
- Tab chính: **EVALUATION FRAMEWORK**. Cột **C** là tên tiêu chí, **D** là định nghĩa/cách đánh giá, **G** là mức ưu tiên, **H** là bằng chứng cần ghi. Cột **E** liên kết ID nguồn, **F** ghi attribution, **I–J** ghi nguồn tổng hợp và lý do lựa chọn.
- Các tab `PAPERS`, `LITERATURE MATRIX`, `CROSS-STUDY COMPARISON` dùng để truy xuất nguồn nghiên cứu và đối chiếu ý nghĩa các phép đo.

| Tiêu chí | Ô tên / cách đánh giá | Trạng thái hiện tại |
|---|---|---|
| K1 – Thời gian đạt chất lượng mục tiêu | C4 / D4 | Đã đo lần đầu quan sát đạt 90% cho ba thuật toán, theo cả thời gian mô phỏng và thời gian thực |
| K2 – Phân bố staleness | C5 / D5 | Đã lưu staleness lúc nhận/lúc áp dụng, median/p95 cho FedAsync/FedBuff; đơn vị là phiên bản mô hình |
| K3 – Nhạy với độ trễ/online/dropout | C6 / D6 | Mới có một kịch bản độ trễ, chưa là nghiên cứu độ nhạy |
| K4 – So sánh sync/async/buffered | C7 / D7 | Đã có một lượt so sánh 400 lượt client/thuật toán, cùng task/seed/profile; chưa mở rộng nhiều seed/kịch bản |
| K5 – Khả năng mở rộng ở tài nguyên cố định | C8 / D8 | Chưa thiết kế bài đo riêng, chưa đo peak RAM; hai baseline không đủ kết luận K5 |
| K6 – Chi phí truyền thông/tính toán/năng lượng | C9 / D9 | Chưa có phép đo chi phí đầy đủ hoặc đo năng lượng |
| K7 – Độ sát với hệ thống/trace thật | C10 / D10 | Chưa có ground truth để đối chứng |
| K8 – Công bằng tham gia | C11 / D11 | Trace đã có client tham gia, chưa phân tích công bằng theo nhóm |
| K9 – Khả năng tùy biến | C12 / D12 | Có ví dụ bổ sung script/logger và bản sửa dữ liệu; chưa có checklist/rubric hoàn chỉnh |
| K10 – Khả năng tái lập | C13 / D13 | Có config, seed, task, record, log, trace; chưa kiểm chứng tái lập độc lập |

Đây là bộ tiêu chí tổng hợp của nhóm từ nghiên cứu, **không phải chương trình hoặc thuật toán chạy riêng**. Thực nghiệm FedAvg/FedAsync/FedBuff phải được cấu hình và thu thập chỉ số theo các tiêu chí đã chọn. Phân biệt phép đo gốc trong paper với phần nhóm đề xuất; chưa gán điểm nếu chưa có rubric.

Khi commit minh chứng, có thể đưa bản XLSX này cùng `PROGRESS.md` lên repo. Mọi thay đổi trong file tiêu chí cần được ghi lại, không tự thay nội dung khoa học để khớp kết quả thực nghiệm. Việc tạo tài liệu/bản sao local không có nghĩa là đã push.

## 3. Dataset sẽ lưu và đưa lên như thế nào?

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

## 4. Thứ tự công việc tiếp theo

1. Đã hoàn thành lượt so sánh đầu tiên FedAvg/FedAsync/FedBuff và kiểm tra ngân sách, trace, buffer. Chưa xem đây là toàn bộ benchmark của Bảo.
2. Mở rộng nhiều seed, mức trễ và dropout, thiết kế thêm phép đo tài nguyên/công bằng nếu nhóm chọn các tiêu chí tương ứng.
3. Khảo sát/tích hợp LargeST và chạy baseline trên subset trước, sau đó áp dụng các phép đo phù hợp. Chưa tải hoặc tích hợp LargeST trong bước này.
4. Thiết kế threat model, tấn công/phòng vệ và thí nghiệm kiểm chứng Byzantine extension.
5. Hoàn thiện Technical Report và kiểm tra tái lập độc lập từ hướng dẫn, config và task.

Không coi K1–K10 đều hoàn thành sau một lượt chạy. Các bước có thể điều chỉnh theo yêu cầu mới của nhóm, nhưng phải ghi rõ lý do và trạng thái.

## 5. Lệnh chạy hiện có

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

# So sánh theo ngân sách 400 lượt client, chạy lần lượt
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedavg
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedasync
.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedbuff

# Kiểm tra đủ ba lượt và xuất CSV, JSON, biểu đồ so sánh
.\.venv\Scripts\python.exe summarize_comparison.py
```

Các lệnh so sánh dùng [configs/mnist_async_comparison.json](configs/mnist_async_comparison.json), cần task MNIST và profile latency đã lưu. `--budget` chỉ dùng smoke test và sẽ ghi đè kết quả cùng thuật toán; tránh dùng sau khi đã lưu lượt đầy đủ. Chưa có lệnh chạy LargeST. Không dùng `run_baseline.py --plot-only` để thay thế bước xuất báo cáo timing/trace của `run_benchmark.py`.

## 6. Slide: chỉ giữ một bản mới nhất

**File chính duy nhất:** [evidence/slides/FLGo_TV1_DayDu.pptx](evidence/slides/FLGo_TV1_DayDu.pptx).

- Hiện có **31 trang**, gồm **9 trang phân mục và 22 trang nội dung**, theo thứ tự 9 mục đã thống nhất: mục tiêu/phạm vi; tổng quan; kiến trúc/execution flow; môi trường; code/lỗi; thiết kế baseline; kết quả; async/Byzantine; kết luận/hướng tiếp theo.
- Mỗi lần làm slide: đọc bản chính, sửa và kiểm tra bản mới trong thư mục tạm; sau khi kiểm tra thành công thì thay thế **cùng tên file chính**.
- **Xóa bản cũ và file tạm, không giữ archive, không tạo nhiều bản `final`, `v2`, `updated` để bàn giao.** Nếu file đang bị PowerPoint khóa, cần đóng file rồi thay thế; chưa thay được thì phải báo rõ.
- Giữ trang phân mục và thiết kế phân cấp. Phần chưa chạy phải ghi là đang khảo sát/kế hoạch, không trình bày như kết quả hoàn tất.
- Ảnh ở `evidence/images/`: giữ ảnh nguồn đang dùng trong slide hoặc được summary kết quả tham chiếu. Xóa ảnh preview, bản trùng hoặc không còn dùng sau khi kiểm tra tham chiếu.
- Log: giữ 3 log gốc cho baseline/benchmark FedAvg và thêm 3 log đầy đủ của bộ so sánh trong `tasks/mnist_iid_100clients_readme/comparison/<algorithm>/log/`. Đây là thư mục riêng do logger của bộ so sánh khai báo, để tránh ghi đè các record cũ. Đã xóa log smoke test sau khi có kết quả đầy đủ. Log cũ/archive đã xóa theo yêu cầu. Khi chạy lại, chọn log gắn với record/summary dùng cho báo cáo trước khi dọn bản cũ.
- Không xóa task phân chia, record, summary hoặc trace dùng làm bằng chứng chỉ để giảm số lượng file. Không chỉnh sửa log thô để làm đẹp kết quả.

## 7. Git và các việc chưa commit

- Code `run_baseline.py`, `run_benchmark.py` và hai config mới đã nằm trong commit **`1e036f3`**, đã được push lên `dev` trong phiên làm việc.
- Tài liệu tiến độ và workbook tiêu chí đã có trong commit `8be3fe1`. Commit bàn giao hiện tại bao gồm `run_comparison.py`, `summarize_comparison.py`, config, kết quả, ảnh, slide và việc dọn log cũ. Chưa push commit bàn giao này. File khóa PowerPoint `~$...` và thay đổi kết thúc dòng của ví dụ gốc không đưa vào commit.
- Đã đưa 12 file ví dụ gốc trở lại `example/`, xóa thư mục `evidence/example/` rỗng. `git diff` hiện không có thay đổi nội dung `example/realworld_case/server_process.py`, dù status còn báo M do khác kết thúc dòng. Các ví dụ gốc không phải code benchmark mới.
- Trước khi bàn giao: xem `git status`, stage đúng file cần gửi, kiểm tra diff; không dùng `git add .` khi còn file tạm hoặc thay đổi chưa phân loại.
- Quy trình nhóm nằm trong [CONTRIBUTING.md](CONTRIBUTING.md). Việc commit/push thêm phải theo yêu cầu hiện tại của người dùng, không suy ra từ việc đã tạo file local.

## 8. Khi cập nhật tài liệu này

Sau mỗi công việc, ghi ngày, config/lệnh đã chạy, commit hoặc trạng thái source, đường dẫn kết quả, tiêu chí đã đo và phần còn thiếu. Khi sửa/tạo slide, áp dụng mục 6 và cập nhật số trang nếu thay đổi. Không giữ các con số cũ nếu record đang dùng đã được thay bởi một lượt chạy mới.
