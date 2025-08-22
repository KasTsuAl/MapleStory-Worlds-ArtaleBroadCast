from scapy.all import AsyncSniffer, TCP,conf
from DiscordBot import bot, send_to_discord, DISCORD_TOKEN
import asyncio
from IfaceConfig import get_iface

def parse_fields_from_bytes(data: bytes) -> dict:
    """
    高穩定性二進位解析器。
    它從一個可靠的標記開始，逐字節掃描，尋找符合 [長度][名稱][類型][長度][值] 結構的區塊。
    """
    results = {}
    
    # 1. 找到可靠的起始標記 "MegaphoneData"。這是我們解析的起點。
    #    如果連這個標記都沒有，那肯定不是我們要的封包。
    start_anchor = data.find(b"MegaphoneData")
    if start_anchor == -1:
        return {}

    # 2. 從標記之前一點的位置開始掃描，確保能完整讀取到 "MegaphoneData" 這個欄位本身。
    #    這樣解析器就能自動同步到正確的欄位邊界。
    i = start_anchor - 4 # `start_anchor` 是欄位名的位置，前面還有4個bytes的長度資訊
    if i < 0: i = 0
    
    data_len = len(data)

    while i + 10 < data_len: # 確保至少有讀取一個欄位標頭的空間
        try:
            # 讀取欄位名稱長度
            name_len = int.from_bytes(data[i:i+4], "little")
            
            # 健全性檢查：名稱長度應該在一個合理的範圍內
            if not (0 < name_len < 32):
                i += 1
                continue

            # 讀取欄位名稱
            name_start = i + 4
            name_end = name_start + name_len
            if name_end > data_len:
                i += 1
                continue
            name = data[name_start:name_end].decode("ascii")

            # 讀取值的長度 (跳過2 bytes的類型標籤)
            val_len_start = name_end + 2
            val_len_end = val_len_start + 4
            if val_len_end > data_len:
                i += 1
                continue
            val_len = int.from_bytes(data[val_len_start:val_len_end], "little")

            # 健全性檢查：值的長度也不應過大
            if not (0 <= val_len < 2048):
                 i += 1
                 continue

            # 讀取值
            val_start = val_len_end
            val_end = val_start + val_len
            if val_end > data_len:
                i += 1
                continue
            
            value_bytes = data[val_start:val_end]

            # 如果是我們關心的欄位，解碼並儲存
            if name in ["ProfileCode", "Type", "Text", "Nickname", "UserId"]:
                # 使用 utf-8 解碼，並只移除結尾的空字元
                results[name] = value_bytes.decode("utf-8", "replace").rstrip('\x00')
            
            # 成功解析一個欄位後，將指針 `i` 直接跳到下一個欄位的開頭
            i = val_end

        except (UnicodeDecodeError, IndexError):
            # 如果在當前位置解析失敗，就只前進一個字節，然後重試
            i += 1
        except Exception:
            # 捕獲其他潛在錯誤，同樣前進一個字節
            i += 1

    return results


def extract_channel_from_bytes(data):
    # 這個函式非常穩定，保持原樣
    for k in range(len(data) - 6):
        if data[k] == 0x02 and data[k+5] == 0x04:
            val = int.from_bytes(data[k+1:k+5], "little")
            if 1 <= val <= 9999:
                return f"CH{val}"
    return None

def packet_callback(pkt, bot_instance):
    if pkt.haslayer(TCP) and pkt[TCP].payload:
        raw_payload = bytes(pkt[TCP].payload)
        
        # 使用全新的、高穩定性的解析函式
        data_fields = parse_fields_from_bytes(raw_payload)

        # 只有在成功解析出內容時才繼續
        if data_fields and "Nickname" in data_fields:
            profile = data_fields.get("ProfileCode", "")
            text = data_fields.get("Text", "")
            nickname = data_fields.get("Nickname", "")
            
            channel = extract_channel_from_bytes(raw_payload)

            # 清理 Nickname (移除 # 和之後的內容)
            if nickname:
                nickname = nickname.split('#')[0].strip()

            # 清理 Text
            if text:
                text = text.strip()

            # 增加一個過濾條件：如果 nickname 和 text 都為空，則可能是不需要的封包
            if not nickname and not text:
                return

            msg = "## 📡"+channel+"\n💬"+text+"\n👤"+nickname+"#"+profile+"\n\n"
            send_to_discord(bot_instance, msg)

async def main():
    bot.message_queue = asyncio.Queue()

    iface = get_iface(default=None)
    if iface is None:
        # 你也可以選擇 raise 或提示再去 GUI 選一次
        iface = conf.iface
        print(f"⚠️ 未找到 iface.json，使用 Scapy 預設介面：{iface}")
    
    print("📡 開始偵測封包...")
    # 注意：請確保您的 iface (網路介面) 是正確的
    sniffer = AsyncSniffer(
        iface=iface,
        filter="tcp port 32800",
        prn=lambda pkt: packet_callback(pkt, bot),
        store=False
    )
    sniffer.start()

    try:
        await bot.start(DISCORD_TOKEN)
    finally:
        sniffer.stop()
        print("Sniffer 已停止。")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("程式被使用者中斷。")

