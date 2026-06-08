"""
app.py — MM-RCPSP Decision Support System
Run with: streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title='MM-RCPSP Decision Support System',
    page_icon='📊',
    layout='wide',
    initial_sidebar_state='expanded',
)

# ── Global CSS ──────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Dark theme base */
    .stApp { background-color: #0D1117; color: #E6EDF3; }
    .main .block-container { padding: 1.5rem 2rem; max-width: 1400px; }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #161B22 0%, #1C2128 100%);
        border-right: 1px solid #30363D;
    }
    [data-testid="stSidebar"] * { color: #E6EDF3 !important; }

    /* Metric cards */
    [data-testid="metric-container"] {
        background: #161B22;
        border: 1px solid #30363D;
        border-radius: 10px;
        padding: 1rem;
    }
    [data-testid="stMetricValue"] { color: #58A6FF !important; font-size: 1.8rem !important; }
    [data-testid="stMetricLabel"] { color: #8B949E !important; }
    [data-testid="stMetricDelta"] { font-size: 0.85rem !important; }

    /* Headers */
    h1, h2, h3 { color: #E6EDF3 !important; }
    h1 { border-bottom: 2px solid #1F6FEB; padding-bottom: 0.5rem; }

    /* Cards */
    .info-card {
        background: #161B22;
        border: 1px solid #30363D;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
    }
    .success-card {
        background: #0D2818;
        border: 1px solid #238636;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
    }
    .accent { color: #58A6FF; font-weight: 600; }
    .tag {
        background: #1F6FEB22;
        border: 1px solid #1F6FEB55;
        border-radius: 20px;
        padding: 0.2rem 0.8rem;
        font-size: 0.8rem;
        color: #58A6FF;
        display: inline-block;
        margin: 0.2rem;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #1F6FEB, #7C3AED);
        color: white !important;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        width: 100%;
        transition: opacity 0.2s;
    }
    .stButton > button:hover { opacity: 0.85; }

    /* File uploader */
    [data-testid="stFileUploader"] {
        background: #161B22;
        border: 2px dashed #30363D;
        border-radius: 10px;
        padding: 1rem;
    }

    /* Sliders */
    .stSlider > div > div > div > div { background: #1F6FEB; }

    /* Divider */
    hr { border-color: #30363D; }

    /* Success / info boxes */
    .stAlert { border-radius: 8px; }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] { background: #161B22; border-radius: 8px; }
    .stTabs [data-baseweb="tab"] { color: #8B949E; }
    .stTabs [aria-selected="true"] { color: #58A6FF !important; }
</style>
""", unsafe_allow_html=True)

import json, io, os, sys, tempfile
import plotly.io as pio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'services'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'visualizations'))

from services.scheduler_service import run_optimization
from visualizations.gantt import create_gantt
from visualizations.convergence import create_convergence
from visualizations.resources import create_resource_dashboard, create_resource_bar

# ── Session state ───────────────────────────────────────────────────────
for key in ['result', 'uploaded_file', 'project_info']:
    if key not in st.session_state:
        st.session_state[key] = None

