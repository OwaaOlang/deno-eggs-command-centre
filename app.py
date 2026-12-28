import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="T-Eggs Command Centre", layout="wide")

df = pd.read_csv("data/demo_sales.csv", parse_dates=["Date"])
df["Revenue"] = df["Sold"] * df["Price"]
df["Collected"] = df["Cash"] + df["MobileMoney"]
df["MoneyDiff"] = df["Collected"] + df["Credit"] - df["Revenue"]
df["StockDiff"] = df["Opening"] + df["Received"] - df["Sold"] - df["Broken"] - df["Closing"]
df["BreakagePct"] = df["Broken"] / (df["Sold"] + df["Broken"]) * 100

latest = df["Date"].max()

st.title("🥚 T-Eggs Command Centre")
st.caption(f"All 4 branches • 30 seconds • From anywhere • Latest report: {latest.date()}")

period = st.radio("Period", ["Today", "Last 7 Days", "Last 30 Days"], horizontal=True)
days = {"Today": 1, "Last 7 Days": 7, "Last 30 Days": 30}[period]
start = latest - pd.Timedelta(days=days - 1)
data = df[df["Date"].between(start, latest)]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sales", f"UGX {data['Revenue'].sum()/1e6:,.1f}M")
c2.metric("Trays Sold", f"{data['Sold'].sum():,}")
c3.metric("Cash Collected", f"UGX {data['Collected'].sum()/1e6:,.1f}M")
c4.metric("Credit Given", f"UGX {data['Credit'].sum()/1e6:,.1f}M")

st.subheader("Branch Ranking")
branch = data.groupby("Branch").agg(
    Sales=("Revenue", "sum"),
    Trays=("Sold", "sum"),
    Credit=("Credit", "sum"),
    Broken=("Broken", "sum"),
).reset_index()
branch["Credit %"] = branch["Credit"] / branch["Sales"] * 100
branch["Breakage %"] = branch["Broken"] / (branch["Trays"] + branch["Broken"]) * 100
branch = branch.sort_values("Sales", ascending=False)

def status(row):
    if row["Breakage %"] > 2 or row["Credit %"] > 22:
        return "🔴 Check"
    if row["Breakage %"] > 1.4 or row["Credit %"] > 18:
        return "🟡 Watch"
    return "🟢 Good"

branch["Status"] = branch.apply(status, axis=1)
st.dataframe(
    branch.style.format({
        "Sales": "UGX {:,.0f}", "Credit": "UGX {:,.0f}",
        "Credit %": "{:.1f}%", "Breakage %": "{:.2f}%"
    }),
    use_container_width=True, hide_index=True
)

st.subheader("🚨 CEO Alerts")
alerts = []
recent = df[df["Date"] > latest - pd.Timedelta(days=7)]

for _, r in recent[recent["MoneyDiff"] != 0].iterrows():
    alerts.append(f"🔴 {r['Branch']} {r['Date'].date()}: Money mismatch UGX {abs(r['MoneyDiff']):,.0f}")

for _, r in branch.iterrows():
    if r["Breakage %"] > 2:
        alerts.append(f"🔴 {r['Branch']}: Breakage {r['Breakage %']:.2f}% is too high")
    if r["Credit %"] > 22:
        alerts.append(f"🟡 {r['Branch']}: Credit is {r['Credit %']:.1f}% of sales")

# Declining branch: last 7 days vs previous 7
for b in df["Branch"].unique():
    bdf = df[df["Branch"] == b]
    last7 = bdf[bdf["Date"] > latest - pd.Timedelta(days=7)]["Sold"].mean()
    prev7 = bdf[bdf["Date"].between(latest - pd.Timedelta(days=13), latest - pd.Timedelta(days=7))]["Sold"].mean()
    change = (last7 - prev7) / prev7 * 100
    if change < -5:
        alerts.append(f"🟡 {b}: Sales down {abs(change):.1f}% vs previous week")

if alerts:
    for a in alerts:
        st.warning(a)
