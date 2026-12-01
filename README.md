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
  "group_id": "2A202603",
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

Điền nội dung thật dưới từng mục sau.

> Toàn bộ số liệu dưới đây lấy từ lần chạy ngày 2026-12-01 trên Kaggle (Tesla T4) và khớp với các tệp trong `evidence/`. Danh sách đã chọn được khóa bằng mã băm trước khi mở nhãn kho ứng viên (xem mục *Cài đặt và chạy lại*).

### Vấn đề và nghiên cứu

**Phạm vi và lỗi mục tiêu.** Tìm ảnh camera hành trình có **người nhỏ bị bỏ sót**. Một ảnh có lỗi mục tiêu (`verified=true`) khi có ít nhất một người trong nhãn gốc (BDD100K `pedestrian` hoặc `rider`) **cao dưới 32 px** trên ảnh gốc 1280×720 mà mô hình v1 **`yolo26n.pt`** (Ultralytics 8.4.224, pretrained COCO, `imgsz=640`) không có khung `person` nào với **độ tin cậy ≥ 0,30** và **IoU ≥ 0,50**.

**Tài liệu kỹ thuật đã đọc.**
1. F. C. Akyon, S. O. Altinuc, A. Temizel, *Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection (SAHI)*, IEEE ICIP 2022 — https://arxiv.org/abs/2202.06934. Cơ sở cho ý tưởng cắt ảnh thành ô để phóng to vật nhỏ.
2. F. Yu et al., *BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning*, CVPR 2020 — https://arxiv.org/abs/1805.04687. Cấu trúc nhãn, thuộc tính `timeofday` / `weather` / `scene`.
3. Tài liệu Ultralytics YOLO26 — https://docs.ultralytics.com/. Mô hình v1.

**Chẩn đoán v1 trên tập dev (1.000 ảnh, chỉ dev được xem nhãn).** Recall tại IoU 0,5, conf ≥ 0,30, theo chiều cao khung bao (`evidence/dev_recall_by_class_size.csv`):

| Lớp | small (< 32 px) | medium (32–96 px) | large (≥ 96 px) |
|---|---|---|---|
| pedestrian | 0,01 (n = 305) | 0,18 (n = 773) | 0,71 (n = 242) |
| rider | 0,00 (n = 15) | 0,17 (n = 53) | 0,62 (n = 21) |
| car | 0,08 (n = 4.848) | 0,50 (n = 3.898) | 0,81 (n = 1.683) |

Có **hai điểm yếu chồng lên nhau**:
- **Kích thước:** recall của người đi bộ tụt từ 0,71 (large) xuống 0,01 (small). v1 bỏ sót **317/320 người nhỏ (99%)**.
- **Lệch miền:** v1 train trên COCO, nên ngay cả người lớn cũng chỉ đạt recall 0,71 trên ảnh camera hành trình.

**Vì sao bỏ sót** (3 thí nghiệm can thiệp trên 317 ca bị sót, `evidence/dev_small_person_diagnosis.csv`):

| Đổi yếu tố | Tìm lại được |
|---|---|
| Chạy theo lưới 2×2 (người to ~1,7×) | 5% |
| Hạ ngưỡng tin cậy 0,30 → 0,05 | 6% |
| Box lệch (IoU 0,1–0,5) | 1% |
| **Không thấy ở cả 3 cách** | **89%** |

Phần lớn người nhỏ vẫn quá nhỏ ngay cả khi phóng to 1,7 lần. Ví dụ người cao 24 px chỉ còn 12 px khi chạy toàn ảnh và 20 px khi chạy theo ô. Cắt lát theo `timeofday`, `weather`, `scene`, `occluded` không phân biệt được gì vì tỷ lệ bỏ sót đều ≈ 95–100% (hiệu ứng trần).

**Giả thuyết và lý do chọn phương pháp.** Dù lưới ô chỉ *phục hồi* được ít người, **sự bất đồng** giữa chạy theo ô và chạy toàn ảnh vẫn có thể là tín hiệu tốt để *xếp hạng* ảnh có người nhỏ. Phương pháp này:
- không cần nhãn và không cần mô hình thứ hai;
- tất định (`seed = null`);
- chạy theo ý tưởng của SAHI.

### Dữ liệu và quyền sử dụng

