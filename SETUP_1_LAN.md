# Hướng Dẫn Thiết Lập 1 Lần Duy Nhất — Để APEX-50 Tự Vận Hành 24/7

Toàn bộ mã nguồn tự xây **Web Micro-Tools**, **Sản Phẩm Số (.ZIP)**, **Blog SEO**, **Thu Tiền Thật**, **Đo Traffic Giai Đoạn 0 (30 ngày)** và **Báo Cáo Về Điện Thoại** đã dựng xong 100%.

Bạn chỉ cần điền **1 tệp duy nhất**: `secrets.env` (nằm ngay trong `e:\antigravity earn money\secrets.env`) rồi đẩy kho mã này lên GitHub để chạy **miễn phí 24/7 trên mây kể cả khi bạn tắt máy tính**.

---

## Bước 1 — Tạo kho GitHub miễn phí (Chạy 24/7 + Host Website miễn phí $0)
1. Đăng nhập [github.com](https://github.com) → tạo 1 repository mới (vd: `apex50`).
2. Vào **Settings → Pages → Build and deployment → Source**: chọn **GitHub Actions**.
3. Đẩy thư mục `e:\antigravity earn money` lên repo đó (`git init && git add . && git commit -m "init" && git push`).
4. Website công khai của bạn sẽ tự sống 24/7 tại `https://<username>.github.io/apex50/` và **Dashboard điện thoại 24/7** tại `https://<username>.github.io/apex50/dashboard/`.
5. Ghi URL đó vào `SITE_BASE_URL` trong `secrets.env` (và dán các key tương tự vào **GitHub Repo → Settings → Secrets and variables → Actions** để chạy 24/7 trên cloud!).

## Bước 2 — Nối Đo Traffic Thật Miễn Phí (Nuôi Luật Khai Tử Giai Đoạn 0 — 30 Ngày)
1. Tạo tài khoản miễn phí tại [goatcounter.com](https://www.goatcounter.com) (vd: `apex50.goatcounter.com`).
2. Vào **Settings → API → Create API token** (chọn quyền `Count/Stats`).
3. Điền `GOATCOUNTER_SITE` và `GOATCOUNTER_API_TOKEN` vào `secrets.env`.
   → Từ đó mọi lượt khách mở từng Web Micro-Tool / Blog SEO / Sản phẩm số của 50 agent sẽ tự đổ về SQLite mỗi 6 giờ để làm chuẩn **khai tử Bottom 50% / nhân bản Top 20%** mỗi Thứ Hai!

## Bước 3 — Nối Tài Khoản Nhận Tiền Thật Của Chính Bạn (Chọn 1 hoặc cả 2)
> **An toàn tuyệt đối**: Bạn **KHÔNG BAO GIỜ** đưa mật khẩu ngân hàng hay OTP vào hệ thống. Tiền chảy thẳng về tài khoản đứng tên bạn.

- **Thu USD quốc tế (Visa / Mastercard / PayPal → Payoneer / Ngân hàng VN)**:
  - Mở tài khoản [LemonSqueezy](https://lemonsqueezy.com) hoặc [Gumroad](https://gumroad.com) → liên kết tài khoản ngân hàng/Payoneer trực tiếp trên trang của họ.
  - Lấy API Key (chỉ cần đọc đơn hàng) và URL cửa hàng dán vào `GUMROAD_ACCESS_TOKEN` / `LEMONSQUEEZY_API_KEY`.
- **Thu VNĐ thẳng vào ngân hàng Việt Nam (VietQR nhận tiền + SePay tự đối soát)**:
  - Điền `VIETQR_BANK_ID` (vd: `VCB`, `MBBank`, `TCB`, `ACB`), `VIETQR_ACCOUNT_NO` (số tài khoản nhận tiền) và `VIETQR_ACCOUNT_NAME`. Mã QR sẽ tự hiển thị trên mọi công cụ & sản phẩm số với nội dung chuyển khoản gắn đúng mã `APEX50 AGT-XXX`.
  - Muốn tự xác nhận tiền vào 24/7 mà không cần nhập tay: đăng ký [sepay.vn](https://sepay.vn) liên kết tài khoản nhận → dán `SEPAY_API_TOKEN` vào `secrets.env`.

## Bước 4 — Bật Thu Nhỏ Giọt (Quảng Cáo + Tip Jar + Affiliate)
- **Quảng cáo duyệt ngay không cần traffic tối thiểu**: Đăng ký [a-ads.com](https://a-ads.com) → lấy `AADS_UNIT_ID` (hoặc sau này dùng `ADSENSE_CLIENT_ID` của Google AdSense).
- **Tip Jar**: Tạo trang miễn phí trên [ko-fi.com](https://ko-fi.com) hoặc [buymeacoffee.com](https://buymeacoffee.com) → dán link vào `TIP_JAR_URL`.
- **Affiliate**: Điền các link giới thiệu công cụ AI / Hosting / Crypto của bạn vào `AFFILIATE_LINKS_JSON`.

## Bước 5 — Nhận Báo Cáo Tự Động Trên Điện Thoại (Telegram Bot)
1. Nhắn `/newbot` cho `@BotFather` trên Telegram để lấy `TELEGRAM_BOT_TOKEN`.
2. Nhắn `/start` cho `@userinfobot` để lấy `TELEGRAM_OWNER_CHAT_ID` của riêng bạn.
3. (Tùy chọn) Tạo 1 Telegram Channel công khai, thêm bot làm Admin và điền `TELEGRAM_PUBLIC_CHANNEL_ID=@ten_kenh` để 50 agent tự đăng bài/tool/tín hiệu kéo traffic 24/7!

## Bước 6 — Kiểm Tra 1 Lệnh Duy Nhất
```powershell
python cli.py check-setup
python cli.py autopilot
```
Hoặc chạy nền 24/7 trực tiếp trên máy Windows của bạn:
```powershell
powershell -ExecutionPolicy Bypass -File install_24x7_windows.ps1
```
