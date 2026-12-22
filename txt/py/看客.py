# coding=utf-8
"""
看客 App —— TVBox / 影视仓 / OK影视 Python Spider

接口来自 看客 Android 包（com.mivglu.ywy，应用类 com.shenma.tvlauncher.application.MyApplication）：
  1. 配置入口：
     GET https://app-1361125462.cos.ap-guangzhou.myqcloud.com/azapp2.json
     返回 "43.248.117.45:9001" 形式的地址，拼成 http://<host>/ 作为主入口 root。
  2. root + /extend/api/set.php?type=set
     返回 pgdz（看客 VOD 接口域名）、miyao（响应/集地址解密密钥）、rck（播放 key 签名密钥）等。
  3. VOD 接口（{pgdz}/api.php/localhost/...）：
     - Category                         分类列表
     - vod/?ac=list&class=xxx&page=n    分类列表（加密 hex，RC4 解密）
     - So/?ac=list&zm=xxx&pg=n          搜索
     - vod/?ac=detail&ids=xxx           详情（player 字段加密，videolist 里的集 url 是加密 hex 令牌）
  4. 首页推荐：
     - top?key=...&tt=...               顶栏/热门
     - recommend?key=...&tt=...&type=1  推荐（电影）
     - recommend?key=...&tt=...&type=2  推荐（剧集）
  5. 播放解析：POST {root}/Client{client}/?url={集 hex 令牌}
     form: app=10000, key=hex(RC4("&account=520720&password=520720&series="
                                   + URLEncode(videoName + "-" + episodeTitle)
                                   + "&edition=2.9", rck))
     响应解密后包含 url / UserAgent / Referer 等。

说明：
- 分类列表、搜索、详情里的 player 字段、Client 响应都是十六进制 RC4 密文；
- videolist 里每一集的 url 是十六进制令牌，不需要解密，直接当 Client 的 ?url= 参数使用；
- 播放 URL 带时效，不要缓存；本文件 detail 只缓存 60 秒；
- 本文件访问方式按已验证能在安卓运行的河豚源写法：
  只用 requests，明确传 headers，不在 init 里发网络请求，不用线程/自定义适配器。
"""

import json
import re
import time

try:
    import requests
except Exception:
    requests = None

try:
    from base.spider import Spider as _BaseSpider
except Exception:
    class _BaseSpider(object):
        pass


UA_DEFAULT = "okhttp/4.12.0"
AZAPP_URL = "https://app-1361125462.cos.ap-guangzhou.myqcloud.com/azapp2.json"
DEFAULT_ROOT_HOST = "43.248.117.45:9001"
DEFAULT_VOD_BASE = "http://43.248.117.4:1122"
DEFAULT_APP = "10000"
DEFAULT_MIYAO = "520720ygq"
DEFAULT_RCK = "GN8ZGa4DmaHQrHhSTyQ3FwnhCQt68EXQ"
TOP_QUERY = "key=70a96caf3dec8a4c1e13&tt=1744547499"

FALLBACK_CATS = [
    ("tvplay", "电视剧"),
    ("movie", "电影"),
    ("tvshow", "综艺"),
    ("comic", "动漫"),
    ("oumeiju", "海外剧"),
    ("hanguoju", "4K"),
    ("movie_4k", "少儿"),
    ("movie_ZB", "短剧"),
]

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _s(v, default=""):
    if v is None:
        return default
    return str(v)


def _int(v, default=0):
    try:
        return int(str(v).strip())
    except Exception:
        return default


def _is_alnum_ascii(b):
    return (48 <= b <= 57) or (65 <= b <= 90) or (97 <= b <= 122)


def _pct(text):
    """URL 查询参数编码，等价于 Python quote(s, safe='')。"""
    out = []
    for b in _s(text).encode("utf-8"):
        if _is_alnum_ascii(b) or b in (45, 46, 95, 126):  # - . _ ~
            out.append(chr(b))
        else:
            out.append("%%%02X" % b)
    return "".join(out)


