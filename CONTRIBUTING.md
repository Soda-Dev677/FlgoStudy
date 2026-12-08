# Quy tắc làm việc GitHub

Mọi thành viên cần đọc và tuân thủ tài liệu này trước khi sửa code, tạo nhánh, commit hoặc gửi Pull Request (PR).

## 1. Vai trò các nhánh

| Nhánh | Mục đích | Cách cập nhật |
|---|---|---|
| `main` | Bản ổn định để demo và báo cáo | Nhận PR từ `dev` sau khi kiểm tra |
| `dev` | Tích hợp công việc của nhóm | Nhận PR từ các nhánh công việc |
| Nhánh công việc | Làm một tính năng, sửa lỗi hoặc thí nghiệm | Thành viên tự commit và push |

Luồng làm việc: **nhánh công việc → dev → main**.

- Không push trực tiếp vào `main` hoặc `dev`.
- Mỗi nhánh chỉ xử lý một công việc cụ thể.
- Nếu repo vẫn dùng `FLGo` làm nhánh chính, leader cần thống nhất tên nhánh và chuẩn bị `main`, `dev` trước khi áp dụng quy trình này. Không tự ý đổi tên hoặc xóa nhánh chung.

## 2. Quy tắc tên thành viên

- Mỗi người chọn một tên định danh và dùng thống nhất trong tên nhánh, commit và tiêu đề PR.
- Dùng chữ thường, không dấu, không khoảng trắng. Ví dụ: `duy`.
- Nếu trùng tên, thêm phần tên hoặc chữ cái để phân biệt, ví dụ `duy-phan`.
- Các tên trong ví dụ chỉ để minh họa; thay bằng tên định danh của người thực hiện.

## 3. Quy tắc tạo và đặt tên nhánh

Tạo nhánh từ `dev` đã cập nhật, theo mẫu:

```text
<loai>/<ten-thanh-vien>/<noi-dung>
```

| Loại | Dùng khi |
|---|---|
| `feat` | Thêm chức năng |
| `fix` | Sửa lỗi |
| `exp` | Thêm hoặc chạy thí nghiệm |
| `docs` | Viết tài liệu, báo cáo, slide |
| `chore` | Sửa cấu hình, dependencies hoặc dọn dự án |

Ví dụ:

```text
feat/duy/largest-loader
fix/duy/checkpoint-learning-rate
exp/duy/fedasync-mnist
docs/duy/flgo-architecture
chore/duy/update-dependencies
```

Phần nội dung dùng tiếng Anh, chữ thường và dấu `-` để nối từ. Không đặt tên chung chung như `test`, `new-branch`, `final`.

## 4. Quy tắc đặt tên commit

Commit bắt buộc có tên định danh của thành viên, theo mẫu:

```text
<loai>(<ten-thanh-vien>): <mo-ta-ngan>
```

Ví dụ:

```text
feat(duy): add LargeST dataset loader
fix(duy): restore client learning rate from checkpoint
exp(duy): add FedAsync MNIST configuration and results
docs(duy): explain FLGo execution flow
chore(duy): ignore downloaded datasets
```

- Dùng các loại đã quy định ở phần tên nhánh.
- Viết mô tả ngắn bằng tiếng Anh, nêu rõ thay đổi.
- Mỗi commit gồm các thay đổi có liên quan đến nhau.
- Không dùng tên như `update`, `fix bug`, `done`, `final2`.
- Tên trong commit là quy ước của nhóm; vẫn phải cấu hình đúng Git author của mình. Không dùng danh tính của thành viên khác.

## 5. Quy trình làm việc

Nhận việc trên Issue hoặc thống nhất người phụ trách với nhóm trước khi bắt đầu.

Từ working tree đã sạch, cập nhật `dev` rồi tạo nhánh công việc:

```powershell
git switch dev
git pull --ff-only origin dev
git switch -c feat/duy/largest-loader
```

Sau khi sửa code và kiểm tra, xem lại diff rồi commit các file liên quan:

```powershell
git status
git diff
git add <duong-dan-file>
git diff --cached
git commit -m "feat(duy): add LargeST dataset loader"
git push -u origin feat/duy/largest-loader
```

