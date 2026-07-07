import json
from pathlib import Path
import pandas as pd, plotly.express as px, streamlit as st
from config import APPS, MARKETS
from news_fetcher import fetch_news

st.set_page_config(page_title="OTT Search Intelligence Radar",page_icon="📡",layout="wide",initial_sidebar_state="collapsed")
st.markdown("""<style>.block-container{padding-top:1rem;max-width:1500px}div[data-testid="stMetric"]{border:1px solid rgba(128,128,128,.24);padding:16px;border-radius:16px}div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px}</style>""",unsafe_allow_html=True)
DATA=Path("data")

def intent(q):
    q=q.lower()
    if any(x in q for x in ["free","price","plan","cost"]):return "Price"
    if any(x in q for x in ["subscription","subscribe","membership"]):return "Purchase"
    if any(x in q for x in ["live","ipl","cricket","sports"]):return "Sports / Live"
    if any(x in q for x in ["login","app","tv","download"]):return "Navigation / Device"
    if any(x in q for x in ["problem","not working","error","cancel"]):return "Support"
    return "Content / Discovery"

def theme(t):
    t=t.lower()
    rules={"Sports":["ipl","cricket","match","sports"],"Partnership":["partner","bundle","tie-up","collaboration"],"Pricing":["price","subscription","free","discount","plan"],"Technology":[" ai ","technology","platform"," app "],"Financial":["revenue","profit","loss","earnings"],"Leadership":["ceo","chief","appoint","leadership"],"Marketing":["campaign","influencer","advertising","marketing"],"Content Launch":["launch","series","film","movie","show","original","release","trailer"]}
    for k,v in rules.items():
        if any(x in " "+t+" " for x in v):return k
    return "General / PR"

def touch(t):
    t=t.lower()
    rules={"Telecom / Recharge":["airtel","recharge","telecom","prepaid","postpaid"],"Sports / Live Events":["ipl","cricket","match","sports"],"YouTube / Video":["youtube","trailer","teaser"],"Instagram / Social":["instagram","social media","reel","facebook"],"Smart TV / CTV":["smart tv","android tv","connected tv","tv app"],"Device / OEM":["fire tv","chromecast","apple tv","samsung","lg tv"],"Creator / Influencer":["influencer","creator","brand ambassador"],"Partnership / Bundle":["partnership","partnered","bundle","tie-up","collaboration"],"App / Mobile":["play store","app store","mobile app"]}
    for k,v in rules.items():
        if any(x in t for x in v):return k
    return "News / PR"

@st.cache_data(ttl=1800)
def news():return fetch_news()

st.title("📡 OTT Search Intelligence Radar")
st.caption("Measured search-interest data, customer search queries, market reach and competitor media intelligence.")

a,b=st.columns(2)
market=a.radio("Market",["Tamil Nadu","India"],horizontal=True)
period=b.radio("Period",["Past 7 Days","Past 30 Days","Past 90 Days"],horizontal=True)
geo=MARKETS[market]; suffix=period.replace(" ","_")
vf=DATA/f"visibility_{geo}_{suffix}.csv"; kf=DATA/f"keywords_{geo}_{suffix}.csv"

meta={}
if (DATA/"metadata.json").exists():
    try:meta=json.loads((DATA/"metadata.json").read_text())
    except:pass
updated=meta.get("last_success_utc","No successful collection yet")
st.caption(f"Search data last successfully updated: {updated}")

vis=pd.read_csv(vf) if vf.exists() else pd.DataFrame()
kw=pd.read_csv(kf) if kf.exists() else pd.DataFrame()
if not vis.empty: vis["date"]=pd.to_datetime(vis["date"])

