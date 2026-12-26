from src.chat import floating_chat
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from src.dashboard_data import DASHBOARD
from src.dashboard_utils import load_css, dashboard_header

st.set_page_config(page_title='Demand | Zippto',layout='wide')
load_css()
floating_chat()
dashboard_header('Demand & behaviour', 'All four cities • eight weeks before and after launch')
d = pd.read_csv(DASHBOARD/'demand.csv')
scores = pd.read_csv(DASHBOARD/'validation.csv')
a,b,c = st.columns(3)
a.metric('Next four weeks',f'{d.Forecast.sum():,.0f} orders')
b.metric('Break-even per week','5,289 orders')
c.metric('Mean absolute error',f'{scores.MAE.iloc[0]:.0f} orders')
fig = go.Figure()
for col,color in [('High','#64748B'),('Low','#64748B'),('Orders','#38BDF8'),('Forecast','#FBBF24')]:
    fig.add_scatter(x=d.Monday,y=d[col],name=col,mode='lines+markers',
                    line_color=color,fill='tonexty' if col=='Low' else None)
fig.add_hline(y=5289,line_dash='dot',annotation_text='Break-even at current economics')
fig.update_layout(yaxis_title='Night deliveries',xaxis_title='Week starting Monday',height=390)
st.plotly_chart(fig)
st.caption('Last week won on mean absolute error for four rolling one-week tests. Low and high are planning scenarios using the worst absolute miss times √horizon. They have no assigned probability. The forecast assumes the same stores and offer mix.')
st.dataframe(d.tail(4).drop(columns='Orders'),hide_index=True)
with st.expander('Compare models'):
    st.dataframe(scores,hide_index=True)
    st.write('Only eight weeks of demand are available. Four-week accuracy and seasonality remain untested.')
st.download_button('Download weekly demand',d.to_csv(index=False),'night_demand.csv')
st.divider()
st.subheader('Do night customers order more during the day?')
data = pd.read_csv(DASHBOARD/'behaviour.csv')
choice = st.radio('Compare',data.Comparison.unique(),horizontal=True)
subset = data[data.Comparison==choice].set_index('Metric')
names = ['Night buyers','No night purchase'] if choice.startswith('Night') else ['Free delivery','Control']
st.write(f"{names[0]} (n = {subset.N_A.iloc[0]:,}) vs {names[1]} (n = {subset.N_B.iloc[0]:,}). Includes users with zero orders.")
st.bar_chart(subset.loc[['before','after'],['A','B']].rename(columns=dict(zip(['A','B'],names))),stack=False,y_label='Day orders per user')
st.dataframe(subset.drop(columns=['Comparison','N_A','N_B']).rename(columns=dict(zip(['A','B'],names))).round(4))
st.caption('Orders or GMV (₹) per assigned user. Gap = first group minus second. Lower and upper are unadjusted 95% Welch intervals. Change compares each user with their own prior eight weeks.')
st.info('There is no clear daytime order lift. Night buyers self-select. Random assignment tests the fee waiver only. Neither comparison identifies the effect of opening stores overnight.')
st.download_button('Download both comparisons',data.to_csv(index=False),'daytime.csv')
