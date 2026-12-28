"""
APEX-50 Local 24/7 Always-On Daemon.
Runs BOTH:
  1) Dashboard Web Server + Live Public Site Preview at http://127.0.0.1:8787
  2) Background 24/7 Autopilot Loop (every 6 hours) + Automatic Monday 09:00 VN Harsh Evolution
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timedelta, timezone

from engine.config import LOGS_DIR, ensure_directories, load_config
from engine.connectors import run_autopilot_cycle, send_owner_telegram_report
from engine.db import init_db
from engine.evolution import run_weekly_evolution
from web.server import run_server

VN_TZ = timezone(timedelta(hours=7))


def _setup_logging() -> logging.Logger:
    ensure_directories()
    logger = logging.getLogger("apex50.daemon")
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(LOGS_DIR / "daemon_24x7.log", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def _autopilot_loop(logger: logging.Logger) -> None:
    last_cycle_ts = 0.0
    last_evolve_iso_week: tuple[int, int] | None = None

    while True:
        try:
            cfg = load_config()
            now_vn = datetime.now(VN_TZ)
            interval_sec = max(1, int(cfg.daemon_cycle_interval_hours)) * 3600

            # 1. Run 6-hour autopilot sync + build + publish cycle
            if time.time() - last_cycle_ts >= interval_sec:
                logger.info("Bắt đầu chu kỳ Autopilot 24/7...")
                res = run_autopilot_cycle(prefer_live_market=True, send_report=True)
                last_cycle_ts = time.time()
                logger.info(
                    "Hoàn tất chu kỳ Autopilot: %s trang live, %s",
                    (res.get("site") or {}).get("total_urls", 0),
                    (res.get("daily") or {}).get("market_source", ""),
                )

            # 2. Every Monday >= 09:00 Vietnam time -> run Harsh Weekly Evolution once per ISO week
            iso_wk = (now_vn.isocalendar().year, now_vn.isocalendar().week)
            if now_vn.weekday() == 0 and now_vn.hour >= 9 and last_evolve_iso_week != iso_wk:
                logger.info("Kích hoạt phiên Tiến Hóa Khắc Nghiệt Thứ Hai 09:00 VN...")
                ev = run_weekly_evolution(auto_run_daily_if_empty=True, rebuild_site=True)
                send_owner_telegram_report(kind="weekly")
                last_evolve_iso_week = iso_wk
                logger.info(
                    "Đã chốt Tuần %s: Khai tử %s, Sản sinh %s, Thắng %s",
                    ev["week_number"], ev["killed_count"], ev["spawned_count"], ev["winning_archetype"],
                )
        except Exception as exc:
            logger.exception("Lỗi trong vòng lặp daemon 24/7 (tự phục hồi ở nhịp sau): %s", exc)

        time.sleep(60)


def main() -> None:
    init_db()
    cfg = load_config()
    logger = _setup_logging()
    logger.info("Khởi động APEX-50 24/7 Daemon (Dashboard http://%s:%s)", cfg.dashboard_host, cfg.dashboard_port)

    worker = threading.Thread(target=_autopilot_loop, args=(logger,), daemon=True)
    worker.start()

    run_server(host=cfg.dashboard_host, port=cfg.dashboard_port)


if __name__ == "__main__":
    main()
