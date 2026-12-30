import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Deno-Eggs Command Centre", layout="wide")

PRICES = {"Branch A": 13500, "Branch B": 13500, "Branch C": 13000, "Branch D": 13000}
EGGS_PER_TRAY = 30

df = pd.read_csv("data/demo_sales.csv", parse_dates=["Date"])
df["Revenue"] = df["Sold"] * df["Price"]
df["Collected"] = df["Cash"] + df["MobileMoney"]
df["MoneyDiff"] = df["Collected"] + df["Credit"] - df["Revenue"]
df["StockDiffEggs"] = (
    df["Opening"] * EGGS_PER_TRAY + df["OpeningEggs"]
    + df["Received"] * EGGS_PER_TRAY
    - df["Sold"] * EGGS_PER_TRAY
    - df["BrokenEggs"]
    - (df["Closing"] * EGGS_PER_TRAY + df["ClosingEggs"])
)
latest = df["Date"].max()

def daily_entry():
    st.markdown("## 📝 Deno-Eggs Daily Entry")
    st.caption("Branch staff only. Broken counted as individual eggs, not full trays.")

    with st.form("entry_form"):
        branch = st.selectbox("Branch", list(PRICES.keys()))
        entry_date = st.date_input("Date", value=latest.date())
        opening = st.number_input("Opening full trays", min_value=0, step=1)
        opening_eggs = st.number_input("Opening loose eggs", min_value=0, max_value=29, step=1)
        received = st.number_input("Received trays", min_value=0, step=1)
        sold = st.number_input("Sold trays", min_value=0, step=1)
        broken_eggs = st.number_input("Broken eggs, individual count", min_value=0, step=1)
        closing = st.number_input("Closing full trays counted", min_value=0, step=1)
        closing_eggs = st.number_input("Closing loose eggs", min_value=0, max_value=29, step=1)
        cash = st.number_input("Cash UGX", min_value=0, step=1000)
        mobile = st.number_input("Mobile Money UGX", min_value=0, step=1000)
        credit = st.number_input("Credit UGX, hotels/homes paying later", min_value=0, step=1000)
        submitted = st.form_submit_button("Submit Report")

    if submitted:
        expected_closing_eggs = (
            opening * EGGS_PER_TRAY + opening_eggs
            + received * EGGS_PER_TRAY
            - sold * EGGS_PER_TRAY
            - broken_eggs
        )
        entered_closing_eggs = closing * EGGS_PER_TRAY + closing_eggs
        expected_money = sold * PRICES[branch]
        entered_money = cash + mobile + credit
        duplicate = ((df["Branch"] == branch) & (df["Date"].dt.date == entry_date)).any()

        if duplicate:
            st.error("❌ Duplicate: This branch already reported for this date. Admin must edit.")
        elif entered_closing_eggs != expected_closing_eggs:
            diff = entered_closing_eggs - expected_closing_eggs
            st.error(f"❌ Stock mismatch: Difference is {diff} eggs. Recount closing stock and broken eggs.")
        elif entered_money != expected_money:
            st.error(f"❌ Money mismatch: Expected UGX {expected_money:,}, entered UGX {entered_money:,}")
        else:
            st.success("✅ Balanced. Demo mode: report not saved. Real system saves with staff login.")

view = st.sidebar.radio("View", ["CEO Dashboard", "Staff Entry"])
st.sidebar.caption("Demo data. Pilot will use staff and CEO logins.")

if view == "Staff Entry":
    daily_entry()
    st.stop()

st.markdown("## 🥚 T-Eggs Command Centre")
st.caption(f"All 4 branches • 30 seconds • From anywhere • Latest report: {latest.date()}")

period = st.radio("Period", ["Today", "Last 7 Days", "Last 30 Days"], horizontal=True)
days = {"Today": 1, "Last 7 Days": 7, "Last 30 Days": 30}[period]
data = df[df["Date"].between(latest - pd.Timedelta(days=days - 1), latest)]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Sales", f"UGX {data['Revenue'].sum()/1e6:,.1f}M")
c2.metric("Trays Sold", f"{data['Sold'].sum():,}")
c3.metric("Money Collected", f"UGX {data['Collected'].sum()/1e6:,.1f}M")
c4.metric("Credit Given", f"UGX {data['Credit'].sum()/1e6:,.1f}M")

