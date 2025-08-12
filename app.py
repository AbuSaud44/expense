
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, date
import calendar
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import io
import os

st.set_page_config(page_title="لوحة التحكم - المصاريف اليومية", layout="wide")

DATA_PATH = "expenses.csv"

# -------------- Helpers --------------
def init_data():
    if not os.path.exists(DATA_PATH):
        df = pd.DataFrame(columns=["date","category","amount","notes"])
        df.to_csv(DATA_PATH, index=False)

def load_data():
    init_data()
    df = pd.read_csv(DATA_PATH)
    if not df.empty:
        # Ensure types
        df["date"] = pd.to_datetime(df["date"]).dt.date
        df["category"] = df["category"].astype(str)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
        df["notes"] = df["notes"].astype(str)
    return df

def save_data(df: pd.DataFrame):
    df.to_csv(DATA_PATH, index=False)

def month_name_to_num(name: str) -> int:
    months = {calendar.month_name[i]: i for i in range(1,13)}
    # Arabic names also supported if user types them manually (optional mapping)
    ar_map = {
        "يناير":1,"فبراير":2,"مارس":3,"أبريل":4,"ابريل":4,"مايو":5,"يونيو":6,
        "يوليو":7,"أغسطس":8,"اغسطس":8,"سبتمبر":9,"أكتوبر":10,"اكتوبر":10,"نوفمبر":11,"ديسمبر":12
    }
    if name in months: return months[name]
    if name in ar_map: return ar_map[name]
    return 0

def filter_df(df, year, month_opt, categories):
    if df.empty:
        return df
    df2 = df.copy()
    df2["year"] = pd.to_datetime(df2["date"]).dt.year
    df2["month"] = pd.to_datetime(df2["date"]).dt.month
    df2 = df2[df2["year"] == year]
    if month_opt != "كل السنة":
        m = month_name_to_num(month_opt)
        df2 = df2[df2["month"] == m]
    if categories:
        df2 = df2[df2["category"].isin(categories)]
    return df2.drop(columns=["year","month"], errors="ignore")

def compute_kpis(df: pd.DataFrame):
    if df.empty:
        return 0.0, 0.0, 0.0, 0.0
    total = float(df["amount"].sum())
    by_day = df.groupby("date")["amount"].sum()
    avg_day = float(by_day.mean()) if not by_day.empty else 0.0
    max_day = float(by_day.max()) if not by_day.empty else 0.0
    categories = float(df.groupby("category")["amount"].sum().sort_values(ascending=False).head(1).values[0]) if not df.empty else 0.0
    return total, avg_day, max_day, categories

def generate_pdf(df_filtered, year, month_opt, total, avg_day, max_day):
    # Create multi-page PDF using matplotlib only
    buffer = io.BytesIO()
    with PdfPages(buffer) as pdf:
        # Page 1: Summary KPIs
        fig1 = plt.figure(figsize=(8.27, 11.69))  # A4 portrait in inches approx
        plt.axis("off")
        title = f"تقرير المصاريف - {month_opt} {year}" if month_opt != "كل السنة" else f"تقرير المصاريف - السنة {year}"
        lines = [
            title,
            "",
            f"إجمالي المصاريف: {total:,.2f}",
            f"متوسط المصروف اليومي: {avg_day:,.2f}",
            f"أعلى يوم إنفاق: {max_day:,.2f}",
            f"عدد السجلات: {len(df_filtered)}",
        ]
        y = 0.9
        for ln in lines:
            plt.text(0.1, y, ln, fontsize=14)
            y -= 0.06
        pdf.savefig(fig1, bbox_inches="tight")
        plt.close(fig1)

        # Page 2: Daily chart
        fig2 = plt.figure(figsize=(8.27, 11.69))
        if not df_filtered.empty:
            by_day = df_filtered.groupby("date")["amount"].sum().sort_index()
            plt.bar(by_day.index.astype(str), by_day.values)
            plt.title("المصروفات حسب اليوم")
            plt.xticks(rotation=90)
            plt.ylabel("المبلغ")
            plt.tight_layout()
        else:
            plt.axis("off")
            plt.text(0.1, 0.9, "لا توجد بيانات لعرضها", fontsize=14)
        pdf.savefig(fig2, bbox_inches="tight")
        plt.close(fig2)

        # Page 3: Categories chart
        fig3 = plt.figure(figsize=(8.27, 11.69))
        if not df_filtered.empty:
            by_cat = df_filtered.groupby("category")["amount"].sum().sort_values(ascending=False)
            if not by_cat.empty:
                plt.pie(by_cat.values, labels=by_cat.index, autopct="%1.1f%%")
                plt.title("التوزيع حسب الفئات")
            else:
                plt.axis("off")
                plt.text(0.1, 0.9, "لا توجد فئات", fontsize=14)
        else:
            plt.axis("off")
            plt.text(0.1, 0.9, "لا توجد بيانات", fontsize=14)
        pdf.savefig(fig3, bbox_inches="tight")
        plt.close(fig3)

        # Page 4: Top table snapshot
        fig4 = plt.figure(figsize=(8.27, 11.69))
        plt.axis("off")
        plt.title("أول 30 سجل (حسب التاريخ الأحدث)")
        if not df_filtered.empty:
            sample = df_filtered.sort_values("date", ascending=False).head(30).copy()
            sample["date"] = sample["date"].astype(str)
            table_data = [list(sample.columns)] + sample.values.tolist()
            # Render a simple table using matplotlib
            from matplotlib.table import Table
            ax = fig4.add_subplot(111)
            ax.axis("off")
            tbl = Table(ax, bbox=[0,0,1,1])
            n_rows = len(table_data)
            n_cols = len(table_data[0])
            width, height = 1.0 / n_cols, 1.0 / (n_rows+1)
            for r in range(n_rows):
                for c in range(n_cols):
                    txt = str(table_data[r][c])
                    tbl.add_cell(r, c, width, height, text=txt, loc='left')
            ax.add_table(tbl)
        pdf.savefig(fig4, bbox_inches="tight")
        plt.close(fig4)

    buffer.seek(0)
    return buffer.getvalue()

