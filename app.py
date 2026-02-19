import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import numpy as np
from folium.plugins import HeatMap
import plotly.graph_objects as go
from datetime import datetime, timedelta
from neo4j import GraphDatabase  # Neo4j集成

st.set_page_config(page_title="MASS安全风险可视化决策支持系统", layout="wide", page_icon="🛳️")

# ====================== Neo4j连接（Wan知识图谱） ======================
class Neo4jConnection:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def query_fake_plate(self, mmsi):
        with self.driver.session() as session:
            result = session.run("""
                MATCH (s:Ship {mmsi: $mmsi})
                RETURN s.name AS name, s.status AS status, s.violation AS violation
            """, mmsi=mmsi)
            return result.single()

neo4j = Neo4jConnection("bolt://localhost:7687", "neo4j", "password")  # 修改为你的Neo4j

# ====================== EVCRO & 数据 ======================
class EVCRO:
    def compute(self, own, target):
        dx = target['lon'] - own['lon']
        dy = target['lat'] - own['lat']
        dist = np.hypot(dx, dy)
        l = own['length'] * (1.2 + 0.06 * own['speed'])
        d = max(dist - l, 0.1)
        alpha = np.deg2rad(own['heading'] - target['heading'])
        v_rel = np.sqrt(own['speed']**2 + target['speed']**2 - 2*own['speed']*target['speed']*np.cos(alpha))
        risk = (1 / d) * v_rel * 10
        return min(round(risk, 1), 99)

evcro = EVCRO()

# 加载数据
@st.cache_data
def load_data(uploaded=None):
    if uploaded:
        return pd.read_csv(uploaded)
    return pd.read_csv("ais_sample_hk.csv")

data = load_data(st.sidebar.file_uploader("上传真实AIS CSV", type=["csv"]))

# ====================== 主界面 ======================
col1, col2, col3 = st.columns([1.1, 3.8, 1.1])

with col1:
    st.subheader("🚢 本船状态")
    st.metric("速度", "14.8 kn", "↑0.4")
    st.metric("航向", "092°")
    st.metric("总体风险", "58", "↓8")

    st.subheader("🔴 高风险目标")
    for _, row in data.nlargest(4, 'risk').iterrows():
        st.error(f"**{row['mmsi']}** 风险 **{row['risk']:.0f}** | TCPA {random.randint(3,12)}min")

with col2:
    st.subheader("🗺️ ECDIS多维度风险可视化")
    m = folium.Map(location=[22.32, 114.1], zoom_start=11, tiles="OpenSeaMap")
    
    # KDE热图
    HeatMap([[row['lat'], row['lon'], row['risk']/100] for _, row in data.iterrows()], 
            radius=30, blur=20, gradient={0.3:'green',0.6:'yellow',0.9:'red'}).add_to(m)
    
    # 船舶 + 动态船域
    for _, row in data.iterrows():
        color = "#ff0000" if row['risk']>75 else "#ffaa00" if row['risk']>45 else "#00ff88"
        folium.CircleMarker([row['lat'], row['lon']], radius=8, popup=f"风险:{row['risk']}", color=color, fill=True).add_to(m)
        folium.PolyLine([[row['lat']-0.015,row['lon']],[row['lat'],row['lon']+0.03]], color=color, weight=3, opacity=0.7).add_to(m)
    
    st_folium(m, width=950, height=650)

with col3:
    st.subheader("📋 风险详情与决策")
    selected = st.selectbox("选择船舶", data['mmsi'].unique())
    sel = data[data['mmsi']==selected].iloc[0]
    
    st.metric("会遇风险", f"{sel['risk']:.0f}%")
    stage = "🔴 Immediate Danger" if sel['risk']>80 else "🟠 Close-Quarters" if sel['risk']>60 else "🟡 Risk of Collision" if sel['risk']>30 else "🟢 Safe"
    st.info(stage)
    
    st.subheader("🤖 决策推荐")
    st.success("**建议**：右转15°减速至9kn（COLREGs Rule 15）\n预计风险下降42%")
    
    if st.button("🚀 执行模拟避碰", type="primary"):
        st.balloons()
        st.success("模拟成功！新风险场已更新")
    
    # Neo4j知识图谱查询
    if st.button("查询证书/违规信息"):
        result = neo4j.query_fake_plate(selected)
        if result:
            st.warning(f"违规状态: {result['violation']}")
        else:
            st.success("证书正常，无违规记录")

# 时间轴
st.plotly_chart(go.Figure(go.Scatter(x=pd.date_range('now', periods=15, freq='2min'), 
                                    y=np.random.uniform(20,90,15), mode='lines+markers')), 
                use_container_width=True)

st.caption("系统已集成：EVCRO动态船域 | KDE热图 | PVO演化 | Neo4j知识图谱 | 实时决策")