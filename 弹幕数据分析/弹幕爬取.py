import requests, zlib, time
from bs4 import BeautifulSoup
import pandas as pd

# ================= 配置区 =================
# 已经帮你填好了刚才抓到的《生命树》的 AID
AID = "7467061064159901"
MAX_EPISODE = 2
MAX_SEGMENT = 15


# =========================================

def get_tvid_list(aid, max_ep):
    print(f"正在获取专辑 {aid} 的剧集列表...")
    tv_ids = []
    for page in range(1, max_ep + 1):
        url = f"https://pcw-api.iqiyi.com/albums/album/avlistinfo?aid={aid}&page={page}&size=30"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}).json()
        epsodes = res.get("data", {}).get("epsodelist", [])
        if not epsodes:
            break
        for ep in epsodes:
            tv_ids.append(str(ep["tvId"]))

        print(f"  第 {page} 页获取到 {len(epsodes)} 集")
        if len(epsodes) < 30:
            break  # 最后一页了
        time.sleep(0.5)
    print(f"共获取到 {len(tv_ids)} 集\n")
    return tv_ids


def fetch_danmaku(tvid):
    all_items = []
    for i in range(1, MAX_SEGMENT + 1):
        url = f"https://cmts.iqiyi.com/bullet/{tvid[-4:-2]}/{tvid[-2:]}/{tvid}_300_{i}.z"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if res.status_code != 200:
            break
        try:
            xml_text = zlib.decompress(bytearray(res.content)).decode("utf-8")
        except zlib.error:
            try:
                xml_text = zlib.decompress(bytearray(res.content), 15 + 32).decode("utf-8")
            except:
                break

        soup = BeautifulSoup(xml_text, "xml")
        for entry in soup.find_all("entry"):
            all_items.append({
                "tvid": tvid,
                "uid": entry.find("uid").text if entry.find("uid") else "",
                "content": entry.find("content").text if entry.find("content") else "",
                "likeCount": entry.find("likeCount").text if entry.find("likeCount") else "0",
            })
        time.sleep(0.2)  # 友好延迟，防止被封
    return all_items


def main():
    tvid_list = get_tvid_list(AID, MAX_EPISODE)
    if not tvid_list:
        print("❌ 未获取到tvid，可能是接口变了或AID不对，请检查。")
        return

    all_danmaku = []
    for idx, tvid in enumerate(tvid_list, 1):
        print(f"[{idx}/{len(tvid_list)}] 正在爬取 tvid: {tvid} ...")
        items = fetch_danmaku(tvid)
        print(f"   -> 抓到 {len(items)} 条弹幕")
        all_danmaku.extend(items)

    if all_danmaku:
        df = pd.DataFrame(all_danmaku)
        output_file = f"danmaku_album_{AID}.csv"
        df.to_csv(output_file, index=False, encoding="utf-8-sig")

        print("\n" + "=" * 40)
        print(f"🎉 爬取完成！共获取 {len(all_danmaku)} 条弹幕。")
        print(f"📁 文件已保存为：{output_file}")
    else:
        print("\n⚠️ 爬取结束，但没有抓到任何弹幕，可能是接口限制或该剧无弹幕。")


if __name__ == "__main__":
    main()
