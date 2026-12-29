# APEX-50 — Kiến Trúc Hệ Thống v7 (Evolution Controller + Giám Sát + DNA + Bộ Nhớ 2 Tầng)

> Tài liệu này thay thế toàn bộ mô tả kiến trúc cũ (v1 → v6). Nó gộp phần đã xây dựng với các yêu cầu mới của chủ nhân, loại bỏ trùng lặp, và nói rõ phần nào làm được ngay bằng công cụ miễn phí, phần nào chưa.
>
> Cập nhật: 2026-12-29 • Giai đoạn: **Phase 0 — \$0 vốn, \$0 chi phí API**

---

## 0. Tóm tắt 1 phút

| Thành phần | Số lượng | Vai trò |
| :--- | :--- | :--- |
| **Evolution Controller** | 1 | Bộ não điều phối: giao đề bài, quản lý vòng đời, chấm điểm, quyết định chọn lọc / đột biến / lai ghép, quản lý ngân sách |
| **Giám sát viên (Supervisor)** | 4 (2 mỗi phân khu) | **Judge** kiểm chứng số liệu từ nguồn độc lập • **Critic** soi lỗi chiến lược và chấm điểm |
| **Agent Kinh Doanh (Hoạt động)** | **8** *(32 con cũ lưu Research Reserve)* | Tự chọn mô hình kinh doanh, kiếm **tiền thật**, cạnh tranh sòng phẳng trong cùng 1 tuần |
| **Agent Trading (Hoạt động)** | **4** *(6 con cũ lưu Research Reserve)* | Forward-test trên **nến thật Binance** bằng **tiền ảo**, chạy 24/7 song song |
| **Bộ nhớ** | 2 tầng | Private Memory (riêng từng agent) • Collective Memory (chung, chỉ đọc báo cáo có cấu trúc) |

Nguyên tắc cốt lõi:
1. **Agent không bao giờ tự xác nhận doanh thu.** Chỉ số liệu từ nguồn độc lập (on-chain, API cổng thanh toán, analytics) mới được tính.
2. **Không đào thải sai người.** Có giai đoạn Exploration được bảo vệ trước khi bị chấm điểm khai thác.
3. **Không để 50 agent hội tụ thành 1.** DNA riêng + Private Memory + điểm Đa dạng Chiến lược.
4. **Ngân sách quản lý ở cấp hệ thống**, không phải từng agent tự tiêu.
5. **Chưa có doanh thu thật thì không chi tiền thật.**

---

## 1. Hiện trạng: hệ thống cũ đã có gì, sai ở đâu

### 1.1 Đã xây và đang chạy
| Hạng mục | Trạng thái |
| :--- | :--- |
| Engine Python + SQLite (`engine/*.py`, `data/apex50.db`), 50 agent với genome | ✅ Chạy |
| Cloud 24/7 qua GitHub Actions (mỗi 6h + Thứ Hai 09:00) | ✅ Chạy |
| Website + 6 microsite + 5 repo độc lập trên GitHub Pages | ✅ Live |
| Nhận tiền: PayPal.me, USDT 3 mạng (Aptos / ERC-20 / Solana), Ko-fi; Gumroad (shop đang 0 sản phẩm) | ✅ Live |
| Quét on-chain USDT tự động (đối chiếu số tiền có đuôi cent gắn agent) | ✅ Kiểm chứng được |
| Dev.to API tự đăng bài (đúng tệp dev) | ✅ Live (đang bị giới hạn tốc độ tài khoản mới) |
| 3 bộ sản phẩm bán lẻ hoàn chỉnh (Excel có công thức + Word + PDF + ảnh bìa) | ✅ Đã tạo, **chưa lên Gumroad** |
| Dashboard 1 link + bảng điều khiển tiếng Việt + nhận lệnh qua GitHub Issue | ✅ Live |
| Telegram báo cáo chủ nhân | ✅ Live |
| Antigravity Automation (Google AI Pro) mỗi 6h để nghiên cứu / tạo sản phẩm | ✅ Chạy **khi máy bật** |

