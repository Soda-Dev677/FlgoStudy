# Tiến độ TV1, tiêu chí đánh giá và quản lý dữ liệu

Cập nhật: **01/12/2026**, múi giờ Asia/Bangkok. Người phụ trách TV1: **Duy**.

Tài liệu này ghi trạng thái đã có bằng chứng trong workspace. Cập nhật lại sau mỗi công việc hoàn tất; không đổi trạng thái thành “đã làm” chỉ vì có source hoặc kế hoạch.

## 1. Đang làm tới đâu?

**Đã setup và chạy FedAvg/MNIST; đang ở bước đầu benchmark FLGo theo tiêu chí của Bảo. Chưa chạy FedAsync/FedBuff, chưa tích hợp LargeST hoặc Byzantine extension.**

| Giai đoạn | Trạng thái và bằng chứng |
|---|---|
| Thiết lập môi trường | Đã chạy source local với Python 3.11.9, PyTorch 2.12.0+cu126, torchvision 0.27.0+cu126, FLGo v0.4.3 và RTX 3050 Laptop 6 GB |
| Khảo sát framework | Đã tổng hợp module, luồng FedAvg, code liên quan và điểm mở rộng vào slide; chưa kiểm thử toàn bộ repo |
| Baseline FedAvg | Đã chạy MNIST IID với 10 client/5 vòng và 100 client/20 vòng |
| Benchmark theo tiêu chí Bảo | Đã chạy một kịch bản FedAvg có độ trễ, đo thời gian tới ngưỡng 90% test accuracy và lưu trace |
| So sánh sync/async/buffered | Chưa chạy FedAsync/FedBuff, chưa có bảng so sánh hoàn chỉnh |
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

## 2. File tiêu chí của Bảo nằm ở đâu và đưa lên repo thế nào?

Giữ bản XLSX gốc, không sửa nội dung nghiên cứu khi chạy benchmark:

- Bản dùng trong repo: [evidence/references/bao_evaluation_criteria.xlsx](evidence/references/bao_evaluation_criteria.xlsx).
- Tên file nguồn: `Thiên Bảo.report.xlsx`. Bản trong repo được sao chép nguyên trạng từ file người dùng cung cấp.
- SHA-256 bản đã sao chép: `C453A0252AFD677F3366789D0D38D0AD107E759577AE56CEB7FCD0122E6AD7F2`.
- Tab chính: **EVALUATION FRAMEWORK**. Cột **C** là tên tiêu chí, **D** là định nghĩa/cách đánh giá, **G** là mức ưu tiên, **H** là bằng chứng cần ghi. Cột **E** liên kết ID nguồn, **F** ghi attribution, **I–J** ghi nguồn tổng hợp và lý do lựa chọn.
- Các tab `PAPERS`, `LITERATURE MATRIX`, `CROSS-STUDY COMPARISON` dùng để truy xuất nguồn nghiên cứu và đối chiếu ý nghĩa các phép đo.

| Tiêu chí | Ô tên / cách đánh giá | Trạng thái hiện tại |
|---|---|---|
| K1 – Thời gian đạt chất lượng mục tiêu | C4 / D4 | Đã có phép đo ngưỡng 90% cho một lượt FedAvg có độ trễ |
| K2 – Phân bố staleness | C5 / D5 | Chưa đo cho FedAsync/FedBuff |
| K3 – Nhạy với độ trễ/online/dropout | C6 / D6 | Mới có một kịch bản độ trễ, chưa là nghiên cứu độ nhạy |
| K4 – So sánh sync/async/buffered | C7 / D7 | Chưa hoàn thành; mới có FedAvg |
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

