import pandas as pd
import numpy as np
import streamlit as st

DATA_PATH = "data.xlsx"

@st.cache_data
def load_all():
    xl = pd.ExcelFile(DATA_PATH)
    leads   = xl.parse("Leads_Master")
    posts   = xl.parse("Post_Metrics")
    scoring = xl.parse("Scoring_Dim")
    dim_cat = xl.parse("Category_Dim")
    cal     = xl.parse("Calendar")

    # ── Clean ─────────────────────────────────────────────────────────────────
    dim_cat["Category_ID"]    = dim_cat["Category_ID"].str.strip()
    dim_cat["Category_Name"]  = dim_cat["Category_Name"].str.strip().str.title()
    leads["Category_ID"]      = leads["Category_ID"].str.strip()
    leads["Handle"]           = leads["Handle"].str.strip()
    posts["Handle"]           = posts["Handle"].str.strip()
    posts["Post_Date"]        = pd.to_datetime(posts["Post_Date"], errors="coerce")
    posts["Year"]             = posts["Post_Date"].dt.year
    posts["Month"]            = posts["Post_Date"].dt.to_period("M").dt.to_timestamp()
    posts["MonthLabel"]       = posts["Post_Date"].dt.strftime("%b %Y")
    posts["Quarter"]          = posts["Post_Date"].dt.to_period("Q").astype(str)

    # ── Attach scoring (row-aligned) ─────────────────────────────────────────
    leads["Lead_Quality"]        = scoring["Quality_Label"].str.strip().str.title().values
    leads["Action_Recommended"]  = scoring["Action_Recommended"].str.strip().str.title().values
    leads["Score_Range"]         = scoring["Score_Range"].str.strip().values
    leads["Priority_Level"]      = leads["Lead_Quality"].map({"High":"P1","Medium":"P2","Low":"P3"})

    # ── Lead Score: formula blended with range midpoint ──────────────────────
    max_fol  = leads["Follower_Count"].max()
    cat_saas = dim_cat.set_index("Category_ID")["SaaS_Relevance_Weight"]
    leads["SaaS_W"] = leads["Category_ID"].map(cat_saas).fillna(0.5)
    raw = (
        leads["Engagement_Rate"] / leads["Engagement_Rate"].max() * 40
        + leads["Follower_Count"] / max_fol * 30
        + leads["SaaS_W"] * 10
    )
    def mid(r):
        lo, hi = map(int, str(r).split("-"))
        return (lo + hi) / 2
    leads["Lead_Score"] = (raw * 0.5 + leads["Score_Range"].apply(mid) * 0.5).round(1)

    # ── Derived fields ────────────────────────────────────────────────────────
    def tier(f):
        if f < 50_000:   return "Nano"
        if f < 200_000:  return "Micro"
        if f < 500_000:  return "Mid"
        if f < 1_000_000:return "Macro"
        return "Mega"
    leads["Tier"]     = leads["Follower_Count"].apply(tier)
    leads["FF_Ratio"] = (leads["Following_Count"] / leads["Follower_Count"]).round(4)

    # ── Join dims ─────────────────────────────────────────────────────────────
    leads = leads.merge(dim_cat, on="Category_ID", how="left")
    hmap  = leads[["Handle","Category_Name","Lead_Quality","Lead_Score",
                   "Engagement_Rate","Tier"]].drop_duplicates("Handle")
    posts = posts.merge(hmap, on="Handle", how="left")

    def sent_label(s):
        if s < -0.2: return "Negative"
        if s < 0.2:  return "Neutral"
        return "Positive"
    posts["Sent_Label"] = posts["Sentiment_Score"].apply(sent_label)

    return leads, posts, dim_cat

@st.cache_data
def summary_kpis(leads_df, posts_df):
    hq  = (leads_df["Lead_Quality"] == "High").sum()
    med = (leads_df["Lead_Quality"] == "Medium").sum()
    low = (leads_df["Lead_Quality"] == "Low").sum()
    yr  = posts_df.groupby("Year")["Engagement"].sum()
    yoy = ((yr.iloc[-1]-yr.iloc[-2])/yr.iloc[-2]*100) if len(yr)>=2 else 0
    pos_pct = (posts_df["Sentiment_Score"]>0.2).mean()*100
    return {
        "n_leads":      len(leads_df),
        "n_posts":      len(posts_df),
        "avg_er":       round(leads_df["Engagement_Rate"].mean(), 2),
        "total_eng":    int(leads_df["Engagement"].sum()),
        "hq_leads":     int(hq),
        "med_leads":    int(med),
        "low_leads":    int(low),
        "hq_rate":      round(hq/len(leads_df)*100, 1),
        "avg_score":    round(leads_df["Lead_Score"].mean(), 1),
        "avg_likes":    round(posts_df["Likes"].mean(), 0),
        "avg_comments": round(posts_df["Comments"].mean(), 0),
        "avg_sent":     round(posts_df["Sentiment_Score"].mean(), 3),
        "pos_sent_pct": round(pos_pct, 1),
        "yoy_growth":   round(yoy, 1),
    }
