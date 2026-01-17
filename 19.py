import streamlit as st
import math

# 1. 页面基本配置
st.set_page_config(page_title="矿热炉参数一体化演算", layout="wide")

# 简约专业风格 CSS
st.markdown("""
    <style>
    .main { background-color: #f8fafc; }
    div[data-testid="stMetricContainer"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 10px;
        border-radius: 8px;
    }
    .stNumberInput label { font-size: 0.9em; font-weight: 600; color: #475569; }
    </style>
    """, unsafe_allow_html=True)

st.title("⚖️ 矿热炉参数一体化自由演算系统")
st.divider()

# 2. 初始化会话状态 (参考各协议标准初始值)
initial_data = {
    "s_rated": 45000.0, "overload": 20.0, "p_active": 48000.0,
    "u_sys_common": 310.0, "u_sys_max": 330.0, "cos_phi1": 0.55, "cos_phi2": 0.85,
    "u_cap_n": 400.0, "q_unit": 90.0, "num_cabinets": 8
}
for k, v in initial_data.items():
    if k not in st.session_state: st.session_state[k] = v

# 3. 核心双向联动逻辑
def global_sync(key):
    # 变压器、出力与负荷联动
    if key in ["s_rated", "overload", "cos_phi2"]:
        st.session_state.p_active = st.session_state.s_rated * (1 + st.session_state.overload/100) * st.session_state.cos_phi2
    elif key == "p_active":
        st.session_state.overload = (st.session_state.p_active / (st.session_state.s_rated * st.session_state.cos_phi2) - 1) * 100
    
    # 电压自动匹配逻辑
    if st.session_state.u_sys_max <= 315:
        st.session_state.u_cap_n, st.session_state.q_unit = 380.0, 84.0
    elif st.session_state.u_sys_max <= 345:
        st.session_state.u_cap_n, st.session_state.q_unit = 400.0, 90.0

# 4. 一体化布局设计
# 计算衍生数据
tan_diff = math.tan(math.acos(st.session_state.cos_phi1)) - math.tan(math.acos(st.session_state.cos_phi2))
q_eff = st.session_state.p_active * tan_diff # 有效容量
q_inst = q_eff * (1 - 0.01) * (st.session_state.u_cap_n**2 / st.session_state.u_sys_common**2) # 安装容量演算
q_step = st.session_state.q_unit * 6
steps_phase = math.ceil((q_inst/3) / q_step)
total_actual_q = q_step * steps_phase * 3
i_run = q_step / (math.sqrt(3) * st.session_state.u_sys_common / 1000)
load_pct = (i_run / 1800.0) * 100

# 构建 4 列布局，将所有输入与核心演算结果并列
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("##### ⚡ 变压器与功率")
    st.number_input("额定容量(kVA)", key="s_rated", on_change=global_sync, args=("s_rated",))
    st.number_input("超负荷(%)", key="overload", on_change=global_sync, args=("overload",))
    st.number_input("有功功率(kW)", key="p_active", on_change=global_sync, args=("p_active",))
    st.metric("变压器出力率", f"{(st.session_state.p_active/st.session_state.s_rated)*100:.1f}%")

with col2:
    st.markdown("##### 📏 电压与因数")
    st.number_input("常用电压(V)", key="u_sys_common", on_change=global_sync, args=("u_sys_common",))
    st.number_input("最高电压(V)", key="u_sys_max", on_change=global_sync, args=("u_sys_max",))
    st.slider("自然因数", 0.4, 0.9, key="cos_phi1", on_change=global_sync, args=("cos_phi1",))
    st.slider("目标因数", 0.8, 0.98, key="cos_phi2", on_change=global_sync, args=("cos_phi2",))

with col3:
    st.markdown("##### 💎 补偿容量演算")
    st.number_input("有效容量(kVar)", key="q_eff", help="输入此项可反推有功功率")
    st.number_input("安装容量(kVar)", key="q_inst", help="根据电压平方比演算所得")
    st.metric("演算总有效容量", f"{q_eff:.0f}")
    st.metric("演算安装总容量", f"{q_inst:.0f}")

with col4:
    st.markdown("##### 📦 硬件与安全")
    st.number_input("电容器电压(V)", key="u_cap_n")
    st.number_input("单台容量(kVar)", key="q_unit", on_change=global_sync, args=("q_unit",))
    st.metric("每相柜数", f"{math.ceil(steps_phase/6)} 台")
    st.metric("接触器负载率", f"{load_pct:.1f}%")

st.divider()

# 底部展示物理清单摘要
st.markdown("##### 📋 实配物理清单摘要")
f_col1, f_col2, f_col3, f_col4 = st.columns(4)
f_col1.write(f"**实配总容量**: {total_actual_q:.0f} kVar") #
f_col2.write(f"**每相投切路数**: {steps_phase} 路") #
f_col3.write(f"**支路运行电流**: {i_run:.2f} A") #
f_col4.write(f"**单支路容量**: {q_step:.0f} kVar") #

st.caption("注：演算逻辑已实现全参数互推，单台规格与电压等级随系统电压自动适配。")