# ── Sidebar ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('## 📊 MM-RCPSP DSS')
    st.markdown('---')
    page = st.radio(
        'Navigation',
        ['🏠 Home', '📁 Data Upload', '⚙️ Algorithm Config', '🚀 Optimization', '📈 Results'],
        label_visibility='collapsed',
    )
    st.markdown('---')
    st.markdown('''
<div style="font-size:0.8rem; color:#8B949E;">
<b style="color:#E6EDF3;">Ezgi ŞENGÜN</b><br>
Istanbul Arel University<br>
Industrial Engineering<br>
Graduation Project — 2026
</div>
''', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════
# HOME PAGE
# ═══════════════════════════════════════════════════════════════════════
if page == '🏠 Home':
    st.markdown('# 📊 MM-RCPSP Decision Support System')
    st.markdown('### Multi-Mode Resource Constrained Project Scheduling')
    st.markdown('---')

    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown('''
<div class="info-card">
<h3>🎯 About This System</h3>
<p>This Decision Support System (DSS) provides an end-to-end platform for solving the
<span class="accent">Multi-Mode Resource Constrained Project Scheduling Problem (MM-RCPSP)</span>
using a <span class="accent">Hybrid Genetic Algorithm (HGA)</span>.</p>
<p>Upload your PSPLIB benchmark instance, configure the algorithm parameters,
and obtain an optimized project schedule complete with Gantt charts, resource
utilization analysis, and convergence statistics.</p>
</div>
''', unsafe_allow_html=True)

        st.markdown('''
<div class="info-card">
<h3>🧬 What is MM-RCPSP?</h3>
<p>The Multi-Mode RCPSP involves scheduling project activities where each activity
can be executed in multiple <span class="accent">modes</span> — each with different durations,
renewable resource requirements, and non-renewable resource consumption.</p>
<p>The objective is to <span class="accent">minimize the total project makespan</span>
while respecting all precedence and resource constraints.</p>
<br>
<span class="tag">NP-Hard</span>
<span class="tag">Combinatorial Optimization</span>
<span class="tag">Project Management</span>
<span class="tag">Operations Research</span>
</div>
''', unsafe_allow_html=True)

    with col2:
        st.markdown('''
<div class="info-card">
<h3>⚡ Key Features</h3>
<ul>
<li>📂 PSPLIB .mm parser</li>
<li>🧬 Dual-layer GA chromosome</li>
<li>🔍 Hill Climbing local search</li>
<li>📊 Interactive Gantt chart</li>
<li>📉 Convergence analysis</li>
<li>💾 Export to JSON/PDF</li>
</ul>
</div>
''', unsafe_allow_html=True)

        st.markdown('''
<div class="info-card">
<h3>📈 Algorithm</h3>
<b style="color:#58A6FF;">Hybrid GA (HGA)</b>
<ul style="margin-top:0.5rem;">
<li>Population: 100</li>
<li>Max Gen: 500</li>
<li>PPX Crossover</li>
<li>Hill Climbing</li>
<li>SPT + MSLK seeding</li>
</ul>
</div>
''', unsafe_allow_html=True)

    st.markdown('---')
    st.markdown('### 🗺️ How to Use')
    c1, c2, c3, c4 = st.columns(4)
    steps = [
        ('1️⃣', 'Upload Data', 'Upload your PSPLIB .mm file'),
        ('2️⃣', 'Configure', 'Set algorithm parameters'),
        ('3️⃣', 'Optimize', 'Run the HGA optimizer'),
        ('4️⃣', 'Analyze', 'View results and export'),
    ]
    for col, (icon, title, desc) in zip([c1, c2, c3, c4], steps):
        col.markdown(f'''
<div class="info-card" style="text-align:center;">
<div style="font-size:2rem;">{icon}</div>
<b style="color:#58A6FF;">{title}</b>
<p style="font-size:0.85rem;color:#8B949E;margin-top:0.3rem;">{desc}</p>
</div>
''', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════
# DATA UPLOAD PAGE
# ═══════════════════════════════════════════════════════════════════════
elif page == '📁 Data Upload':
    st.markdown('# 📁 Data Upload')
    st.markdown('Upload a PSPLIB Multi-Mode (.mm) benchmark instance file.')
    st.markdown('---')

    uploaded = st.file_uploader(
        'Choose a PSPLIB .mm file',
        type=['mm'],
        help='Upload a standard PSPLIB Multi-Mode instance file (.mm format)',
    )

    if uploaded:
        st.session_state.uploaded_file = uploaded
        st.success(f'✅ File uploaded: **{uploaded.name}**')

        # Save to temp and parse
        with tempfile.NamedTemporaryFile(suffix='.mm', delete=False, mode='wb') as tmp:
            tmp.write(uploaded.read())
            tmp_path = tmp.name

        try:
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'services'))
            from services.parser import parse_mm
            project = parse_mm(tmp_path)
            st.session_state.project_info = project

            st.markdown('---')
            st.markdown('### 📋 Instance Information')

            col1, col2, col3, col4 = st.columns(4)
            col1.metric('Total Activities', project.n_jobs)
            col2.metric('Real Activities', project.n_jobs - 2)
            col3.metric('Renewable Resources', project.n_renewable)
            col4.metric('Non-Renewable Resources', project.n_nonrenewable)

            st.markdown('---')
            col1, col2 = st.columns(2)

            with col1:
                st.markdown('#### 🔄 Renewable Resource Capacities')
                for i, cap in enumerate(project.renewable_cap):
                    st.markdown(f'''
<div class="info-card" style="padding:0.8rem;">
<span class="accent">R{i+1}</span> — Capacity: <b style="color:#58A6FF;">{cap}</b>
</div>''', unsafe_allow_html=True)

            with col2:
                st.markdown('#### 📦 Non-Renewable Resource Capacities')
                for i, cap in enumerate(project.nonrenewable_cap):
                    st.markdown(f'''
<div class="info-card" style="padding:0.8rem;">
<span class="accent">N{i+1}</span> — Budget: <b style="color:#58A6FF;">{cap}</b>
</div>''', unsafe_allow_html=True)

            st.markdown('---')
            st.markdown('#### 🔗 Activity Details (first 10)')
            rows = []
            for a in project.activities[:12]:
                if a.idx in (1, project.n_jobs):
                    continue
                rows.append({
                    'Job': a.idx,
                    'Modes': a.n_modes,
                    'Successors': str(a.successors),
                    'Min Duration': min(a.durations) if a.durations else '-',
                    'Max Duration': max(a.durations) if a.durations else '-',
                })
            import pandas as pd
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

            st.markdown(f'''
<div class="success-card">
✅ Instance <b>{project.name}</b> parsed successfully.
Horizon: <span class="accent">{project.horizon}</span> |
MPM Lower Bound: <span class="accent">{project.mpm_time}</span>
</div>''', unsafe_allow_html=True)

        except Exception as e:
            st.error(f'❌ Error parsing file: {e}')