Thay tên nhánh, tên thành viên và đường dẫn file cho đúng công việc thực tế. Sau đó mở PR với **base: `dev`**, **compare: nhánh công việc**.

## 6. Quy tắc Pull Request và review

Tiêu đề PR dùng cùng mẫu với commit, bao gồm tên thành viên:

```text
feat(duy): add LargeST dataset loader
```

Nội dung PR cần có:

```markdown
## Mục đích
Giải quyết vấn đề gì?

## Thay đổi
Đã bổ sung hoặc sửa những gì?

## Kiểm tra
Đã chạy lệnh/config nào, kết quả ra sao?
Ghi rõ phần chưa kiểm tra hoặc lỗi còn tồn tại.

## Issue liên quan
Closes #<so-issue>
```

- PR phải được ít nhất một thành viên khác duyệt trước khi merge.
- Người tạo PR xử lý góp ý và kiểm tra xung đột trước khi merge.
- Dùng **Squash and merge** khi gộp nhánh công việc vào `dev`; kiểm tra tiêu đề squash commit vẫn đúng mẫu có tên thành viên.
- Xóa nhánh công việc sau khi merge; không xóa `main` hoặc `dev`.
- Khi `dev` đã được kiểm tra ổn định, leader mở PR từ `dev` vào `main` để chốt bản demo hoặc báo cáo.
- Không force push lên nhánh chung. Không ghi đè công việc của người khác.

## 7. File và bằng chứng thí nghiệm

- File Python dùng `snake_case`; tên tài liệu và ảnh dùng chữ không dấu, không khoảng trắng.
- Config đặt trong `configs/`, nêu rõ thuật toán, dataset và cấu hình chính.
- Ảnh minh họa đặt trong `evidence/images/`; slide đặt trong `evidence/slides/`.
- Log và kết quả thí nghiệm giữ theo cấu trúc `tasks/<task_name>/log/` và `tasks/<task_name>/record/` của FLGo.
- Mỗi thí nghiệm phải ghi lại thuật toán, dataset, cách chia dữ liệu, số client, seed, config, lệnh chạy và mã commit dùng để chạy. Ghi các thông tin bổ sung vào mô tả PR hoặc ghi chú thí nghiệm.
- Phân biệt kết quả chạy thử với kết quả dùng trong báo cáo. Không ghi đã kiểm thử nếu chưa chạy.

Ví dụ tên file:

```text
configs/fedavg_mnist_iid_10clients.json
evidence/images/fedavg_mnist_accuracy.png
evidence/slides/flgo_progress_2026-11-30.pptx
```

## 8. Những thứ không đưa lên repo

- Môi trường `.venv/`, cache `__pycache__/` và file Python biên dịch.
- Dataset tải về, file mô hình hoặc checkpoint dung lượng lớn khi chưa thống nhất cách lưu với nhóm.
- Mật khẩu, token, khóa riêng hoặc file cấu hình chứa thông tin bí mật.
- File tạm, file cá nhân không liên quan tới dự án.

Giữ thông tin nguồn FLGo và file `LICENSE`. Ghi rõ phần nhóm bổ sung so với mã nguồn gốc.

## 9. Thiết lập trên GitHub

Leader cấu hình bảo vệ `main` và `dev`: yêu cầu PR, ít nhất một approval, chặn force push và hạn chế xóa nhánh. Tài liệu này quy định cách làm việc; cần cấu hình trên GitHub để tự động chặn các thao tác không đúng quy tắc.

## 10. Cấu trúc code thí nghiệm

- Code thí nghiệm dùng lại đặt trong package `experiments/`; phần riêng cho dataset đặt trong `experiments/benchmarks/<dataset>/`.
- Config vẫn đặt trong `configs/`; task, log, record và bằng chứng giữ theo mục 7.
- Công cụ bảo trì repo đặt trong `scripts/`, chạy bằng `python -m scripts.<module>`.
- Chạy thí nghiệm qua `python -m experiments <command>`, không thêm script chạy thí nghiệm ở gốc repo.
- Xem [kiến trúc](docs/architecture.md) trước khi thêm module. Không tạo module rỗng cho chức năng chưa triển khai.