else:
    st.success("🟢 All branches good. No action needed.")

st.subheader("Sales Trend, Last 30 Days")
trend = df[df["Date"] > latest - pd.Timedelta(days=30)]
fig = px.line(trend, x="Date", y="Revenue", color="Branch", markers=False)
fig.update_layout(yaxis_title="Sales (UGX)", xaxis_title="")
st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("🔎 Branch Detail")
selected = st.selectbox("Select branch", sorted(df["Branch"].unique()))
bdata = data[data["Branch"] == selected]

b1, b2, b3, b4 = st.columns(4)
b1.metric("Branch Sales", f"UGX {bdata['Revenue'].sum()/1e6:,.1f}M")
b2.metric("Trays Sold", f"{bdata['Sold'].sum():,}")
b3.metric("Closing Stock", f"{int(df[df['Branch']==selected].iloc[-1]['Closing']):,} trays")
b4.metric("Broken", f"{bdata['Broken'].sum():,}")

st.dataframe(
    bdata[["Date", "Opening", "Received", "Sold", "Broken", "Closing", "Revenue", "Collected", "Credit"]]
    .sort_values("Date", ascending=False),
    use_container_width=True, hide_index=True
)

st.divider()
st.subheader("📝 Daily Entry, Branch Staff")
st.caption("Staff enter only. They do not see CEO totals.")

prices = {"Branch A": 13500, "Branch B": 13500, "Branch C": 13000, "Branch D": 13000}

with st.form("entry_form"):
    entry_branch = st.selectbox("Branch", list(prices.keys()))
    entry_date = st.date_input("Date")
    opening = st.number_input("Opening trays", min_value=0, step=1)
    received = st.number_input("Received trays", min_value=0, step=1)
    sold = st.number_input("Sold trays", min_value=0, step=1)
    broken = st.number_input("Broken trays", min_value=0, step=1)
    closing = st.number_input("Closing trays counted", min_value=0, step=1)
    cash = st.number_input("Cash UGX", min_value=0, step=1000)
    mobile = st.number_input("Mobile Money UGX", min_value=0, step=1000)
    credit = st.number_input("Credit UGX", min_value=0, step=1000)
    submitted = st.form_submit_button("Submit Report")

if submitted:
    expected_closing = opening + received - sold - broken
    expected_money = sold * prices[entry_branch]
    entered_money = cash + mobile + credit
    duplicate = ((df["Branch"] == entry_branch) & (df["Date"].dt.date == entry_date)).any()

    if duplicate:
        st.error("❌ Duplicate: This branch already reported for this date. Admin must edit.")
    elif closing != expected_closing:
        st.error(f"❌ Stock mismatch: Expected closing {expected_closing}, you entered {closing}")
    elif entered_money != expected_money:
        st.error(f"❌ Money mismatch: Expected UGX {expected_money:,}, entered UGX {entered_money:,}")
    else:
        new_row = pd.DataFrame([{
            "Date": entry_date, "Branch": entry_branch, "Price": prices[entry_branch],
            "Opening": opening, "Received": received, "Sold": sold, "Broken": broken,
            "Closing": closing, "Cash": cash, "MobileMoney": mobile, "Credit": credit
        }])
        new_row.to_csv("data/demo_sales.csv", mode="a", header=False, index=False)
        st.success("✅ Report submitted and balanced.")
        st.rerun()

st.divider()
st.subheader("📱 WhatsApp Daily Summary")
today = df[df["Date"] == latest]
summary = f"""🥚 T-EGGS DAILY SUMMARY
Date: {latest.date()}

Sales: UGX {today['Revenue'].sum():,.0f}
Trays: {today['Sold'].sum():,}
Collected: UGX {today['Collected'].sum():,.0f}
Credit: UGX {today['Credit'].sum():,.0f}
Broken: {today['Broken'].sum()} trays

Best: {today.loc[today['Revenue'].idxmax(), 'Branch']}
Check alerts in Command Centre."""
st.code(summary, language=None) 