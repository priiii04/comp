from urllib.parse import quote_plus
import feedparser, pandas as pd
from config import NEWS_TERMS
def fetch_news(days=90):
    rows=[]
    for app,words in NEWS_TERMS.items():
        for word in words:
            u=f"https://news.google.com/rss/search?q={quote_plus(chr(34)+word+chr(34)+f' when:{days}d')}&hl=en-IN&gl=IN&ceid=IN:en"
            for x in feedparser.parse(u).entries:
                s=x.get("source",{}); source=s.get("title","Unknown") if isinstance(s,dict) else getattr(s,"title","Unknown")
                rows.append([app,x.get("title",""),source,x.get("published",""),x.get("link","")])
    d=pd.DataFrame(rows,columns=["competitor","headline","source","published","news_link"])
    if d.empty:return d
    d["published"]=pd.to_datetime(d["published"],errors="coerce",utc=True)
    return d.dropna(subset=["published"]).drop_duplicates(["competitor","headline"]).sort_values("published",ascending=False)
