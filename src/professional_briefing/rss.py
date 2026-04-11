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


def _first_channel(root: ET.Element) -> ET.Element | None:
    for ch in list(root):
        if _local_tag(ch.tag).lower() == "channel":
            return ch
    return None


def _channel_title(channel_el: ET.Element | None, default_source: str) -> str:
    if channel_el is None:
        return default_source
    t = _child_text(channel_el, "title")
    return t if t else default_source


def _items_under_channel(channel_el: ET.Element) -> list[ET.Element]:
    item_els: list[ET.Element] = []
    for ch in list(channel_el):
        if _local_tag(ch.tag).lower() == "item":
            item_els.append(ch)
    return item_els


def _items_from_root_iter(root: ET.Element) -> list[ET.Element]:
    item_els: list[ET.Element] = []
    for el in root.iter():
        if _local_tag(el.tag).lower() == "item":
            item_els.append(el)
    return item_els


def _collect_item_elements(channel_el: ET.Element | None, root: ET.Element) -> list[ET.Element]:
    if channel_el is not None:
        return _items_under_channel(channel_el)
    return _items_from_root_iter(root)


def _first_enclosure_url(item_el: ET.Element) -> str | None:
    for ch in list(item_el):
        if _local_tag(ch.tag).lower() != "enclosure":
            continue
        u = ch.attrib.get("url")
        if u and str(u).strip().lower().startswith(("http://", "https://")):
            return str(u).strip()
    return None


def _item_to_rss_item(item_el: ET.Element, channel_title: str) -> RssItem | None:
    title = _child_text(item_el, "title") or ""
    link = _child_text(item_el, "link") or ""
    pub = _child_text(item_el, "pubDate") or _child_text(item_el, "published")
    enclosure_url = _first_enclosure_url(item_el)
    if not (title and link):
        return None
    return RssItem(
        title=title.strip(),
        link=link.strip(),
        source=channel_title,
        published=pub,
        enclosure_url=enclosure_url,
    )


def parse_rss_xml(xml: str, *, default_source: str) -> tuple[list[RssItem], str]:
    root = ET.fromstring(xml)
    channel_el = _first_channel(root)
    channel_title = _channel_title(channel_el, default_source)
    item_els = _collect_item_elements(channel_el, root)
    items: list[RssItem] = []
    for it in item_els:
        row = _item_to_rss_item(it, channel_title)
        if row is not None:
            items.append(row)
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