if not vis.empty:
    cur=vis[APPS].tail(3).mean().sort_values(ascending=False)
    changes={}
    for x in APPS:
        s=vis[x].astype(float);h=max(1,len(s)//2);old,new=s.iloc[:h].mean(),s.iloc[h:].mean()
        changes[x]=0 if old==0 else (new-old)/old*100
    visible=cur.index[0]; rising=max(changes,key=changes.get)
else: visible=rising="No cached data";changes={}

if not kw.empty:
    kw["Intent"]=kw["query"].apply(intent)
    rising_kw=kw[kw["trend_type"]=="Rising"].copy()
    top_search=(kw.sort_values("value",ascending=False).iloc[0]["query"] if len(kw) else "—")
    top_rising=(rising_kw.sort_values("value",ascending=False).iloc[0]["query"] if len(rising_kw) else "—")
else: top_search=top_rising="No cached data"

m1,m2,m3,m4=st.columns(4)
m1.metric("Most Visible App",visible)
m2.metric("Fastest Rising App",rising,f"{changes.get(rising,0):.1f}%" if rising in changes else None)
m3.metric("Top Customer Search",top_search)
m4.metric("Top Rising Search",top_rising)

with st.container(border=True):
    st.subheader(f"OTT App Search Visibility Trend — {market}")
    st.caption("Relative Google Trends search-interest index (0–100), not absolute search volume.")
    if vis.empty:st.warning("No cached search dataset yet. Run the GitHub Actions collector once.")
    else:
        long=vis.melt(id_vars="date",value_vars=APPS,var_name="App",value_name="Search Visibility Index")
        fig=px.line(long,x="date",y="Search Visibility Index",color="App")
        fig.update_layout(height=520,hovermode="x unified",xaxis_title="Date",yaxis_title="Search Visibility Index (0–100)")
        st.plotly_chart(fig,use_container_width=True)

t1,t2,t3,t4=st.tabs(["🔥 Search Intelligence","📱 App Intelligence","🎯 Market Reach","📰 Competitor News"])
with t1:
    selected=st.selectbox("OTT app",APPS)
    q=kw[kw["app"]==selected].copy() if not kw.empty else pd.DataFrame()
    c1,c2=st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Top Trends")
            if q.empty:st.info("No cached customer-query data yet.")
            else:
                z=q[q["trend_type"]=="Rising"].sort_values("value",ascending=False)[["query","formatted_value","Intent"]]
                z.columns=["Trending Customer Search","Growth / Trend","Intent"]
                st.dataframe(z.head(20),use_container_width=True,hide_index=True,height=390)
    with c2:
        with st.container(border=True):
            st.subheader("User Search Keywords")
            st.caption("Actual related queries returned for the selected OTT app and market; not extracted from news.")
            if q.empty:st.info("No cached customer-query data yet.")
            else:
                z=q.sort_values(["trend_type","value"],ascending=[True,False])[["query","trend_type","value","formatted_value","Intent"]]
                z.columns=["User Search Keyword","Query Type","Interest / Trend Value","Google Trend Label","Intent"]
                st.dataframe(z.head(50),use_container_width=True,hide_index=True,height=390)
    with st.container(border=True):
        st.subheader("Search Opportunities")
        if not q.empty:
            z=q[(q["trend_type"]=="Rising") & (q["Intent"].isin(["Content / Discovery","Price","Sports / Live"]))].sort_values("value",ascending=False)
            st.dataframe(z[["query","formatted_value","Intent"]].rename(columns={"query":"Opportunity Search","formatted_value":"Growth / Trend"}),use_container_width=True,hide_index=True)

with t2:
    with st.container(border=True):
        st.subheader("App Visibility Ranking")
        if vis.empty:st.info("No cached visibility data yet.")
        else:
            rows=[[i+1,x,round(v,1),round(changes[x],1),"↑ Rising" if changes[x]>10 else "↓ Falling" if changes[x]<-10 else "→ Stable"] for i,(x,v) in enumerate(cur.items())]
            st.dataframe(pd.DataFrame(rows,columns=["Rank","App","Visibility Index","Change %","Direction"]),use_container_width=True,hide_index=True)

n=news();days={"Past 7 Days":7,"Past 30 Days":30,"Past 90 Days":90}[period]
pn=n[n["published"]>=pd.Timestamp.now(tz="UTC")-pd.Timedelta(days=days)].copy()
pn["News Theme"]=pn["headline"].apply(theme);pn["Touchpoint"]=pn["headline"].apply(touch)

with t3:
    with st.container(border=True):
        st.subheader("Where Competitors Are Featured to Reach Customers")
        r=pn[["competitor","Touchpoint","headline","source","news_link"]].copy();r.columns=["Competitor","Touchpoint","Featured / Evidence","Source","Evidence Link"]
        st.dataframe(r,use_container_width=True,hide_index=True,height=540,column_config={"Evidence Link":st.column_config.LinkColumn("Evidence Link",display_text="View evidence")})

with t4:
    s1,s2,s3,s4=st.tabs(["News Table","Most Featured","Source Intelligence","Article Explorer"])
    with s1:
        z=pn[["competitor","headline","source","published","News Theme","news_link"]].copy();z.columns=["Competitor","News Headline","News Source","Published","News Theme","News Link"]
        st.dataframe(z,use_container_width=True,hide_index=True,height=560,column_config={"News Link":st.column_config.LinkColumn("News Link",display_text="View article")})
    with s2:
        total=pn.groupby("competitor").size().rename("Total News Features");unique=pn.groupby("competitor")["source"].nunique().rename("Unique News Sources");cs=pn.groupby(["competitor","source"]).size().reset_index(name="Features");top=cs.sort_values(["competitor","Features"],ascending=[True,False]).groupby("competitor").first()
        rank=pd.concat([total,unique],axis=1).join(top[["source","Features"]]).reset_index();rank.columns=["Competitor","Total News Features","Unique News Sources","Top Source","Features in Top Source"];rank["Top Source Share %"]=(rank["Features in Top Source"]/rank["Total News Features"]*100).round(1);rank["Media Spread"]=rank["Top Source Share %"].apply(lambda x:"Concentrated" if x>=35 else "Moderate" if x>=20 else "Broad");rank=rank.sort_values("Total News Features",ascending=False).reset_index(drop=True);rank.insert(0,"Rank",range(1,len(rank)+1))
        st.dataframe(rank,use_container_width=True,hide_index=True)
    with s3:
        si=pn.groupby(["competitor","source"]).agg(Features=("headline","size"),Latest_Feature=("published","max")).reset_index().sort_values("Features",ascending=False);si.columns=["Competitor","News Source","Number of Features","Latest Feature"]
        st.dataframe(si,use_container_width=True,hide_index=True,height=520)
    with s4:
        x,y=st.columns(2);comp=x.selectbox("Competitor",APPS,key="newscomp");sources=sorted(pn[pn["competitor"]==comp]["source"].unique())
        if sources:
            src=y.selectbox("News source",sources);art=pn[(pn["competitor"]==comp)&(pn["source"]==src)][["headline","published","News Theme","news_link"]].copy();art.columns=["Headline","Published","News Theme","Link"]
            st.dataframe(art,use_container_width=True,hide_index=True,height=500,column_config={"Link":st.column_config.LinkColumn("Link",display_text="View article")})
        else:st.info("No articles in selected period.")