### 1.2 Những điểm sai / yếu cần sửa (nói thẳng)
| Vấn đề | Hệ quả | Sửa trong v7 |
| :--- | :--- | :--- |
| **Trading ảo có thành phần ngẫu nhiên** (`rng.gauss` trong `_evaluate_quant_agent`) | P&L ảo **không phản ánh đúng thị trường** — đây chính là "số liệu tự tạo" | Thay bằng **forward-test trên nến thật**: lệnh mở ở giá thật, đóng khi giá thật chạm TP/SL; Judge đối chiếu nến |
| Agent kinh doanh có điểm "rubric" ngẫu nhiên làm tiebreak | Xếp hạng tuần đầu là **ngẫu nhiên** → dễ đào thải sai | Bỏ hoàn toàn; chỉ tính chỉ số đã kiểm chứng |
| "Agent" thực chất là bản ghi genome; chỉ ~2 agent/6h được dùng AI thật | 40 agent không thể đều "suy nghĩ" mỗi ngày | Controller **phân bổ quota AI theo trạng thái** (mục 9) |
| Luật đào thải 60%/tuần áp dụng từ tuần 1 | Giết agent đang thử nghiệm hợp lệ | Thay bằng vòng đời Exploration / Exploitation + 4 trạng thái |
| Không có bộ nhớ: agent mới không biết agent cũ đã sai ở đâu | Lặp lại thất bại | Bộ nhớ 2 tầng + 3 cấp chia sẻ |
| Ngách bị gán cứng từ đầu (40 ngách do người nghiên cứu) | Agent không tự chọn thị trường | DNA chỉ định hướng; agent tự chọn mô hình trong khung giới hạn chung |
| PayPal.me không có API kiểm chứng tự động cho tài khoản cá nhân | Đơn PayPal không tự tính được | Đánh dấu "chờ xác minh"; chủ nhân xác nhận 1 chạm qua Telegram, hoặc nâng lên PayPal Business API khi có doanh thu |
| Traffic thật chưa đo (GoatCounter chưa cấu hình) | Chỉ số "tìm khách" đang = 0 với tất cả | Kích hoạt GoatCounter (miễn phí) |

> Các mệnh lệnh cũ #2 (đào thải 60% mỗi tuần, máy chém \$0 sau 14 ngày) được **thay thế** bởi luật vòng đời ở mục 6. Mệnh lệnh #1 (đúng tệp, đúng nền tảng) và #3 (chỉ bán sản phẩm cuối hoàn chỉnh) **giữ nguyên**.

---

## 2. Kiến trúc tổng thể

```mermaid
flowchart TD
    OWNER["Chủ nhân - 1 Link Dashboard + Telegram"] -->|"Lệnh / hiệu chỉnh luật"| EC
    EC["Evolution Controller"] -->|"Giao đề bài + quota"| BIZ
    EC -->|"Giao đề bài + quota"| TRD
    subgraph BIZ["Phân khu Kinh Doanh - 8 agent tiền thật (+32 Reserve)"]
        BA["Agent = DNA + Private Memory"]
    end
    subgraph TRD["Phân khu Trading - 4 agent tiền ảo nến thật (+6 Reserve)"]
        TA["Agent = DNA + Private Memory"]
    end
    BA -->|"Báo cáo War Room"| SB["Giám sát KD: Judge + Critic"]
    TA -->|"Báo cáo War Room"| ST["Giám sát Trading: Judge + Critic"]
    SRC["Nguồn độc lập: On-chain USDT, Gumroad API, GoatCounter, Dev.to stats, nến Binance/CoinGecko"] --> SB
    SRC --> ST
    SB -->|"Điểm đã kiểm chứng"| EC
    ST -->|"Điểm đã kiểm chứng"| EC
    EC <--> CM["Collective Memory - báo cáo có cấu trúc"]
    BA -.->|"Chỉ đọc cấp 1-2"| CM
    TA -.->|"Chỉ đọc cấp 1-2"| CM
    EC --> TREAS["Ngân sách hệ thống: Quota AI + Quỹ 70/30"]
```

Luồng một chu kỳ: Controller giao đề bài → agent thực thi và nộp báo cáo → Judge kiểm chứng số liệu → Critic chấm điểm và soi lỗi → Controller cập nhật Collective Memory, trạng thái, và (cuối tuần) chọn lọc / đột biến / lai ghép.

---

## 3. Evolution Controller

| Chức năng | Mô tả |
| :--- | :--- |
| **Phân phối đề bài** | Mỗi chu kỳ chọn agent được chạy (theo trạng thái và quota), gửi brief gồm DNA, tóm tắt Private Memory, báo cáo cấp 1-2 liên quan, và giới hạn chung |
| **Quản lý vòng đời** | Theo dõi giai đoạn Exploration / Exploitation, chuyển trạng thái Survivor / Challenger / Research Reserve / Eliminated |
| **Đánh giá thành tích** | Tổng hợp điểm từ Supervisor thành Business Fitness Score + Strategic Diversity Score |
| **Chọn lọc, đột biến, lai ghép** | Quyết định cuối tuần (mục 8) |
| **Quản lý ngân sách** | Phân bổ quota AI và (khi có) tiền thật theo hiệu quả |
| **Quyền cấp 3** | Duy nhất được đọc toàn bộ lịch sử và Private Memory để phát hiện mẫu thành công, lỗi lặp lại, đề xuất DNA mới |

Triển khai: Python thuần trong `engine/controller.py` (quy tắc cứng, chạy trên GitHub Actions) + 1 lượt phân tích AI mỗi tuần qua Antigravity (viết nhận định chiến lược, đề xuất lai ghép). **Quy tắc cứng quyết định sinh tử; AI chỉ đề xuất** — tránh AI tự "bịa" lý do.

---

## 4. Giám sát viên — 2 mỗi phân khu

