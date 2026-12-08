"""Update the repository progress document from the audited final suite report."""

import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from experiments.config import ROOT
from experiments.suite import SUITE


def display(value):
    return str(Decimal(str(value)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    report=json.loads((SUITE/'full/report.json').read_text(encoding='utf-8'))
    if report['run_count'] != 84 or report['repeatability_run_count'] != 3:
        raise RuntimeError('Incomplete benchmark report')
    path=ROOT/'PROGRESS.md'
    text=path.read_text(encoding='utf-8')
    if '## Đợt benchmark đang chạy' in text:
        start=text.index('## Đợt benchmark đang chạy')
        end=text.index('## Môi trường đã sử dụng',start)
        text=text[:start]+text[end:]
    heading='## Benchmark mở rộng theo tiêu chí của Bảo'
    if heading in text:
        raise RuntimeError('Benchmark section already exists; inspect before updating')
    lines=[heading,'',
        'Đã hoàn tất **84 lượt chính và 3 lượt chạy lại cùng seed**. Mỗi lượt có 400 lượt client huấn luyện hoàn tất (3.600 bước tối ưu), dùng cùng task MNIST IID 100 client. Có 4 seed (0–3), ba thuật toán FedAvg/FedAsync/FedBuff và 7 cấu hình:',
        '',
        '| Cấu hình | Độ trễ | Khả dụng | Dropout trước huấn luyện | Concurrency |',
        '|---|---|---:|---:|---:|',
        '| Cơ sở | Profile 1–5 | 100% | 0% | 20 |',
        '| Trễ ×3 | Profile 3–15 | 100% | 0% | 20 |',
        '| Khả dụng 50% | Profile 1–5 | 50% | 0% | 20 |',
        '| Dropout 20% | Profile 1–5 | 100% | 20% | 20 |',
        '| Kết hợp | Profile 3–15 | 50% | 20% | 20 |',
        '| Concurrency 5 | Profile 1–5 | 100% | 0% | 5 |',
        '| Concurrency 40 | Profile 1–5 | 100% | 0% | 40 |',
        '',
        'Chạy tuần tự trên cùng một GPU. Ngân sách đếm lượt huấn luyện **hoàn tất**; lượt bị dropout được thử lại nên số lần thử gửi khác nhau. FLGo mô phỏng dropout trước local training. Harness giải phóng slot async của lượt gửi thất bại để tránh giữ slot mãi, giữ nguyên luật tổng hợp của thuật toán. Concurrency mô phỏng không tương đương chạy local training song song trên nhiều GPU.',
        '',
        '### Cấu hình cơ sở qua 4 seed',
        '',
        '| Thuật toán | Test accuracy TB ± SD mẫu | Đạt 90% | Thời gian mô phỏng tới 90% TB | Giây thực TB |',
        '|---|---:|---:|---:|---:|']
    for a in ('fedavg','fedasync','fedbuff'):
        r=next(x for x in report['aggregates'] if x['scenario']=='baseline' and x['algorithm']==a)
        lines.append(f"| {a} | {display(r['test_accuracy_mean']*100)}% ± {display(r['test_accuracy_std']*100)} điểm % | {r['target_reached_seed_count']}/{r['seed_count']} | {display(r['target_virtual_time_mean'])} | {display(r['wall_seconds_mean'])} |")
    lines += ['',
        'Thời gian đạt 90% là lần đầu record quan sát đạt ngưỡng. Khi có seed chưa đạt, trung bình thời gian tới ngưỡng chỉ tính các seed đạt và phải đọc cùng cột số seed đạt. Giây thực gồm đánh giá trong vòng chạy, chưa gồm khởi tạo và đánh giá riêng từng nhóm sau cùng. Đồng hồ mô phỏng chưa hiệu chỉnh theo thời gian hệ thống thật.',
        '',
        '### Phạm vi bằng chứng K1–K10',
        '',
        '| Tiêu chí | Bằng chứng / giới hạn |',
        '|---|---|',
        '| K1 | Thời gian mô phỏng và thực tới 90%, tỷ lệ seed đạt, accuracy/loss cuối. |',
        '| K2 | Median/p95 staleness lúc nhận và áp dụng, kèm trace và buffer dư. |',
        '| K3 | So sánh trễ, khả dụng, dropout và cấu hình kết hợp trong grid trên. |',
        '| K4 | Ba thuật toán, task/seed/ngân sách khớp nhau; khác biệt mục tiêu local và luật tổng hợp vẫn tồn tại. |',
        '| K5 | Đo thời gian, throughput, RAM và CUDA ở concurrency 5/20/40. Chưa khảo sát tăng tổng số client. |',
        '| K6 | Đếm lần thử gửi/round-trip, ước tính payload tensor, đo thời gian tính toán và công suất GPU lấy mẫu. Chưa đo traffic mạng thực hoặc điện năng toàn máy. |',
        '| K7 | **Chưa đánh giá:** chưa có trace thực hoặc triển khai vật lý cùng workload làm ground truth. Không gán điểm fidelity. |',
        '| K8 | Tỷ lệ dispatch thành công và accuracy validation theo nhóm trễ, có tổng hợp qua seed. |',
        '| K9 | Code chạy được dùng clock, biến trạng thái, sampling subclass, module aggregation và logger. Minh chứng chức năng, chưa gán điểm rubric. |',
        '| K10 | Lưu split/config/seed/manifest mã/log/trace và chạy lại cùng môi trường. Chưa tái lập độc lập trên máy khác. |',
        '',
        'RAM dùng peak working set suốt vòng đời tiến trình, gồm khởi tạo. CUDA peaks đặt lại ở đầu vòng chạy. Payload tính từ kích thước tensor mô hình nhân số lượt gửi/nhận, chưa gồm serialization/protocol/retry bytes thực. Điện năng GPU là tích phân hình thang telemetry `power.draw` khoảng một giây/mẫu, tính giữa mẫu đầu và cuối, gồm người dùng GPU khác và chưa gồm CPU/host. Đây là ước lượng có phạm vi đo cụ thể.',
        '',
        '### Kiểm tra chạy lại cùng seed',
        '',
        '| Thuật toán | Hash mô hình cuối | Metric curves | Virtual trace |',
        '|---|---|---|---|']
    for r in report['reproduction']:
        lines.append('| '+r['algorithm']+' | '+' | '.join('Trùng' if r[k] else 'Khác' for k in ('exact_final_model','exact_metric_curves','exact_virtual_trace'))+' |')
    lines += ['',
        '**Artifact:** [báo cáo JSON](tasks/mnist_iid_100clients_readme/bao_benchmark/full/report.json), [từng lượt chạy](tasks/mnist_iid_100clients_readme/bao_benchmark/full/runs.csv), [thống kê qua seed](tasks/mnist_iid_100clients_readme/bao_benchmark/full/aggregates.csv), [nhóm client](tasks/mnist_iid_100clients_readme/bao_benchmark/full/participation_groups.csv), [ảnh đầu ra](evidence/images/bao_benchmark/). Mỗi lượt có config, log, record, summary, trace và manifest SHA-256 mã đã chạy.',
        '',
        'Chạy lại bằng `python -m experiments suite`, sau đó `python -m experiments summarize-suite` trong `.venv`. Runner chỉ bỏ qua lượt đã hoàn tất khi protocol khớp, từ chối ghi đè đầu ra cũ. Smoke test: `python -m experiments suite --smoke --output-dir tasks/mnist_iid_100clients_readme/structure_smoke`. Muốn thí nghiệm mới có protocol khác, dùng thư mục đầu ra riêng, giữ nguyên bằng chứng đã bàn giao.',
        '',
        '**Giới hạn chung:** bộ đánh giá hữu hạn trên MNIST IID, một máy và profile trễ tổng hợp. Không suy ra ưu thế thuật toán hoặc tính sát thực toàn diện của FLGo. LargeST và Byzantine chưa triển khai trong đợt này. Kết quả seed 0 trước đây ở các mục phía dưới là bộ chạy lịch sử, không thay thế thống kê mới.',
        '']
    text=text.replace('## Môi trường đã sử dụng','\n'.join(lines)+'\n## Môi trường đã sử dụng',1)
    text=text.replace('Benchmark theo tiêu chí của Bảo mới có phép đo bước đầu cho K1, K2, K4, K8.',
        'Đã chạy bộ benchmark mở rộng theo tiêu chí của Bảo, có phép đo cho K1–K6, K8 và minh chứng chức năng/tái lập cùng môi trường cho K9–K10. K7 chưa có ground truth để đánh giá.')
    text=text.replace('| FedAvg / FedAsync / FedBuff | Đã chạy 400 lượt client mỗi thuật toán |',
        '| FedAvg / FedAsync / FedBuff | 84 lượt benchmark chính và 3 lượt chạy lại, 400 lượt client mỗi lần |')
    text=text.replace('| Tiêu chí Bảo | Có phép đo bước đầu K1, K2, K4, K8 |',
        '| Tiêu chí Bảo | K1–K6, K8 có phép đo; K9–K10 có minh chứng; K7 chưa đánh giá |')
    text=text.replace('**Git:** đã commit `5ad82155`, chưa push trong phiên làm việc. Bản chỉnh trình bày tài liệu này chưa commit.',
        '**Git:** bộ so sánh trước đã gộp vào `dev` và push tại `144cc230`. Code, kết quả và slide benchmark mở rộng của đợt này đang là thay đổi local, chưa commit/push.')
    text=text.replace('- [ ] Mở rộng benchmark: nhiều seed, mức trễ và dropout.',
        '- [x] Chạy grid benchmark mở rộng: 4 seed, trễ/khả dụng/dropout và concurrency. Phạm vi cụ thể ở mục benchmark mở rộng.')
    text=text.replace('- [ ] Thiết kế thêm phép đo tài nguyên/công bằng nếu nhóm chọn các tiêu chí tương ứng.',
        '- [x] Bổ sung phép đo RAM/CUDA, compute/payload/GPU power và chất lượng theo nhóm trễ, với giới hạn phép đo đã nêu.')
    text=text.replace('**K1, K2, K4, K8 mới có bằng chứng bước đầu.**',
        '**Bộ benchmark mở rộng ở đầu tài liệu là trạng thái mới nhất. Bảng dưới tóm tắt phạm vi bằng chứng hiện có.**')
    current_status={
        'K1':'Đã đo qua 4 seed và grid cấu hình, có số seed đạt 90%',
        'K2':'Đã có trace và median/p95 lúc nhận, lúc áp dụng',
        'K3':'Đã chạy trễ ×1/×3, khả dụng 100%/50%, dropout 0%/20% và kết hợp',
        'K4':'Đã chạy ba thuật toán theo cùng task/seed/ngân sách trong grid',
        'K5':'Đã đo concurrency 5/20/40, thời gian/RAM/CUDA; chưa tăng tổng số client',
        'K6':'Đã đo compute, ước tính payload, đếm trips và telemetry GPU; chưa đo mạng thực/toàn máy',
        'K7':'Chưa có ground truth cùng workload để tính sai số',
        'K8':'Đã đo tham gia và validation theo nhóm trễ qua 4 seed',
        'K9':'Có code minh chứng các điểm mở rộng chạy được, chưa chấm điểm rubric',
        'K10':'Có artifact và kiểm tra chạy lại cùng môi trường, chưa tái lập độc lập',
    }
    updated_lines=[]
    for line in text.splitlines():
        for key,status in current_status.items():
            if line.startswith('| '+key+' —'):
                cells=line.split('|');cells[3]=' '+status+' ';line='|'.join(cells)
                break
        updated_lines.append(line)
    text='\n'.join(updated_lines)+'\n'
    text=text.replace('## Kết quả mới nhất','## Bộ so sánh ban đầu (seed 0)',1)
    text=text.replace('### K8 — Tần suất tham gia theo độ trễ','### K8 — Tần suất tham gia theo độ trễ (bộ chạy trước)',1)
    text=text.replace('Slide chính — 31 trang, 9 mục','Slide chính — 40 trang, 9 mục')
    text=text.replace('Hiện có **31 trang**, gồm **9 trang phân mục và 22 trang nội dung**',
        'Hiện có **40 trang**, gồm **9 trang phân mục và 31 trang nội dung**')
    text=text.replace('Chưa push commit bàn giao này.', 'Đã gộp bộ bàn giao trước vào `dev` và push tại `144cc230`.')
    text=text.replace('Bản chỉnh bố cục PROGRESS.md hiện tại chưa commit. Trạng thái push ở đây phản ánh lần kiểm tra trong phiên, cần kiểm tra remote khi bàn giao.',
        'Đợt benchmark mở rộng hiện chưa commit/push. Trạng thái Git cần kiểm tra lại khi bàn giao.')
    path.write_text(text,encoding='utf-8')
    print('Updated PROGRESS.md from audited report')


if __name__=='__main__':
    main()