# ═══════════════════════════════════════════════════════════════════════
# ALGORITHM CONFIG PAGE
# ═══════════════════════════════════════════════════════════════════════
elif page == '⚙️ Algorithm Config':
    st.markdown('# ⚙️ Algorithm Configuration')
    st.markdown('Adjust the Hybrid Genetic Algorithm parameters below.')
    st.markdown('---')

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('### 🧬 GA Parameters')
        pop_size = st.slider('Population Size', 20, 200, 100, 10,
            help='Number of individuals in the population. Larger = better quality, slower.')
        max_gen  = st.slider('Maximum Generations', 50, 1000, 500, 50,
            help='Maximum number of evolutionary generations.')
        crossover_rate = st.slider('Crossover Rate', 0.5, 1.0, 0.80, 0.05,
            help='Probability of applying PPX crossover to selected parents.')
        mutation_rate  = st.slider('Mutation Rate', 0.01, 0.20, 0.05, 0.01,
            help='Probability of mutating an individual.')

    with col2:
        st.markdown('### 🔍 Hill Climbing Parameters')
        hc_iter = st.slider('Hill Climbing Iterations', 0, 200, 50, 10,
            help='Number of mode-swap iterations per elite individual. Set to 0 to disable.')
        elite_pct = st.slider('Elite Percentage (%)', 1, 20, 5, 1,
            help='Top % of population subjected to Hill Climbing local search.')
        seed = st.number_input('Random Seed', value=42, min_value=0, max_value=9999,
            help='Fixed seed for reproducible results.')

    st.markdown('---')
    st.markdown('### 📋 Current Configuration')
    config = {
        'Population Size': pop_size,
        'Maximum Generations': max_gen,
        'Crossover Rate': crossover_rate,
        'Mutation Rate': mutation_rate,
        'HC Iterations': hc_iter,
        'Elite %': elite_pct,
        'Seed': seed,
    }
    c1, c2, c3, c4 = st.columns(4)
    items = list(config.items())
    for i, col in enumerate([c1, c2, c3, c4]):
        if i < len(items):
            col.metric(items[i][0], items[i][1])
        if i + 4 < len(items):
            col.metric(items[i+4][0], items[i+4][1])

    st.session_state['config'] = {
        'pop_size': pop_size, 'max_gen': max_gen,
        'crossover_rate': crossover_rate, 'mutation_rate': mutation_rate,
        'hc_iter': hc_iter, 'elite_frac': elite_pct / 100, 'seed': seed,
    }
    st.success('✅ Configuration saved. Go to Optimization to run.')

# ═══════════════════════════════════════════════════════════════════════
# OPTIMIZATION PAGE
# ═══════════════════════════════════════════════════════════════════════
elif page == '🚀 Optimization':
    st.markdown('# 🚀 Optimization')
    st.markdown('---')

    if st.session_state.uploaded_file is None:
        st.warning('⚠️ Please upload a .mm file first (Data Upload page).')
    else:
        proj = st.session_state.project_info
        if proj:
            col1, col2, col3 = st.columns(3)
            col1.metric('Instance', proj.name)
            col2.metric('Activities', proj.n_jobs - 2)
            col3.metric('Lower Bound', proj.mpm_time)

        st.markdown('---')
        cfg = st.session_state.get('config', {
            'pop_size': 100, 'max_gen': 500, 'crossover_rate': 0.80,
            'mutation_rate': 0.05, 'hc_iter': 50, 'elite_frac': 0.05, 'seed': 42,
        })

        st.markdown('**Active Configuration:**')
        c1, c2, c3, c4 = st.columns(4)
        c1.metric('Population', cfg['pop_size'])
        c2.metric('Max Gen', cfg['max_gen'])
        c3.metric('HC Iter', cfg['hc_iter'])
        c4.metric('Seed', cfg['seed'])

        st.markdown('---')
        if st.button('🚀  Optimize Project', key='run_btn'):
            with tempfile.NamedTemporaryFile(suffix='.mm', delete=False, mode='wb') as tmp:
                st.session_state.uploaded_file.seek(0)
                tmp.write(st.session_state.uploaded_file.read())
                tmp_path = tmp.name

            progress = st.progress(0, text='Initializing...')
            status   = st.empty()

            try:
                progress.progress(10, text='Parsing instance...')
                status.info('📂 Reading PSPLIB instance...')

                progress.progress(25, text='Running Standard GA baseline...')
                status.info('🧬 Running Standard GA (baseline)...')

                progress.progress(50, text='Running Hybrid GA...')
                status.info('🔥 Running Hybrid GA with Hill Climbing...')

                result = run_optimization(tmp_path, **cfg)
                st.session_state.result = result

                progress.progress(90, text='Generating visualizations...')
                status.info('📊 Building charts...')

                progress.progress(100, text='Done!')
                status.empty()

                m = result['metrics']
                st.markdown('---')
                st.markdown('### ✅ Optimization Complete!')
                c1, c2, c3 = st.columns(3)
                c1.metric('HGA Makespan', m['hga_makespan'],
                          delta=f"{-m['improvement_pct']:.1f}% vs GA", delta_color='inverse')
                c2.metric('Standard GA', m['ga_makespan'])
                c3.metric('Lower Bound', m['lower_bound'])

                st.success(f"✅ Optimization completed in {m['runtime']:.2f}s. Go to **Results** to see full analysis.")

            except Exception as e:
                st.error(f'❌ Error: {e}')