| Vai trò | Nhiệm vụ | Cách làm | Chạy bằng |
| :--- | :--- | :--- | :--- |
| **Judge (Kiểm chứng)** | Đảm bảo mọi con số là thật | Đối chiếu từng claim với nguồn độc lập; số không có nguồn → điểm 0 và gắn cờ | **Code thuần, không AI** — để không thể bị thuyết phục bằng lời |
| **Critic (Phản biện)** | Tìm lỗi chiến lược, đánh giá 6 chiều | Đọc báo cáo đã kiểm chứng, so với Collective Memory, chấm điểm định tính có lý do | Code chấm định lượng + AI (Antigravity) viết nhận xét định tính hàng tuần |

### 4.1 Nguồn kiểm chứng độc lập
| Chỉ số | Phân khu KD | Phân khu Trading |
| :--- | :--- | :--- |
| Tiền thật | USDT on-chain (đuôi cent gắn agent), Gumroad Sales API, PayPal (xác nhận chủ nhân) | Không áp dụng |
| Đơn hàng | Gumroad API, giao dịch on-chain | Không áp dụng |
| Traffic / khách tiềm năng | GoatCounter (theo đường dẫn), lượt xem Dev.to API, GitHub repo traffic API | Không áp dụng |
| Kết quả lệnh | Không áp dụng | Nến OHLC công khai (Binance public klines / CoinGecko) — lệnh chỉ đóng khi giá thật chạm TP/SL |
| Sản phẩm tồn tại thật | HTTP 200 trên URL đã khai, file tải về mở được | Log lệnh có timestamp khớp nến |

Quy tắc Judge: `verified_value = claim` nếu khớp nguồn; `= 0` và cờ **UNVERIFIED** nếu không có nguồn; cờ **MISMATCH** + phạt điểm Độ tin cậy nếu claim lệch nguồn. 3 lần MISMATCH → chuyển thẳng Research Reserve.

---

## 5. Agent = DNA + Private Memory

### 5.1 DNA — 5 nhóm gen (định hướng, không khóa chiến lược)

| Nhóm | Gen (giá trị 0.0–1.0 hoặc nhãn) |
| :--- | :--- |
| **Personality** | `creativity`, `risk_tolerance`, `contrarian_bias`, `patience` |
| **Intelligence** | `research_method` (keyword / behavior / competitor / community), `evidence_threshold`, `decision_horizon` (nhanh ↔ dài hạn) |
| **Business** | `market_preference` (B2B / B2C / creator / dev / ecom…), `revenue_model_bias` (one-time / subscription / affiliate / service), `price_tier`, `customer_segment` |
| **Execution** | `speed`, `experiment_style` (nhiều thử nhỏ ↔ ít thử lớn), `build_vs_outsource`, `channel_bias` (SEO / social / community / marketplace) |
| **Adaptation** | `pivot_readiness`, `learning_rate`, `memory_weight_real_data`, `collective_trust` (mức tin Collective Memory) |

- DNA chỉ ảnh hưởng **xu hướng ra quyết định** trong brief gửi AI. Agent được phép đổi thị trường / mô hình khi có bằng chứng; thay đổi được ghi vào Private Memory.
- Mỗi DNA có `dna_version`, `parent_ids`, `mutation_log` — lưu trong bảng `agent_dna` (JSON), xem và sửa được trên dashboard.

### 5.2 File cấu hình DNA (thay đổi được, theo dõi được)
`config/dna_schema.json` định nghĩa: tên gen, kiểu, khoảng giá trị, biên độ đột biến cho phép, nhóm. Sửa file này (hoặc qua lệnh dashboard) → Controller áp dụng từ thế hệ tiếp theo; mọi thay đổi được commit lên GitHub nên có lịch sử đầy đủ.

### 5.3 Private Memory (mỗi agent)
| Mục | Nội dung |
| :--- | :--- |
| Lịch sử quyết định | Quyết định + lý do + ngày |
| Chiến lược hiện tại | Thị trường, mô hình, kênh, giá |
| Thất bại | Thử gì, tốn gì, vì sao hỏng (đã được Judge xác nhận) |
| Thành công | Kết quả đã kiểm chứng |
| Giả thuyết chưa kiểm chứng | Hàng đợi thử nghiệm tiếp theo |
| Phong cách nghiên cứu | Nguồn hay dùng, cách đánh giá |
| DNA + lịch sử đột biến | Phiên bản gen qua các thế hệ |

Lưu ở bảng `agent_memory` (SQLite). Khi gửi brief cho AI chỉ gửi **bản tóm tắt ≤ 600 từ** để tiết kiệm quota.

---

## 6. Bộ nhớ tập thể và 3 cấp chia sẻ

### 6.1 Collective Memory
| Mục | Nguồn ghi |
| :--- | :--- |
| Chiến lược đã thử nghiệm (kèm kết quả đã kiểm chứng) | Controller, sau War Room |
| Thị trường đã kiểm chứng (có tiền thật hoặc tín hiệu mạnh) | Judge |
| Nguyên nhân thất bại | Critic |
| Phương pháp bán hàng hiệu quả | Controller, khi có ≥ 1 đơn thật |
| Dữ liệu đối thủ | Agent nghiên cứu, Critic xác nhận |
| Cơ hội chưa khai thác | Agent đề xuất, Controller lọc |

