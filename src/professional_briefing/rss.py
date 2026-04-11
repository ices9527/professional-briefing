from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass

import httpx


@dataclass(frozen=True, slots=True)
class RssItem:
    title: str
    link: str
    source: str
    published: str | None
    enclosure_url: str | None


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.rpartition("}")[2]
    return tag


def _decode_feed_body(body: bytes) -> str:
    for enc in ("utf-8", "gb18030", "gbk"):
        try:
            return body.decode(enc)
        except UnicodeDecodeError:
            continue
    return body.decode("utf-8", errors="replace")


def _child_text(el: ET.Element, name: str) -> str | None:
    for ch in list(el):
        if _local_tag(ch.tag).lower() == name.lower():
            raw = (ch.text or "").strip()
            return raw or None
    return None


def parse_rss_xml(xml: str, *, default_source: str) -> tuple[list[RssItem], str]:
    root = ET.fromstring(xml)
    channel_title = default_source
    channel_el = None
    for ch in list(root):
        if _local_tag(ch.tag).lower() == "channel":
            channel_el = ch
            break
    if channel_el is not None:
        t = _child_text(channel_el, "title")
        if t:
            channel_title = t

    items: list[RssItem] = []
    item_els: list[ET.Element] = []
    if channel_el is not None:
        for ch in list(channel_el):
            if _local_tag(ch.tag).lower() == "item":
                item_els.append(ch)
    else:
        for el in root.iter():
            if _local_tag(el.tag).lower() == "item":
                item_els.append(el)

    for it in item_els:
        title = _child_text(it, "title") or ""
        link = _child_text(it, "link") or ""
        pub = _child_text(it, "pubDate") or _child_text(it, "published")
        enclosure_url: str | None = None
        for ch in list(it):
            if _local_tag(ch.tag).lower() == "enclosure":
                u = ch.attrib.get("url")
                if u and str(u).strip().lower().startswith(("http://", "https://")):
                    enclosure_url = str(u).strip()
                    break
        if title and link:
            items.append(
                RssItem(
                    title=title.strip(),
                    link=link.strip(),
                    source=channel_title,
                    published=pub,
                    enclosure_url=enclosure_url,
                )
            )

    return items, channel_title


def canonical_link(url: str) -> str:
    return url.strip()


def fetch_rss_items(
    client: httpx.Client,
    url: str,
    *,
    default_source: str,
    timeout_s: float,
) -> tuple[list[RssItem], str | None]:
    try:
        resp = client.get(url, timeout=timeout_s, follow_redirects=True)
    except Exception as e:  # noqa: BLE001
        return [], f"RSS 请求失败 {url}: {e}"
    if resp.status_code >= 400:
        return [], f"RSS HTTP {resp.status_code} {url}"
    body = resp.content
    try:
        xml = _decode_feed_body(body)
        items, _ = parse_rss_xml(xml, default_source=default_source)
        return items, None
    except ET.ParseError as e:
        return [], f"RSS 解析失败 {url}: {e}"