1. Chốt protocol so sánh: task, seed, profile độ trễ, lịch tham gia khi cần, ngưỡng chất lượng và ngân sách công việc. Cùng số vòng aggregation chưa chắc tương đương lượng huấn luyện giữa ba thuật toán.
2. Chạy FedAsync với protocol đã chốt; ghi độ cũ cập nhật và các chỉ số thời gian/chất lượng.
3. Chạy FedBuff; khai báo buffer size và các tham số, giữ điều kiện so sánh tương ứng.
4. Tổng hợp FedAvg/FedAsync/FedBuff theo tiêu chí đã chọn. Sau khi cách chạy/đo được kiểm tra, mới mở rộng các mức trễ, dropout, seed và tài nguyên.
5. Khảo sát/tích hợp LargeST và chạy baseline trước; sau đó áp dụng các phép đo phù hợp.
6. Thiết kế threat model, tấn công/phòng vệ và thí nghiệm kiểm chứng Byzantine extension; hoàn thiện báo cáo và khả năng tái lập.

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
```

Các script hiện có chưa phải lệnh chạy FedAsync, FedBuff hoặc LargeST. Không dùng `run_baseline.py --plot-only` để thay thế bước xuất báo cáo timing/trace của `run_benchmark.py`.

## 6. Slide: chỉ giữ một bản mới nhất

**File chính duy nhất:** [evidence/slides/FLGo_TV1_DayDu.pptx](evidence/slides/FLGo_TV1_DayDu.pptx).

- Hiện có **27 trang**, gồm **9 trang phân mục và 18 trang nội dung**, theo thứ tự 9 mục đã thống nhất: mục tiêu/phạm vi; tổng quan; kiến trúc/execution flow; môi trường; code/lỗi; thiết kế baseline; kết quả; async/Byzantine; kết luận/hướng tiếp theo.
- Mỗi lần làm slide: đọc bản chính, sửa và kiểm tra bản mới trong thư mục tạm; sau khi kiểm tra thành công thì thay thế **cùng tên file chính**.
- **Xóa bản cũ và file tạm, không giữ archive, không tạo nhiều bản `final`, `v2`, `updated` để bàn giao.** Nếu file đang bị PowerPoint khóa, cần đóng file rồi thay thế; chưa thay được thì phải báo rõ.
- Giữ trang phân mục và thiết kế phân cấp. Phần chưa chạy phải ghi là đang khảo sát/kế hoạch, không trình bày như kết quả hoàn tất.
- Ảnh ở `evidence/images/`: giữ ảnh nguồn đang dùng trong slide hoặc được summary kết quả tham chiếu. Xóa ảnh preview, bản trùng hoặc không còn dùng sau khi kiểm tra tham chiếu.
- Log: hiện giữ 3 log chính, tương ứng baseline 10 client, Quick Start 100 client và lượt benchmark có độ trễ đã xuất đủ trace. Log cũ/archive đã xóa theo yêu cầu. Khi chạy lại, chọn log gắn với record/summary dùng cho báo cáo trước khi dọn bản cũ.
- Không xóa task phân chia, record, summary hoặc trace dùng làm bằng chứng chỉ để giảm số lượng file. Không chỉnh sửa log thô để làm đẹp kết quả.

## 7. Git và các việc chưa commit

- Code `run_baseline.py`, `run_benchmark.py` và hai config mới đã nằm trong commit **`1e036f3`**, đã được push lên `dev` trong phiên làm việc.
- Slide, ảnh, file tiêu chí vừa sao chép, tài liệu này, phần kết quả và việc dọn file **chưa được commit/push trong bước tạo tài liệu này**.
- Có 12 file ví dụ gốc chuyển từ `example/` sang `evidence/example/`, chưa commit. 11 file giữ nguyên nội dung; `realworld_case/server_process.py` có đổi import. Đây không phải code benchmark FedAvg mới. Vị trí này cần được xử lý riêng; chưa tự di chuyển hoặc xóa trong bước viết tài liệu.
- Trước khi bàn giao: xem `git status`, stage đúng file cần gửi, kiểm tra diff; không dùng `git add .` khi còn file tạm hoặc thay đổi chưa phân loại.
- Quy trình nhóm nằm trong [CONTRIBUTING.md](CONTRIBUTING.md). Việc commit/push thêm phải theo yêu cầu hiện tại của người dùng, không suy ra từ việc đã tạo file local.

## 8. Khi cập nhật tài liệu này

Sau mỗi công việc, ghi ngày, config/lệnh đã chạy, commit hoặc trạng thái source, đường dẫn kết quả, tiêu chí đã đo và phần còn thiếu. Khi sửa/tạo slide, áp dụng mục 6 và cập nhật số trang nếu thay đổi. Không giữ các con số cũ nếu record đang dùng đã được thay bởi một lượt chạy mới.
