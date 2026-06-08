"""visualizations/resources.py — Resource utilization charts."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def create_resource_dashboard(r1_util, r2_util, r1_cap, r2_cap):
    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{'type': 'indicator'}, {'type': 'indicator'}]],
        subplot_titles=['R1 Utilization', 'R2 Utilization'],
    )

    fig.add_trace(go.Indicator(
        mode='gauge+number+delta',
        value=r1_util,
        number={'suffix': '%', 'font': {'color': 'white', 'size': 32}},
        title={'text': f'R1 (Capacity: {r1_cap})', 'font': {'color': 'white', 'size': 14}},
        delta={'reference': 50, 'increasing': {'color': '#27AE60'}, 'decreasing': {'color': '#E74C3C'}},
        gauge={
            'axis': {'range': [0, 100], 'tickcolor': 'white'},
            'bar': {'color': '#3498DB'},
            'bgcolor': 'rgba(255,255,255,0.05)',
            'steps': [
                {'range': [0, 40],  'color': 'rgba(231,76,60,0.2)'},
                {'range': [40, 70], 'color': 'rgba(241,196,15,0.2)'},
                {'range': [70, 100],'color': 'rgba(39,174,96,0.2)'},
            ],
            'threshold': {'line': {'color': '#E74C3C', 'width': 2}, 'thickness': 0.75, 'value': 90},
        },
    ), row=1, col=1)

    fig.add_trace(go.Indicator(
        mode='gauge+number+delta',
        value=r2_util,
        number={'suffix': '%', 'font': {'color': 'white', 'size': 32}},
        title={'text': f'R2 (Capacity: {r2_cap})', 'font': {'color': 'white', 'size': 14}},
        delta={'reference': 50, 'increasing': {'color': '#27AE60'}, 'decreasing': {'color': '#E74C3C'}},
        gauge={
            'axis': {'range': [0, 100], 'tickcolor': 'white'},
            'bar': {'color': '#9B59B6'},
            'bgcolor': 'rgba(255,255,255,0.05)',
            'steps': [
                {'range': [0, 40],  'color': 'rgba(231,76,60,0.2)'},
                {'range': [40, 70], 'color': 'rgba(241,196,15,0.2)'},
                {'range': [70, 100],'color': 'rgba(39,174,96,0.2)'},
            ],
            'threshold': {'line': {'color': '#E74C3C', 'width': 2}, 'thickness': 0.75, 'value': 90},
        },
    ), row=1, col=2)

    fig.update_layout(
        plot_bgcolor='rgba(20,25,40,1)',
        paper_bgcolor='rgba(20,25,40,1)',
        font=dict(color='white'),
        height=300,
        margin=dict(l=20, r=20, t=60, b=20),
    )
    return fig


def create_resource_bar(r1_util, r2_util):
    fig = go.Figure(go.Bar(
        x=['R1 Utilization', 'R2 Utilization'],
        y=[r1_util, r2_util],
        marker_color=['#3498DB', '#9B59B6'],
        text=[f'{r1_util:.1f}%', f'{r2_util:.1f}%'],
        textposition='outside',
        textfont=dict(color='white', size=14),
    ))
    fig.add_hline(y=50, line_dash='dash', line_color='rgba(255,255,255,0.3)',
                  annotation_text='50% baseline')
    fig.update_layout(
        title=dict(text='Renewable Resource Utilization', font=dict(color='white', size=16)),
        xaxis=dict(color='white'),
        yaxis=dict(range=[0, 110], color='white', gridcolor='rgba(255,255,255,0.1)'),
        plot_bgcolor='rgba(20,25,40,1)',
        paper_bgcolor='rgba(20,25,40,1)',
        font=dict(color='white'),
        height=280,
        margin=dict(l=40, r=40, t=50, b=40),
    )
    return fig
