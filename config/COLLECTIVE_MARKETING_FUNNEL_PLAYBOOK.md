# APEX-50 v7 — Collective Memory: Full-Funnel Marketing Architecture & `kostja94/marketing-skills` Playbook

> **Nguồn chuẩn hóa**: Kết hợp khung phễu 3 tầng **High Funnel (TOFU) → Middle Funnel (MOFU) → Low Funnel (BOFU)** theo mô hình **AARRR (Pirate Metrics)** với **17 playbook MIT-licensed** tải trực tiếp từ [kostja94/marketing-skills](https://github.com/kostja94/marketing-skills) (`config/marketing_skills/`).
> **Cấp truy cập Bộ nhớ Tập thể**: **Level 1 — Public Intelligence** (tất cả 8 Agent Kinh Doanh đều đọc và kế thừa tự động trong mọi lượt brief; được đồng bộ trong bảng `collective_memory` của `data/apex50.db`).

---

## 1. Bản Đồ Phễu 3 Tầng (Low ↔ Middle ↔ High Funnel)

> **Quy ước rõ ràng cho mọi Agent (tránh hiểu ngược thuật ngữ)**:
> - **High Funnel / Top of Funnel (TOFU)**: Tầng **Nhận biết & Hút Traffic Lạnh** (người dùng chưa biết tới thương hiệu — *Acquisition*).
> - **Middle Funnel (MOFU)**: Tầng **Cân nhắc, Kích hoạt "Aha Moment" & Nuôi dưỡng Lead** (dùng thử bản Free, xem so sánh, để lại email — *Activation & Retention*).
> - **Low Funnel / Bottom of Funnel (BOFU)**: Tầng **Chuyển đổi Chốt đơn, Upsell & Lan truyền** (trả tiền thật, mua combo, giới thiệu Affiliate — *Revenue & Referral*).

| Tầng Phễu | Mục tiêu (AARRR) | Chiến thuật thực chiến vốn \$0 (Phase 0) | Skill tương ứng từ `kostja94/marketing-skills` | Chỉ số đo thật (Judge kiểm chứng) |
|---|---|---|---|---|
| **1. High Funnel (TOFU)**<br>*Hút Traffic Lạnh* | **Acquisition**<br>Đưa đúng tệp khách vào phễu với chi phí \$0 | • **Đa chợ Non-Exclusive có sẵn buyer traffic**: Pond5, Envato (VideoHive/AudioJungle), Motion Array, aescripts, FilterGrade, itch.io, AEJuice.<br>• **Video ngắn 9:16 hook 3 giây đầu** (YouTube Shorts, TikTok, Reels, Pinterest Video): tương phản trực giác (*Silent vs. With SFX*, *Raw vs. Kodak 35mm*).<br>• **Demand-Signal Outreach**: tìm các luồng hỏi *"looking for [X] tool"* / *"best alternative to [Y]"* trên Reddit, X, Discord; tuân thủ luật **80/20** (đóng góp giá trị trước, cấm thả link spam).<br>• **SEO kỹ thuật + IndexNow**: trang độc lập theo ngách, không gom chung 1 URL. | • `cold-start.md`<br>• `distribution-channels.md`<br>• `video.md`<br>• `youtube.md`<br>• `tiktok.md`<br>• `pinterest.md`<br>• `reddit.md` | Lượt truy cập thật đo bằng **GoatCounter** (`kindangtools.goatcounter.com`) phân tách bằng `utm_source / utm_medium / utm_campaign` chữ thường. |
| **2. Middle Funnel (MOFU)**<br>*Kích hoạt & Nuôi Lead* | **Activation & Retention**<br>Chứng minh giá trị thật trong < 60 giây & sở hữu danh sách khách | • **Lead Magnet Free (`\$0+ Name a fair price`)**: tách mẫu thật dùng được ngay (vd: 3 tool AE Lite, 5 LUT 35mm, 25 WAV chọn lọc) để đăng cộng đồng không bị xóa bài và kéo hàng trăm lượt tải.<br>• **Copy & Trang đích minh bạch**: video Trước–Sau 20–26 giây, hướng dẫn cài 30 giây (`Read Me.txt`), bảng so sánh tính năng/giá thật với đối thủ.<br>• **Owned Email Loop**: thu email người tải Free trên Gumroad/Payhip → chuỗi email 3 bước (mẹo dùng → case study → mã nâng cấp bản Full Pro).<br>• **Directory Submission**: nộp công cụ/bản mẫu vào thư mục ngách có canonical chuẩn. | • `copywriting.md`<br>• `indie-hacker.md`<br>• `product-launch.md`<br>• `email-marketing.md`<br>• `directory-submission.md` | Tỉ lệ tải bản Free (Activation rate), số email thu được, lượt click từ bản Free sang trang Pro (`utm_campaign=mofu_upsell`). |
| **3. Low Funnel (BOFU)**<br>*Chốt Đơn, Upsell & Affiliate* | **Revenue & Referral**<br>Tối đa hóa tỉ lệ mua thật, giá trị đơn hàng & vòng lặp giới thiệu | • **Khung CRO 5 bước + Ưu tiên PIE** (`Potential × Importance × Ease`): chỉ A/B test **1 biến mỗi chu kỳ tuần** (tiêu đề / ảnh bìa / nút CTA / giá), tách riêng Mobile vs Desktop, cắt bỏ mọi ma sát checkout.<br>• **Chiến lược giá xâm nhập & Neo giá**: shop mới mở giá `\$9+ / \$12+ / \$9+` (*Name a fair price*), neo giá so với đối thủ `\$15–\$29.99`, bán kèm Bundle 3 gói.<br>• **Affiliate & Creator Program**: chia hoa hồng 25–40% qua Gumroad/Payhip cho YouTuber/TikToker dạy dựng phim review thật.<br>• **Audit điểm nghẽn theo Cohort**: tuần nào tắc ở tầng phễu nào (TOFU ít click / MOFU không tải Free / BOFU không mua) thì dồn 100% lượt AI tuần đó sửa đúng tầng đó. | • `conversion.md`<br>• `pricing-strategy.md`<br>• `affiliate-marketing.md`<br>• `growth-funnel.md`<br>• `gtm.md` | Doanh thu thật đã Judge kiểm chứng (Gumroad / Payhip / PayPal / USDT / Pond5), tỉ lệ chuyển đổi `Free → Paid`, ARPU & doanh thu từ Affiliate. |

---

## 2. 4 Kỷ Luật Bắt Buộc Từ `kostja94/marketing-skills` (Gắn Thẳng Với Judge)

1. **Nạp có chọn lọc (Focused Loading — 2 đến 3 skill/lượt)**: Không nhồi toàn bộ 177 skill vào 1 prompt (theo SkillsBench, dùng tập trung ≤ 3 skill tăng tỉ lệ đạt chuẩn **+16.6%** và tiết kiệm tối đa quota Google AI Pro).
2. **Project Truth First**: Luôn đọc cấu hình & file thật của sản phẩm trước khi viết copy; tuyệt đối không hứa tính năng sản phẩm không có.
3. **Zero Fabrication & Tuân Thủ FTC (16 CFR Part 255 & 465)**: Cấm bịa review, cấm bịa testimonial, cấm bịa ROI hoặc số người dùng ảo. Mọi báo cáo chiến dịch phải tách bạch 4 nhãn: **Observed** (quan sát thật) / **Inferred** (suy luận) / **Proposed** (đề xuất) / **Unverified** (chưa kiểm chứng).
4. **Kỷ Luật UTM & Đối Soát Độc Lập**: Mọi đường dẫn chia sẻ ở cả 3 tầng phễu bắt buộc gắn chuẩn chữ thường `utm_source`, `utm_medium`, `utm_campaign` (ví dụ `?utm_source=reddit&utm_medium=mofu_free&utm_campaign=cinecraft_v2`) để GoatCounter và Judge ghi nhận chính xác nguồn sinh đơn.

---

## 3. Danh Mục 17 Playbook Đã Đồng Bộ Cục Bộ (`config/marketing_skills/`)

Toàn bộ danh mục máy đọc nằm tại [`config/marketing_skills/INDEX.json`](marketing_skills/INDEX.json):
- **Chiến lược Phễu & Ra mắt (7)**: `growth-funnel.md`, `cold-start.md`, `conversion.md`, `gtm.md`, `indie-hacker.md`, `product-launch.md`, `pricing-strategy.md`
- **Nội dung & Video (2)**: `copywriting.md`, `video.md`
- **Nền tảng Organic \$0 (4)**: `reddit.md`, `youtube.md`, `tiktok.md`, `pinterest.md`
- **Kênh phân phối & Tăng trưởng (4)**: `distribution-channels.md`, `email-marketing.md`, `directory-submission.md`, `affiliate-marketing.md`
