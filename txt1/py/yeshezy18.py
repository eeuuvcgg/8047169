# 夜社资源 FongMi 爬虫 v1.0.0（nl373，2026-12-22）
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
import gzip as gzip_lib
import html as html_lib
import json
import random
import re
import time
import urllib.parse
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

_DEFAULT_HOST = "https://yeshezy.com"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
_TIMEOUT_MS = 8000
_BRAND = "蝴蝶影视"
_LINE_MAIN = "蝴蝶专线"
_LINE_RELATED = "相关推荐"
_LINE_FEED = "沉浸连刷"
_LIST_PAGE_SIZE = 30
_SEARCH_PAGE_SIZE = 10
_FEED_MAX = 70
_RELATED_MAX = 24

_TYPES = (
    ("feed", "沉浸连刷", 1.78),
    ("6", "国产视频", 1.78),
    ("7", "日本AV", 1.49),
    ("9", "欧美情色", 1.78),
    ("43", "韩国BJ", 1.78),
    ("8", "H动漫", 1.78),
    ("28", "AI短剧", 0.75),
    ("10", "擦边短剧", 0.75),
    ("46", "精彩电影", 0.75),
    ("47", "热门网剧", 0.75),
    ("48", "热门综艺", 0.75),
    ("49", "热血动漫", 0.75),
    ("50", "精彩短剧", 0.75),
    ("53", "电影解说", 0.75),
    ("51", "红果短剧", 0.75),
    ("52", "海外短剧", 0.75)
)


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.siteUrl = _DEFAULT_HOST
        self._ua = _UA
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.options = {}

    def init(self, extend=""):
        self.siteUrl = _DEFAULT_HOST
        self._ua = _UA
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.extend = extend or ""
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif extend:
            try:
                options = json.loads(extend)
            except Exception:
                options = {}
        if isinstance(options, dict):
            host = str(options.get("host") or "").strip()
            if host:
                host = host.rstrip("/")
                if host.startswith("http://") or host.startswith("https://"):
                    self.siteUrl = host
        if isinstance(extend, str):
            raw = extend.strip()
            if raw.startswith("http://") or raw.startswith("https://"):
                self.siteUrl = raw.rstrip("/")
        self.options = options
        return None

    def isVideoFormat(self, url):
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        return path.endswith(".mp4") or path.endswith(".m3u8")

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _to_int(self, value, default):
        try:
            return int(value)
        except Exception:
            return default

    def _clean(self, text):
        t = str(text or "")
        t = re.sub(r"<script[\s\S]*?</script>", " ", t, flags=re.I)
        t = re.sub(r"<style[\s\S]*?</style>", " ", t, flags=re.I)
        t = re.sub(r"<[^>]+>", " ", t)
        t = html_lib.unescape(t)
        t = t.replace("\xa0", " ")
        t = re.sub(r"\s+", " ", t)
        return t.strip()

    def _clean_ep_name(self, text):
        t = self._clean(text)
        t = t.replace("$", " ").replace("#", " ")
        t = re.sub(r"\s+", " ", t)
        t = t.strip()
        return t or "正片"

    def _sanitize_body(self, text):
        t = str(text or "")
        t = t.replace("导演", "执导")
        t = t.replace("━", "")
        t = re.sub(r"共\s*\d+\s*[集条个部篇]", "", t)
        t = re.sub(r"\s+", " ", t)
        return t.strip()

    def _abs_url(self, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http://") or u.startswith("https://"):
            return u
        if u.startswith("/"):
            return self.siteUrl + u
        return self.siteUrl + "/" + u

    def _ratio_for(self, tid):
        for type_id, type_name, ratio in _TYPES:
            if type_id == str(tid):
                return ratio
        return 0.75

    def _fetch(self, url, deadline):
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        last_err = ""
        for attempt in range(2):
            remaining = deadline - time.monotonic()
            if remaining <= 0.5:
                raise RuntimeError("请求超时预算不足")
            timeout_ms = int(min(_TIMEOUT_MS, remaining * 1000))
            if timeout_ms < 1000:
                timeout_ms = 1000
            try:
                resp = self.net.req(url, {
                    "headers": headers,
                    "timeout": timeout_ms,
                    "callTimeout": timeout_ms,
                    "buffer": 3
                })
            except Exception as err:
                last_err = str(err) or type(err).__name__
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if not isinstance(resp, dict):
                last_err = "网络请求失败"
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if code in (404, 500):
                try:
                    text = raw.decode("utf-8")
                except Exception:
                    text = raw.decode("latin1", errors="ignore")
                return {"code": code, "text": text}
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
            if not 200 <= code < 300:
                if code in (403, 429, 451) and attempt == 0:
                    continue
                raise RuntimeError("HTTP %s" % code)
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip_lib.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            return {"code": code, "text": text}
        raise RuntimeError(last_err or "网络请求失败")

    def _page_tip(self, page_html):
        match = re.search(
            r"共\s*(\d+)\s*条数据\s*,\s*当前\s*(\d+)\s*/\s*(\d+)\s*页",
            str(page_html or "")
        )
        if not match:
            return None
        return {
            "total": int(match.group(1)),
            "page": int(match.group(2)),
            "pagecount": int(match.group(3))
        }

    def _parse_cards(self, page_html, ratio):
        cards = []
        seen = {}
        raw = 0
        pattern = re.compile(
            r'<a href="/voddetail/(\d+)\.html" title="([^"]*)" class="pic">'
            r'<img src="([^"]+)"[^>]*>'
            r'(?:<span class="type">[^<]*</span>)?'
            r'(?:<span class="time">([^<]*)</span>)?'
        )
        for match in pattern.finditer(str(page_html or "")):
            raw += 1
            vid = match.group(1)
            if vid in seen:
                continue
            name = self._clean(match.group(2))
            if not name:
                continue
            seen[vid] = True
            cards.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._abs_url(match.group(3)),
                "vod_remarks": format_remarks(
                    _BRAND,
                    self._clean(match.group(4) or "")
                ),
                "style": {"type": "rect", "ratio": ratio}
            })
        return {"cards": cards, "raw": raw}

    def _fetch_list(self, tid, page, deadline):
        if page <= 1:
            url = self.siteUrl + "/vodtype/%s.html" % tid
        else:
            url = self.siteUrl + "/vodtype/%s-%d.html" % (tid, page)
        res = self._fetch(url, deadline)
        if res["code"] != 200:
            if page > 1:
                return {"cards": [], "raw": 0, "tip": None}
            raise RuntimeError("列表请求失败（HTTP %s）" % res["code"])
        parsed = self._parse_cards(res["text"], self._ratio_for(tid))
        parsed["tip"] = self._page_tip(res["text"])
        if not parsed["cards"] and page <= 1:
            raise RuntimeError("列表解析失败，站点结构可能已变化")
        return parsed

    def _page_result(self, items, page, got, full_size):
        tip = got.get("tip")
        if tip:
            return {
                "list": items,
                "page": int(page),
                "pagecount": int(max(tip["pagecount"], 1)),
                "limit": int(full_size),
                "total": int(tip["total"])
            }
        raw = got.get("raw", 0)
        if raw == 0:
            pagecount = page - 1 if page > 1 else 1
            total = 0
        elif raw >= full_size:
            pagecount = page + 1
            total = len(items)
        else:
            pagecount = page
            total = len(items)
        return {
            "list": items,
            "page": int(page),
            "pagecount": int(pagecount),
            "limit": int(full_size),
            "total": int(total)
        }

    def homeContent(self, filter):
        classes = []
        for type_id, type_name, ratio in _TYPES:
            classes.append({
                "type_id": type_id,
                "type_name": type_name
            })
        return {"class": classes}

    def homeVideoContent(self):
        deadline = time.monotonic() + 11.0
        got = self._fetch_list("6", 1, deadline)
        if not got["cards"]:
            raise RuntimeError("首页解析失败，站点结构可能已变化")
        return {
            "list": got["cards"],
            "page": 1,
            "pagecount": 1,
            "limit": int(_LIST_PAGE_SIZE),
            "total": int(len(got["cards"]))
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_int(pg, 1)
        if page < 1:
            page = 1
        tid = str(tid or "6").strip()
        deadline = time.monotonic() + 11.0
        if tid == "feed":
            got = self._fetch_list("6", page, deadline)
            stamp = int(time.time())
            items = []
            for card in got["cards"]:
                items.append({
                    "vod_id": "feed@@m_%s@@%d" % (card["vod_id"], stamp),
                    "vod_name": card["vod_name"],
                    "vod_pic": card["vod_pic"],
                    "vod_remarks": card["vod_remarks"],
                    "style": card["style"]
                })
            return self._page_result(items, page, got, _LIST_PAGE_SIZE)
        got = self._fetch_list(tid, page, deadline)
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        return self._page_result(got["cards"], page, got, _LIST_PAGE_SIZE)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_int(pg, 1)
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {
                "list": [],
                "page": 1,
                "pagecount": 1,
                "limit": int(_SEARCH_PAGE_SIZE),
                "total": 0
            }
        deadline = time.monotonic() + 11.0
        quoted = urllib.parse.quote(keyword, safe="")
        if page <= 1:
            url = self.siteUrl + "/vodsearch/-------------.html?wd=" + quoted
        else:
            url = self.siteUrl + "/vodsearch/" + quoted + "----------%d---.html" % page
        res = self._fetch(url, deadline)
        if res["code"] != 200:
            if page > 1:
                return {
                    "list": [],
                    "page": int(page),
                    "pagecount": int(page - 1),
                    "limit": int(_SEARCH_PAGE_SIZE),
                    "total": 0
                }
            raise RuntimeError("搜索请求失败（HTTP %s）" % res["code"])
        cards = []
        seen = {}
        raw = 0
        pattern = re.compile(
            r'<a href="/voddetail/(\d+)\.html"[^>]*class="blocka">'
            r'<img src="([^"]+)"[^>]*>(?:<span[^>]*>[^<]*</span>)?</a>[\s\S]*?'
            r'<h3 class="title"><a[^>]*title="([^"]*)"'
        )
        for match in pattern.finditer(res["text"]):
            raw += 1
            vid = match.group(1)
            if vid in seen:
                continue
            name = self._clean(match.group(3))
            if not name:
                continue
            seen[vid] = True
            cards.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._abs_url(match.group(2)),
                "vod_remarks": format_remarks(_BRAND, ""),
                "style": {"type": "rect", "ratio": 0.75}
            })
        got = {"raw": raw, "tip": self._page_tip(res["text"])}
        out = self._page_result(cards, page, got, _SEARCH_PAGE_SIZE)
        if not cards and page <= 1:
            out["msg"] = "未找到相关影片"
        return out

    def _parse_detail(self, page_html, vid):
        text = str(page_html or "")
        title = ""
        title_m = re.search(r"<title>(.+?)详情\s*-", text)
        if title_m:
            title = self._clean(title_m.group(1))
        poster = ""
        for img in re.finditer(r'<img[^>]+src="([^"]+)"', text):
            src = img.group(1)
            if "logo" in src:
                continue
            poster = self._abs_url(src)
            break
        category = ""
        cat_m = re.search(r"分类：</span>\s*([^<]+)", text)
        if not cat_m:
            cat_m = re.search(r"分类：\s*(?:<[^>]+>)*\s*([^<\s]+)", text)
        if cat_m:
            category = self._clean(cat_m.group(1))
        duration = ""
        dur_m = re.search(r"时长：</span>\s*([^<]+)", text)
        if dur_m:
            duration = self._clean(dur_m.group(1))
        intro = ""
        intro_m = re.search(
            r'class="tjuqing">([\s\S]*?)</div>',
            text
        )
        if intro_m:
            intro = self._clean(intro_m.group(1))
        episodes = []
        ep_pattern = re.compile(
            r'class="link">([^<$]+)\$(https?://[^<]+)</a>'
        )
        for match in ep_pattern.finditer(text):
            episodes.append({
                "name": self._clean_ep_name(match.group(1)),
                "url": html_lib.unescape(match.group(2).strip())
            })
        related = []
        marker = text.find("精彩推荐")
        if marker >= 0:
            rel_pattern = re.compile(
                r'<a class="title" href="/voddetail/(\d+)\.html" title="([^"]*)"'
            )
            seen = {}
            for match in rel_pattern.finditer(text[marker:]):
                rid = match.group(1)
                if rid == str(vid) or rid in seen:
                    continue
                seen[rid] = True
                related.append({
                    "vod_id": rid,
                    "vod_name": self._clean(match.group(2))
                })
                if len(related) >= _RELATED_MAX:
                    break
        ratio = 0.75
        for type_id, type_name, type_ratio in _TYPES:
            if type_name == category:
                ratio = type_ratio
        return {
            "title": title,
            "poster": poster,
            "category": category,
            "duration": duration,
            "intro": intro,
            "episodes": episodes,
            "related": related,
            "ratio": ratio
        }

    def _fetch_detail(self, vid, deadline):
        url = self.siteUrl + "/voddetail/%s.html" % vid
        res = self._fetch(url, deadline)
        if res["code"] == 500 and "System Error" in res["text"]:
            return None
        if res["code"] == 404:
            return None
        if res["code"] != 200:
            raise RuntimeError("详情请求失败（HTTP %s）" % res["code"])
        return res["text"]

    def _detail_item(self, vod_id, vid, info, play_from, play_url, remarks_meta):
        divider = ""
        for _i in range(28):
            divider += "━"
        brand_lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            divider
        ]
        intro = self._sanitize_body(info.get("intro") or "")
        if intro:
            body_lines = [intro]
        else:
            body_lines = [
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
                "标题: " + self._sanitize_body(info["title"]),
                "分类: " + self._sanitize_body(info.get("category") or "视频"),
                "片源: " + play_from.split("$$$")[0],
                "编号: " + str(vid)
            ]
            if info.get("related"):
                names = []
                for card in info["related"][:6]:
                    names.append(self._sanitize_body(card["vod_name"]))
                body_lines.append("相关推荐: " + "、".join(names))
        vod_content = "\n".join(brand_lines + body_lines)
        poster = info["poster"]
        remarks = format_remarks(_BRAND, remarks_meta)
        ep_match = re.match(r"^共(\d+)集$", str(remarks_meta or ""))
        if ep_match:
            remarks = _BRAND + " · " + ep_match.group(1) + "集"
        return {
            "vod_id": str(vod_id),
            "vod_name": info["title"] or ("影片 " + str(vid)),
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": remarks,
            "vod_content": vod_content,
            "vod_play_from": play_from,
            "vod_play_url": play_url,
            "style": {"type": "rect", "ratio": info.get("ratio", 0.75)}
        }

    def _detail(self, video_id, deadline):
        raw_id = str(video_id or "").strip()
        if raw_id.startswith("feed@@"):
            match = re.match(r"^feed@@m_(\d+)@@\d+$", raw_id)
            if not match:
                raise RuntimeError("连刷条目无效，请重新进入分类")
            first_id = match.group(1)
            fetched = []
            seen = {}
            for page in range(1, 4):
                got = self._fetch_list("6", page, deadline)
                for card in got["cards"]:
                    if card["vod_id"] in seen:
                        continue
                    seen[card["vod_id"]] = True
                    fetched.append(card)
                if got["raw"] < _LIST_PAGE_SIZE:
                    break
            first_card = None
            for card in fetched:
                if card["vod_id"] == first_id:
                    first_card = card
            if first_card is not None:
                remarks = first_card["vod_remarks"]
                duration = ""
                if " | " in remarks:
                    duration = remarks.split(" | ", 1)[1]
                info = {
                    "title": first_card["vod_name"],
                    "poster": first_card["vod_pic"],
                    "category": "国产视频",
                    "duration": duration,
                    "intro": "",
                    "episodes": [],
                    "related": [],
                    "ratio": 1.78
                }
            else:
                first_html = self._fetch_detail(first_id, deadline)
                if first_html is None:
                    return {"list": [], "msg": "未找到该影片"}
                info = self._parse_detail(first_html, first_id)
                first_card = {
                    "vod_id": first_id,
                    "vod_name": info["title"] or ("影片 " + first_id)
                }
            pool = [first_card]
            for card in fetched:
                if len(pool) >= _FEED_MAX:
                    break
                if card["vod_id"] != first_id:
                    pool.append(card)
            tail = pool[1:]
            random.shuffle(tail)
            pool = [pool[0]] + tail
            episodes = []
            for card in pool:
                episodes.append(
                    self._clean_ep_name(card["vod_name"]) + "$" + card["vod_id"]
                )
            item = self._detail_item(
                raw_id,
                first_id,
                info,
                _LINE_FEED,
                "#".join(episodes),
                info.get("duration") or ""
            )
            return {"list": [item]}
        match = re.search(r"(\d+)$", raw_id)
        if not match:
            return {"list": [], "msg": "未找到该影片"}
        vid = match.group(1)
        page_html = self._fetch_detail(vid, deadline)
        if page_html is None:
            return {"list": [], "msg": "未找到该影片"}
        info = self._parse_detail(page_html, vid)
        if not info["title"]:
            raise RuntimeError("详情解析失败，站点结构可能已变化")
        if not info["episodes"]:
            raise RuntimeError("详情未给出播放集，站点结构可能已变化")
        play_from = _LINE_MAIN
        ep_parts = []
        for ep in info["episodes"]:
            ep_parts.append(ep["name"] + "$" + ep["url"])
        play_url = "#".join(ep_parts)
        if info["related"]:
            related_eps = []
            for card in info["related"]:
                related_eps.append(
                    self._clean_ep_name(card["vod_name"]) + "$" + card["vod_id"]
                )
            play_from = play_from + "$$$" + _LINE_RELATED
            play_url = play_url + "$$$" + "#".join(related_eps)
        if len(info["episodes"]) > 1:
            remarks_meta = "共%d集" % len(info["episodes"])
        else:
            remarks_meta = info.get("duration") or ""
        item = self._detail_item(
            vid,
            vid,
            info,
            play_from,
            play_url,
            remarks_meta
        )
        return {"list": [item]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        deadline = time.monotonic() + 11.0
        merged = []
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        msgs = []
        for video_id in ids:
            response = self._detail(video_id, deadline)
            if response.get("list"):
                merged.extend(response["list"])
            elif response.get("msg"):
                msgs.append(str(response["msg"]))
        if msgs and not merged:
            return {"list": [], "msg": msgs[0]}
        if msgs:
            return {"list": merged, "msg": "；".join(msgs)}
        return {"list": merged}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        url = ""
        if raw.startswith("http://") or raw.startswith("https://"):
            url = raw
        elif re.match(r"^\d+$", raw):
            deadline = time.monotonic() + 11.0
            try:
                page_html = self._fetch_detail(raw, deadline)
            except Exception as err:
                return {
                    "parse": 0,
                    "msg": "取链失败: " + (str(err) or type(err).__name__)
                }
            if page_html is None:
                return {"parse": 0, "msg": "未找到该影片"}
            info = self._parse_detail(page_html, raw)
            if not info["episodes"]:
                return {"parse": 0, "msg": "站方未给出播放地址，可能已下架"}
            url = info["episodes"][0]["url"]
        else:
            return {"parse": 0, "msg": "播放条目无效，请重新进入详情"}
        path = urllib.parse.urlsplit(url).path.lower().rstrip("/")
        if not path.endswith(".mp4") and not path.endswith(".m3u8"):
            separator = "&" if "?" in url else "?"
            url = url + separator + "format=.m3u8"
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl
        }
        return {"parse": 0, "url": url, "header": headers}

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {"msg": "ok"}

    def proxy(self, params):
        return [404, "text/plain", b"Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