# -------------- UI --------------
st.title("💸 لوحة التحكم للمصاريف اليومية")

with st.sidebar:
    st.header("الإعدادات")
    year = st.number_input("السنة", min_value=2000, max_value=2100, value=date.today().year, step=1)
    months = ["كل السنة"] + [calendar.month_name[i] for i in range(1,13)]
    month_opt = st.selectbox("الشهر", months, index=date.today().month)
    st.markdown("---")
    st.caption("إضافة عملية جديدة")
    with st.form("add_expense", clear_on_submit=True):
        d = st.date_input("التاريخ", value=date.today())
        cat = st.text_input("الفئة / التصنيف", placeholder="مثال: مطاعم، مواصلات، سوبرماركت")
        amt = st.number_input("المبلغ", min_value=0.0, step=1.0, format="%.2f")
        note = st.text_input("ملاحظات", placeholder="اختياري")
        submitted = st.form_submit_button("إضافة")
        if submitted:
            df = load_data()
            new_row = {"date": d, "category": cat if cat.strip() else "غير مصنف", "amount": amt, "notes": note}
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            save_data(df)
            st.success("تمت الإضافة")

df_all = load_data()
cats_all = sorted(df_all["category"].dropna().unique().tolist()) if not df_all.empty else []
categories = st.multiselect("فلترة بالفئة", cats_all, default=[])

df_filtered = filter_df(df_all, year, month_opt, categories)

# KPIs
total, avg_day, max_day, top_cat_value = compute_kpis(df_filtered)
c1, c2, c3, c4 = st.columns(4)
c1.metric("إجمالي المصاريف", f"{total:,.2f}")
c2.metric("متوسط اليوم", f"{avg_day:,.2f}")
c3.metric("أعلى يوم", f"{max_day:,.2f}")
c4.metric("عدد السجلات", f"{len(df_filtered)}")

st.markdown("---")

# Charts
st.subheader("الرسوم البيانية")
# Daily bar chart
if not df_filtered.empty:
    by_day = df_filtered.groupby("date")["amount"].sum().sort_index()
    fig1 = plt.figure()
    plt.bar(by_day.index.astype(str), by_day.values)
    plt.title("المصروفات حسب اليوم")
    plt.xticks(rotation=90)
    plt.ylabel("المبلغ")
    st.pyplot(fig1)

    by_cat = df_filtered.groupby("category")["amount"].sum().sort_values(ascending=False)
    fig2 = plt.figure()
    if not by_cat.empty:
        plt.pie(by_cat.values, labels=by_cat.index, autopct="%1.1f%%")
        plt.title("التوزيع حسب الفئات")
    st.pyplot(fig2)
else:
    st.info("لا توجد بيانات حسب الفلاتر الحالية.")

st.markdown("---")
st.subheader("البيانات")
st.dataframe(df_filtered.sort_values("date"))

# Export buttons
colA, colB = st.columns(2)
with colA:
    csv_bytes = df_filtered.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ تصدير CSV", data=csv_bytes, file_name=f"expenses_{year}_{month_opt}.csv", mime="text/csv")

with colB:
    pdf_bytes = generate_pdf(df_filtered, year, month_opt, total, avg_day, max_day)
    st.download_button("⬇️ تصدير PDF", data=pdf_bytes, file_name=f"expenses_{year}_{month_opt}.pdf", mime="application/pdf")

st.caption("ملاحظة: يتم حفظ البيانات محليًا في ملف expenses.csv بجانب التطبيق.")