- **Nguồn:** BDD100K, tập `val` 10.000 ảnh (`100k/val`), nhãn bản 2018 `bdd100k_labels_images_val.json`, lấy từ bản tải trên Kaggle (dataset `bdd100k`). Truy cập ngày 2026-12-01.
- **Lý do chọn:**
  - ảnh giao thông thật, có nhiều người ở xa;
  - lớp `pedestrian` / `rider` tương ứng trực tiếp với lớp `person` của mô hình COCO;
  - có sẵn thuộc tính ảnh và thuộc tính đối tượng để chẩn đoán.
- **Chia tập (`split_rule`):** xáo 10.000 ảnh bằng `seed = 42` →
  - **dev 1.000 ảnh:** chẩn đoán, chốt ngưỡng, chọn cấu hình;
  - **pool 4.000 ảnh:** kho ứng viên, nhãn bị khóa đến khi chốt danh sách;
  - **5.000 ảnh excluded** để vừa thời gian chạy.
  - Danh sách ảnh lấy từ thư mục ảnh, không lấy từ tệp nhãn.
- **Mã cảnh:** mỗi ảnh BDD100K là một khung hình trích từ **một video riêng**, nên `group_id` trong manifest là mã video (tên tệp bỏ đuôi). Dev và pool không có chung video.
- **Chốt ngưỡng "người nhỏ" theo quy tắc định trước:** dùng 32 px; nếu tỷ lệ ảnh lỗi trên dev vượt 50% thì đổi sang 24 px. Trên dev: 32 px → 14,8%, 24 px → 8,7%, nên **giữ 32 px**.
- **Quyền sử dụng:**
  - **Ảnh và nhãn BDD100K:** BDD100K License (© 2018 The Regents of the University of California, https://doc.bdd100k.com/license.html). Cho phép dùng, sao chép, sửa đổi và phân phối cho mục đích giáo dục, nghiên cứu, phi lợi nhuận, kèm thông báo bản quyền. `rights_status = allowed`, `approved_use = lab-noncommercial`, kiểm quyền ngày 2026-12-01.
  - **Chia sẻ:** `share_allowed = review` cho mọi mẫu, cho đến khi người kiểm quyền xác nhận việc đưa ảnh minh họa lên repo. Mỗi ảnh minh họa đều có dòng bản quyền ở chân ảnh.
  - **Mô hình:** Ultralytics YOLO26, giấy phép AGPL-3.0, dùng cho mục đích học tập.
- **Giới hạn:**
  - Nhãn BDD100K không gán đủ mọi người ở rất xa, nên một số ca "sai" có thể là người thật không có nhãn.
  - Chỉ dùng 5.000/10.000 ảnh val.

### Cài đặt và chạy lại

- **Môi trường:** Kaggle, GPU Tesla T4, Python 3.13.16, torch 2.11.0+cu130, ultralytics 8.4.224, numpy 2.1.3. Thời gian chạy 571 giây.
- **Mã nguồn:** `notebook/lab-16.ipynb`, chạy lần lượt Bước 0 → Bước 10. Mọi tham số nằm ở ô Bước 0.
  - Bước 1: chia tập.
  - Bước 2: suy luận, lưu vào `evidence/predictions/std.csv` và `tile.csv`.
  - Bước 4–5: chẩn đoán và chọn cấu hình trên dev.
  - Bước 6: chọn và khóa.
  - Bước 7: mở nhãn và xác minh.
  - Bước 8–10: phân tích lỗi, ảnh minh họa, ghi tệp nộp.
- **Cấu hình chính:**
  - K = 50; baseline seed 16;
  - lưới 2×2 chồng 20%;
  - cấu hình bộ chọn chốt trên dev: `match = iou, edge_filter = False, tile_conf = 0.25`.
- **Bằng chứng khóa danh sách:** danh sách được ghi vào `evidence/selected_LOCKED.csv` lúc **2026-12-01T11:32:31+07:00**, *trước* khi nạp nhãn pool. Mã băm trong `evidence/lock.json`:
  `1ce9beb98ee25bc8be459552b6c46cf48382117705997d9a9c6c53f0412d6f71`
- **Bước chạy lại khi demo (không cần GPU)**, kiểm tra danh sách không bị sửa sau khi khóa:
  ```bash
  python -c "import hashlib;print(hashlib.sha256(open('evidence/selected_LOCKED.csv','rb').read()).hexdigest())"
  ```
  Kết quả phải trùng với `sha256` trong `evidence/lock.json`.
- **Link xem:** <!-- TODO: dán link Kaggle notebook / repo mà người chấm có quyền xem -->

### Đối chứng và kết quả

**Điều kiện so sánh:** cùng pool 4.000 ảnh, cùng đơn vị đếm là **ảnh**, cùng K = 50, cùng quy tắc xác minh bằng nhãn gốc. Tỷ lệ nền thật của pool (tính sau khi khóa) là 555/4.000 = **13,9%**.

**Chọn cấu hình trên dev** (`evidence/dev_tuning.csv`, 12 cấu hình). Cấu hình `match = iou, edge_filter = False, tile_conf = 0.25` trúng **28/50** ảnh trên dev. Các biến thể lọc box chạm biên hoặc so khớp IoS đạt tối đa 25/50; ngưỡng cao hơn giảm còn 12–18/50.

**Kết quả trên pool** (`evidence/selected.csv`, `evidence/extra_baseline_person.csv`; khoảng tin cậy Wilson 95%):

| Cách chọn | `method` | Ảnh có lỗi / K | Tỷ lệ | CI 95% |
|---|---|---|---|---|
| Đối chứng: ngẫu nhiên toàn pool, seed 16 | `baseline` | **7 / 50** | **14%** | 7,0–26,2% |
| Đề xuất: bất đồng lưới 2×2 – toàn ảnh | `proposed` | **34 / 50** | **68%** | 54,2–79,2% |
| *Đối chứng phụ:* ngẫu nhiên trong 737 ảnh pool mà v1 thấy ≥ 1 người, seed 16 | `baseline_person` | 22 / 50 | 44% | 31,2–57,7% |

- **Proposed so với đối chứng: +54 điểm phần trăm** (gấp 4,9 lần). Fisher chính xác một phía p = 2,6 × 10⁻⁸.
- **Proposed so với đối chứng phụ: +24 điểm phần trăm**, p = 0,013.
  - Khoảng **một nửa** lợi thế so với ngẫu nhiên đến từ việc chọn ảnh có người.
  - Phần còn lại, có ý nghĩa thống kê ở mức 0,05, đến từ tín hiệu lưới ô.
- Hai danh sách chính không trùng ảnh nào (0/50).

**Đúng vì đúng lý do?** Trong 34 ảnh proposed chọn đúng:
- 19 ảnh (**56%**) có ít nhất một box đáng ngờ trùng (IoU ≥ 0,5) với người nhỏ bị bỏ sót;
- tính theo box, 25/72 box đáng ngờ (**35%**) trùng người bị bỏ sót.

Các ảnh còn lại được chọn đúng nhưng nhờ tín hiệu gián tiếp, chủ yếu là ảnh đông người (xem phân tích lỗi).

**Ảnh minh họa** (`evidence/examples/`, © 2018 The Regents of the University of California, BDD100K License). Màu: xanh dương = v1 toàn ảnh, xanh lá = box đáng ngờ của bộ chọn, đỏ = người nhỏ GT bị v1 bỏ sót.

1. **Proposed đúng, hạng #1** (`c9aa50be-62caa81b`, ban ngày): 4 người nhỏ bị sót (đỏ) ở nhóm người sau xe; box xanh lá của bộ chọn nằm cùng vùng đó.
   ![proposed tp 1](evidence/examples/proposed_tp_rank01_c9aa50be-62caa81b.png)
2. **Proposed đúng, hạng #2** (`b5a09604-69dd5d9f`, ban ngày): 3 người nhỏ bị sót ở vạch qua đường. Nhiều box xanh lá rơi vào đầu những người v1 đã thấy.
   ![proposed tp 2](evidence/examples/proposed_tp_rank02_b5a09604-69dd5d9f.png)
3. **Proposed sai, hạng #11** (`b3048201-d86d9cd8`): không có người nhỏ nào bị sót. Phân tích ở mục sau.
   ![proposed fp 11](evidence/examples/proposed_fp_rank11_b3048201-d86d9cd8.png)
4. **Đối chứng, hạng #1** (`bb423617-10625110`, ban đêm): đường vắng, không có người. Đây là dạng ảnh điển hình mà chọn ngẫu nhiên thường bốc phải.
   ![baseline 1](evidence/examples/baseline_neg_rank01_bb423617-10625110.png)

### Phân tích lỗi và bước tiếp theo

**16/50 ảnh proposed chọn sai** (`evidence/error_analysis.csv`). Tổng 21 box đáng ngờ trong các ảnh này được phân loại như sau:

| Lý do | Số box | Ý nghĩa |
|---|---|---|
| `inside_detected` | 9 | Box nằm trong người v1 đã thấy: đầu hoặc chân bị cắt ở biên ô |
| `gt_not_small` | 4 | Trùng người có nhãn nhưng cao ≥ 32 px (sát ngưỡng) |
| `other_class` | 4 | Trùng biển báo, đèn hoặc xe trong nhãn: mô hình nhầm lớp |
| `no_gt` | 4 | Không trùng nhãn nào: người không được gán nhãn hoặc báo nhầm, cần xem tay |

13/16 ca sai là ảnh ban ngày.

**Ca sai minh họa, hạng #11** (`b3048201-d86d9cd8`):
- Hai box xanh lá nằm ở **chân** của hai người v1 đã phát hiện đúng (người áo xanh giữa ảnh và người bên phải), ngay trên đường cắt ngang của lưới (y ≈ 288 px). Ô phía dưới chỉ thấy phần chân, tạo ra một "người" cao dưới 32 px không khớp IoU với box toàn thân.
- Box thứ ba là một vật nhỏ phía trái, gần vùng chói trên kính chắn gió, không trùng nhãn nào (`no_gt`, cần xem tay).

**Giới hạn của phương pháp:**
1. **Hiệu ứng cắt biên và tín hiệu "đông người".** Bộ lọc box chạm biên và so khớp IoS loại được các box "đầu/chân", nhưng trên dev lại làm giảm số ảnh trúng (25 so với 28/50). Lý do: các box đó tình cờ đánh dấu ảnh đông người, mà ảnh đông người hay có người nhỏ. Vì vậy chỉ 56% ảnh trúng là "đúng lý do".
2. **v1 gần như mù với người nhỏ trên BDD100K.** 89% người nhỏ bị sót không tìm lại được bằng lưới 2×2. Bộ chọn tìm đúng *ảnh*, nhưng phần lớn không chỉ ra đúng *người*.

**Hướng xử lý và kiểm chứng tiếp:**
- Thử lưới dày hơn (3×3) hoặc chạy ô ở `imgsz = 1280`. Đo trước tỷ lệ phục hồi trên dev (hiện 5%), chỉ giữ cấu hình nâng được con số này.
- Tách hai tín hiệu thành hai đặc trưng riêng: số người v1 thấy (độ đông) và số box nhỏ không khớp sau khi lọc biên + IoS. Sau đó đo xem tín hiệu nào thật sự đóng góp.
- Xem tay 4 box `no_gt` để ước lượng tỷ lệ người thật bị thiếu nhãn trong BDD100K.
- Lặp đối chứng ngẫu nhiên với nhiều seed để báo phân bố, thay vì một lần bốc.

### Demo và đóng góp

<!-- TODO: thay bằng mã/tên thật của từng thành viên và kiểm tra lại phân công -->

| Thành viên | Phần việc |
|---|---|
| `2A202603247` | Thiết kế giao thức (`submission.json`), chạy notebook trên Kaggle, khóa danh sách và demo kiểm mã băm |
| `2A202604058` | Chuẩn bị BDD100K, chia dev/pool, kiểm quyền sử dụng, hoàn thiện `data_manifest.csv` |
| `2A202604045` | Chẩn đoán v1 trên dev, xác minh kết quả, phân tích 16 ca sai và chọn ảnh minh họa |

**Bước demo:**
1. Chạy lệnh kiểm mã băm ở mục *Cài đặt và chạy lại*. Kết quả trùng `evidence/lock.json` chứng minh danh sách không bị sửa sau khi mở nhãn.
2. Mở `evidence/selected.csv` và bảng kết quả: 7/50 so với 34/50.
3. Giải thích ca sai hạng #11: box "chân người" do đường cắt ngang của lưới ô.

**Thử thách bổ sung:**
- Đối chứng phụ trong ảnh có người: `evidence/extra_baseline_person.csv`.
- Chỉ số "đúng vì đúng lý do": `evidence/metrics_summary.json` → `right_reason`.
- Chẩn đoán lớp × kích thước và 3 thí nghiệm can thiệp: `evidence/dev_*.csv`.