Mỗi mục là 1 **báo cáo có cấu trúc** (JSON: `type`, `market`, `channel`, `model`, `evidence`, `verified`, `result`, `lesson`). Agent không đọc Private Memory của nhau.

### 6.2 Ba cấp quyền
| Cấp | Ai đọc | Nội dung |
| :--- | :--- | :--- |
| **1 — Public Intelligence** | Mọi agent | Xu hướng, dữ liệu nghiên cứu, mô hình đã thử, sai lầm phổ biến, cơ hội trống |
| **2 — Competitive Intelligence** | Mọi agent | Kết quả của agent khác (ví dụ: "A07 thử Facebook Ads, thất bại vì CAC > biên lợi nhuận") — **không** có quá trình suy nghĩ riêng |
| **3 — Evolution Intelligence** | Chỉ Controller | Toàn bộ lịch sử, Private Memory, phân tích lai ghép, đề xuất DNA |

Cơ chế **kế thừa** chính là cấp 1-2: thị trường bị đánh dấu "đã thất bại vì X" sẽ được đưa vào brief như vùng cần tránh (trừ khi agent có giả thuyết mới khác biệt rõ); phương pháp bán hiệu quả được đưa vào brief của agent cùng loại thị trường.

Không có trò chuyện tự do giữa agent — chỉ trao đổi qua báo cáo.

---

## 7. Vòng đời và luật chống đào thải sai

### 7.1 Exploration và Exploitation
| Giai đoạn | Thời gian được bảo vệ | Được đánh giá bằng |
| :--- | :--- | :--- |
| **Exploration** | Theo mô hình: affiliate / nội dung 7 ngày • sản phẩm số 14 ngày • công cụ / SaaS 21 ngày | Tốc độ học, chất lượng giả thuyết, tín hiệu sớm (traffic, đăng ký, phản hồi) — **không xét doanh thu** |
| **Exploitation** | Sau khi có bằng chứng (≥ 1 đơn thật hoặc tín hiệu mạnh đã kiểm chứng) | Toàn bộ Business Fitness Score |

Agent tự khai loại mô hình khi bắt đầu; Controller kiểm tra để tránh khai gian kéo dài thời gian bảo vệ.

### 7.2 Bốn trạng thái
| Trạng thái | Điều kiện | Hệ quả |
| :--- | :--- | :--- |
| **Survivor** | Điểm cao trong Exploitation | Tiếp tục, ưu tiên quota, đủ điều kiện nhân bản / lai ghép |
| **Challenger** | Chưa tốt nhưng có tín hiệu (hoặc còn trong Exploration) | Tiếp tục với quota vừa phải |
| **Research Reserve** | Hết Exploration không có tín hiệu, hoặc 3 lần MISMATCH | Tạm dừng, 0 quota; giữ DNA + bộ nhớ, có thể được hồi sinh nếu thị trường của nó thay đổi |
| **Eliminated** | Ở Reserve quá 2 chu kỳ mà không được chọn lại, hoặc vi phạm giới hạn chung | Kết thúc vòng đời; bài học được ghi vào Collective Memory |

Luật bảo vệ: không agent nào bị Eliminated khi chưa hết Exploration, trừ khi vi phạm giới hạn chung.

---

## 8. Chấm điểm

### 8.1 Business Fitness Score (BFS, 0–100) — chỉ dùng số đã kiểm chứng
| Chiều | Trọng số mặc định | Đo bằng |
| :--- | ---: | :--- |
| Lợi nhuận đóng góp và dòng tiền thực | 30% | Doanh thu thật − chi phí thật (Judge) |
| Khả năng tìm và chuyển đổi khách hàng | 20% | Traffic → click → đơn (GoatCounter, Gumroad, on-chain) |
| Khả năng lặp lại và mở rộng | 15% | Số đơn lặp, số kênh / sản phẩm cho kết quả tương tự |
| Hiệu quả vốn và AI quota | 15% | Kết quả trên mỗi lượt AI và mỗi đô chi |
| Tốc độ học từ thử nghiệm | 10% | Số giả thuyết được kiểm chứng / bác bỏ có dữ liệu |
| Tính độc lập và khác biệt chiến lược | 10% | Lấy từ SDS (8.2) |

Trong Exploration, chiều 1 và 3 tạm bằng 0 và trọng số dồn vào chiều 2, 5, 6. Trọng số chỉnh được qua dashboard.

Phân khu Trading dùng biến thể: lợi nhuận ảo trên nến thật, Sharpe / max drawdown, số lệnh đủ ý nghĩa thống kê (≥ 20 lệnh mới xét nghiêm túc), tốc độ học, khác biệt chiến lược.

### 8.2 Strategic Diversity Score (SDS)
Mỗi agent được mã hóa thành vector: thị trường, mô hình doanh thu, phân khúc khách hàng, kênh phân phối, cấu trúc chi phí, phương pháp phát triển sản phẩm. SDS = khoảng cách trung bình đến các agent khác (Jaccard / Hamming, tính bằng Python thuần). Agent có SDS cao được bảo vệ khỏi đào thải dù BFS chưa cao.

