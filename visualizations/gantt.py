"""visualizations/gantt.py — Interactive Gantt chart using Plotly."""
import plotly.graph_objects as go
import plotly.express as px


def create_gantt(gantt_data, makespan):
    if not gantt_data:
        return go.Figure()

    colors = px.colors.qualitative.Pastel + px.colors.qualitative.Set2
    fig = go.Figure()

    for i, row in enumerate(sorted(gantt_data, key=lambda x: x['job'])):
        color = colors[i % len(colors)]
        fig.add_trace(go.Bar(
            x=[row['duration']],
            y=[f"J{row['job']}"],
            base=[row['start']],
            orientation='h',
            marker=dict(color=color, line=dict(color='rgba(255,255,255,0.3)', width=1)),
            name=f"J{row['job']}",
            hovertemplate=(
                f"<b>Activity J{row['job']}</b><br>"
                f"Mode: {row['mode']}<br>"
                f"Start: {row['start']}<br>"
                f"Finish: {row['finish']}<br>"
                f"Duration: {row['duration']}<br>"
                f"R1: {row['r1']}  R2: {row['r2']}"
                "<extra></extra>"
            ),
            showlegend=False,
        ))

    fig.add_vline(
        x=makespan, line_dash='dash', line_color='#FF6B6B', line_width=2,
        annotation_text=f"Makespan = {makespan}",
        annotation_position="top right",
        annotation_font_color="#FF6B6B",
    )

    fig.update_layout(
        title=dict(text='Project Schedule — Gantt Chart', font=dict(size=18, color='white')),
        xaxis=dict(title='Time (units)', color='white', gridcolor='rgba(255,255,255,0.1)',
                   showgrid=True, zeroline=False),
        yaxis=dict(title='Activity', color='white', gridcolor='rgba(255,255,255,0.1)',
                   autorange='reversed'),
        plot_bgcolor='rgba(20,25,40,1)',
        paper_bgcolor='rgba(20,25,40,1)',
        font=dict(color='white'),
        height=max(400, len(gantt_data) * 22 + 100),
        bargap=0.2,
        margin=dict(l=60, r=40, t=60, b=50),
    )
    return fig
