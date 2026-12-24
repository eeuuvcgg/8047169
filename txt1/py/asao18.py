# ASMR耳骚 FongMi 爬虫 v1.0.0（nl373，2026-12-22）
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
import gzip as gzip_lib
import html as html_lib
import json
import re
import time
import urllib.parse
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

_DEFAULT_HOST = "https://asao.lat"
_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
_TIMEOUT_MS = 8000
_BRAND = "蝴蝶影视"
_LINE_MAIN = "蝴蝶专线"
_PAGE_SIZE = 30
_CACHE_TTL = 600.0

_TYPES = (
    ("recent", "最近更新"),
    ("creators", "全部创作者")
)


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍


class Spider(BaseSpider):
    def __init__(self):
        try:
            super(Spider, self).__init__()
        except Exception:
            pass
        self.siteUrl = _DEFAULT_HOST
        self._ua = _UA
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._index = None
        self._index_at = 0.0

    def init(self, extend=""):
        self.siteUrl = _DEFAULT_HOST
        self._ua = _UA
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._index = None
        self._index_at = 0.0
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
        return path.endswith(".mp3") or path.endswith(".wav") or path.endswith(".m4a")

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        self._index = None

    def _to_int(self, value, default):
        try:
            return int(value)
        except Exception:
            return default

    def _clean(self, text):
        t = str(text or "")
        t = re.sub(r"<[^>]+>", " ", t)
        t = html_lib.unescape(t)
        t = re.sub(r"\s+", " ", t)
        return t.strip()

    def _clean_ep_name(self, text):
        t = self._clean(text)
        t = t.replace("$", " ").replace("#", " ")
        t = re.sub(r"\s+", " ", t)
        return t.strip()

    def _fetch(self, url, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0.5:
            raise RuntimeError("请求超时预算不足")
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
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
            timeout_ms = int(min(_TIMEOUT_MS, remaining * 1000))
            try:
                resp = self.net.req(url, {
                    "headers": headers,
                    "timeout": timeout_ms,
                    "callTimeout": timeout_ms,
                    "buffer": 3
                })
            except Exception as err:
                last_err = str(err)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err or "网络请求失败")
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if code == 404:
                return {"code": 404, "text": ""}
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

    def _load_index(self, deadline):
        now = time.monotonic()
        if self._index is not None and now - self._index_at < _CACHE_TTL:
            return self._index
        res = self._fetch(self.siteUrl + "/index.xml", deadline)
        if res["code"] == 404:
            raise RuntimeError("站方目录不存在，站方可能已改版")
        items = []
        for block in re.findall(r"<item>(.*?)</item>", res["text"], re.S):
            title_m = re.search(r"<title>(.*?)</title>", block, re.S)
            link_m = re.search(r"<link>(.*?)</link>", block, re.S)
            date_m = re.search(r"<pubDate>(.*?)</pubDate>", block, re.S)
            desc_m = re.search(r"<description>(.*?)</description>", block, re.S)
            if not title_m or not link_m:
                continue
            link = html_lib.unescape(link_m.group(1).strip())
            slug = link.strip("/")
            if slug.startswith("plays/"):
                slug = slug[len("plays/"):]
            if not slug:
                continue
            items.append({
                "name": self._clean(title_m.group(1)),
                "slug": slug,
                "date": self._clean(date_m.group(1)) if date_m else "",
                "desc": self._clean(desc_m.group(1)) if desc_m else ""
            })
        if not items:
            raise RuntimeError("站方目录解析为空，站方可能已改版")
        self._index = items
        self._index_at = now
        return items

    def _card(self, item):
        date = item.get("date", "")
        meta = ""
        m = re.search(r"(\d{1,2}) (\w{3}) (\d{4})", date)
        months = {
            "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
            "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
            "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"
        }
        if m and m.group(2) in months:
            meta = "%s-%s-%02d 更新" % (m.group(3), months[m.group(2)], int(m.group(1)))
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        return {
            "vod_id": item["slug"],
            "vod_name": item["name"],
            "vod_pic": self.siteUrl + "/images/none.png",
            "vod_remarks": format_remarks(_BRAND, meta),
            "style": {"type": "rect", "ratio": 1.81}
        }

    def _page_result(self, cards, page):
        total = len(cards)
        pagecount = (total + _PAGE_SIZE - 1) // _PAGE_SIZE
        if pagecount < 1:
            pagecount = 1
        start = (page - 1) * _PAGE_SIZE
        page_cards = cards[start:start + _PAGE_SIZE]
        return {
            "list": page_cards,
            "page": page,
            "pagecount": pagecount,
            "limit": _PAGE_SIZE,
            "total": total
        }

    def homeContent(self, filter):
        classes = []
        for type_id, type_name in _TYPES:
            classes.append({
                "type_id": type_id,
                "type_name": type_name
            })
        return {"class": classes}

    def homeVideoContent(self):
        deadline = time.monotonic() + 11.0
        items = self._load_index(deadline)
        cards = []
        for item in items[:_PAGE_SIZE]:
            cards.append(self._card(item))
        return {"list": cards}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._to_int(pg, 1)
        if page < 1:
            page = 1
        deadline = time.monotonic() + 11.0
        items = self._load_index(deadline)
        if str(tid) not in ("recent", "creators"):
            raise RuntimeError("未知分类")
        ordered = list(items)
        if str(tid) == "creators":
            ordered.sort(key=lambda it: it["name"])
        cards = []
        for item in ordered:
            cards.append(self._card(item))
        return self._page_result(cards, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._to_int(pg, 1)
        if page < 1:
            page = 1
        keyword = str(key or "").strip().lower()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": _PAGE_SIZE,
                "total": 0
            }
        deadline = time.monotonic() + 11.0
        items = self._load_index(deadline)
        cards = []
        for item in items:
            if keyword in item["name"].lower() or keyword in item["desc"].lower():
                cards.append(self._card(item))
        return self._page_result(cards, page)

    def _detail(self, video_id, deadline):
        slug = str(video_id or "").strip().strip("/")
        if not slug or "$" in slug or "#" in slug or "/" in slug or "?" in slug:
            return {"list": [], "msg": "未找到该影片"}
        page_url = self.siteUrl + "/plays/" + slug + "/"
        res = self._fetch(page_url, deadline)
        if res["code"] == 404:
            return {"list": [], "msg": "未找到该影片"}
        m = re.search(r"audios\s*=\s*(\[.*?\]);", res["text"], re.S)
        if not m:
            raise RuntimeError("详情解析失败，站方可能已改版")
        try:
            audios = json.loads(m.group(1))
        except Exception:
            raise RuntimeError("详情解析失败，站方可能已改版")
        if not isinstance(audios, list):
            raise RuntimeError("详情解析失败，站方可能已改版")
        if not audios:
            return {"list": [], "msg": "该创作者暂无可播曲目"}
        title_m = re.search(r"<title>(.*?)</title>", res["text"], re.S)
        name = ""
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍
        if title_m:
            name = self._clean(title_m.group(1)).split(" - ")[0].strip()
        if not name:
            name = urllib.parse.unquote(slug)
        album_eps = {}
        album_order = []
        total_eps = 0
        for audio in audios:
            if not isinstance(audio, dict):
                continue
            url = str(audio.get("url") or "").strip()
            if not url.startswith("/files/"):
                continue
            ep_name = self._clean_ep_name(audio.get("name"))
            if not ep_name:
                ep_name = self._clean_ep_name(urllib.parse.unquote(url.rsplit("/", 1)[-1]))
            parts = url.split("/")
            album = "全部曲目"
            if len(parts) >= 5:
                album = urllib.parse.unquote(parts[3]) or album
            album = self._clean_ep_name(album)
            if album not in album_eps:
                album_eps[album] = []
                album_order.append(album)
            if len(album_eps[album]) < 1500:
                album_eps[album].append(ep_name + "$" + urllib.parse.quote(url, safe="/%"))
                total_eps += 1
        if total_eps == 0:
            raise RuntimeError("详情解析失败，站方可能已改版")
        if len(album_order) == 1:
            play_from = _LINE_MAIN
            play_url = "#".join(album_eps[album_order[0]])
        else:
            play_from = "$$$".join(album_order)
            play_url = "$$$".join("#".join(album_eps[album]) for album in album_order)
        related_names = []
        sibling = re.search(r"sibling-posts(.*?)</div>\s*</div>", res["text"], re.S)
        if sibling:
            for link_name in re.findall(r'href="/plays/[^"]+/">([^<]+)</a>', sibling.group(1)):
                clean_name = self._clean(link_name)
                if clean_name and clean_name not in related_names:
                    related_names.append(clean_name)
        brand_lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            "━" * 28
        ]
        body_lines = [
            "标题: " + name,
            "分类: 创作者",
            "片源: " + _LINE_MAIN,
            "编号: " + urllib.parse.unquote(slug)
        ]
        if related_names:
            body_lines.append("相关推荐: " + "、".join(related_names[:6]))
        vod_content = "\n".join(brand_lines) + "\n" + "\n".join(body_lines)
        poster = self.siteUrl + "/images/none.png"
        vod = {
            "vod_id": slug,
            "vod_name": name,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(_BRAND, ""),
            "vod_content": vod_content,
            "vod_play_from": play_from,
            "vod_play_url": play_url
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        deadline = time.monotonic() + 11.0
        merged = []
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
#‍​​‌‌‌​​​​​‌‌​‌​​​​‌‌‌​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌‌‌‍

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        path = urllib.parse.unquote(raw)
        if not path.startswith("/files/") or "$" in path or "#" in path or ".." in path:
            return {"parse": 0, "msg": "无效的播放标识"}
        lower = path.lower()
        ext = ".mp3"
        if lower.endswith(".wav"):
            ext = ".wav"
        elif lower.endswith(".m4a"):
            ext = ".m4a"
        elif not lower.endswith(".mp3"):
            return {"parse": 0, "msg": "不支持的音频格式"}
        url = self.siteUrl + urllib.parse.quote(path, safe="/%")
        separator = "&" if "?" in url else "?"
        url = url + separator + "format=" + ext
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