---

## 9. Ngân sách hệ thống

### 9.1 Quota AI (nguồn lực khan hiếm nhất ở Phase 0 — Cạnh tranh công bằng)
Antigravity + Google AI Pro tính hạn mức theo **khung 5 giờ + trần tuần**. Để **100% agent Kinh Doanh được thi đấu sòng phẳng trong cùng 1 tuần (không xếp hàng theo lượt)**, Phase 0 khóa đội hình tinh gọn **12 agent hoạt động = 8 Kinh Doanh + 4 Trading** (38 con cũ chuyển vào `Research Reserve` với 0 quota, giữ nguyên lịch sử).

- **Giai đoạn Khởi động / Exploration (Công bằng tuyệt đối):** Toàn bộ **8 Agent Kinh Doanh** nhận **định mức lượt AI ngang nhau (2 lượt sâu/con/tuần)** để mọi con đều có đủ chiều sâu nghiên cứu thị trường, làm sản phẩm bán lẻ hoàn chỉnh, viết bài đúng tệp và tự nộp báo cáo War Room.
- **Giai đoạn Exploitation (Khi đã có Survivor chứng minh bằng tiền thật):**

| Nhóm | Tỷ lệ quota |
| :--- | ---: |
| Survivor (đã có bằng chứng tiền/traffic thật) | 45% |
| Challenger (gồm agent đang trong Exploration) | 35% |
| Novelty slot / thử hướng mới | 10% |
| Supervisor Critic + Controller phân tích tuần | 10% |
| Research Reserve (38 con lưu kho) | 0% |
| 4 Agent Trading (chạy Python + nến Binance 24/7) | 0% thực thi ngày *(chỉ 1 phiên Critic tuần gộp chung)* |

### 9.2 Tiền thật
- Mọi khoản thu đã kiểm chứng chia **70% Quỹ tái đầu tư / 30% chủ nhân**.
- Quỹ 70% do Controller giữ; agent **đề xuất** chi tiêu trong báo cáo War Room, Controller duyệt theo ngưỡng (mục 13).
- Phase 0 không chi tiền thật cho bất cứ thứ gì.

---

## 10. Tiến hóa — 4 cơ chế kết hợp

### 10.1 Natural Selection (cuối mỗi chu kỳ tuần, tỷ lệ theo quy mô 8 KD + 4 Trading)
| Nhóm | Phân khu KD (8 hoạt động) | Phân khu Trading (4 hoạt động) |
| :--- | :--- | :--- |
| Giữ các agent tốt nhất (Survivor) | 3 | 2 |
| Giữ agent tiềm năng chưa đủ dữ liệu (Challenger) | 2 | 1 |
| Vị trí bắt buộc cho hướng thử nghiệm mới (Novelty) | 1–2 | ≥ 1 *(gộp cùng Challenger nếu cần)* |
| Loại / đưa vào Reserve (chỉ sau khi hết Exploration) | 1–2 yếu nhất | 1 yếu nhất |

Không bắt buộc số lượng đào thải cố định — chỉ loại agent **không đạt chuẩn và đã hết Exploration**. Khi **Quỹ 70% đạt Phase 2 (≥ \$150 tiền thật đã kiểm chứng)** và mở rộng năng lực AI, đội hình Kinh Doanh mới tăng dần từ **8 → 16 → 30 → 50**.

### 10.2 Mutation — đột biến kiến trúc, không chỉ đổi câu chữ
| Thành phần | Ví dụ |
| :--- | :--- |
| Personality | Tăng `risk_tolerance` |
| Research | Nghiên cứu từ khóa → nghiên cứu hành vi cộng đồng |
| Decision | Doanh thu nhanh → lợi nhuận dài hạn |
| Business model | B2C → B2B; one-time → subscription |
| Acquisition | SEO → community / marketplace |
| Execution | Tự xây → dùng template / thuê ngoài (khi có quỹ) |
| Memory | Tăng `memory_weight_real_data` |

Mỗi con đột biến 1–3 gen kiến trúc; biên độ theo `dna_schema.json`; ghi `mutation_log`.

### 10.3 Crossover — lai ghép năng lực đã chứng minh
Controller chọn các agent có điểm cao ở **từng chiều** khác nhau (ví dụ A01 giỏi nghiên cứu, A06 giỏi xây sản phẩm, A07 giỏi tìm khách), tạo con mới lấy **nhóm gen tương ứng** của từng cha mẹ (Intelligence từ A01, Execution từ A06, `channel_bias` từ A07). Không ghép bộ nhớ hay prompt; con mới bắt đầu Private Memory trống + được đọc Collective Memory.

### 10.4 Novelty Search
Mỗi thế hệ dành vị trí cho agent có SDS cao nhất hoặc DNA được sinh cố ý khác xa quần thể. Ngăn hệ thống hội tụ về một kiểu kinh doanh.

---

## 11. Agent War Room (hàng tuần, Thứ Hai 09:00 giờ VN)

