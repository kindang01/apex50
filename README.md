# APEX-50 — Hệ Sinh Thái 50 Agent Tự Trị Tiến Hóa Kiếm Tiền (0 USD Khởi Đầu)

Hệ thống tự động hóa 50 agent kiếm tiền theo cơ chế **chọn lọc tự nhiên khắc nghiệt** tận dụng **Google AI Pro + Antigravity Scheduled Automations**, với **vốn tiền mặt khởi đầu = $0.00** và cơ chế hạch toán **70% tái cấu trúc hệ thống / 30% trích về chủ nhân**.

## Kiến trúc 3 tầng
1. **Lõi Tiến Hóa 50 Agent (`engine/`, `data/apex50.db`)**:
   - 50 agent hoạt động đồng thời trên 5 chiến lược đa kênh với sai số bộ gen (`genome_json`) khác nhau:
     - `QUANT_MOMENTUM`: Giao dịch định lượng Crypto theo xu hướng (giá thật Binance/CoinGecko, chế độ Paper 0-rủi-ro + xuất bản tin tín hiệu).
     - `QUANT_MEAN_REV`: Giao dịch định lượng Crypto đảo chiều/biến động (Paper mode + cảnh báo định lượng).
     - `DIGITAL_PRODUCT`: Sản xuất sản phẩm số 0-vốn (Prompt Pack, Playbook, Template kèm trang bán Gumroad).
     - `CONTENT_AFFILIATE`: Sản xuất kịch bản Shorts/Reels, bài SEO & phễu link Affiliate.
     - `MICRO_SAAS_FREELANCE`: Tạo gói Micro-Tool & đề xuất dịch vụ tự động hóa B2B/Freelance.
   - **Chế độ khắc nghiệt mặc định (`HARSH_50_TOP_20`)**: Hàng tuần khai tử **Bottom 50% (25 agent)** *dù có lãi*, và nhân bản **Top 20% (10 agent xuất sắc nhất)** thành 25 bản sao có **đột biến sai số nhỏ** để giữ đúng 50 agent hoạt động.
   - Ghi lại toàn bộ lịch sử: chiến lược hiệu quả theo tuần (WoW %, tỷ lệ sống, thị phần), số agent mất/sinh, **Chỉ số nhân bản (`reproduction_index`)**, nhật ký đột biến gen (`parent -> child`) kèm đo lường hiệu quả thực tế tuần đầu của thế hệ con.
2. **Tầng Tự Động Hóa Antigravity (`Google AI Pro`)**:
   - **Chu kỳ hàng ngày (09:00 `Asia/Ho_Chi_Minh`, `--model=flash`)**: Chạy `python cli.py daily`, kiểm tra mệnh lệnh chủ nhân đang chờ, và dùng AI nâng cấp chất lượng các tài sản số Top trong `artifacts/`.
   - **Phiên tiến hóa hàng tuần (Thứ Hai 09:00 `Asia/Ho_Chi_Minh`, `--model=pro`)**: Chạy `python cli.py evolve`, phân tích sâu chiến lược thắng/thua & hiệu quả đột biến, ghi **Strategist Memo** vào DB và xuất báo cáo `reports/week_XXX_report.md` + `reports/weekly_summary.csv`.
3. **Dashboard Điều Hành & Ra Lệnh (`web/`)**:
   - Chạy bằng `start_dashboard.bat` hoặc `python cli.py serve` tại `http://127.0.0.1:8787`.
   - Chủ nhân theo dõi doanh thu tuần, phả hệ nhân bản, tài sản số sinh ra, gửi **Mệnh lệnh (`Owner Directives`)**, **Tái cấu trúc tham số (`Restructure`)**, và ghi nhận doanh thu thật qua form hoặc Webhook `POST /api/revenue/ingest`.

## Lệnh CLI nhanh
```powershell
# Khởi tạo sạch 50 agent Gen-1
python cli.py init --reset

# Chạy 1 chu kỳ hàng ngày (lấy giá Crypto thật + xuất 5 tài sản số/tín hiệu)
python cli.py daily

# Chạy phiên đánh giá & tiến hóa tuần (khai tử Bottom 50%, nhân bản Top 20%)
python cli.py evolve

# Ghi nhận doanh thu thật (tự động chia 70% hệ thống / 30% chủ nhân)
python cli.py ingest-revenue --amount 29 --agent AGT-003 --channel GUMROAD --note "Don hang dau tien"

# Gửi mệnh lệnh cho hệ thống tự động
python cli.py directive add --category STRATEGY --text "Uu tien san pham so tieng Anh gia 19-29 USD"

# Xem trạng thái nhanh
python cli.py status

# Mở Dashboard Web
python cli.py serve --host 127.0.0.1 --port 8787
```