def _java_urlencode(text):
    """等价于 Java URLEncoder.encode(text, "UTF-8")。"""
    out = []
    for b in _s(text).encode("utf-8"):
        if _is_alnum_ascii(b) or b in (45, 46, 95, 42):  # - . _ *
            out.append(chr(b))
        elif b == 32:
            out.append("+")
        else:
            out.append("%%%02X" % b)
    return "".join(out)


def _rc4(data, key):
    if isinstance(data, str):
        data = data.encode("utf-8")
    if isinstance(key, str):
        key = key.encode("utf-8")
    if not key:
        return data
    s = list(range(256))
    j = 0
    klen = len(key)
    for i in range(256):
        j = (j + s[i] + key[i % klen]) & 255
        s[i], s[j] = s[j], s[i]
    out = bytearray(len(data))
    i = 0
    j = 0
    for idx, b in enumerate(data):
        i = (i + 1) & 255
        j = (j + s[i]) & 255
        s[i], s[j] = s[j], s[i]
        out[idx] = b ^ s[(s[i] + s[j]) & 255]
    return bytes(out)


def _decode_entities(text):
    s = _s(text)
    for _ in range(3):
        s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        s = s.replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " ")
        s = s.replace("\xa0", " ").replace("\u3000", " ")
        if "&#" in s:
            s = re.sub(r"&#(\d{1,7});", lambda m: chr(_int(m.group(1))) if 0 < _int(m.group(1)) < 0x110000 else "", s)
    return s


def _clean_text(text):
    s = _decode_entities(text)
    s = _TAG_RE.sub(" ", s)
    return _WS_RE.sub(" ", s).strip()


def _clean_ep_title(text, idx=0):
    s = _clean_text(text)
    s = s.replace("$", " ").replace("#", " ").strip()
    return s or "第{}集".format(idx + 1)


def _parse_json_text(text):
    if not text:
        return None
    t = text.strip()
    if not t:
        return None
    try:
        return json.loads(t)
    except Exception:
        pass
    pos_candidates = [p for p in (t.find("{"), t.find("[")) if p >= 0]
    if pos_candidates:
        p = min(pos_candidates)
        try:
            return json.loads(t[p:])
        except Exception:
            return None
    return None


