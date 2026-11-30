# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

- **Phạm vi và định nghĩa lỗi mục tiêu (`target_failure`):** Tìm thêm ảnh chứa **người nhỏ bị bỏ sót** trên bộ dữ liệu ảnh đời thực. Một ảnh được xác minh có lỗi mục tiêu (`verified=true`) khi có ít nhất một nhãn người đơn lẻ (`category_id=1`, `iscrowd=0`) với **chiều cao khung bao `< 32 px`** mà mô hình phát hiện chuẩn **YOLOv8n** (`ultralytics 8.4.222`, pretrained COCO, `imgsz=640`, `conf=0.30`) bỏ sót (không có dự đoán lớp `person` nào đạt `IoU >= 0.50`).
- **Tài liệu kỹ thuật tham khảo:**
  1. F. C. Akyon, S. O. Altinuc, A. Temizel, *"Slicing Aided Hyper Inference and Fine-Tuning for Small Object Detection (SAHI)"*, **IEEE ICIP 2022** (https://arxiv.org/abs/2202.06934).
  2. T.-Y. Lin et al., *"Microsoft COCO: Common Objects in Context"*, **ECCV 2014** (https://arxiv.org/abs/1405.0312) — định nghĩa đối tượng nhỏ và cấu trúc nhãn `instances_val2017.json`.
- **Giả thuyết và lý do chọn phương pháp:** Các detector một pha chạy ở độ phân giải cố định `640×640` thường làm mất thông tin chi tiết của người ở xa (`h < 32 px`) do bước giảm mẫu (downsampling). Theo ý tưởng **SAHI**, nếu cắt ảnh thành lưới **2×2 ô chồng lấp 20%** và chạy lại chính `YOLOv8n` ở độ phân giải `640` trên từng ô (không dùng bất kỳ nhãn nào của tập `pool`), các người nhỏ sẽ được phóng lớn tương đối và xuất hiện trong dự đoán theo ô nhưng **không khớp (`IoU < 0.50`) với dự đoán toàn ảnh chuẩn**. Do đó, mức độ **bất đồng giữa suy luận theo ô 2×2 và suy luận chuẩn (Tiled Inference Disagreement)** là tín hiệu không giám sát mạnh, tất định (`seed=null`), dễ tái lập để xếp hạng tìm ảnh có người nhỏ bị bỏ sót.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu:** **COCO 2017 `val2017`** (5.000 ảnh đời thực, nguồn chính thức https://cocodataset.org/, bản tải trên Kaggle `awsaf49/coco-2017-dataset`, truy cập ngày `2026-11-30`).
- **Lý do chọn dữ liệu:** Khớp hoàn toàn với lớp `person` của mô hình `YOLOv8n` pretrained COCO; tỷ lệ nền ảnh có người nhỏ bị bỏ sót ở mức tự nhiên (~12,6%), giúp phép so sánh với chọn ngẫu nhiên phản ánh thực tế; tệp `instances_val2017.json` lưu sẵn mã giấy phép Flickr của từng ảnh để kiểm soát quyền chia sẻ chính xác.
- **Cách chia tập và tách độc lập (`split_rule`):** Toàn bộ 5.000 ảnh `val2017` được tách cố định bằng `seed=42` thành:
  - `dev`: **1.000 ảnh** (tỷ lệ lỗi nền `127/1000 = 12,7%`) — chỉ dùng để chọn ngưỡng tin cậy cho nhánh tiled (`tile_conf_thr ∈ {0.25, 0.30, 0.35, 0.40}`).
  - `pool`: **4.000 ảnh** (tỷ lệ lỗi nền thực tế `502/4000 = 12,55%`) — giả lập kho chưa gán nhãn; **nhãn của `pool` bị khóa hoàn toàn** trong bước xếp hạng và chỉ mở sau khi chốt danh sách Top-50 của cả hai cách.
  - *Giới hạn:* COCO `val2017` là các ảnh Flickr độc lập, không có mã cảnh/video đi kèm nên cột `group_id` trong [data_manifest.csv](data_manifest.csv) được ghi `unknown` theo quy ước đề bài và tách ở mức ảnh.
- **Quyền sử dụng (dữ liệu, nhãn, mô hình):**
  - **Nhãn COCO 2017:** giấy phép **CC BY 4.0** (COCO Consortium).
  - **Ảnh `val2017`:** thuộc **Flickr Terms of Use**, từng ảnh có giấy phép riêng trong trường `license` của `instances_val2017.json`. Toàn bộ 100 ảnh xuất hiện trong [evidence/selected.csv](evidence/selected.csv) đều được ghi đầy đủ URL, giấy phép gốc và mã băm SHA-256 trong [data_manifest.csv](data_manifest.csv) (`rights_status=allowed`, `approved_use=lab`, kiểm quyền ngày `2026-11-30` bởi `2A202604058`).
  - **Quyền chia sẻ tư liệu minh họa (`share_allowed`):** Chỉ đặt `share_allowed=yes` cho các ảnh có giấy phép cho phép tạo phái sinh & chia sẻ lại có ghi nguồn (CC BY 2.0, CC BY-SA 2.0, No known copyright restrictions, US Gov Work); các ảnh giấy phép `NC` hoặc `NoDerivs` đều đặt `share_allowed=no` và **không** chia sẻ ảnh gốc trong repo. Cả **4 ảnh minh họa** trong `evidence/examples/` đều được chọn nghiêm ngặt từ nhóm `share_allowed=yes`.
  - **Mô hình `YOLOv8n`:** Ultralytics AGPL-3.0 (dùng cho mục đích học thuật/lab).

### Cài đặt và chạy lại

- **Môi trường đã chạy (Kaggle GPU):**
  - Kernel công khai: https://www.kaggle.com/code/keishaaaa/k5-l2-day-16-track-a-2a202604058
  - Phần cứng: `Tesla T4`, tổng thời gian chạy: `417,87 giây` (~7 phút cho toàn bộ 5.000 ảnh).
  - Phiên bản thư viện: `Python 3.13.16`, `torch 2.11.0+cu130`, `ultralytics 8.4.222`, `numpy 2.1.3`.
- **Mã nguồn tái lập:** [kaggle_kernel/day16_track_a_coco2017.py](kaggle_kernel/day16_track_a_coco2017.py) (cấu hình Kaggle tại [kaggle_kernel/kernel-metadata.json](kaggle_kernel/kernel-metadata.json)).
- **Lệnh chạy lại khi demo:**
  - Chạy lại trên Kaggle qua CLI:
    ```bash
    kaggle kernels push -p kaggle_kernel
    ```
  - Hoặc chạy trực tiếp trên máy local (khi đã có `data/raw/coco2017/val2017` và `instances_val2017.json`):
    ```bash
    pip install ultralytics pillow numpy
    python kaggle_kernel/day16_track_a_coco2017.py
    ```

### Đối chứng và kết quả

- **Điều kiện so sánh:** Cùng kho ứng viên `pool` (`4.000` ảnh, nhãn khóa), cùng đơn vị đánh giá `image`, cùng ngân sách chọn `K = 50` ảnh.
- **Chọn ngưỡng trên `dev` (1.000 ảnh) trước khi chạy trên `pool`:**

| `tile_conf_thr` | Số ca đúng trên `dev` (`Top-50`) | Tỷ lệ (`Precision@50`) |
| --- | --- | --- |
| **0,25 (chọn & khóa)** | **38 / 50** | **76,0%** |
| 0,30 | 37 / 50 | 74,0% |
| 0,35 | 36 / 50 | 72,0% |
| 0,40 | 36 / 50 | 72,0% |

- **Kết quả chính thức trên `pool` (4.000 ảnh, `K = 50`):**

| Phương pháp | Mã trong CSV | Cấu hình | Số ảnh có lỗi mục tiêu (`verified=true`) | Tỷ lệ | Chênh lệch so với đối chứng |
| --- | --- | --- | --- | --- | --- |
| **Đối chứng (Chọn ngẫu nhiên)** | `baseline` | Random sampling không hoàn lại (`seed=16`) | **7 / 50** | **14,0%** | — |
| **Đề xuất (SAHI 2×2 Tiled Disagreement)** | `proposed` | `YOLOv8n`, lưới 2×2 overlap 20%, `tile_conf >= 0.25`, `seed=null` | **45 / 50** | **90,0%** | **+76,0 điểm phần trăm** (gấp 6,43×) |

- **Bằng chứng chi tiết:**
  - Danh sách Top-50 từng phương pháp: [evidence/selected.csv](evidence/selected.csv) (100 dòng, không trùng mẫu giữa 2 danh sách).
  - Manifest & kiểm quyền 100 mẫu: [data_manifest.csv](data_manifest.csv).
  - Nhật ký chỉ số & phân tích lỗi: [evidence/metrics_summary.json](evidence/metrics_summary.json).
- **Minh họa 4 ảnh thực tế (đều thuộc giấy phép CC BY 2.0 / CC BY-SA 2.0, `share_allowed=yes`):**
  1. **Proposed đúng (TP) — Hạng #6 (`coco-val-000000377723`, CC BY 2.0):** Phát hiện ảnh có **2 người nhỏ bị bỏ sót** (tài xế trong xe buýt và người đứng sau đám đông).
     ![Proposed TP Rank 6](evidence/examples/proposed_tp_rank06_id000000377723.png)
  2. **Proposed đúng (TP) — Hạng #10 (`coco-val-000000364884`, CC BY-SA 2.0):** Phát hiện ảnh có **11 người nhỏ bị bỏ sót**.
     ![Proposed TP Rank 10](evidence/examples/proposed_tp_rank10_id000000364884.png)
  3. **Proposed sai (FP) — Hạng #32 (`coco-val-000000572620`, CC BY 2.0):** `verified=false` (0 người nhỏ đơn lẻ `iscrowd=0` bị bỏ sót, nhưng có đám đông `iscrowd=1` ở hậu cảnh — phân tích chi tiết bên dưới).
     ![Proposed FP Rank 32](evidence/examples/proposed_fp_rank32_id000000572620.png)
  4. **Baseline đối chứng — Hạng #5 (`coco-val-000000249025`, CC BY-SA 2.0):** `verified=false`, mẫu ngẫu nhiên không chứa người nhỏ bị bỏ sót.
     ![Baseline Neg Rank 5](evidence/examples/baseline_neg_rank05_id000000249025.png)

### Phân tích lỗi và bước tiếp theo

Trong 50 ảnh do `proposed` chọn, có **5 ca sai (`verified=false`)** ở các hạng #1 (`id=36494`), #12 (`id=163057`), #26 (`id=60886`), #32 (`id=572620`) và #37 (`id=82812`). Phân tích định lượng và trực quan cho thấy **3 nguyên nhân chính**:

1. **Quy ước gộp đám đông `iscrowd=1` của COCO (4/5 ca sai):** Các ảnh hạng #1, #12, #26, #32 đều có `has_crowd_person=true` với `13` nhãn người đơn lẻ. Trên ảnh minh họa `id=572620` (sân trượt ván), nhánh tiled thực tế đã phát hiện đúng các khán giả rất nhỏ đứng xa bên trái, nhưng COCO gộp họ vào một vùng `iscrowd=1` thay vì gắn khung từng người nên theo luật xác minh nghiêm ngặt `iscrowd=0`, ảnh bị tính là `false`.
2. **Hiệu ứng cắt biên ô lưới (Tile-boundary truncation):** Khi đường cắt ngang của lưới 2×2 đi qua thân một người lớn, ô phía trên chỉ thấy phần đầu (`h < 32 px`). Khung nhỏ quanh đầu này có `IoU < 0.50` so với khung toàn thân của dự đoán chuẩn (thấy rõ ở các khung xanh lá quanh đầu người đứng chờ xe buýt trong `id=377723` và `id=572620`), làm tăng điểm giả.
3. **Ngưỡng cứng 32 px:** 3/5 ca sai (`id=36494`, `id=163057`, `id=82812`) thực chất có 2–4 người bị bỏ sót với chiều cao `32–48 px` (ngay sát ngưỡng cắt 32 px).

**Hướng xử lý và kiểm chứng tiếp theo:**
- Loại bỏ các khung dự đoán theo ô chạm sát biên cắt trong của lưới 2×2, đồng thời thay/kết hợp điều kiện đối chiếu bằng **IoS** (*Intersection over Smaller box* `inter / area(tile_box) < 0.50`) so với dự đoán chuẩn để triệt tiêu hoàn toàn lỗi cắt đầu người lớn.
- Thử nghiệm mở rộng trên một tập dữ liệu có mã cảnh/video rõ ràng (như VisDrone2019-DET) để kiểm tra khả năng tổng quát hóa khi tách `dev`/`pool` theo cảnh.

### Demo và đóng góp

- **Phân công thành viên trong nhóm (3 thành viên):**
  - **`2A202604058`:** Thiết kế giao thức thử nghiệm ([submission.json](submission.json)), triển khai pipeline `YOLOv8n` + SAHI-style 2×2 trên Kaggle GPU ([kaggle_kernel/day16_track_a_coco2017.py](kaggle_kernel/day16_track_a_coco2017.py)), chạy đối chứng `baseline` vs `proposed` và trình bày demo chạy lại.
  - **`2A202603247`:** Chuẩn bị dữ liệu COCO 2017 `val2017`, thiết lập tách tập `dev`/`pool` (`seed=42`) chống rò rỉ nhãn, kiểm tra giấy phép Flickr từng ảnh, tính checksum SHA-256 và hoàn thiện [data_manifest.csv](data_manifest.csv).
  - **`2A202604045`:** Đối chiếu xác minh Top-50 sau khi khóa danh sách ([evidence/selected.csv](evidence/selected.csv)), tổng hợp số liệu ([evidence/metrics_summary.json](evidence/metrics_summary.json)), chọn lọc 4 ảnh minh họa thuộc nhóm `share_allowed=yes` và viết phân tích 5 ca sai.
- **Bước demo:** Chạy trực tiếp hoặc đối chiếu log thực thi trên Kaggle Kernel (https://www.kaggle.com/code/keishaaaa/k5-l2-day-16-track-a-2a202604058), kiểm tra sự khớp giữa [evidence/selected.csv](evidence/selected.csv), [data_manifest.csv](data_manifest.csv) và [submission.json](submission.json), sau đó giải thích trực tiếp ca sai `coco-val-000000572620` (ảnh hưởng của vùng đám đông `iscrowd=1` và hiện tượng cắt biên ô lưới 2×2).
