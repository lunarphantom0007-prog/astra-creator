"""Free public-web search and Wikimedia fallback for ASTRA."""
import requests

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
          headers={"User-Agent":"ASTRA-Creator-Studio/0.3"},timeout=15)
        r.raise_for_status()
        for x in r.json().get("query",{}).get("search",[]):
            title=x.get("title","")
            out.append({"title":title,"body":x.get("snippet","").replace("<span class=\"searchmatch\">","").replace("</span>",""),
              "href":"https://en.wikipedia.org/wiki/"+title.replace(" ","_"),"source":"Wikipedia"})
    except Exception: pass
    return out[:limit]

def trend_ideas(niche, audience):
    query=f"{niche} trending topics India {audience}"
    return search_web(query,8)
