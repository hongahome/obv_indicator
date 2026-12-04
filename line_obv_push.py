from datetime import datetime
import json
import os
from zoneinfo import ZoneInfo
import urllib.request
from swing_diag_engine import diagnose_stock

LINE_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")

# 持股與觀察名單（可隨時增減）
WATCHLIST = [
    ("1303", "南亞"),
    ("3105", "穩懋"),
    ("8046", "南電"),
    ("2368", "金像電"),
    ("4989", "榮科"),
    ("2313", "華通"),
]


def push_line_message(text: str):
  if not LINE_TOKEN:
    raise RuntimeError("找不到 LINE_CHANNEL_ACCESS_TOKEN")

  url = "https://api.line.me/v2/bot/message/broadcast"
  headers = {
      "Content-Type": "application/json",
      "Authorization": f"Bearer {LINE_TOKEN}",
  }
  payload = {"messages": [{"type": "text", "text": text}]}
  req = urllib.request.Request(
      url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
  )
  with urllib.request.urlopen(req, timeout=15) as resp:
    print(f"✅ OBV 雙週期籌碼戰報群發成功！HTTP {resp.status}")


def build_report() -> str:
  today_str = datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y/%m/%d")
  lines = [f"📊 盤後 OBV × 雙週期籌碼戰報 ({today_str})", "=" * 24]

  for code, name in WATCHLIST:
    res = diagnose_stock(code)
    if "error" in res:
      lines.append(f"【{code} {name}】❌ {res['error']}")
      lines.append("-" * 24)
      continue

    # 取得雙週期法人淨額來判定短線與波段籌碼集中度結語
    f_5d = res.get("foreign_5d", 0)
    t_5d = res.get("trust_5d", 0)
    f_20d = res.get("foreign_20d", 0)
    t_20d = res.get("trust_20d", 0)

    inst_5d_net = f_5d + t_5d
    inst_20d_net = f_20d + t_20d

    # 對應評分卡的雙週期結語文字
    if inst_5d_net > 500:
      short_chip = "🔥 5日短線強勢鎖碼 (法人連買)"
    elif inst_5d_net < -300:
      short_chip = "⚠️ 5日短線籌碼鬆動"
    else:
      short_chip = "⚪ 5日短線中性沉澱"

    if inst_20d_net > 1500:
      trend_chip = "📈 20日波段大戶築底 (籌碼集中)"
    elif inst_20d_net < -1000:
      trend_chip = "📉 20日波段籌碼流出"
    else:
      trend_chip = "⚪ 20日波段觀望中"

    lines.append(f"【{code} {name}】收 {res['close']} ({res['date']})")
    lines.append(f"👉 {res['verdict']}")
    lines.append(f"• OBV：{res['obv_relation']}｜{res['hist_status']}")
    lines.append(f"• 極值：{res['z_status']}")
    lines.append(f"• 💰 雙週期籌碼集中度：")
    lines.append(f"  {short_chip}")
    lines.append(f"  {trend_chip}")
    lines.append(
        f"  (5日淨額: {inst_5d_net:+.0f}張 ｜ 20日淨額: {inst_20d_net:+.0f}張)"
    )
    lines.append("-" * 24)

  return "\n".join(lines)


if __name__ == "__main__":
  report = build_report()
  print(report)
  push_line_message(report)
