# Hanime18 映匣 Python 源 v1.0.0（Dialen，2026-12-22）
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
import re
from html import unescape
from urllib.parse import quote
from urllib.parse import unquote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
SYNOPSIS_GROUP = "🦋 蝴蝶影视官方交流群：@tvshare23"
DIVIDER_THIN = "────────────────────"
DIVIDER_THICK = "━━━━━━━━━━━━━━"
MARKER = "〔影片简介〕"
LINE_NAME = "🦋 蝴蝶专线"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)
MIRRORS = [
    "https://www.hanime101.com",
    "https://hanime1.me",
    "https://www.hanime1.me",
    "https://hanime1.com",
]
GENRES = [
    ["裏番", "里番"],
    ["泡麵番", "泡面番"],
    ["Motion Anime", "Motion Anime"],
    ["3DCG", "3DCG"],
    ["2.5D", "2.5D"],
    ["2D動畫", "2D动画"],
    ["AI生成", "AI生成"],
    ["MMD", "MMD"],
    ["Cosplay", "Cosplay"],
    ["新番預告", "新番预告"],
]
SORT_OPTS = [
    ["最新上市", "最新上市"],
    ["最新上傳", "最新上传"],
    ["本日排行", "本日排行"],
    ["本週排行", "本周排行"],
    ["本月排行", "本月排行"],
    ["觀看次數", "观看次数"],
    ["讚好比例", "点赞比例"],
    ["時長最長", "时长最长"],
    ["他們在看", "他们在看"],
]
DATE_OPTS = [
    ["過去 24 小時", "过去 24 小时"],
    ["過去 2 天", "过去 2 天"],
    ["過去 1 週", "过去 1 周"],
    ["過去 1 個月", "过去 1 个月"],
    ["過去 3 個月", "过去 3 个月"],
    ["過去 1 年", "过去 1 年"],
]
DURATION_OPTS = [
    ["1 分鐘 +", "1 分钟 +"],
    ["5 分鐘 +", "5 分钟 +"],
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
    ["10 分鐘 +", "10 分钟 +"],
    ["20 分鐘 +", "20 分钟 +"],
    ["30 分鐘 +", "30 分钟 +"],
    ["60 分鐘 +", "60 分钟 +"],
    ["0 - 10 分鐘", "0 - 10 分钟"],
    ["0 - 20 分鐘", "0 - 20 分钟"],
]
TAGS = [
    ["無碼", "无码"],
    ["AI解碼", "AI解码"],
    ["中文字幕", "中文字幕"],
    ["中文配音", "中文配音"],
    ["同人作品", "同人作品"],
    ["斷面圖", "断面图"],
    ["ASMR", "ASMR"],
    ["4K", "4K"],
    ["60FPS", "60FPS"],
    ["近親", "近亲"],
    ["姐", "姐"],
    ["妹", "妹"],
    ["母", "母"],
    ["女兒", "女儿"],
    ["師生", "师生"],
    ["情侶", "情侣"],
    ["青梅竹馬", "青梅竹马"],
    ["同事", "同事"],
    ["JK", "JK"],
    ["處女", "处女"],
    ["御姐", "御姐"],
    ["熟女", "熟女"],
    ["人妻", "人妻"],
    ["女教師", "女教师"],
    ["男教師", "男教师"],
    ["女醫生", "女医生"],
    ["女病人", "女病人"],
    ["護士", "护士"],
    ["OL", "OL"],
    ["女警", "女警"],
    ["大小姐", "大小姐"],
    ["偶像", "偶像"],
    ["女僕", "女仆"],
    ["巫女", "巫女"],
    ["魔女", "魔女"],
    ["修女", "修女"],
    ["風俗娘", "风俗娘"],
    ["公主", "公主"],
    ["女忍者", "女忍者"],
    ["女戰士", "女战士"],
    ["女騎士", "女骑士"],
    ["魔法少女", "魔法少女"],
    ["異種族", "异种族"],
    ["天使", "天使"],
    ["妖精", "妖精"],
    ["魔物娘", "魔物娘"],
    ["魅魔", "魅魔"],
    ["吸血鬼", "吸血鬼"],
    ["女鬼", "女鬼"],
    ["獸娘", "兽娘"],
    ["福瑞", "福瑞"],
    ["乳牛", "乳牛"],
    ["機械娘", "机械娘"],
    ["碧池", "碧池"],
    ["痴女", "痴女"],
    ["雌小鬼", "雌小鬼"],
    ["不良少女", "不良少女"],
    ["傲嬌", "傲娇"],
    ["病嬌", "病娇"],
    ["無口", "无口"],
    ["無表情", "无表情"],
    ["眼神死", "眼神死"],
    ["正太", "正太"],
    ["偽娘", "伪娘"],
    ["扶他", "扶他"],
    ["短髮", "短发"],
    ["馬尾", "马尾"],
    ["雙馬尾", "双马尾"],
    ["丸子頭", "丸子头"],
    ["巨乳", "巨乳"],
    ["大屁股", "大屁股"],
    ["貧乳", "贫乳"],
    ["乳環", "乳环"],
    ["舌環", "舌环"],
    ["黑皮膚", "黑皮肤"],
    ["曬痕", "晒痕"],
    ["眼鏡娘", "眼镜娘"],
    ["獸耳", "兽耳"],
    ["尖耳朵", "尖耳朵"],
    ["異色瞳", "异色瞳"],
    ["美人痣", "美人痣"],
    ["肌肉女", "肌肉女"],
    ["白虎", "白虎"],
    ["陰毛", "阴毛"],
    ["腋毛", "腋毛"],
    ["大屌", "大屌"],
    ["黑屌", "黑屌"],
    ["著衣", "着衣"],
    ["水手服", "水手服"],
    ["體操服", "体操服"],
    ["泳裝", "泳装"],
    ["比基尼", "比基尼"],
    ["死庫水", "死库水"],
    ["和服", "和服"],
    ["兔女郎", "兔女郎"],
    ["圍裙", "围裙"],
    ["啦啦隊", "啦啦队"],
    ["絲襪", "丝袜"],
    ["吊襪帶", "吊袜带"],
    ["熱褲", "热裤"],
    ["迷你裙", "迷你裙"],
    ["性感內衣", "性感内衣"],
    ["緊身衣", "紧身衣"],
    ["丁字褲", "丁字裤"],
    ["高跟鞋", "高跟鞋"],
    ["睡衣", "睡衣"],
    ["婚紗", "婚纱"],
    ["旗袍", "旗袍"],
    ["古裝", "古装"],
    ["哥德", "哥德"],
    ["口罩", "口罩"],
    ["刺青", "刺青"],
    ["淫紋", "淫纹"],
    ["身體寫字", "身体写字"],
    ["校園", "校园"],
    ["教室", "教室"],
    ["圖書館", "图书馆"],
    ["保健室", "保健室"],
    ["體育倉庫", "体育仓库"],
    ["游泳池", "游泳池"],
    ["愛情賓館", "爱情宾馆"],
    ["醫院", "医院"],
    ["辦公室", "办公室"],
    ["浴室", "浴室"],
    ["窗邊", "窗边"],
    ["公共廁所", "公共厕所"],
    ["公眾場合", "公众场合"],
    ["戶外野戰", "户外野战"],
    ["電車", "电车"],
    ["車震", "车震"],
    ["遊艇", "游艇"],
    ["露營帳篷", "露营帐篷"],
    ["電影院", "电影院"],
    ["健身房", "健身房"],
    ["沙灘", "沙滩"],
    ["溫泉", "温泉"],
    ["夜店", "夜店"],
    ["監獄", "监狱"],
    ["教堂", "教堂"],
    ["純愛", "纯爱"],
    ["戀愛喜劇", "恋爱喜剧"],
    ["後宮", "后宫"],
    ["十指緊扣", "十指紧扣"],
    ["剪刀手", "剪刀手"],
    ["開大車", "开大车"],
    ["NTR", "NTR"],
    ["精神控制", "精神控制"],
    ["藥物", "药物"],
    ["痴漢", "痴汉"],
    ["阿嘿顏", "阿嘿颜"],
    ["哭泣", "哭泣"],
    ["精神崩潰", "精神崩溃"],
    ["獵奇", "猎奇"],
    ["BDSM", "BDSM"],
    ["綑綁", "捆绑"],
    ["眼罩", "眼罩"],
    ["項圈", "项圈"],
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
    ["調教", "调教"],
    ["異物插入", "异物插入"],
    ["尋歡洞", "寻欢洞"],
    ["肉便器", "肉便器"],
    ["性奴隸", "性奴隶"],
    ["胃凸", "胃凸"],
    ["強制", "强制"],
    ["輪姦", "轮奸"],
    ["凌辱", "凌辱"],
    ["監禁", "监禁"],
    ["性暴力", "性暴力"],
    ["逆強制", "逆强制"],
    ["女王樣", "女王样"],
    ["榨精", "榨精"],
    ["母女丼", "母女丼"],
    ["姐妹丼", "姐妹丼"],
    ["出軌", "出轨"],
    ["醉酒", "醉酒"],
    ["攝影", "摄影"],
    ["睡眠姦", "睡眠奸"],
    ["機械姦", "机械奸"],
    ["蟲姦", "虫奸"],
    ["性轉換", "性转换"],
    ["百合", "百合"],
    ["耽美", "耽美"],
    ["時間停止", "时间停止"],
    ["異世界", "异世界"],
    ["怪獸", "怪兽"],
    ["哥布林", "哥布林"],
    ["世界末日", "世界末日"],
    ["手交", "手交"],
    ["看護手交", "看護手交"],
    ["指交", "指交"],
    ["玩乳頭", "玩乳头"],
    ["吸乳頭", "吸乳頭"],
    ["乳交", "乳交"],
    ["乳頭交", "乳头交"],
    ["肛交", "肛交"],
    ["雙洞齊下", "双洞齐下"],
    ["腳交", "脚交"],
    ["素股", "素股"],
    ["拳交", "拳交"],
    ["3P", "3P"],
    ["群交", "群交"],
    ["口交", "口交"],
    ["跪舔", "跪舔"],
    ["深喉嚨", "深喉咙"],
    ["口爆", "口爆"],
    ["吞精", "吞精"],
    ["舔蛋蛋", "舔蛋蛋"],
    ["舔穴", "舔穴"],
    ["69", "69"],
    ["自慰", "自慰"],
    ["腋交", "腋交"],
    ["舔腋下", "舔腋下"],
    ["髮交", "发交"],
    ["舔耳朵", "舔耳朵"],
    ["舔腳", "舔脚"],
    ["內射", "内射"],
    ["外射", "外射"],
    ["顏射", "颜射"],
    ["潮吹", "潮吹"],
    ["懷孕", "怀孕"],
    ["噴奶", "喷奶"],
    ["放尿", "放尿"],
    ["排便", "排便"],
    ["騎乘位", "骑乘位"],
    ["背後位", "背后位"],
    ["側面位", "侧面位"],
    ["顏面騎乘", "颜面骑乘"],
    ["火車便當", "火车便当"],
    ["一字馬", "一字马"],
    ["性玩具", "性玩具"],
    ["飛機杯", "飞机杯"],
    ["跳蛋", "跳蛋"],
    ["毒龍鑽", "毒龙钻"],
    ["觸手", "触手"],
    ["獸交", "兽交"],
    ["頸手枷", "颈手枷"],
    ["扯頭髮", "扯头发"],
    ["掐脖子", "掐脖子"],
    ["壓頭", "壓頭"],
    ["打屁股", "打屁股"],
    ["臀浪", "臀浪"],
    ["肉棒打臉", "肉棒打脸"],
    ["陰道外翻", "阴道外翻"],
    ["男乳首責", "男乳首责"],
    ["接吻", "接吻"],
    ["舌吻", "舌吻"],
    ["POV", "POV"],
]


