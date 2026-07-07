import json, time, random
from pathlib import Path
from datetime import datetime, timezone
import requests, pandas as pd
from config import APPS, APP_TERMS, MARKETS, PERIODS

BASE="https://trends.google.com/trends/api"
HEADERS={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/150 Safari/537.36"}
DATA=Path("data"); DATA.mkdir(exist_ok=True)

def parse(text):
    i=text.find("{")
    if i<0: raise ValueError("No JSON returned")
    return json.loads(text[i:])

def get_widget(words, geo, timeframe, widget_id):
    req={"comparisonItem":[{"keyword":w,"geo":geo,"time":timeframe} for w in words],"category":0,"property":""}
    params={"hl":"en-IN","tz":"-330","req":json.dumps(req)}
    with requests.Session() as s:
        s.headers.update(HEADERS)
        r=s.get(f"{BASE}/explore",params=params,timeout=45); r.raise_for_status()
        payload=parse(r.text)
        widget=next(w for w in payload["widgets"] if w["id"]==widget_id)
        time.sleep(random.uniform(3.0,5.0))
        endpoint="multiline" if widget_id=="TIMESERIES" else "relatedsearches"
        r=s.get(f"{BASE}/widgetdata/{endpoint}",params={"hl":"en-IN","tz":"-330","req":json.dumps(widget["request"]),"token":widget["token"]},timeout=45)
        r.raise_for_status()
        return parse(r.text)

def retry(fn, attempts=4):
    last=None
    for n in range(attempts):
        try: return fn()
        except Exception as e:
            last=e
            time.sleep((2**n)*15 + random.uniform(2,8))
    raise last

def timeseries(words,geo,timeframe):
    p=retry(lambda:get_widget(words,geo,timeframe,"TIMESERIES"))
    rows=[]
    for x in p["default"]["timelineData"]:
        row={"date":pd.to_datetime(int(x["time"]),unit="s",utc=True)}
        for i,w in enumerate(words): row[w]=x["value"][i]
        rows.append(row)
    return pd.DataFrame(rows)

def related(term,geo,timeframe):
    p=retry(lambda:get_widget([term],geo,timeframe,"RELATED_QUERIES"))
    rows=[]
    for ranked in p.get("default",{}).get("rankedList",[]):
        kind="Top" if ranked.get("rankedKeyword") and ranked is p.get("default",{}).get("rankedList",[None])[0] else "Rising"
        for x in ranked.get("rankedKeyword",[]):
            rows.append({"query":x.get("query",""),"value":x.get("value",0),"formatted_value":x.get("formattedValue",""),"trend_type":kind})
    # Google generally returns top list first, rising list second
    rl=p.get("default",{}).get("rankedList",[])
    rows=[]
    for idx, ranked in enumerate(rl):
        for x in ranked.get("rankedKeyword",[]):
            rows.append({"query":x.get("query",""),"value":x.get("value",0),"formatted_value":x.get("formattedValue",""),"trend_type":"Top" if idx==0 else "Rising"})
    return pd.DataFrame(rows)

def collect_market(label,geo,period_label,timeframe):
    # Two comparison batches joined with JioHotstar anchor
    a_terms=[APP_TERMS[x] for x in APPS[:5]]
    b_terms=[APP_TERMS[APPS[0]]] + [APP_TERMS[x] for x in APPS[5:]]
    a=timeseries(a_terms,geo,timeframe); time.sleep(8)
    b=timeseries(b_terms,geo,timeframe)
    out=pd.DataFrame({"date":a["date"]})
    for app,term in zip(APPS[:5],a_terms): out[app]=a[term]
    scale=max(a[a_terms[0]].mean(),.01)/max(b[b_terms[0]].mean(),.01)
    for app,term in zip(APPS[5:],b_terms[1:]): out[app]=(b[term]*scale).clip(upper=100)
    out.to_csv(DATA/f"visibility_{geo}_{period_label.replace(' ','_')}.csv",index=False)

    keyword_frames=[]
    for app in APPS:
        time.sleep(8)
        try:
            q=related(APP_TERMS[app],geo,timeframe)
            if not q.empty:
                q["app"]=app; q["market"]=label; q["period"]=period_label
                keyword_frames.append(q)
        except Exception as e:
            print("related query failed",app,label,period_label,e)
    if keyword_frames:
        pd.concat(keyword_frames,ignore_index=True).to_csv(DATA/f"keywords_{geo}_{period_label.replace(' ','_')}.csv",index=False)

def main():
    success=[]
    for label,geo in MARKETS.items():
        for period_label,timeframe in PERIODS.items():
            try:
                collect_market(label,geo,period_label,timeframe)
                success.append(f"{label} / {period_label}")
            except Exception as e:
                print("collection failed",label,period_label,e)
            time.sleep(15)
    meta={"last_attempt_utc":datetime.now(timezone.utc).isoformat(),"successful_datasets":success}
    if success: meta["last_success_utc"]=datetime.now(timezone.utc).isoformat()
    old={}
    mp=DATA/"metadata.json"
    if mp.exists():
        try: old=json.loads(mp.read_text())
        except: pass
    if "last_success_utc" not in meta and "last_success_utc" in old: meta["last_success_utc"]=old["last_success_utc"]
    mp.write_text(json.dumps(meta,indent=2))
    if not success: raise SystemExit("No datasets refreshed; cached files remain untouched.")
if __name__=="__main__": main()
