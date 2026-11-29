import streamlit as st
import pandas as pd

st.set_page_config(page_title="マーケ数値管理 App", layout="wide")
st.title("📊 講座LP マーケ数値管理 App")

# 基準日（ダミーデータの「現在」とみなす日）
AS_OF_DATE = pd.to_datetime("2026-10-31")

@st.cache_data
def load_data():
    master = pd.read_csv("data/course_master.csv")
    ga4 = pd.read_csv("data/ga4_daily.csv")
    ads = pd.read_csv("data/ads_daily.csv")
    apps = pd.read_csv("data/applications_daily.csv")

    # 日付形式の統一
    ga4["date"] = pd.to_datetime(ga4["date"].astype(str), format="%Y%m%d")
    ads["date"] = pd.to_datetime(ads["date"])
    apps["date"] = pd.to_datetime(apps["date"])
    master["recruitment_start"] = pd.to_datetime(master["recruitment_start"])
    master["recruitment_end"] = pd.to_datetime(master["recruitment_end"])

    return master, ga4, ads, apps

master, ga4, ads, apps = load_data()

st.caption(f"基準日: {AS_OF_DATE.strftime('%Y-%m-%d')} / 取り込み済みデータ: 4種類（マスタ・GA4・広告・本申込）")

# --- 必須要件 M-3: 講座ごとの目標進捗・ギャップの可視化 ---
st.subheader("1. 講座・募集回ごとの目標進捗とペース一覧")

# 募集回ごとの実績申込数を集計
app_summary = apps.groupby("term_id", as_index=False)["applications"].sum()
progress_df = pd.merge(master, app_summary, on="term_id", how="left")
progress_df["applications"] = progress_df["applications"].fillna(0).astype(int)

# 達成率・ギャップ・期間経過率・ペース判定の計算
progress_df["達成率(%)"] = (progress_df["applications"] / progress_df["target_applications"] * 100).round(1)
progress_df["残数(ギャップ)"] = progress_df["target_applications"] - progress_df["applications"]

def calc_status(row):
    start = row["recruitment_start"]
    end = row["recruitment_end"]
    if AS_OF_DATE > end:
        elapsed_ratio = 1.0
        state = "募集終了"
    elif AS_OF_DATE < start:
        elapsed_ratio = 0.0
        state = "募集前"
    else:
        total_days = (end - start).days + 1
        elapsed_days = (AS_OF_DATE - start).days + 1
        elapsed_ratio = elapsed_days / total_days
        state = "募集中"

    expected_rate = elapsed_ratio * 100
    actual_rate = row["達成率(%)"]
    pace_diff = round(actual_rate - expected_rate, 1)

    if state == "募集終了":
        alert = "✅ 達成" if actual_rate >= 100 else "⚠️ 未達終了"
    else:
        alert = "🚨 遅延アラート" if pace_diff < -5.0 else "🟢 順調"

    return pd.Series([state, round(expected_rate, 1), pace_diff, alert])

progress_df[["状態", "期間経過率(%)", "ペース乖離(pt)", "ステータス"]] = progress_df.apply(calc_status, axis=1)

display_cols = [
    "course_name", "term_id", "term_name", "状態",
    "target_applications", "applications", "残数(ギャップ)",
    "達成率(%)", "期間経過率(%)", "ペース乖離(pt)", "ステータス"
]
rename_map = {
    "course_name": "講座名",
    "term_id": "募集回ID",
    "term_name": "募集回",
    "target_applications": "目標申込数",
    "applications": "現在申込数",
}

st.dataframe(
    progress_df[display_cols].rename(columns=rename_map),
    use_container_width=True,
    hide_index=True
)