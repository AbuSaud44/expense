
# Streamlit Daily Expenses Dashboard

لوحة تحكم تفاعلية للمصاريف اليومية مع تصدير PDF و CSV.

## التشغيل محليًا
```bash
pip install -r requirements.txt
streamlit run app.py
```

## النشر على Streamlit Cloud
1) ارفع هذا المجلد كمستودع GitHub (اسم الملف الرئيسي: `app.py`).
2) افتح https://share.streamlit.io/ وسجّل دخولك.
3) اختر "New app" ثم اربط المستودع وحدّد:
   - Branch: main
   - Main file path: `app.py`
4) اضغط Deploy وسيظهر لك رابط التطبيق.

> البيانات تُحفظ في ملف `expenses.csv` داخل نفس المستودع (غير مناسب للبيانات الحساسة).