Mỗi agent nộp báo cáo JSON 7 mục:
1. Tôi đã thử làm gì?
2. Tôi đã tiêu bao nhiêu (tiền, lượt AI)?
3. Tôi đã tạo ra bao nhiêu tiền thực? *(chỉ là claim — Judge xác nhận)*
4. Tôi học được gì?
5. Tôi đã đổi chiến lược thế nào?
6. Tôi đề xuất thử gì tiếp theo?
7. Vì sao tôi xứng đáng được tiếp tục?

Controller xử lý 3 bước: **Judge** (kiểm chứng) → **Critic** (soi lỗi, chấm 6 chiều) → **Evolution** (chọn lọc, đột biến, lai ghép, cập nhật Collective Memory). Kết quả hiển thị trên dashboard và gửi Telegram.

Lưu ý thực tế: với quota hiện tại, không phải 50 agent đều "viết" báo cáo bằng AI mỗi tuần. Báo cáo của agent không được chạy AI tuần đó sẽ được **Controller tự điền từ dữ liệu đã ghi** (mục 1, 2, 3, 5 từ log; mục 4, 6, 7 để trống và bị trừ điểm học hỏi).

---

## 12. Giới hạn chung cho mọi agent

Agent được tự chọn lĩnh vực và mô hình, miễn thỏa:
- Bắt đầu được với vốn thấp (có thể \$0).
- Thử nghiệm được trong 7–21 ngày.
- Có thị trường và khách hàng xác định.
- Thu được tiền thật qua kênh hệ thống đang có (PayPal, USDT, Ko-fi, Gumroad).
- Có khả năng mở rộng.
- Không phụ thuộc vào hành vi vi phạm chính sách nền tảng.
- Không gian lận, spam, review giả, click giả, hay xâm phạm dữ liệu.
- Sản phẩm bán ra phải là **sản phẩm cuối hoàn chỉnh** (mệnh lệnh #3).
- Phân phối đúng tệp, đúng nền tảng (mệnh lệnh #1).

Vi phạm → Eliminated ngay, ghi lý do vào Collective Memory.

---

## 13. Công nghệ — chỉ dùng miễn phí đến khi có doanh thu

| Chức năng | Công cụ | Chi phí | Ghi chú |
| :--- | :--- | :--- | :--- |
| "Não" AI (nghiên cứu, viết sản phẩm, Critic, phân tích tuần) | Antigravity + Google AI Pro | Đã có gói | **Chỉ chạy khi máy bật**; hạn mức quota |
| Chạy 24/7 (Judge, Controller, sync, trading, đăng bài) | GitHub Actions (repo public) | \$0 | Không cần máy bật |
| Lưu trữ | SQLite trong repo | \$0 | Đủ cho hàng nghìn agent-tuần |
| Website, dashboard | GitHub Pages | \$0 | |
| Kiểm chứng tiền | RPC công khai Aptos / Ethereum / Solana, Gumroad API | \$0 | PayPal cá nhân không có API → xác nhận thủ công |
| Đo traffic | GoatCounter | \$0 | Cần tạo tài khoản |
| Giá thị trường cho Trading | Binance public klines, CoinGecko | \$0 | |
| Phân phối | Dev.to, Bluesky, Hashnode, Pinterest API, Telegram | \$0 | Cần tài khoản từng kênh |
| Báo cáo | Telegram Bot | \$0 | |

Tùy chọn đáng cân nhắc: Google AI Studio có **gói API miễn phí** (giới hạn tốc độ, \$0) — nếu dùng, GitHub Actions có thể tự gọi AI khi máy tắt. Hệ thống không phụ thuộc vào lựa chọn này.

---

## 14. Lộ trình nâng cấp theo doanh thu thật

| Mốc | Điều kiện (Quỹ 70% tích lũy đã kiểm chứng) | Mở khóa |
| :--- | :--- | :--- |
| **Phase 0** | \$0 | Mọi thứ ở mục 13 |
| **Phase 1** | ≥ \$50 | Tên miền riêng cho 1–2 thương hiệu thắng; PayPal Business để kiểm chứng tự động |
| **Phase 2** | ≥ \$150 | API AI trả phí có giới hạn để AI chạy 24/7 không cần máy bật; tăng số agent được suy nghĩ mỗi chu kỳ |
| **Phase 3** | ≥ \$500 | Ngân sách quảng cáo thử nghiệm nhỏ cho chiến lược có CAC đã chứng minh; mở rộng quần thể KD |
| **Phase 4** | ≥ \$2,000 | Cân nhắc vốn thật cho Top Trading agent có ≥ 4 tuần forward-test dương trên nến thật (giới hạn rủi ro nghiêm ngặt) |

Quy tắc dân số giữ nguyên: +1 agent KD cho mỗi \$5 Quỹ 70%, tối đa 500 — nhưng chỉ khi quota AI đủ nuôi thêm (agent không được "suy nghĩ" thì thêm vào vô ích).

---

## 15. Mô hình dữ liệu bổ sung (SQLite)

| Bảng | Nội dung chính |
| :--- | :--- |
| `agent_dna` | `agent_id`, `dna_json` (5 nhóm), `dna_version`, `parent_ids`, `mutation_log` |
| `agent_memory` | `agent_id`, `kind` (decision / failure / success / hypothesis / style), `content_json`, `verified`, `created_at` |
| `collective_memory` | `id`, `type`, `market`, `channel`, `model`, `evidence_json`, `verified`, `lesson`, `source_agent`, `level` (1 / 2) |
| `war_room_reports` | `week`, `agent_id`, 7 mục báo cáo, `judge_status`, `critic_notes`, `bfs`, `sds` |
| `verifications` | `claim_id`, `source`, `claimed_value`, `verified_value`, `status` (OK / UNVERIFIED / MISMATCH) |
| `lifecycle` | `agent_id`, `phase` (exploration / exploitation), `model_type`, `protected_until`, `status` (survivor / challenger / reserve / eliminated) |
| `budget_ledger` | `week`, `bucket`, `ai_turns_allocated`, `ai_turns_used`, `usd_allocated`, `usd_spent` |
| `paper_trades` | `agent_id`, `pair`, `side`, `entry_ts`, `entry_price`, `tp`, `sl`, `exit_ts`, `exit_price`, `exit_reason`, `pnl` |

Bảng cũ giữ lại: `agents`, `deliverables`, `treasury_ledger`, `publish_logs`, `owner_directives`, `weekly_cycles`.

---

## 16. Lịch vận hành (giờ Việt Nam)

| Thời điểm | Ở đâu | Việc |
| :--- | :--- | :--- |
| 00:00, 06:00, 12:00, 18:00 | Antigravity (máy bật) | Controller chọn agent theo quota → agent nghiên cứu / tạo / cải tiến sản phẩm → ghi Private Memory |
| 01:00, 07:00, 13:00, 19:00 | GitHub Actions | Judge sync nguồn độc lập, cập nhật paper trades trên nến thật, đăng bài đúng kênh, build dashboard, Telegram |
| Thứ Hai 09:00 | GitHub Actions + Antigravity | War Room: Judge → Critic → Evolution; cập nhật Collective Memory |
| Bất kỳ lúc nào | Dashboard → GitHub Issue | Lệnh chủ nhân được áp dụng sau ~20 giây |

---

## 17. Dashboard (1 link duy nhất)

`https://kindang01.github.io/apex50/dashboard/` bổ sung các khối:
1. **Evolution Controller**: quota tuần đã chia / đã dùng, ngân sách, quyết định gần nhất.
2. **Giám sát**: số claim OK / UNVERIFIED / MISMATCH theo phân khu, danh sách cờ đỏ.
3. **12 Agent hoạt động (8 KD + 4 Trading) + 38 Reserve**: trạng thái (Survivor / Challenger / Reserve / Eliminated), giai đoạn và ngày bảo vệ còn lại, BFS 6 chiều, SDS, DNA 5 nhóm, nút xem Private Memory (chỉ chủ nhân).
4. **Collective Memory**: thị trường đã kiểm chứng, thất bại và nguyên nhân, phương pháp bán hiệu quả, cơ hội trống.
5. **War Room tuần**: báo cáo 7 mục + nhận xét Judge / Critic.
6. **Cây phả hệ**: ai lai với ai, ai đột biến gì.
7. **Bảng điều khiển tiếng Việt** (đã có) + chỉnh trọng số BFS và thời gian Exploration.

---

## 18. Ưu điểm, nhược điểm và rủi ro

### 18.1 Ưu điểm
- **Số liệu đáng tin**: Judge bằng code + nguồn độc lập loại bỏ số tự tạo.
- **Không giết nhầm**: Exploration theo mô hình + Research Reserve giữ lại DNA có giá trị.
- **Học tập thể có kiểm soát**: kế thừa thất bại và thành công qua báo cáo cấu trúc, không sao chép mù quáng.
- **Đa dạng bền vững**: DNA riêng + SDS + Novelty slot chống hội tụ.
- **Tiết kiệm quota**: AI chỉ dành cho agent có triển vọng.
- **Minh bạch, chỉnh được**: DNA và luật nằm trong file cấu hình có lịch sử Git; chủ nhân chỉnh từ dashboard.
- **\$0 chi phí** ở Phase 0.

### 18.2 Nhược điểm
- **Quota AI được tối ưu nhờ tinh gọn 8 KD + 4 Trading**: 100% agent Kinh Doanh hoạt động đều có lượt suy nghĩ thực sự trong cùng 1 tuần thay vì xếp hàng 40 con; tuy nhiên vẫn phụ thuộc máy bật cho các phiên Antigravity.
- **Phụ thuộc máy bật** cho phần AI (trừ khi dùng gói API miễn phí của Google AI Studio).
- **Tín hiệu yếu ở giai đoạn đầu**: khi tất cả đều \$0 doanh thu, BFS dựa nhiều vào traffic và tốc độ học — dễ nhiễu.
- **Phức tạp hơn nhiều** so với chọn lọc đơn giản → nhiều chỗ để lỗi; cần kiểm thử kỹ.
- **Kiểm chứng PayPal cá nhân thủ công**.
- **Critic dùng AI có thể sai**; vì vậy chỉ được đề xuất, không quyết định sinh tử.

### 18.3 Rủi ro và cách giảm
| Rủi ro | Giảm thiểu |
| :--- | :--- |
| Agent khai gian loại mô hình để kéo dài Exploration | Controller kiểm tra nhất quán giữa mô hình khai và sản phẩm thực |
| Collective Memory chứa bài học sai (kết luận từ mẫu quá nhỏ) | Mỗi mục có `evidence` và mức tin cậy; mục ít dữ liệu đánh dấu "tạm thời" |
| Tài khoản nền tảng bị khóa vì đăng quá dày | Giới hạn tần suất theo kênh, giãn cách 72h/góc bài |
| Kết quả Trading ảo không lặp lại khi dùng tiền thật | Chỉ mở vốn thật ở Phase 4, sau ≥ 4 tuần forward-test và giới hạn rủi ro |
| Thời gian chờ doanh thu dài | Ưu tiên mô hình có chu kỳ ngắn (affiliate, sản phẩm số đã có sẵn) trong 30 ngày đầu |

---

## 19. Khả năng xây dựng bằng Google AI Pro + Antigravity + công cụ miễn phí

| Hạng mục | Khả thi Phase 0? | Ghi chú |
| :--- | :--- | :--- |
| Evolution Controller (quy tắc cứng) | ✅ Hoàn toàn | Python trên GitHub Actions |
| Judge kiểm chứng | ✅ Hoàn toàn | Trừ PayPal cá nhân (thủ công) |
| Critic định lượng | ✅ Hoàn toàn | |
| Critic định tính bằng AI | ✅ Một phần | 1 lượt / tuần / phân khu qua Antigravity |
| DNA 5 nhóm + file cấu hình | ✅ Hoàn toàn | |
| Private Memory + Collective Memory | ✅ Hoàn toàn | SQLite |
| Mutation / Crossover / Novelty / SDS | ✅ Hoàn toàn | Thuật toán Python thuần |
| Trading forward-test trên nến thật | ✅ Hoàn toàn | Binance public klines |
| 50 agent đều suy nghĩ bằng AI mỗi ngày | ❌ Không | Quota không đủ — giải quyết bằng phân bổ theo trạng thái |
| AI chạy khi máy tắt | ⚠️ Chỉ khi dùng API miễn phí Google AI Studio | Hoặc chờ Phase 2 |
| Phân phối đa kênh tự động | ⚠️ Phụ thuộc tài khoản | Dev.to đã có; Bluesky, Pinterest, GoatCounter cần chủ nhân tạo tài khoản |

---

## 20. Thay đổi so với hệ thống cũ

| Hạng mục | Cũ (v1–v6) | Mới (v7) |
| :--- | :--- | :--- |
| Điều phối | Script autopilot | Evolution Controller có trách nhiệm rõ |
| Kiểm chứng | Một phần (on-chain, Gumroad) | Judge độc lập cho mọi claim, 2 giám sát / phân khu |
| Trading | P&L ảo có thành phần ngẫu nhiên | Forward-test trên nến thật |
| Agent | Genome đơn giản, ngách gán sẵn | DNA 5 nhóm + Private Memory, tự chọn mô hình |
| Học hỏi | Không có | Collective Memory + 3 cấp chia sẻ |
| Chọn lọc | Cắt cố định 50–60% mỗi tuần từ tuần 1 | Exploration / Exploitation + 4 trạng thái + Novelty slot |
| Điểm | Doanh thu + traffic + rubric ngẫu nhiên | BFS 6 chiều đã kiểm chứng + SDS |
| Tiến hóa | Nhân bản + đột biến nhẹ | Selection + Mutation kiến trúc + Crossover + Novelty |
| Báo cáo | Telegram tổng hợp | War Room 7 mục + Judge / Critic |
| Ngân sách | Chỉ quỹ 70/30 | Quỹ 70/30 + phân bổ quota AI theo trạng thái |

---

## 21. Thứ tự triển khai đề xuất

1. Bỏ thành phần ngẫu nhiên: Trading forward-test trên nến thật; xóa rubric tiebreak. *(nền tảng cho mọi số liệu đáng tin)*
2. Bảng `verifications` + Judge cho cả 2 phân khu.
3. `agent_dna` + `dna_schema.json`; chuyển genome cũ sang DNA 5 nhóm.
4. `lifecycle` + 4 trạng thái + luật Exploration; tắt luật cắt 60% cố định.
5. `agent_memory` + `collective_memory` + brief có cấp 1-2.
6. BFS 6 chiều + SDS.
7. Controller phân bổ quota + War Room.
8. Mutation kiến trúc + Crossover + Novelty.
9. Dashboard bổ sung các khối ở mục 17.

Ước tính: bước 1–4 khoảng 1 phiên làm việc; bước 5–9 khoảng 1–2 phiên. Mỗi bước kiểm thử cục bộ rồi mới đẩy lên Cloud.
