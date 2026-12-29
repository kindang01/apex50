"""Configuration, secrets.env loader, and Phase-0 30-day self-funding milestones."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = WORKSPACE_DIR / "data"
CONFIG_DIR = WORKSPACE_DIR / "config"
DNA_SCHEMA_PATH = CONFIG_DIR / "dna_schema.json"
ARTIFACTS_DIR = WORKSPACE_DIR / "artifacts"
REPORTS_DIR = WORKSPACE_DIR / "reports"
PUBLIC_SITE_DIR = WORKSPACE_DIR / "public_site"
LOGS_DIR = WORKSPACE_DIR / "logs"
DB_PATH = DATA_DIR / "apex50.db"
CONFIG_PATH = WORKSPACE_DIR / "config.json"
SECRETS_PATH = WORKSPACE_DIR / "secrets.env"
SECRETS_EXAMPLE_PATH = WORKSPACE_DIR / "secrets.env.example"


SELF_FUNDING_MILESTONES = [
    {
        "tier": 0,
        "name": "Giai Đoạn 0 (30 Ngày): Khởi Nghiệp 0 USD — Micro-Tools, Blog SEO, Sản Phẩm Số & Thu Nhỏ Giọt",
        "required_reinvest_usd": 0.0,
        "unlocks": "Tự dựng Web bán hàng + Micro-Tools + Blog SEO deploy 24/7 miễn phí (GitHub Pages/Actions); lấy Traffic & Đơn hàng thật làm chuẩn khai tử Bottom 50%.",
    },
    {
        "tier": 1,
        "name": "Giai Đoạn 1: Tên Miền Riêng & Tăng Tốc SEO / Email Funnel",
        "required_reinvest_usd": 25.0,
        "unlocks": "Mua tên miền .com riêng trỏ về GitHub/Cloudflare Pages, nâng uy tín Google SEO & kích hoạt phễu email bán lại tự động.",
    },
    {
        "tier": 2,
        "name": "Giai Đoạn 2: VPS 24/7 & API Burst Đa Ngôn Ngữ",
        "required_reinvest_usd": 100.0,
        "unlocks": "Thuê VPS riêng + nạp quỹ API bổ trợ ngoài Google AI Pro để nhân bản Micro-Tools sang thị trường Anh / Nhật / Tây Ban Nha.",
    },
    {
        "tier": 3,
        "name": "Giai Đoạn 3: Mở Khóa Vốn Quant Trading Thật (API Trade-Only)",
        "required_reinvest_usd": 500.0,
        "unlocks": "Trích vốn từ Quỹ Tái Đầu Tư 70% cấp cho Top 5 Quant Agent sống sót > 4 tuần với Sharpe cao nhất.",
    },
    {
        "tier": 4,
        "name": "Giai Đoạn 4: Cụm 100+ Agent & Chạy Quảng Cáo Hoàn Vốn Tự Động",
        "required_reinvest_usd": 2000.0,
        "unlocks": "Mở rộng quy mô 100+ agent đa cụm và tái đầu tư quảng cáo cho các sản phẩm số/tool đạt tỷ lệ chuyển đổi cao nhất.",
    },
]


@dataclass
class SystemConfig:
    system_name: str = "APEX-50 v7 Evolutionary Autonomous Revenue System"
    population_size: int = 12
    starting_cash_usd: float = 0.0
    infrastructure_stack: str = "Google AI Pro + Antigravity + GitHub Pages/Actions 24/7 ($0 Capital)"

    # Division & Fair-Competition Phase 0 Roster (8 Real-Money Business + 4 Real-Candle Virtual Trading = 12 Active!)
    # Excess legacy agents are archived cleanly in RESEARCH_RESERVE (0 AI quota) until Phase 2 ($150+ real revenue) unlocks expansion.
    base_business_population: int = 8
    trading_sandbox_population: int = 4
    usd_per_new_agent: float = 5.0
    phase2_scale_unlock_usd: float = 150.0
    max_population_size: int = 500
    ai_agents_per_cycle: int = 2
    ai_turns_per_business_agent_weekly: int = 2

    # Phase 0 (v7 Evolution Controller + Exploration/Exploitation Anti-False-Elimination)
    phase_name: str = "PHASE_0_V7_EVOLUTION_CONTROLLER"
    phase0_duration_days: int = 30

    # Selection & Evolution Rules
    # Modes: V7_EVOLUTION_CONTROLLER | NATURAL_SELECTION_V3 | PHASE0_HARSH_TRAFFIC_SALES | HARSH_50_TOP_20 | BELOW_MEAN | FIXED_THRESHOLD
    selection_mode: str = "V7_EVOLUTION_CONTROLLER"
    cull_ratio: float = 0.25          # v7: only post-Exploration weak agents move to Reserve (never blind 60% Week-1 cull)
    elite_clone_ratio: float = 0.375  # v7: Top 3/8 Business Survivors + Top 2/4 Trading Survivors
    min_weekly_target_usd: float = 0.0
    min_weekly_traffic_target: int = 0
    mutation_sigma: float = 0.18
    archetype_mutation_prob: float = 0.12

    # v7 Anti-False-Elimination Lifecycle & Supervisor Guardrails
    exploration_days_by_model: dict[str, int] = field(
        default_factory=lambda: {
            "affiliate_content": 7,
            "digital_product": 14,
            "saas_tool": 21,
            "trading_strategy": 14,
        }
    )
    reserve_max_cycles: int = 2
    mismatch_strike_limit: int = 3
    trading_min_trades_for_eval: int = 20

    # v7 Business Fitness Score (BFS, 0-100) 6-Dimension Weights (editable from Dashboard)
    bfs_weights: dict[str, float] = field(
        default_factory=lambda: {
            "real_profit": 0.30,
            "acquisition_conversion": 0.20,
            "repeatability_scale": 0.15,
            "capital_quota_efficiency": 0.15,
            "learning_speed": 0.10,
            "strategic_diversity": 0.10,
        }
    )

    # Treasury Split Rules (70% Reinvest / 30% Owner)
    reinvest_ratio: float = 0.70
    owner_payout_ratio: float = 0.30

    # Verified Real Metric Weights (Zero random tiebreak!)
    real_revenue_weight: float = 50.0
    order_weight: float = 40.0
    traffic_weight: float = 0.35
    outbound_click_weight: float = 1.50
    paper_tiebreak_weight: float = 0.0  # Permanently 0.0 in v7: NEVER use synthetic noise to rank Business agents!

    # Schedule Metadata (Asia/Ho_Chi_Minh)
    timezone: str = "Asia/Ho_Chi_Minh"
    daily_cron: str = "0 9 * * *"
    weekly_evolution_cron: str = "0 9 * * 1"
    daemon_cycle_interval_hours: int = 6

    channel_weights: dict[str, float] = field(
        default_factory=lambda: {
            "QUANT_MOMENTUM": 1.0,
            "QUANT_MEAN_REV": 1.0,
            "DIGITAL_PRODUCT": 1.2,
            "CONTENT_AFFILIATE": 1.2,
            "MICRO_SAAS_FREELANCE": 1.3,
        }
    )
    paper_notional_per_quant_agent_usd: float = 650.0
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8787

    def validate(self) -> None:
        self.base_business_population = max(4, min(200, int(self.base_business_population)))
        self.trading_sandbox_population = max(0, min(50, int(self.trading_sandbox_population)))
        self.population_size = max(4, min(500, int(self.base_business_population + self.trading_sandbox_population)))
        self.usd_per_new_agent = max(1.0, float(self.usd_per_new_agent))
        self.phase2_scale_unlock_usd = max(50.0, float(self.phase2_scale_unlock_usd))
        self.max_population_size = max(12, min(500, int(self.max_population_size)))
        self.ai_agents_per_cycle = max(1, min(20, int(self.ai_agents_per_cycle)))
        self.ai_turns_per_business_agent_weekly = max(1, min(14, int(self.ai_turns_per_business_agent_weekly)))
        self.cull_ratio = max(0.05, min(0.80, float(self.cull_ratio)))
        self.elite_clone_ratio = max(0.05, min(0.60, float(self.elite_clone_ratio)))
        self.mutation_sigma = max(0.01, min(0.45, float(self.mutation_sigma)))
        self.min_weekly_target_usd = max(0.0, float(self.min_weekly_target_usd))
        self.min_weekly_traffic_target = max(0, int(self.min_weekly_traffic_target))
        self.phase0_duration_days = max(7, min(365, int(self.phase0_duration_days)))
        self.reserve_max_cycles = max(1, min(8, int(self.reserve_max_cycles)))
        self.mismatch_strike_limit = max(1, min(10, int(self.mismatch_strike_limit)))
        self.trading_min_trades_for_eval = max(5, min(100, int(self.trading_min_trades_for_eval)))
        self.paper_tiebreak_weight = 0.0
        reinvest = max(0.0, min(1.0, float(self.reinvest_ratio)))
        self.reinvest_ratio = round(reinvest, 4)
        self.owner_payout_ratio = round(1.0 - self.reinvest_ratio, 4)
        # Normalize BFS weights safely
        if isinstance(self.bfs_weights, dict) and self.bfs_weights:
            cleaned = {k: max(0.0, float(v)) for k, v in self.bfs_weights.items()}
            s = sum(cleaned.values())
            if s > 0:
                self.bfs_weights = {k: round(v / s, 4) for k, v in cleaned.items()}
        if self.selection_mode not in (
            "V7_EVOLUTION_CONTROLLER",
            "NATURAL_SELECTION_V3",
            "PHASE0_HARSH_TRAFFIC_SALES",
            "HARSH_50_TOP_20",
            "BELOW_MEAN",
            "FIXED_THRESHOLD",
        ):
            self.selection_mode = "V7_EVOLUTION_CONTROLLER"


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    for sub in ("digital_products", "content_affiliate", "micro_saas", "quant_signals"):
        (ARTIFACTS_DIR / sub).mkdir(parents=True, exist_ok=True)
    for sub in ("tools", "products", "downloads", "blog", "signals", "dashboard"):
        (PUBLIC_SITE_DIR / sub).mkdir(parents=True, exist_ok=True)
    # Auto-create secrets.env from template if user hasn't created it yet
    if not SECRETS_PATH.exists() and SECRETS_EXAMPLE_PATH.exists():
        SECRETS_PATH.write_text(SECRETS_EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")


def load_secrets() -> dict[str, str]:
    """
    Load unified configuration from secrets.env AND environment variables
    (GitHub Actions Secrets override local secrets.env cleanly).
    """
    ensure_directories()
    secrets: dict[str, str] = {}
    if SECRETS_PATH.exists():
        for raw_line in SECRETS_PATH.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            secrets[key] = val

    # Environment variables always take precedence (ideal for GitHub Actions 24/7)
    known_keys = [
        "MARKET_LOCALE", "SITE_BASE_URL", "SITE_TITLE", "GIT_DEPLOY_BRANCH",
        "GEMINI_API_KEY", "GEMINI_MODEL", "AI_AGENTS_PER_CYCLE",
        "GOATCOUNTER_SITE", "GOATCOUNTER_API_TOKEN", "INDEXNOW_KEY",
        "PAYPAL_ME_URL",
        "USDT_APTOS_ADDRESS", "USDT_ERC20_ADDRESS", "USDT_SOLANA_ADDRESS",
        "GUMROAD_ACCESS_TOKEN", "GUMROAD_STORE_URL",
        "LEMONSQUEEZY_API_KEY", "LEMONSQUEEZY_STORE_ID", "LEMONSQUEEZY_STORE_URL",
        "VIETQR_BANK_ID", "VIETQR_ACCOUNT_NO", "VIETQR_ACCOUNT_NAME", "SEPAY_API_TOKEN",
        "ADSENSE_CLIENT_ID", "AADS_UNIT_ID", "TIP_JAR_URL", "BUYMEACOFFEE_URL", "AFFILIATE_LINKS_JSON",
        "TELEGRAM_BOT_TOKEN", "TELEGRAM_OWNER_CHAT_ID", "TELEGRAM_PUBLIC_CHANNEL_ID",
        "DEVTO_API_KEY", "HASHNODE_TOKEN", "HASHNODE_PUBLICATION_ID", "BLUESKY_HANDLE", "BLUESKY_APP_PASSWORD",
        "BINANCE_API_KEY", "BINANCE_API_SECRET", "LIVE_TRADING_ENABLED",
    ]
    for k in known_keys:
        env_v = os.environ.get(k)
        if env_v is not None and env_v.strip() != "":
            secrets[k] = env_v.strip()
        else:
            secrets.setdefault(k, "")
    return secrets


def get_connector_readiness() -> list[dict[str, Any]]:
    """Return safe, redacted readiness status of every 24/7 external connector."""
    s = load_secrets()
    return [
        {
            "id": "public_site",
            "name": "Website Công Khai (GitHub Pages / Cloudflare)",
            "category": "DEPLOY_24X7",
            "configured": bool(s.get("SITE_BASE_URL")),
            "detail": s.get("SITE_BASE_URL") or "Chưa điền SITE_BASE_URL (đang build cục bộ vào public_site/)",
        },
        {
            "id": "goatcounter",
            "name": "Đo Traffic Thật Miễn Phí (GoatCounter)",
            "category": "TRAFFIC_PHASE0",
            "configured": bool(s.get("GOATCOUNTER_SITE") and s.get("GOATCOUNTER_API_TOKEN")),
            "detail": s.get("GOATCOUNTER_SITE") or "Chưa điền GOATCOUNTER_SITE & GOATCOUNTER_API_TOKEN",
        },
        {
            "id": "indexnow",
            "name": "IndexNow SEO Ping Tự Động (Bing/Yandex)",
            "category": "TRAFFIC_PHASE0",
            "configured": bool(s.get("SITE_BASE_URL") and s.get("INDEXNOW_KEY")),
            "detail": "Sẵn sàng ping khi có SITE_BASE_URL" if s.get("INDEXNOW_KEY") else "Chưa có INDEXNOW_KEY",
        },
        {
            "id": "antigravity_pro_brain",
            "name": "Bộ Não AI Nghiên Cứu & Tạo SP (Antigravity + Google AI Pro • 0 USD API)",
            "category": "AI_BRAIN_V3",
            "configured": True,
            "detail": "Chạy trực tiếp trên quota gói Google AI Pro mỗi 6 giờ (không cần GEMINI_API_KEY)",
        },
        {
            "id": "usdt_multichain",
            "name": "Thanh Toán USDT 3 Mạng (Aptos / ERC-20 / Solana)",
            "category": "PAYMENTS_REAL",
            "configured": bool(s.get("USDT_APTOS_ADDRESS") or s.get("USDT_ERC20_ADDRESS") or s.get("USDT_SOLANA_ADDRESS")),
            "detail": ", ".join(
                lbl for cond, lbl in (
                    (bool(s.get("USDT_APTOS_ADDRESS")), "Aptos"),
                    (bool(s.get("USDT_ERC20_ADDRESS")), "ERC-20"),
                    (bool(s.get("USDT_SOLANA_ADDRESS")), "Solana"),
                ) if cond
            ) or "Chưa điền địa chỉ ví USDT",
        },
        {
            "id": "paypal_global",
            "name": "Thanh Toán Quốc Tế Ưu Tiên (PayPal.me USD)",
            "category": "PAYMENTS_REAL",
            "configured": bool(s.get("PAYPAL_ME_URL")),
            "detail": s.get("PAYPAL_ME_URL") or "Chưa điền PAYPAL_ME_URL",
        },
        {
            "id": "gumroad",
            "name": "Thu USD Quốc Tế (Gumroad API)",
            "category": "PAYMENTS_REAL",
            "configured": bool(s.get("GUMROAD_ACCESS_TOKEN")),
            "detail": s.get("GUMROAD_STORE_URL") or ("Đã gắn Token" if s.get("GUMROAD_ACCESS_TOKEN") else "Chưa điền GUMROAD_ACCESS_TOKEN"),
        },
        {
            "id": "lemonsqueezy",
            "name": "Thu USD Quốc Tế (LemonSqueezy API)",
            "category": "PAYMENTS_REAL",
            "configured": bool(s.get("LEMONSQUEEZY_API_KEY") and s.get("LEMONSQUEEZY_STORE_ID")),
            "detail": s.get("LEMONSQUEEZY_STORE_URL") or ("Đã gắn API Key" if s.get("LEMONSQUEEZY_API_KEY") else "Chưa điền LEMONSQUEEZY_API_KEY"),
        },
        {
            "id": "vietqr_sepay",
            "name": "Thu VNĐ Tự Động (VietQR Nhận Tiền + SePay)",
            "category": "PAYMENTS_REAL",
            "configured": bool(s.get("VIETQR_BANK_ID") and s.get("VIETQR_ACCOUNT_NO")),
            "detail": (
                f"{s.get('VIETQR_BANK_ID')} • ***{s.get('VIETQR_ACCOUNT_NO')[-4:]}"
                + (" (+ SePay Auto-Sync)" if s.get("SEPAY_API_TOKEN") else " (chỉ hiện mã QR, chưa có SePay token)")
            ) if (s.get("VIETQR_BANK_ID") and s.get("VIETQR_ACCOUNT_NO")) else "Chưa điền VIETQR_BANK_ID & VIETQR_ACCOUNT_NO",
        },
        {
            "id": "trickle_ads_aff",
            "name": "Thu Nhỏ Giọt (PayPal Tip / Ko-fi / BuyMeACoffee / Ads / Affiliate)",
            "category": "TRICKLE_MONETIZATION",
            "configured": bool(s.get("ADSENSE_CLIENT_ID") or s.get("AADS_UNIT_ID") or s.get("TIP_JAR_URL") or s.get("BUYMEACOFFEE_URL")),
            "detail": ", ".join(
                label for cond, label in (
                    (bool(s.get("ADSENSE_CLIENT_ID")), "AdSense"),
                    (bool(s.get("AADS_UNIT_ID")), "A-Ads"),
                    (bool(s.get("TIP_JAR_URL")), "Ko-fi"),
                    (bool(s.get("BUYMEACOFFEE_URL")), "BuyMeACoffee"),
                ) if cond
            ) or "Chưa điền mã quảng cáo / Tip Jar (đã chừa sẵn slot trên toàn bộ web)",
        },
        {
            "id": "telegram_owner",
            "name": "Báo Cáo Tự Động Về Telegram Chủ Nhân",
            "category": "REPORTING_24X7",
            "configured": bool(s.get("TELEGRAM_BOT_TOKEN") and s.get("TELEGRAM_OWNER_CHAT_ID")),
            "detail": "Đang bật báo cáo điện thoại" if (s.get("TELEGRAM_BOT_TOKEN") and s.get("TELEGRAM_OWNER_CHAT_ID")) else "Chưa điền TELEGRAM_BOT_TOKEN & TELEGRAM_OWNER_CHAT_ID",
        },
        {
            "id": "dist_channels",
            "name": "Tự Động Quảng Bá Đa Kênh (Dev.to / Hashnode / Bluesky / Telegram Channel)",
            "category": "TRAFFIC_PHASE0",
            "configured": bool(s.get("TELEGRAM_PUBLIC_CHANNEL_ID") or s.get("DEVTO_API_KEY") or s.get("HASHNODE_TOKEN") or s.get("BLUESKY_HANDLE")),
            "detail": ", ".join(
                label for cond, label in (
                    (bool(s.get("TELEGRAM_PUBLIC_CHANNEL_ID")), f"Telegram {s.get('TELEGRAM_PUBLIC_CHANNEL_ID')}"),
                    (bool(s.get("DEVTO_API_KEY")), "Dev.to"),
                    (bool(s.get("HASHNODE_TOKEN")), "Hashnode"),
                    (bool(s.get("BLUESKY_HANDLE")), "Bluesky"),
                ) if cond
            ) or "Chưa điền kênh phân phối tự động (Dev.to / Hashnode / Bluesky đều 100% miễn phí)",
        },
    ]


def load_config() -> SystemConfig:
    ensure_directories()
    if not CONFIG_PATH.exists():
        cfg = SystemConfig()
        save_config(cfg)
        return cfg
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    valid_fields = SystemConfig.__dataclass_fields__.keys()
    filtered = {k: v for k, v in raw.items() if k in valid_fields}
    cfg = SystemConfig(**filtered)
    cfg.validate()
    return cfg


def save_config(cfg: SystemConfig) -> None:
    ensure_directories()
    cfg.validate()
    CONFIG_PATH.write_text(
        json.dumps(asdict(cfg), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def update_config(updates: dict[str, Any]) -> SystemConfig:
    cfg = load_config()
    data = asdict(cfg)
    for key, val in updates.items():
        if key in data:
            if key == "channel_weights" and isinstance(val, dict):
                merged = dict(data["channel_weights"])
                for ck, cv in val.items():
                    if ck in merged:
                        merged[ck] = max(0.0, min(3.0, float(cv)))
                data[key] = merged
            elif key == "bfs_weights" and isinstance(val, dict):
                merged = dict(data["bfs_weights"])
                for bk, bv in val.items():
                    if bk in merged:
                        merged[bk] = max(0.0, min(1.0, float(bv)))
                data[key] = merged
            elif key == "exploration_days_by_model" and isinstance(val, dict):
                merged = dict(data["exploration_days_by_model"])
                for mk, mv in val.items():
                    if mk in merged:
                        merged[mk] = max(3, min(45, int(mv)))
                data[key] = merged
            else:
                data[key] = val
    new_cfg = SystemConfig(**data)
    new_cfg.validate()
    save_config(new_cfg)
    return new_cfg