# ═══════════════════════════════════════════════════════════════════════
# RESULTS PAGE
# ═══════════════════════════════════════════════════════════════════════
elif page == '📈 Results':
    st.markdown('# 📈 Results & Analysis')
    st.markdown('---')

    if st.session_state.result is None:
        st.warning('⚠️ No results yet. Run optimization first.')
    else:
        result = st.session_state.result
        m = result['metrics']
        p = result['project']

        # ── Metrics row ─────────────────────────────────────────────
        st.markdown('### 📊 Performance Summary')
        c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
        c1.metric('HGA Makespan', m['hga_makespan'])
        c2.metric('Lower Bound',  m['lower_bound'])
        c3.metric('LB Gap',       f"{m['lb_gap_pct']}%")
        c4.metric('Improvement',  f"{m['improvement_pct']}%")
        c5.metric('R1 Util',      f"{m['r1_util']}%")
        c6.metric('R2 Util',      f"{m['r2_util']}%")
        c7.metric('Runtime',      f"{m['runtime']}s")

        st.markdown('---')

        tab1, tab2, tab3, tab4 = st.tabs(['📅 Gantt Chart', '📉 Convergence', '⚡ Resources', '💾 Export'])

        # ── Gantt ────────────────────────────────────────────────────
        with tab1:
            st.markdown('### 📅 Project Schedule — Gantt Chart')
            gantt_fig = create_gantt(result['gantt_data'], m['hga_makespan'])
            st.plotly_chart(gantt_fig, use_container_width=True)

        # ── Convergence ──────────────────────────────────────────────
        with tab2:
            st.markdown('### 📉 Convergence Analysis')
            conv_fig = create_convergence(
                result['ga_convergence'],
                result['hga_convergence'],
                lb=m['lower_bound'],
            )
            st.plotly_chart(conv_fig, use_container_width=True)

            col1, col2 = st.columns(2)
            col1.metric('GA Final Makespan',  result['ga_convergence'][-1] if result['ga_convergence'] else '-')
            col2.metric('HGA Final Makespan', result['hga_convergence'][-1] if result['hga_convergence'] else '-')

        # ── Resources ────────────────────────────────────────────────
        with tab3:
            st.markdown('### ⚡ Resource Utilization Dashboard')
            gauge_fig = create_resource_dashboard(
                m['r1_util'], m['r2_util'],
                p['renewable_cap'][0] if p['renewable_cap'] else 0,
                p['renewable_cap'][1] if len(p['renewable_cap']) > 1 else 0,
            )
            st.plotly_chart(gauge_fig, use_container_width=True)
            bar_fig = create_resource_bar(m['r1_util'], m['r2_util'])
            st.plotly_chart(bar_fig, use_container_width=True)

        # ── Export ───────────────────────────────────────────────────
        with tab4:
            st.markdown('### 💾 Export Results')
            col1, col2 = st.columns(2)

            with col1:
                st.markdown('#### 📄 JSON Export')
                export_data = {
                    'instance': p['name'],
                    'metrics':  m,
                    'gantt_data': result['gantt_data'],
                }
                json_str = json.dumps(export_data, indent=2)
                st.download_button(
                    label='⬇️  Download results.json',
                    data=json_str,
                    file_name=f"results_{p['name']}.json",
                    mime='application/json',
                )

            with col2:
                st.markdown('#### 🖼️ Gantt PNG Export')
                gantt_fig2 = create_gantt(result['gantt_data'], m['hga_makespan'])
                img_bytes = pio.to_image(gantt_fig2, format='png', width=1400, height=700)
                st.download_button(
                    label='⬇️  Download Gantt Chart (.png)',
                    data=img_bytes,
                    file_name=f"gantt_{p['name']}.png",
                    mime='image/png',
                )
