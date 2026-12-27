from src.chat import floating_chat
import streamlit as st
from src.dashboard_data import ROOT, load_report
from src.dashboard_utils import load_css, dashboard_header

st.set_page_config(page_title='Evidence | Zippto',layout='wide')
load_css()
floating_chat()
dashboard_header('Answers & data quality', 'Full study • 28 September to 22 November 2026 unless stated')
answers = load_report('Answer_Table.csv')
tabs = st.tabs(['12 questions','Cleaning audit','SQL checks'])
with tabs[0]:
    st.caption('Q1 covers all 16 weeks. Q10 and Q11 start with raw records. Night runs from 00:00 up to 04:00 IST.')
    q = st.selectbox('Inspect a query',answers.Question.unique(),format_func=lambda x:
        x+' · '+answers.loc[answers.Question==x,'Metric'].iloc[0])
    result = answers[answers.Question==q]
    st.dataframe(result[['Metric','Answer','Unit']],hide_index=True)
    st.code(result.SQL_Query.iloc[0],language='sql')
    st.download_button('All answers with SQL', answers.to_csv(index=False),'Answer_Table.csv')
    st.download_button('Complete SQL including views',(ROOT/'sql/business_questions.sql').read_bytes(),'business_questions.sql')
with tabs[1]:
    st.write('340,249 rows − 3,691 duplicates − 911 test records − 8,661 cancellations − 10,005 separate refunds = **316,981 deliveries**.')
    st.caption('917 raw test flags include six exact duplicates. The 911 count follows exact deduplication. Refunds reduce net GMV. The cost sheet uses gross GMV less discounts for contribution.')
    for title,file in [('Issues','Data_Quality'),('Rows','Row_Reconciliation'),('Money','Financial_Reconciliation')]:
        st.subheader(title)
        st.dataframe(load_report(file+'_Report.csv'),hide_index=True)
with tabs[2]:
    st.caption('Agreement between SQL and Python on the same dataset. Shared assumptions can still affect both.')
    st.dataframe(load_report('SQL_Reconciliation_Report.csv'),hide_index=True)

st.divider()
st.subheader("Project documents")
st.caption("These files cover the full study. Page 1 of the report is the CFO memo.")
documents = [
    ("Full report · PDF", "Zippto_Report.pdf", "application/pdf"),
    ("CFO memo · PDF", "CFO_Memo.pdf", "application/pdf"),
    ("AI judgment · Markdown", "AI_Judgment.md", "text/markdown"),
]
for column, (label, filename, mime) in zip(st.columns(3), documents):
    column.download_button(
        label, (ROOT / "reports" / filename).read_bytes(),
        file_name=filename, mime=mime, on_click="ignore", width="stretch",
    )
