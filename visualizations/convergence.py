"""visualizations/convergence.py — GA vs HGA convergence curves."""
import plotly.graph_objects as go


def create_convergence(ga_conv, hga_conv, lb=None):
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=list(range(len(ga_conv))),
        y=ga_conv,
        mode='lines',
        name='Standard GA',
        line=dict(color='#F18F01', width=2),
    ))

    fig.add_trace(go.Scatter(
        x=list(range(len(hga_conv))),
        y=hga_conv,
        mode='lines',
        name='Hybrid GA (HGA)',
        line=dict(color='#A23B72', width=2.5),
    ))

    if lb and lb > 0:
        fig.add_hline(
            y=lb, line_dash='dot', line_color='#2E86AB', line_width=1.5,
            annotation_text=f'Lower Bound = {lb}',
            annotation_font_color='#2E86AB',
        )

    fig.update_layout(
        title=dict(text='Convergence Analysis: GA vs. HGA', font=dict(size=18, color='white')),
        xaxis=dict(title='Generation', color='white', gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(title='Best Makespan', color='white', gridcolor='rgba(255,255,255,0.1)'),
        plot_bgcolor='rgba(20,25,40,1)',
        paper_bgcolor='rgba(20,25,40,1)',
        font=dict(color='white'),
        legend=dict(bgcolor='rgba(255,255,255,0.05)', bordercolor='rgba(255,255,255,0.1)'),
        height=380,
        margin=dict(l=60, r=40, t=60, b=50),
    )
    return fig
