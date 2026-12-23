"""Free public-web search and live India trend discovery for ASTRA."""
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus

TRENDS_NAMESPACE = {"ht": "https://trends.google.com/trending/rss"}

def parse_google_trends_rss(xml_text, limit=10):
    """Parse Google's public India Trending Now RSS without treating traffic buckets as counts."""
    try:
        root=ET.fromstring(xml_text)
        channel=root.find("channel")
        if channel is None:
            return []
        results=[]
        for item in channel.findall("item")[:limit]:
            title=(item.findtext("title") or "").strip()
            if not title:
                continue
            traffic=(item.findtext("ht:approx_traffic",default="",namespaces=TRENDS_NAMESPACE) or "").strip()
            published=(item.findtext("pubDate") or "").strip()
            news=item.findall("ht:news_item",TRENDS_NAMESPACE)
            news_title=""; news_url=""; news_source=""
            if news:
                news_title=(news[0].findtext("ht:news_item_title",default="",namespaces=TRENDS_NAMESPACE) or "").strip()
                news_url=(news[0].findtext("ht:news_item_url",default="",namespaces=TRENDS_NAMESPACE) or "").strip()
                news_source=(news[0].findtext("ht:news_item_source",default="",namespaces=TRENDS_NAMESPACE) or "").strip()
            details=[]
            if traffic: details.append(f"Google Trends traffic bucket: {traffic} (approximate, not an exact search count)")
            if published: details.append(f"Started: {published}")
            if news_title: details.append(f"Related coverage: {news_title}"+(f" — {news_source}" if news_source else ""))
            results.append({
              "title":title,
              "body":" · ".join(details) or "Currently listed in Google Trends India.",
              "href":news_url or f"https://trends.google.com/trends/explore?geo=IN&q={quote_plus(title)}",
              "source":"Google Trends India",
              "traffic":traffic,
              "published":published
            })
        return results
    except (ET.ParseError, TypeError, ValueError):
        return []

def google_trends_india(limit=10):
    try:
        response=requests.get("https://trends.google.com/trending/rss",params={"geo":"IN"},
          headers={"User-Agent":"ASTRA-Creator-Studio/0.5 (trend discovery)","Accept":"application/rss+xml, application/xml"},
          timeout=15)
        response.raise_for_status()
        return parse_google_trends_rss(response.text,limit)
    except Exception:
        return []

def search_web(query, limit=8):
    out=[]
    try:
        from ddgs import DDGS
        with DDGS() as ddgs:
            for x in ddgs.text(query,max_results=limit):
                out.append({"title":x.get("title","Search result"),"body":x.get("body",""),
                  "href":x.get("href",""),"source":"DuckDuckGo"})
    except Exception:
        pass
    if out: return out[:limit]
    try:
        r=requests.get("https://en.wikipedia.org/w/api.php",
          params={"action":"query","list":"search","srsearch":query,"format":"json","srlimit":limit},
          headers={"User-Agent":"ASTRA-Creator-Studio/0.5"},timeout=15)
        r.raise_for_status()
        for x in r.json().get("query",{}).get("search",[]):
            title=x.get("title","")
            out.append({"title":title,"body":x.get("snippet","").replace("<span class=\"searchmatch\">","").replace("</span>",""),
              "href":"https://en.wikipedia.org/wiki/"+title.replace(" ","_"),"source":"Wikipedia"})
    except Exception: pass
    return out[:limit]

def trend_ideas(niche, audience):
    """Combine real-time India trend signals with niche-specific research leads."""
    live=google_trends_india(10)
    niche_leads=search_web(f"{niche} India popular stories audience {audience}",6)
    for item in niche_leads:
        item["source"]=item.get("source","Web discovery")+" · niche research"
    return live+niche_leads