def _txt(v):
    return "" if v is None else str(v)


def _clean(s):
    s = re.sub(r"<[^>]+>", "", _txt(s))
    return unescape(s).replace("\xa0", " ").strip()


def _ep_num(title):
    t = _txt(title)
    m = re.search(r"第\s*(\d+)\s*[集話话]", t)
    if m:
        return int(m.group(1))
    m = re.search(r"[＃#]\s*(\d+)", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d+)\s*$", t)
    if m:
        return int(m.group(1))
    return 99999


class Spider(BaseSpider):
    def __init__(self):
        self.host = ""
        self._entered = {}

    def init(self, extend=""):
        pass

    def getName(self):
        return "Hanime18"

    def isVideoFormat(self, url):
        return ".mp4" in _txt(url) or ".m3u8" in _txt(url)

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _headers(self, host):
        return {
            "User-Agent": UA,
            "Referer": host + "/enter",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    def _req_text(self, url, host):
        resp = self.net.req(
            url,
            {
                "method": "GET",
                "headers": self._headers(host),
                "timeout": 20000,
            },
        )
        status = int(resp.get("code") or resp.get("status") or 0) if isinstance(resp, dict) else 0
        content = resp.get("content") if isinstance(resp, dict) else ""
        if isinstance(content, bytes):
            content = content.decode("utf-8", "ignore")
        return status, _txt(content)

    def _fetch(self, path):
        hosts = []
        if self.host:
            hosts.append(self.host)
        for h in MIRRORS:
            if h not in hosts:
                hosts.append(h)
        last = ""
        for host in hosts:
            try:
                if host not in self._entered:
                    self._req_text(host + "/enter", host)
                    self._entered[host] = 1
                status, text = self._req_text(host + path, host)
                if status == 200 and len(text) > 5000:
                    self.host = host
                    return host, text
                last = "%s HTTP %s" % (host, status)
            except Exception as e:
                last = "%s %s" % (host, e)
        raise Exception("Hanime 全部镜像不可达（%s），请开代理后重试" % last)

    def _parse_cards(self, html_text, host):
        out = []
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        seen = {}
        pattern = r"<a[^>]*href=[\"'](?:https?://[^/]+)?(/watch\?v=\d+)[\"'][^>]*>([\s\S]*?)</a>"
        for m in re.finditer(pattern, html_text, re.I):
            vm = re.search(r"v=(\d+)", m.group(1))
            if not vm:
                continue
            vid = vm.group(1)
            if vid in seen:
                continue
            inner = m.group(2)
            title = ""
            tm = re.search(r"(?:title|alt)=[\"']([^\"']+)[\"']", inner)
            if tm:
                title = _clean(tm.group(1))
            if not title:
                dm = re.search(
                    r"<div[^>]*class=[\"'][^\"']*(?:title|caption|text)[^\"']*[\"'][^>]*>([\s\S]*?)</div>",
                    inner,
                    re.I,
                )
                if dm:
                    title = _clean(dm.group(1))
            if not title:
                continue
            seen[vid] = 1
            im = re.search(r"(?:data-src|src)=[\"']([^\"']+)[\"']", inner, re.I)
            pic = im.group(1).strip() if im else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            elif pic.startswith("/"):
                pic = host + pic
            dum = re.search(
                r"<div[^>]*class=[\"'][^\"']*duration[^\"']*[\"'][^>]*>([\s\S]*?)</div>",
                inner,
                re.I,
            )
            dur = _clean(dum.group(1)) if dum else ""
            out.append(
                {
                    "vid": vid,
                    "title": title,
                    "pic": pic,
                    "dur": dur,
                }
            )
        return out

    def _card(self, c):
        remarks = "🦋 蝴蝶影视"
        if c["dur"]:
            remarks = remarks + " | " + c["dur"]
        return {
            "vod_id": c["vid"],
            "vod_name": c["title"],
            "vod_pic": c["pic"],
            "vod_remarks": remarks,
        }

    def _filters(self):
        def group(key, name, opts):
            values = [
                {
                    "n": "全部",
                    "v": "",
                }
            ]
            for v, n in opts:
                values.append(
                    {
                        "n": n,
                        "v": v,
                    }
                )
            return {
                "key": key,
                "name": name,
                "value": values,
            }

        return [
            group("sort", "排序", SORT_OPTS),
            group("date", "发布日期", DATE_OPTS),
            group("duration", "时长", DURATION_OPTS),
            group("tag", "标签", TAGS),
            {
                "key": "broad",
                "name": "广泛配对",
                "value": [
                    {
                        "n": "关闭",
                        "v": "",
                    },
                    {
                        "n": "开启",
                        "v": "on",
                    },
                ],
            },
        ]

    def homeContent(self, filter):
        classes = []
        filters = {}
        for gid, name in GENRES:
            classes.append(
                {
                    "type_id": gid,
                    "type_name": name,
                }
            )
            filters[gid] = self._filters()
        return {
            "class": classes,
            "filters": filters,
        }

    def homeVideoContent(self):
        host, text = self._fetch(
            "/search?genre=" + quote("裏番") + "&page=1"
        )
        cards = self._parse_cards(text, host)
        return {
            "list": [self._card(c) for c in cards[:30]],
        }

    def _list_result(self, path, page):
        host, text = self._fetch(path)
        cards = self._parse_cards(text, host)
        items = [self._card(c) for c in cards]
        pages = [int(p) for p in re.findall(r"[?&]page=(\d+)", text)]
        pagecount = max(pages) if pages else page
        if pagecount < page:
            pagecount = page
        if len(items) >= 24 and pagecount <= page:
            pagecount = page + 1
        return {
            "page": page,
            "pagecount": pagecount,
            "limit": len(items) if items else 24,
            "total": pagecount * 24,
            "list": items,
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = int(pg) if _txt(pg).isdigit() else 1
        ext = extend if isinstance(extend, dict) else {}
        params = []
        if _txt(tid).startswith("tag:"):
            params.append("tags%5B%5D=" + quote(_txt(tid)[4:]))
        elif tid:
            params.append("genre=" + quote(_txt(tid)))
        tag = _txt(ext.get("tag") or "")
        if tag:
            params.append("tags%5B%5D=" + quote(tag))
        for key in ["sort", "date", "duration"]:
            val = _txt(ext.get(key) or "")
            if val:
                params.append(key + "=" + quote(val))
        if _txt(ext.get("broad") or "") == "on":
            params.append("broad=on")
        params.append("page=" + str(page))
        return self._list_result("/search?" + "&".join(params), page)

    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if _txt(pg).isdigit() else 1
        if not _txt(key).strip():
            return {
                "page": page,
                "pagecount": 1,
                "limit": 0,
                "total": 0,
                "list": [],
            }
        path = "/search?query=" + quote(_txt(key).strip())
        path += "&page=" + str(page)
        return self._list_result(path, page)

    def _og(self, html_text, prop):
        m = re.search(
            r"<meta[^>]*property=[\"']" + prop + r"[\"'][^>]*content=[\"']([^\"']+)[\"']",
            html_text,
            re.I,
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        )
        if not m:
            m = re.search(
                r"<meta[^>]*content=[\"']([^\"']+)[\"'][^>]*property=[\"']" + prop + r"[\"']",
                html_text,
                re.I,
            )
        return _clean(m.group(1)) if m else ""

    def _parse_playlist(self, html_text, host):
        out = []
        seen = {}
        chunks = html_text.split("playlist-hover-wrap")
        for seg in chunks[1:]:
            seg = seg[:4000]
            dm = re.search(r"data-href=\"[^\"]*?/watch\?v=(\d+)\"", seg)
            if not dm:
                continue
            vid = dm.group(1)
            if vid in seen:
                continue
            seen[vid] = 1
            tm = re.search(
                r"<h4 class=\"video-title\">\s*<a[^>]*>([\s\S]*?)</a>",
                seg,
            )
            title = _clean(tm.group(1)) if tm else ""
            im = re.search(r"<img[^>]*class=\"main-thumb\"[^>]*src=\"([^\"]+)\"", seg)
            if not im:
                im = re.search(r"<img[^>]*src=\"([^\"]+)\"", seg)
            pic = im.group(1).strip() if im else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            elif pic.startswith("/"):
                pic = host + pic
            dum = re.search(r"<div class=\"duration\">([\s\S]*?)</div>", seg)
            dur = _clean(dum.group(1)) if dum else ""
            out.append(
                {
                    "vid": vid,
                    "title": title,
                    "pic": pic,
                    "dur": dur,
                }
            )
        return out

    def detailContent(self, ids):
        vod_id = _txt(ids[0] if isinstance(ids, list) and ids else ids)
        m0 = re.search(r"(\d+)\s*$", vod_id)
        if m0:
            vod_id = m0.group(1)
        host, text = self._fetch("/watch?v=" + quote(vod_id))
        title = self._og(text, "og:title")
        title = re.sub(r"\s+-\s+hanime\S*\s*$", "", title, flags=re.I).strip()
        if not title:
            title = "Hanime_" + vod_id
        pic = self._og(text, "og:image")
        if pic.startswith("//"):
            pic = "https:" + pic
        desc = self._og(text, "og:description")
        members = self._parse_playlist(text, host)
        list_id = ""
        lm = re.search(r"/playlist\?list=(\d+)", text)
        if lm:
            list_id = lm.group(1)
        list_title = ""
        if list_id:
            lt = re.search(
                r"/playlist\?list=" + list_id + r"[^\"]*\"[^>]*>([\s\S]*?)</a>",
                text,
            )
            if lt:
                list_title = _clean(lt.group(1))
        all_ids = []
        am = re.search(r"allIds\s*=\s*\[([\d,\s]+)\]", text)
        if am:
            all_ids = [s.strip() for s in am.group(1).split(",") if s.strip().isdigit()]
        if list_id and len(all_ids) > len(members):
            try:
                phost, ptext = self._fetch(
                    "/playlist?list=" + list_id + "&sort=latest"
                )
                by_id = {}
                for mb in members:
                    by_id[mb["vid"]] = mb
                for c in self._parse_cards(ptext, phost):
                    if c["vid"] not in by_id:
                        by_id[c["vid"]] = c
                filled = []
                for vid in all_ids:
                    if vid in by_id:
                        filled.append(by_id[vid])
                for mb in members:
                    if mb["vid"] not in all_ids:
                        filled.append(mb)
                if filled:
                    members = filled
            except Exception:
                pass
        member_ids = {}
        for mb in members:
            member_ids[mb["vid"]] = 1
        related = []
        for c in self._parse_cards(text, host):
            if c["vid"] == vod_id or c["vid"] in member_ids:
                continue
            if len(related) < 24:
                related.append(c)
        chips = []
        genre_val = ""
        chip_re = r"<a[^>]*href=\"/search\?tags%5B%5D=([^&\"]+)(?:&amp;|&)genre=([^\"&]+)\"[^>]*>([\s\S]*?)</a>"
        for cm in re.finditer(chip_re, text, re.I):
            if not genre_val:
                genre_val = unquote(cm.group(2))
            disp = re.sub(r"\(\d+\)\s*$", "", _clean(cm.group(3))).strip()
            if disp and disp not in chips:
                chips.append(disp)
        genre_name = dict(GENRES).get(genre_val, genre_val)
        lines = []
        lines.append(SYNOPSIS_GROUP)
        lines.append("当前节点：" + host)
        lines.append(DIVIDER_THICK)
        if genre_name:
            lines.append("分類：" + genre_name)
        if chips:
            lines.append("標籤：" + "、".join(chips))
        if members:
            lines.append(
                "系列清單："
                + (list_title or "同系列")
                + "（共 "
                + str(len(members))
                + " 集，已整合到下方选集）"
            )
        lines.append(MARKER)
        lines.append(desc or "Hanime 动漫原画精品。")
        play_from = []
        play_url = []
        if members:
            ordered = sorted(
                enumerate(members),
                key=lambda pair: (_ep_num(pair[1]["title"]), pair[0]),
            )
            eps = []
            self_in = False
            for _, mb in ordered:
                if mb["vid"] == vod_id:
                    self_in = True
                name = mb["title"] or ("第" + str(len(eps) + 1) + "集")
                name = name.replace("$", " ").replace("#", " ")
                eps.append(name + "$" + mb["vid"])
            if not self_in:
                eps.append(title.replace("$", " ").replace("#", " ") + "$" + vod_id)
                eps.sort(key=lambda e: _ep_num(e.split("$")[0]))
            play_from.append("🦋 系列清單")
            play_url.append("#".join(eps))
            if related:
                reps = []
                for c in related:
                    name = c["title"].replace("$", " ").replace("#", " ")
                    reps.append(name + "$" + c["vid"])
                play_from.append("猜你喜欢")
                play_url.append("#".join(reps))
        else:
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
            play_from.append(LINE_NAME)
            play_url.append("正片$" + vod_id)
        return {
            "list": [
                {
                    "vod_id": vod_id,
                    "vod_name": title,
                    "vod_pic": pic,
                    "type_name": genre_name or "动漫",
                    "vod_actor": BRAND_ACTOR,
                    "vod_director": BRAND_DIRECTOR,
                    "vod_content": "\n".join(lines),
                    "vod_play_from": "$$$".join(play_from),
                    "vod_play_url": "$$$".join(play_url),
                }
            ]
        }

    def playerContent(self, flag, id, vipFlags):
        vid = _txt(id)
        m0 = re.search(r"(\d+)\s*$", vid)
        if m0:
            vid = m0.group(1)
        host, text = self._fetch("/watch?v=" + quote(vid))
        srcs = re.findall(r"<source[^>]*src=[\"']([^\"']+)[\"']", text, re.I)
        pick = ""
        for tier in ["1080p", "720p", "480p"]:
            for u in srcs:
                if tier in u.lower():
                    pick = u
                    break
            if pick:
                break
        if not pick and srcs:
            pick = srcs[0]
        if not pick:
            mm = re.search(r"[\"'](https?:[^\"']+\.mp4[^\"']*)[\"']", text, re.I)
            if mm:
                pick = mm.group(1)
        if not pick:
            raise Exception("未找到播放源（v=" + vid + "），站方可能已下架")
        if pick.startswith("//"):
            pick = "https:" + pick
        elif pick.startswith("/"):
            pick = host + pick
        return {
            "parse": 0,
            "playUrl": "",
            "url": pick,
            "header": {
                "User-Agent": UA,
                "Referer": host + "/",
            },
        }

    def action(self, action):
        return {
            "msg": "ok",
        }

    def liveContent(self):
        return ""

    def localProxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