st.subheader("Branch Ranking")
branch = data.groupby("Branch").agg(
    Sales=("Revenue", "sum"), Trays=("Sold", "sum"),
    Credit=("Credit", "sum"), BrokenEggs=("BrokenEggs", "sum"),
).reset_index()
branch["Credit %"] = branch["Credit"] / branch["Sales"] * 100
branch["Breakage %"] = branch["BrokenEggs"] / (branch["Trays"] * EGGS_PER_TRAY + branch["BrokenEggs"]) * 100
branch = branch.sort_values("Sales", ascending=False)

def status(row):
    if row["Breakage %"] > 0.20 or row["Credit %"] > 22:
        return "🔴 Check"
    if row["Breakage %"] > 0.13 or row["Credit %"] > 18:
        return "🟡 Watch"
    return "🟢 Good"

branch["Status"] = branch.apply(status, axis=1)
st.dataframe(
    branch[["Branch", "Sales", "Credit", "Credit %", "BrokenEggs", "Breakage %", "Status"]]
    .style.format({"Sales": "UGX {:,.0f}", "Credit": "UGX {:,.0f}",
                   "Credit %": "{:.1f}%", "Breakage %": "{:.2f}%"}),
    use_container_width=True, hide_index=True,
)

st.subheader("🚨 CEO Alerts")
alerts = []
recent = df[df["Date"] > latest - pd.Timedelta(days=7)]

for _, r in recent[recent["MoneyDiff"] != 0].iterrows():
    alerts.append(f"🔴 {r['Branch']} {r['Date'].date()}: Money mismatch UGX {abs(r['MoneyDiff']):,.0f}")
for _, r in recent[recent["StockDiffEggs"] != 0].iterrows():
    alerts.append(f"🔴 {r['Branch']} {r['Date'].date()}: Stock mismatch {abs(int(r['StockDiffEggs']))} eggs")

reported = set(df[df["Date"] == latest]["Branch"])
for b in sorted(set(df["Branch"]) - reported):
    alerts.append(f"🔴 {b}: Has not reported for {latest.date()}")

week = recent.groupby("Branch").agg(
    Sales=("Revenue", "sum"), Trays=("Sold", "sum"),
    Credit=("Credit", "sum"), BrokenEggs=("BrokenEggs", "sum"),
).reset_index()
week["Credit %"] = week["Credit"] / week["Sales"] * 100
week["Breakage %"] = week["BrokenEggs"] / (week["Trays"] * EGGS_PER_TRAY + week["BrokenEggs"]) * 100

for _, r in week.iterrows():
    if r["Breakage %"] > 0.20:
        alerts.append(f"🔴 {r['Branch']}: Breakage {r['Breakage %']:.2f}% last 7 days, {int(r['BrokenEggs'])} eggs broken")
    if r["Credit %"] > 22:
        alerts.append(f"🟡 {r['Branch']}: Credit is {r['Credit %']:.1f}% of sales last 7 days")

for b in sorted(df["Branch"].unique()):
    bdf = df[df["Branch"] == b]
    last7 = bdf[bdf["Date"] > latest - pd.Timedelta(days=7)]["Sold"].mean()
    prev7 = bdf[bdf["Date"].between(latest - pd.Timedelta(days=13),
                                     latest - pd.Timedelta(days=7))]["Sold"].mean()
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
fig = px.line(trend, x="Date", y="Revenue", color="Branch")
fig.update_layout(yaxis_title="Sales (UGX)", xaxis_title="")
st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("🔎 Branch Detail")
selected = st.selectbox("Select branch", sorted(df["Branch"].unique()))
bdata = data[data["Branch"] == selected].copy()
latest_branch = df[df["Branch"] == selected].sort_values("Date").iloc[-1]