class Spider(_BaseSpider):
    def __init__(self):
        self.session = None
        self.headers = {
            "User-Agent": UA_DEFAULT,
            "Accept": "application/json, text/plain, */*",
        }
        self._root = None
        self._vod_base = None
        self._miyao = DEFAULT_MIYAO
        self._rck = DEFAULT_RCK
        self._app = DEFAULT_APP
        self._cfg_ts = 0
        self._cats = None
        self._cats_ts = 0
        self._cache = {}

    def getName(self):
        return "看客"

    def init(self, extend=""):
        # 不在 init 里请求网络，避免安卓 TVBox 因初始化超时判定源不可用；
        # 会话和配置在第一次调用时再建。
        self._cache = {}
        self._ensure_session()

    # -------------------- 基础请求（河豚同款写法） --------------------

    def _ensure_session(self):
        if self.session is None and requests is not None:
            self.session = requests.Session()
        return self.session

    def _get_text(self, url, timeout=15):
        self._ensure_session()
        if self.session is None:
            return ""
        try:
            r = self.session.get(url, headers=self.headers, timeout=timeout)
            if getattr(r, "status_code", 200) != 200:
                return ""
            return r.content.decode("utf-8", "replace")
        except Exception:
            # 老安卓证书库偶尔不认，HTTPS 再给一次不校验证书的机会；
            # HTTP 请求没有证书问题，不会再走这里。
            try:
                r = self.session.get(url, headers=self.headers, timeout=timeout, verify=False)
                if getattr(r, "status_code", 200) == 200:
                    return r.content.decode("utf-8", "replace")
            except Exception:
                pass
            return ""

    def _post_form(self, url, data, timeout=15):
        self._ensure_session()
        if self.session is None:
            return ""
        try:
            r = self.session.post(url, data=data, headers=self.headers, timeout=timeout)
            if getattr(r, "status_code", 200) != 200:
                return ""
            return r.content.decode("utf-8", "replace")
        except Exception:
            try:
                r = self.session.post(url, data=data, headers=self.headers, timeout=timeout, verify=False)
                if getattr(r, "status_code", 200) == 200:
                    return r.content.decode("utf-8", "replace")
            except Exception:
                pass
            return ""

    def _decode_obj(self, text, key=None):
        """明文 JSON 或 hex(RC4(json)) 都能解析。"""
        if not text:
            return None
        t = text.strip()
        if not t:
            return None
        if t[0] in "{[":
            obj = _parse_json_text(t)
            if obj is not None:
                return obj
        try:
            raw = bytes.fromhex(t)
        except Exception:
            return None
        k = (key if key is not None else self._miyao) or ""
        try:
            plain = _rc4(raw, k).decode("utf-8", "replace")
        except Exception:
            return None
        return _parse_json_text(plain)

    def _cache_get(self, key, ttl):
        hit = self._cache.get(key)
        if hit and time.time() - hit[0] < ttl:
            return hit[1]
        return None

    def _cache_put(self, key, val):
        self._cache[key] = (time.time(), val)
        return val

    # -------------------- 配置 --------------------

    def _parse_root(self, text):
        t = _s(text).strip()
        if not t:
            return None
        obj = _parse_json_text(t)
        if isinstance(obj, dict):
            for k in ("domain", "host", "url", "data", "main_url"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip():
                    t = v.strip()
                    break
        m = re.search(r"(https?://)?([A-Za-z0-9][A-Za-z0-9.\-]*(?::\d+)?)", t)
        if not m:
            return None
        scheme = m.group(1) or "http://"
        host = m.group(2)
        if not host or ("." not in host and host != "localhost"):
            return None
        return (scheme + host).rstrip("/")

    def _fetch_set(self, root):
        url = root.rstrip("/") + "/extend/api/set.php?type=set"
        obj = _parse_json_text(self._get_text(url, timeout=5))
        if isinstance(obj, dict) and isinstance(obj.get("data"), dict):
            return obj["data"]
        return None

    def _load_config(self, force=False):
        if not force and self._root and self._vod_base and (time.time() - self._cfg_ts) < 1800:
            return
        default_root = "http://" + DEFAULT_ROOT_HOST
        root = default_root
        # 先用已知主入口直接取 set.php，少一次 HTTPS(COS) 依赖；
        # 只有主入口取不到时，才去 azapp2.json 找新入口。
        data = self._fetch_set(default_root)
        if not data:
            parsed = self._parse_root(self._get_text(AZAPP_URL, timeout=4))
            if parsed and parsed.rstrip("/") != default_root:
                data = self._fetch_set(parsed)
                if data:
                    root = parsed
        if data:
            pgdz = _s(data.get("pgdz")).strip().rstrip("/")
            if pgdz.startswith(("http://", "https://")):
                self._vod_base = pgdz
            miyao = _s(data.get("miyao")).strip()
            rck = _s(data.get("rck")).strip()
            if miyao:
                self._miyao = miyao
            if rck:
                self._rck = rck
        self._root = root.rstrip("/")
        if not self._vod_base:
            self._vod_base = DEFAULT_VOD_BASE
        self._cfg_ts = time.time()

    def _api_json(self, path, timeout=12):
        """按当前 VOD 域名取接口；失败则刷新一次 set.php（看客的 pgdz 会换）。"""
        self._load_config()
        base = self._vod_base
        obj = self._decode_obj(self._get_text(base + path, timeout=timeout))
        if obj is None:
            self._load_config(force=True)
            if self._vod_base and self._vod_base != base:
                obj = self._decode_obj(self._get_text(self._vod_base + path, timeout=timeout))
        return obj

    # -------------------- 分类 / 首页 --------------------

    def _get_categories(self):
        if self._cats is not None and time.time() - self._cats_ts < 1800:
            return self._cats
        self._load_config()
        obj = self._api_json("/api.php/localhost/Category", timeout=12)
        cats = []
        if isinstance(obj, list):
            for it in obj:
                if not isinstance(it, dict):
                    continue
                tid = _s(it.get("type_en")).strip()
                tname = _s(it.get("type_name")).strip()
                status = _s(it.get("type_status")).strip()
                if tid and tname and status in ("", "1", "True", "true"):
                    cats.append({"type_id": tid, "type_name": tname})
        if not cats:
            cats = [{"type_id": a, "type_name": b} for a, b in FALLBACK_CATS]
        self._cats = cats
        self._cats_ts = time.time()
        return cats

    def homeContent(self, filter=False):
        classes = [{"type_name": "推荐", "type_id": "rec"}]
        classes.extend(self._get_categories())
        result = {"class": classes}
        if filter:
            result["filters"] = {}
        return result

    def _vod_card(self, vid, name, pic, remarks="", year=""):
        return {
            "vod_id": _s(vid),
            "vod_name": _clean_text(name),
            "vod_pic": _s(pic),
            "vod_remarks": _clean_text(remarks),
            "vod_year": _s(year),
        }

    def _id_from_link(self, link):
        s = _s(link)
        m = re.search(r"[?&]ids=(\d+)", s)
        if m:
            return m.group(1)
        m = re.search(r"ids=(\d+)", s)
        if m:
            return m.group(1)
        m = re.search(r"(\d{2,})", s)
        return m.group(1) if m else ""

    def _top_items(self):
        self._load_config()
        obj = self._api_json("/api.php/localhost/top?" + TOP_QUERY, timeout=12)
        out = []
        rows = obj if isinstance(obj, list) else (obj.get("data") if isinstance(obj, dict) else None)
        if not isinstance(rows, list):
            return out
        for it in rows:
            if not isinstance(it, dict):
                continue
            vid = self._id_from_link(it.get("tjurl"))
            if not vid:
                vid = _s(it.get("tjid") or it.get("id"))
            name = _s(it.get("tjinfo") or it.get("vod_name") or it.get("title"))
            if not vid or not name:
                continue
            remarks = _s(it.get("tjtype") or "")
            out.append(self._vod_card(vid, name, it.get("tjpicurl") or it.get("tjpic") or "", remarks))
        return out

    def _recommend_items(self, typ):
        self._load_config()
        obj = self._api_json("/api.php/localhost/recommend?" + TOP_QUERY + "&type=" + str(typ), timeout=12)
        out = []
        rows = obj if isinstance(obj, list) else (obj.get("data") if isinstance(obj, dict) else None)
        if not isinstance(rows, list):
            return out
        for it in rows:
            if not isinstance(it, dict):
                continue
            vid = _s(it.get("vod_id") or it.get("id"))
            name = _s(it.get("vod_name") or it.get("title"))
            if not vid or not name:
                continue
            remarks = _s(it.get("vod_remarks") or it.get("vod_state") or "")
            score = _s(it.get("vod_score") or it.get("score") or "").strip()
            if score and score not in ("0", "0.0"):
                remarks = (remarks + " · " + score).strip(" ·")
            out.append(self._vod_card(vid, name, it.get("vod_pic") or it.get("pic") or "", remarks, it.get("vod_year") or ""))
        return out

    def _home_rec_items(self):
        cached = self._cache_get("home:rec", 60)
        if cached is not None:
            return cached
        items = []
        seen = set()
        for row in (self._top_items(), self._recommend_items(1), self._recommend_items(2)):
            for it in row:
                vid = it.get("vod_id")
                if vid and vid not in seen:
                    seen.add(vid)
                    items.append(it)
        self._cache_put("home:rec", items)
        return items

    def homeVideoContent(self):
        return {"list": self._home_rec_items()}

    # -------------------- 列表 / 搜索 --------------------

    def _parse_vod_list(self, obj):
        items = []
        if not isinstance(obj, dict):
            return items, 1, 0
        rows = obj.get("data")
        if not isinstance(rows, list):
            rows = []
        for it in rows:
            if not isinstance(it, dict):
                continue
            vid = self._id_from_link(it.get("nextlink") or it.get("url") or it.get("link"))
            if not vid:
                vid = _s(it.get("id") or it.get("vod_id"))
            name = _s(it.get("title") or it.get("vod_name") or it.get("name"))
            if not vid or not name:
                continue
            remarks = _s(it.get("state") or it.get("vod_remarks") or "")
            score = _s(it.get("score") or it.get("vod_score") or "").strip()
            if score and score not in ("0", "0.0"):
                remarks = (remarks + " · " + score).strip(" ·")
            items.append(self._vod_card(vid, name, it.get("pic") or it.get("vod_pic") or "", remarks))
        page = _int(obj.get("pageindex"), 1)
        totalpage = _int(obj.get("totalpage"), 1)
        videonum = _int(obj.get("videonum"), 0)
        return items, totalpage, videonum

    def categoryContent(self, tid, pg, filter, extend):
        tid = _s(tid).strip() or "rec"
        try:
            page = int(str(pg).strip())
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if tid == "rec":
            rows = self._home_rec_items()
            total = len(rows)
            pagecount = (total + 29) // 30 if total else 1
            start = (page - 1) * 30
            part = rows[start:start + 30]
            return {
                "page": page,
                "pagecount": pagecount,
                "limit": len(part),
                "total": total,
                "list": part,
            }

        self._load_config()
        ck = "cat:{}:{}".format(tid, page)
        cached = self._cache_get(ck, 30)
        if cached is not None:
            return cached
        path = "/api.php/localhost/vod/?ac=list&class={}&page={}".format(_pct(tid), page)
        obj = self._api_json(path, timeout=12)
        items, totalpage, videonum = self._parse_vod_list(obj)
        if totalpage < 1:
            totalpage = 1
        result = {
            "page": page,
            "pagecount": totalpage,
            "limit": len(items),
            "total": videonum if videonum else len(items),
            "list": items,
        }
        self._cache_put(ck, result)
        return result

    def searchContent(self, key, quick, pg="1"):
        q = _s(key).strip()
        if not q:
            return {"list": [], "page": 1, "pagecount": 0, "limit": 0, "total": 0}
        try:
            page = int(str(pg).strip())
        except Exception:
            page = 1
        if page < 1:
            page = 1
        self._load_config()
        ck = "search:{}:{}".format(q, page)
        cached = self._cache_get(ck, 30)
        if cached is not None:
            return cached
        # 搜索接口分页参数名是 pg（不是 page）
        path = "/api.php/localhost/So/?ac=list&zm={}&pg={}".format(_pct(q), page)
        obj = self._api_json(path, timeout=12)
        items, totalpage, videonum = self._parse_vod_list(obj)
        if totalpage < 1:
            totalpage = 1
        result = {
            "list": items,
            "page": page,
            "pagecount": totalpage,
            "limit": len(items),
            "total": videonum if videonum else len(items),
        }
        self._cache_put(ck, result)
        return result

    # -------------------- 详情 --------------------

    def _detail_obj(self, vid):
        vid = _s(vid).strip()
        ck = "detail:" + vid
        cached = self._cache_get(ck, 60)
        if cached is not None:
            return cached
        self._load_config()
        path = "/api.php/localhost/vod/?ac=detail&ids=" + _pct(vid)
        obj = self._api_json(path, timeout=12)
        if isinstance(obj, dict):
            self._cache_put(ck, obj)
        return obj

    def _decrypt_hex_text(self, text, key=None):
        if not text:
            return ""
        t = _s(text).strip()
        try:
            raw = bytes.fromhex(t)
        except Exception:
            return ""
        k = (key if key is not None else self._miyao) or ""
        try:
            return _rc4(raw, k).decode("utf-8", "replace")
        except Exception:
            return ""

    def _player_sources(self, detail):
        """返回 [(from, show)]，按 App player 字段顺序排列。"""
        result = []
        seen = set()
        ptext = detail.get("player")
        if isinstance(ptext, str) and ptext:
            plain = self._decrypt_hex_text(ptext)
            if plain:
                arr = _parse_json_text(plain)
                if isinstance(arr, list):
                    for it in arr:
                        if not isinstance(it, dict):
                            continue
                        frm = _s(it.get("from")).strip()
                        show = _s(it.get("show")).strip() or frm
                        if not frm or frm in seen:
                            continue
                        seen.add(frm)
                        result.append((frm, show))
        vl = detail.get("videolist")
        if isinstance(vl, dict):
            for frm in vl.keys():
                frm = _s(frm).strip()
                if frm and frm not in seen:
                    seen.add(frm)
                    result.append((frm, frm))
        return result

    def _make_detail(self, detail):
        vid = _s(detail.get("id"))
        title = _s(detail.get("title")).strip()
        pic = _s(detail.get("img_url")).strip()
        trunk = _s(detail.get("trunk")).strip()
        intro = _clean_text(detail.get("intro"))
        vl = detail.get("videolist")
        if not isinstance(vl, dict):
            vl = {}

        play_from = []
        play_urls = []
        names_used = {}
        for frm, show in self._player_sources(detail):
            eps = vl.get(frm)
            if not isinstance(eps, list) or not eps:
                continue
            name = _clean_text(show) or frm
            name = name.replace("$", " ").replace("#", " ").strip() or frm
            cnt = names_used.get(name, 0)
            names_used[name] = cnt + 1
            if cnt:
                name = "{}({})".format(name, frm)
            ep_strs = []
            for idx, ep in enumerate(eps):
                if not isinstance(ep, dict):
                    continue
                raw = _s(ep.get("url")).strip()
                if not raw:
                    continue
                ept = _clean_ep_title(ep.get("title"), idx)
                # 集 id 只存 vod_id|from|集下标，播放时再回查详情拿令牌
                ep_strs.append("{}${}|{}|{}".format(ept, vid, frm, idx))
            if not ep_strs:
                continue
            play_from.append(name)
            play_urls.append("#".join(ep_strs))

        actors = detail.get("actor")
        directors = detail.get("director")
        if isinstance(actors, list):
            actors = ", ".join(_s(x) for x in actors if x)
        if isinstance(directors, list):
            directors = ", ".join(_s(x) for x in directors if x)
        areas = detail.get("area")
        if isinstance(areas, list):
            areas = ", ".join(_s(x) for x in areas if x)
        types = detail.get("type")
        if isinstance(types, list):
            types = ", ".join(_s(x) for x in types if x)

        bits = []
        if intro:
            bits.append(intro)
        meta = []
        if types:
            meta.append("类型: " + _s(types))
        if areas:
            meta.append("地区: " + _s(areas))
        pub = _s(detail.get("pubtime")).strip()
        if pub:
            meta.append("年份: " + pub)
        if actors:
            meta.append("演员: " + _s(actors))
        if directors:
            meta.append("导演: " + _s(directors))
        if trunk:
            meta.append("状态: " + trunk)
        if meta:
            bits.append("\n".join(meta))
        content = "\n\n".join(bits)

        return {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_year": pub,
            "vod_area": _s(areas),
            "vod_actor": _s(actors),
            "vod_director": _s(directors),
            "vod_remarks": trunk,
            "vod_content": content,
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_urls),
        }

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        raw = ids[0] if isinstance(ids, (list, tuple)) else ids
        raw = _s(raw).strip()
        if not raw:
            return {"list": []}
        if raw.startswith("http"):
            return {"list": []}
        m = re.search(r"[?&]ids=(\d+)", raw)
        if m:
            vid = m.group(1)
        else:
            m = re.search(r"(\d+)", raw)
            vid = m.group(1) if m else raw
        detail = self._detail_obj(vid)
        if not isinstance(detail, dict) or not detail:
            return {"list": []}
        return {"list": [self._make_detail(detail)]}

    # -------------------- 播放解析 --------------------

    def _play_headers(self, data):
        headers = {"User-Agent": UA_DEFAULT}
        for key, target in (("UserAgent", "User-Agent"), ("Referer", "Referer"),
                            ("Origin", "Origin"), ("Cookie", "Cookie")):
            val = _s(data.get(key)).strip()
            if val:
                headers[target] = val
        return headers

    def _play_result(self, url, data=None):
        headers = self._play_headers(data or {})
        return {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": headers,
        }

    def _resolve_play(self, video_title, ep_title, raw_url):
        """调用 Client 接口把集令牌换成直链。"""
        self._load_config()
        series = _java_urlencode(video_title + "-" + ep_title)
        key_plain = "&account=520720&password=520720&series=" + series + "&edition=2.9"
        key_hex = _rc4(key_plain.encode("utf-8"), self._rck.encode("utf-8")).hex()
        q = _pct(raw_url)
        base_url = self._root.rstrip("/")

        clients = ["", "1"]
        tried = set()
        while clients:
            client = clients.pop(0)
            if client in tried:
                continue
            tried.add(client)
            url = "{}/Client{}/?url={}".format(base_url, client, q)
            txt = self._post_form(url, {"app": self._app, "key": key_hex}, timeout=15)
            if not txt:
                continue
            data = self._decode_obj(txt)
            if not isinstance(data, dict):
                continue
            u = _s(data.get("url")).strip()
            if u.startswith(("http://", "https://")):
                return self._play_result(u, data)
            next_client = _s(data.get("Client")).strip()
            max_client = _int(data.get("maxClient"), 0)
            try:
                cur = int(client) if client else 0
            except Exception:
                cur = 0
            if next_client and next_client not in tried:
                try:
                    nxt = int(next_client)
                except Exception:
                    nxt = 0
                if nxt and nxt != cur and (max_client <= 0 or nxt <= max_client):
                    if str(nxt) not in tried:
                        clients.insert(0, str(nxt))
            for fallback in ("1", "2"):
                if fallback not in tried and (max_client <= 0 or _int(fallback) <= max_client):
                    clients.append(fallback)
        return {"parse": 0, "playUrl": "", "url": "", "msg": "这条线路解析失败，请换线路"}

    def playerContent(self, flag, id, vipFlags=None):
        raw = _s(id).strip()
        if "$" in raw:
            raw = raw.rsplit("$", 1)[-1]
        if "#" in raw:
            raw = raw.split("#", 1)[0].rsplit("$", 1)[-1]
        raw = raw.strip()
        if not raw:
            return {"parse": 0, "playUrl": "", "url": ""}
        if "|" not in raw and "%7C" in raw:
            try:
                raw = raw.replace("%7C", "|").replace("%7c", "|")
            except Exception:
                pass
        if raw.startswith("//"):
            raw = "https:" + raw
        if raw.startswith(("http://", "https://")):
            lower = raw.lower()
            if ".m3u8" in lower or ".mp4" in lower or ".flv" in lower or ".ts" in lower:
                return self._play_result(raw)
            return {"parse": 1, "playUrl": "", "url": raw, "header": {"User-Agent": UA_DEFAULT}}

        parts = raw.split("|")
        if len(parts) != 3:
            return {"parse": 0, "playUrl": "", "url": ""}
        vid, frm, idx_s = parts[0].strip(), parts[1].strip(), parts[2].strip()
        try:
            idx = int(idx_s)
        except Exception:
            return {"parse": 0, "playUrl": "", "url": ""}
        detail = self._detail_obj(vid)
        if not isinstance(detail, dict):
            return {"parse": 0, "playUrl": "", "url": ""}
        vl = detail.get("videolist")
        if not isinstance(vl, dict):
            return {"parse": 0, "playUrl": "", "url": ""}
        eps = vl.get(frm)
        if not isinstance(eps, list) or idx < 0 or idx >= len(eps):
            return {"parse": 0, "playUrl": "", "url": ""}
        ep = eps[idx]
        if not isinstance(ep, dict):
            return {"parse": 0, "playUrl": "", "url": ""}
        raw_token = _s(ep.get("url")).strip()
        ep_title = _s(ep.get("title")).strip()
        video_title = _s(detail.get("title")).strip()
        if not raw_token:
            return {"parse": 0, "playUrl": "", "url": ""}
        return self._resolve_play(video_title, ep_title, raw_token)

    # -------------------- TVBox 兼容方法 --------------------

    def isVideoFormat(self, url):
        u = _s(url).lower()
        return ".m3u8" in u or ".mp4" in u or ".flv" in u or ".ts" in u

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return [404, "text/plain", "", None]

    def action(self, action, value):
        return ""

    def destroy(self):
        if self.session is not None:
            try:
                self.session.close()
            except Exception:
                pass
            self.session = None
