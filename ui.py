"""Midnight Fashion Archive: theme, CSS and small UI helpers."""
from __future__ import annotations

import html
import inspect

import streamlit as st

NAVY, CREAM, GOLD, WHITE = "#17243A", "#F2EBDD", "#B69A62", "#FFFFFF"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Source+Sans+3:wght@400;600&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Source Sans 3', 'Segoe UI', Arial, sans-serif; color: {NAVY}; }}
.stApp {{ background: {CREAM}; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1180px; }}
h1, h2, h3, .fea-serif {{ font-family: 'Cormorant Garamond', Georgia, 'Times New Roman', serif !important; color: {NAVY}; letter-spacing: .01em; }}
h2 {{ border-bottom: 1px solid {GOLD}; padding-bottom: .3rem; margin-top: 1.6rem; }}
/* sidebar */
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] a, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{ color: {CREAM}; }}
[data-testid="stSidebar"] a {{ text-decoration-color: {GOLD}; }}
.fea-brand {{ font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.7rem; font-weight: 700; color: {CREAM}; line-height: 1.1; }}
.fea-brand small {{ display:block; font-family:'Source Sans 3',sans-serif; font-size:.72rem; letter-spacing:.22em; text-transform:uppercase; color:{GOLD}; margin-top:.35rem; }}
/* buttons */
.stButton > button, [data-testid="stDownloadButton"] > button {{
  background: {GOLD}; color: {NAVY}; border: 1px solid {GOLD}; border-radius: 2px; font-weight: 600; letter-spacing: .04em; }}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {{ background: {NAVY}; color: {CREAM}; border-color: {NAVY}; }}
[data-testid="stSidebar"] .stButton > button:hover {{ background: {CREAM}; color: {NAVY}; border-color: {CREAM}; }}
/* metrics become cards */
[data-testid="stMetric"] {{ background: {WHITE}; border: 1px solid #e4dac3; border-left: 4px solid {GOLD}; padding: .8rem 1rem; border-radius: 2px; }}
[data-testid="stMetricLabel"] p {{ text-transform: uppercase; letter-spacing: .08em; font-size: .72rem; }}
[data-testid="stMetricValue"] {{ font-family: 'Cormorant Garamond', Georgia, serif; }}
/* custom blocks */
.fea-hero {{ background: {NAVY}; color: {CREAM}; padding: 2.4rem 2rem; border-radius: 2px; border-bottom: 4px solid {GOLD}; margin-bottom: 1.2rem; }}
.fea-hero h1 {{ color: {CREAM}; font-size: clamp(2rem, 6vw, 3.4rem); margin: 0 0 .4rem 0; line-height: 1.05; }}
.fea-hero p {{ color: {CREAM}; font-size: 1.05rem; max-width: 46rem; margin: 0; }}
.fea-kicker {{ font-size: .75rem; letter-spacing: .24em; text-transform: uppercase; color: {GOLD}; font-weight: 600; margin-bottom: .6rem; }}
.fea-note {{ background: {WHITE}; border-left: 4px solid {GOLD}; padding: .8rem 1rem; margin: .8rem 0; border-radius: 2px; }}
.fea-card-title {{ font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem; font-weight: 700; line-height: 1.2; margin: .4rem 0 .1rem 0; }}
.fea-meta {{ color: {GOLD}; font-weight: 600; font-size: .85rem; letter-spacing: .06em; }}
.fea-body {{ font-size: .93rem; margin-top: .3rem; }}
.fea-tag {{ display:inline-block; border:1px solid {GOLD}; color:{NAVY}; font-size:.72rem; padding:0 .45rem; margin:.15rem .2rem 0 0; border-radius:2px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {WHITE}; }}
@media (max-width: 640px) {{ .fea-hero {{ padding: 1.5rem 1.1rem; }} .block-container {{ padding-left: 1rem; padding-right: 1rem; }} }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value) -> str:
    """Escape archive text before it is placed inside custom HTML."""
    return html.escape("" if value is None else str(value))


def stretch(fn) -> dict:
    """Full-width kwargs that work on both older and newer Streamlit versions."""
    params = inspect.signature(fn).parameters
    return {"width": "stretch"} if "width" in params else {"use_container_width": True}


def show_chart(fig) -> None:
    st.plotly_chart(fig, **stretch(st.plotly_chart))


def show_table(df, **kwargs) -> None:
    st.dataframe(df, hide_index=True, **stretch(st.dataframe), **kwargs)


def show_image(url: str, caption: str | None = None) -> None:
    st.image(url, caption=caption, **stretch(st.image))


def style_fig(fig, x_title: str | None = None, y_title: str | None = None, height: int = 380):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=WHITE, height=height,
        font=dict(family="Source Sans 3, Segoe UI, Arial, sans-serif", color=NAVY),
        title=dict(font=dict(family="Cormorant Garamond, Georgia, serif", size=20)),
        colorway=[GOLD, NAVY, "#7A8CA8", "#D8C79F"], margin=dict(l=10, r=10, t=55, b=10),
    )
    fig.update_xaxes(title=x_title, gridcolor="#eee6d3", linecolor=NAVY)
    fig.update_yaxes(title=y_title, gridcolor="#eee6d3", linecolor=NAVY)
    return fig


def hero(kicker: str, title: str, text: str) -> None:
    st.markdown(
        f'<div class="fea-hero"><div class="fea-kicker">{esc(kicker)}</div><h1>{esc(title)}</h1><p>{esc(text)}</p></div>',
        unsafe_allow_html=True,
    )


def page_title(kicker: str, title: str) -> None:
    st.markdown(f'<div class="fea-kicker" style="margin-bottom:0">{esc(kicker)}</div>', unsafe_allow_html=True)
    st.title(title)


def note(text: str) -> None:
    st.markdown(f'<div class="fea-note">{esc(text)}</div>', unsafe_allow_html=True)


def record_card(title, meta, body, subjects, image=None, link=None) -> None:
    with st.container(border=True):
        if image:
            show_image(image)
        tags = "".join(f'<span class="fea-tag">{esc(s)}</span>' for s in subjects[:4])
        snippet = (body[:220] + "…") if body and len(body) > 220 else (body or "")
        st.markdown(
            f'<div class="fea-meta">{esc(meta)}</div><div class="fea-card-title">{esc(title or "Untitled record")}</div>'
            f'<div class="fea-body">{esc(snippet)}</div><div>{tags}</div>',
            unsafe_allow_html=True,
        )
        if link and str(link).lower().startswith(("http://", "https://")):
            st.markdown(f"[View in the source collection]({link})")