b1, b2, b3, b4 = st.columns(4)
b1.metric("Branch Sales", f"UGX {bdata['Revenue'].sum()/1e6:,.1f}M")
b2.metric("Trays Sold", f"{bdata['Sold'].sum():,}")
b3.metric("Closing Stock", f"{int(latest_branch['Closing'])} trays + {int(latest_branch['ClosingEggs'])} eggs")
b4.metric("Broken Eggs", f"{bdata['BrokenEggs'].sum():,}")

bdata["Date"] = bdata["Date"].dt.date
st.dataframe(
    bdata[["Date", "Opening", "OpeningEggs", "Received", "Sold", "BrokenEggs",
           "Closing", "ClosingEggs", "Revenue", "Collected", "Credit"]]
    .sort_values("Date", ascending=False),
    use_container_width=True, hide_index=True,
)

st.divider()
st.subheader("🏨 Debtor Ledger, Who Owes T-Eggs?")
debtors = pd.DataFrame([
    {"Customer": "Hotel A", "Branch": "Branch B", "Due": latest - pd.Timedelta(days=11), "Trays": 320, "Amount": 4320000, "Paid": 1000000},
    {"Customer": "Hotel B", "Branch": "Branch A", "Due": latest - pd.Timedelta(days=2), "Trays": 210, "Amount": 2835000, "Paid": 0},
    {"Customer": "Restaurant C", "Branch": "Branch C", "Due": latest + pd.Timedelta(days=2), "Trays": 150, "Amount": 1950000, "Paid": 500000},
    {"Customer": "Home Customer D", "Branch": "Branch D", "Due": latest + pd.Timedelta(days=4), "Trays": 60, "Amount": 780000, "Paid": 0},
    {"Customer": "School E", "Branch": "Branch B", "Due": latest - pd.Timedelta(days=7), "Trays": 400, "Amount": 5400000, "Paid": 5400000},
])
debtors["Balance"] = debtors["Amount"] - debtors["Paid"]
debtors["Days Overdue"] = (latest - debtors["Due"]).dt.days.clip(lower=0)
debtors.loc[debtors["Balance"] == 0, "Days Overdue"] = 0

def debtor_status(row):
    if row["Balance"] == 0:
        return "🟢 Paid"
    if row["Days Overdue"] > 7:
        return "🔴 Overdue"
    if row["Days Overdue"] > 0:
        return "🟡 Due"
    return "🔵 Not Due"

debtors["Status"] = debtors.apply(debtor_status, axis=1)
outstanding = debtors[debtors["Balance"] > 0]

d1, d2, d3 = st.columns(3)
d1.metric("Total Outstanding", f"UGX {outstanding['Balance'].sum()/1e6:,.1f}M")
d2.metric("Overdue Amount", f"UGX {outstanding[outstanding['Days Overdue'] > 0]['Balance'].sum()/1e6:,.1f}M")
d3.metric("Customers Owing", f"{len(outstanding)}")

debtors["Due"] = debtors["Due"].dt.date
st.dataframe(
    debtors.sort_values("Balance", ascending=False)
    [["Customer", "Branch", "Due", "Trays", "Amount", "Paid", "Balance", "Days Overdue", "Status"]]
    .style.format({"Amount": "UGX {:,.0f}", "Paid": "UGX {:,.0f}", "Balance": "UGX {:,.0f}"}),
    use_container_width=True, hide_index=True,
)
st.caption("Demo customers. Real system: staff record hotel/home, due date and payments.")

st.divider()
st.subheader("📱 WhatsApp Daily Summary")
today = df[df["Date"] == latest]
summary = f"""🥚 T-EGGS DAILY SUMMARY
Date: {latest.date()}

Sales: UGX {today['Revenue'].sum():,.0f}
Trays: {today['Sold'].sum():,}
Collected: UGX {today['Collected'].sum():,.0f}
Credit: UGX {today['Credit'].sum():,.0f}
Broken: {today['BrokenEggs'].sum()} eggs
Outstanding Debtors: UGX {outstanding['Balance'].sum():,.0f}

Best: {today.loc[today['Revenue'].idxmax(), 'Branch']}
Check alerts in Command Centre."""
st.code(summary, language=None)