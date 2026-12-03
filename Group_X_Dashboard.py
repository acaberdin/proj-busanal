"""
Group X: Olist E-Commerce Dashboard (Plotly Dash)
Run:  pip install -r requirements.txt
      python Group_X_Dashboard.py     ->  open http://127.0.0.1:8050
Loads Group_X_Dataset.csv or builds it from Olist source CSVs in archive/ or olist_data/.
"""
import numpy as np, pandas as pd
import plotly.express as px, plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATA_CANDIDATES = [
    APP_DIR / "Group_X_Dataset.csv",
    APP_DIR / "olist_customers_dataset.csv" / "Group_X_Dataset.csv",
]
RAW_DATA_DIRS = [APP_DIR / "olist_data", APP_DIR / "archive"]
REQUIRED_COLUMNS = {
    "order_purchase_timestamp", "purchase_month", "order_status", "customer_state",
    "product_category", "price", "payment_type", "order_id", "review_score",
    "delivery_days", "customer_city", "freight_value",
}
RAW_FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "product_category_name_translation.csv",
]

def build_from_raw_data(folder):
    dates = [
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ]
    orders = pd.read_csv(folder / "olist_orders_dataset.csv", parse_dates=dates)
    items = pd.read_csv(folder / "olist_order_items_dataset.csv")
    customers = pd.read_csv(folder / "olist_customers_dataset.csv")
    products = pd.read_csv(folder / "olist_products_dataset.csv")
    payments = pd.read_csv(folder / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(folder / "olist_order_reviews_dataset.csv")
    translations = pd.read_csv(folder / "product_category_name_translation.csv")

    payments = payments.groupby("order_id").agg(
        payment_type=("payment_type", lambda values: values.mode().iat[0]),
        payment_installments=("payment_installments", "max"),
        payment_value=("payment_value", "sum"),
    ).reset_index()
    reviews = reviews.groupby("order_id").agg(
        review_score=("review_score", "mean")
    ).reset_index()

    frame = (items.merge(orders, on="order_id", how="left")
             .merge(customers, on="customer_id", how="left")
             .merge(products, on="product_id", how="left")
             .merge(translations, on="product_category_name", how="left")
             .merge(payments, on="order_id", how="left")
             .merge(reviews, on="order_id", how="left"))
    frame["product_category"] = frame["product_category_name_english"].fillna(
        frame["product_category_name"]
    )
    frame["delivery_days"] = (
        frame["order_delivered_customer_date"] - frame["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400
    frame["purchase_month"] = (
        frame["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    )
    return frame.drop(columns=["product_category_name_english"])

df = None
DATA_ERROR = None
DATA = None
for data_path in DATA_CANDIDATES:
    if not data_path.is_file():
        continue
    try:
        candidate = pd.read_csv(data_path)
    except pd.errors.ParserError as exc:
        DATA_ERROR = f"Could not read {data_path}: {exc}"
        continue
    missing_columns = sorted(REQUIRED_COLUMNS.difference(candidate.columns))
    if not missing_columns:
        df = candidate
        DATA = data_path
        break
    DATA_ERROR = (
        f"{data_path} is not the merged dashboard dataset; it is missing required "
        f"columns: {', '.join(missing_columns)}."
    )

if df is None:
    for data_dir in RAW_DATA_DIRS:
        missing_files = [name for name in RAW_FILES if not (data_dir / name).is_file()]
        if missing_files:
            continue
        df = build_from_raw_data(data_dir)
        DATA = data_dir
        DATA_ERROR = None
        break

if df is None:
    if DATA_ERROR is None:
        DATA_ERROR = (
            "Dashboard data is missing. Add Group_X_Dataset.csv beside this script, "
            "or place all seven original Olist CSVs in archive/ or olist_data/."
        )
    df = pd.DataFrame(columns=[
        "order_purchase_timestamp", "purchase_month", "order_status", "customer_state",
        "product_category", "price", "payment_type", "order_id", "review_score",
        "delivery_days", "customer_city", "year",
    ])
else:
    df["order_purchase_timestamp"] = pd.to_datetime(
        df["order_purchase_timestamp"], errors="coerce"
    )
    df["purchase_month"] = pd.to_datetime(df["purchase_month"], errors="coerce")
    df = df[~df.order_status.isin(["canceled", "unavailable"])].copy()
    df["year"] = df.order_purchase_timestamp.dt.year

STATES = sorted(df.customer_state.dropna().unique())
CATS = df.groupby("product_category").price.sum().nlargest(30).index.tolist() if not df.empty else []
PAYS = sorted(df.payment_type.dropna().unique())
YEARS = sorted(df.year.dropna().unique().astype(int))

def filter_df(years, states, cats, pays):
    d = df
    if years: d = d[d.year.isin(years)]
    if states: d = d[d.customer_state.isin(states)]
    if cats: d = d[d.product_category.isin(cats)]
    if pays: d = d[d.payment_type.isin(pays)]
    return d

CHART_FONT = 'Inter, "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif'
PALETTE = {
    "navy": "#142D4E",
    "blue": "#245B91",
    "accent": "#4F7DF3",
    "teal": "#0D9488",
    "amber": "#D97706",
    "coral": "#DC2626",
    "muted": "#94A3B8",
    "grid": "#EDF2F7",
    "axis": "#64748B",
    "axis_title": "#475569",
    "text": "#172B45",
}

QUESTIONS = [
    {
        "num": 1,
        "pill": "Price",
        "eyebrow": "Q1 · DISTRIBUTION",
        "title": "Item Price Distribution",
        "description": "Histogram of item prices up to the 99th percentile (BRL).",
        "tall": False,
        "full": False,
    },
    {
        "num": 2,
        "pill": "Revenue",
        "eyebrow": "Q2 · TREND ANALYSIS",
        "title": "Monthly Revenue Trend",
        "description": "Monthly gross item revenue across months with at least 30 orders.",
        "tall": False,
        "full": False,
    },
    {
        "num": 3,
        "pill": "Category Mix",
        "eyebrow": "Q3 · CROSS-TABULATION",
        "title": "Category Mix by State",
        "description": "Share (%) of each top state's items across the top 10 product categories.",
        "tall": True,
        "full": False,
    },
    {
        "num": 4,
        "pill": "Drill-Down",
        "eyebrow": "Q4 · HIERARCHICAL DRILL-DOWN",
        "title": "Revenue Drill-Down: State → City → Category",
        "description": "Top 6 states, top 4 cities per state, and top 5 categories per city (click tiles to zoom).",
        "tall": True,
        "full": False,
    },
    {
        "num": 5,
        "pill": "Delivery",
        "eyebrow": "Q5 · CORRELATION & TREND",
        "title": "Delivery Time vs. Review Score",
        "description": "Average review score by rounded delivery days (≤ 40 days, ≥ 5 items/day) with OLS trendline.",
        "tall": False,
        "full": False,
    },
    {
        "num": 6,
        "pill": "Peak Month",
        "eyebrow": "Q6 · PEAK DRIVER ANALYSIS",
        "title": "Category Mix in Peak Revenue Month",
        "description": "Percentage-point shift in category revenue share compared with all other months.",
        "tall": False,
        "full": False,
    },
    {
        "num": 7,
        "pill": "Regional Freight",
        "eyebrow": "Q7 · REGIONAL LOGISTICS",
        "title": "Delivery Time, Freight Burden & Satisfaction by State",
        "description": "States with ≥ 100 orders sized by order volume and colored by average review score.",
        "tall": True,
        "full": True,
    },
]

def style_figure(fig, x_title=None, y_title=None, margin=None, showlegend=None):
    """Apply consistent enterprise BI typography, gridlines, margins, and tooltips."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(family=CHART_FONT, size=12, color=PALETTE["text"]),
        title=None,
        margin=margin or dict(t=20, r=24, b=52, l=64),
        hoverlabel=dict(
            bgcolor=PALETTE["navy"],
            bordercolor=PALETTE["navy"],
            font=dict(family=CHART_FONT, size=12, color="#FFFFFF"),
        ),
    )
    if showlegend is not None:
        fig.update_layout(showlegend=showlegend)
    fig.update_xaxes(
        gridcolor=PALETTE["grid"],
        linecolor="#E2E8F0",
        zerolinecolor="#CBD5E1",
        tickfont=dict(size=11, color=PALETTE["axis"]),
        title_font=dict(size=12, color=PALETTE["axis_title"]),
        title_standoff=10,
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor=PALETTE["grid"],
        linecolor="#E2E8F0",
        zerolinecolor="#CBD5E1",
        tickfont=dict(size=11, color=PALETTE["axis"]),
        title_font=dict(size=12, color=PALETTE["axis_title"]),
        title_standoff=10,
        automargin=True,
    )
    if x_title is not None:
        fig.update_xaxes(title_text=x_title)
    if y_title is not None:
        fig.update_yaxes(title_text=y_title)
    return fig

def empty(title):
    f = go.Figure()
    f.add_annotation(
        text="No data available for the selected filters",
        xref="paper", yref="paper", x=0.5, y=0.5,
        showarrow=False,
        font=dict(family=CHART_FONT, size=13, color=PALETTE["axis"]),
    )
    f.update_xaxes(visible=False)
    f.update_yaxes(visible=False)
    return style_figure(f, margin=dict(t=20, r=20, b=20, l=20))

def build_figures(d):
    q6_meta = ""
    if d.empty:
        return ["0 BRL", "0", "0 BRL", "n/a"] + [
            empty(f"Q{i}") for i in range(1, 8)
        ] + [q6_meta]
    # KPIs
    k_rev = f"{d.price.sum():,.0f} BRL"; k_ord = f"{d.order_id.nunique():,}"
    k_aov = f"{d.price.sum()/d.order_id.nunique():,.0f} BRL"
    k_rev_score = f"{d.review_score.mean():.2f} / 5" if d.review_score.notna().any() else "n/a"

    # Q2 trend
    m = d.groupby("purchase_month").agg(revenue=("price", "sum"), orders=("order_id", "nunique"))
    m = m[m.orders >= 30]
    if m.empty:
        f2 = empty("Q2")
    else:
        f2 = px.line(
            m.reset_index(), x="purchase_month", y="revenue", markers=True,
            labels={"purchase_month": "Month", "revenue": "Revenue (BRL)"},
        )
        f2.update_traces(
            line=dict(color=PALETTE["blue"], width=2.5),
            marker=dict(color=PALETTE["accent"], size=6, line=dict(width=1.5, color="#FFFFFF")),
            fill="tozeroy",
            fillcolor="rgba(79, 125, 243, 0.08)",
        )
        style_figure(f2, x_title="Month", y_title="Revenue (BRL)", margin=dict(t=16, r=20, b=52, l=70))

    # Q3 category x state heatmap (column %)
    tc = d.product_category.value_counts().head(10).index; ts = d.customer_state.value_counts().head(10).index
    sub = d[d.product_category.isin(tc) & d.customer_state.isin(ts)]
    if sub.empty: f3 = empty("Q3: Category mix by state")
    else:
        ct = pd.crosstab(sub.product_category, sub.customer_state); ct = ct.div(ct.sum(axis=0), axis=1) * 100
        f3 = px.imshow(
            ct.round(1), text_auto=".0f", aspect="auto", color_continuous_scale="Blues",
            labels={"x": "Customer state", "y": "Product category", "color": "% of items"},
        )
        f3.update_coloraxes(
            colorbar=dict(
                title=dict(text="% items", side="right"),
                orientation="h",
                x=0.5, xanchor="center",
                y=1.03, yanchor="bottom",
                lenmode="pixels", len=140, thickness=10,
                nticks=4,
            )
        )
        style_figure(f3, x_title="Customer state", y_title="Product category", margin=dict(t=42, r=14, b=56, l=16))
        f3.update_xaxes(dtick=1, tickangle=-45, tickfont=dict(size=10, color=PALETTE["axis"]))

    # Q4 treemap drill-down
    lvl = d.groupby(["customer_state", "customer_city", "product_category"], as_index=False).price.sum()
    st_top = d.groupby("customer_state").price.sum().nlargest(6).index
    lvl = lvl[lvl.customer_state.isin(st_top)]
    city_top = (lvl.groupby(["customer_state", "customer_city"]).price.sum().reset_index()
                .sort_values("price", ascending=False).groupby("customer_state").head(4))
    lvl = lvl.merge(city_top[["customer_state", "customer_city"]], on=["customer_state", "customer_city"])
    lvl = lvl.sort_values("price", ascending=False).groupby(["customer_state", "customer_city"]).head(5)
    if lvl.empty:
        f4 = empty("Q4")
    else:
        f4 = px.treemap(
            lvl, path=[px.Constant("All"), "customer_state", "customer_city", "product_category"],
            values="price", color="price", color_continuous_scale="Blues",
        )
        f4.update_traces(
            marker=dict(line=dict(width=1, color="#FFFFFF")),
            hovertemplate="<b>%{label}</b><br>Revenue: %{value:,.0f} BRL<extra></extra>",
        )
        f4.update_coloraxes(colorbar=dict(title="Revenue", thickness=12, len=0.85))
        style_figure(f4, margin=dict(t=12, r=16, b=12, l=12))

    # Q5 delivery days vs review
    r = d.dropna(subset=["delivery_days", "review_score"]); r = r[r.delivery_days <= 40]
    if len(r) < 10: f5 = empty("Q5: Delivery time vs review score")
    else:
        g = r.assign(day=r.delivery_days.round()).groupby("day").review_score.agg(["mean", "size"]).reset_index()
        g = g[g["size"] >= 5]
        f5 = px.scatter(
            g, x="day", y="mean", size="size", size_max=28,
            labels={"day": "Delivery time (days)", "mean": "Average review score", "size": "Items"},
        )
        f5.update_traces(
            marker=dict(color=PALETTE["accent"], opacity=0.75, line=dict(width=1, color="#FFFFFF")),
            selector=dict(mode="markers"),
        )
        if len(g) >= 3:
            b, a = np.polyfit(r.delivery_days, r.review_score, 1); xs = np.array([g.day.min(), g.day.max()])
            f5.add_trace(go.Scatter(
                x=xs, y=a + b * xs, mode="lines",
                name=f"OLS trend ({b:.3f}/day)",
                line=dict(color=PALETTE["coral"], width=2.5),
            ))
        style_figure(f5, x_title="Delivery time (days)", y_title="Average review score", margin=dict(t=32, r=20, b=52, l=64))
        f5.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11)))

    # Q6 peak-month drivers
    monthly = d.groupby("purchase_month").agg(
        revenue=("price", "sum"), orders=("order_id", "nunique")
    )
    monthly = monthly[monthly.orders >= 30]
    if len(monthly) < 2:
        f6 = empty("Q6: What drove the peak month?")
    else:
        peak_month = monthly.revenue.idxmax()
        peak = d[d.purchase_month == peak_month]
        rest = d[d.purchase_month != peak_month]
        peak_revenue = peak.price.sum()
        rest_revenue = rest.price.sum()
        if rest.empty or peak_revenue <= 0 or rest_revenue <= 0:
            f6 = empty("Q6: What drove the peak month?")
        else:
            peak_share = peak.groupby("product_category").price.sum() / peak_revenue
            rest_share = rest.groupby("product_category").price.sum() / rest_revenue
            share_change = (peak_share.subtract(rest_share, fill_value=0) * 100)
            highlighted = pd.concat([
                share_change.nlargest(5), share_change.nsmallest(5)
            ]).loc[lambda values: ~values.index.duplicated(keep="first")].sort_values()
            other_months = monthly.drop(index=peak_month)
            order_index = monthly.loc[peak_month, "orders"] / other_months.orders.mean()
            peak_aov = monthly.loc[peak_month, "revenue"] / monthly.loc[peak_month, "orders"]
            other_aov = other_months.revenue / other_months.orders
            aov_index = peak_aov / other_aov.mean()
            q6_meta = f"Peak: {peak_month:%b %Y}  ·  Orders {order_index:.1f}x  ·  AOV {aov_index:.1f}x typical"
            bar_colors = [PALETTE["blue"] if v >= 0 else PALETTE["muted"] for v in highlighted.values]
            f6 = px.bar(
                highlighted, x=highlighted.values, y=highlighted.index, orientation="h",
                labels={"x": "Revenue share change (pp)", "y": "Product category"},
            )
            f6.update_traces(marker_color=bar_colors)
            f6.add_vline(x=0, line_color="#CBD5E1", line_width=1.5)
            style_figure(f6, x_title="Revenue share change (pp)", y_title="", margin=dict(t=16, r=20, b=52, l=24))

    # Q7 state delivery time and freight burden
    state_stats = d.groupby("customer_state").agg(
        orders=("order_id", "nunique"),
        revenue=("price", "sum"),
        freight=("freight_value", "sum"),
        delivery_days=("delivery_days", "mean"),
        review=("review_score", "mean"),
    )
    state_stats["freight_share_%"] = state_stats.freight / state_stats.revenue * 100
    state_stats = state_stats[state_stats.orders >= 100].reset_index()
    state_stats = state_stats.dropna(subset=["delivery_days", "freight_share_%"])
    if state_stats.empty:
        f7 = empty("Q7: Do remote states pay more and wait longer?")
    else:
        f7 = px.scatter(
            state_stats, x="delivery_days", y="freight_share_%",
            size="orders", color="review", size_max=36,
            hover_name="customer_state", color_continuous_scale="RdYlGn",
            labels={
                "delivery_days": "Average delivery time (days)",
                "freight_share_%": "Freight as % of item price",
                "review": "Average review",
                "orders": "Orders",
            },
        )
        f7.update_traces(marker=dict(opacity=0.85, line=dict(width=1.2, color="#FFFFFF")))
        f7.update_coloraxes(colorbar=dict(title="Avg review", thickness=12, len=0.85))
        style_figure(f7, x_title="Average delivery time (days)", y_title="Freight as % of item price", margin=dict(t=20, r=24, b=52, l=64))

    # Q1 price distribution
    p = d.price[d.price <= d.price.quantile(.99)]
    f1 = px.histogram(p, nbins=50, labels={"value": "Price (BRL)", "count": "Items"})
    f1.update_traces(marker_color=PALETTE["accent"], marker_line_width=0)
    f1.update_layout(bargap=0.08)
    style_figure(f1, x_title="Price (BRL)", y_title="Number of items", margin=dict(t=16, r=20, b=52, l=64), showlegend=False)
    return [k_rev, k_ord, k_aov, k_rev_score, f1, f2, f3, f4, f5, f6, f7, q6_meta]

def kpi(label, id_, caption, accent):
    return html.Div([
        html.Div([
            html.Span(className=f"kpi-dot kpi-dot-{accent}"),
            html.Span(label, className="kpi-label"),
        ], className="kpi-header"),
        html.Div(id=id_, className="kpi-value"),
        html.Div(caption, className="kpi-caption"),
    ], className=f"kpi-card kpi-card-{accent}")

def drop(label, id_, opts, w):
    return html.Div([
        html.Label(label, className="filter-label"),
        dcc.Dropdown(id=id_, options=opts, multi=True, placeholder="All", className="filter-dropdown"),
    ], className="filter-field", style={"--filter-width": str(w)})

def chart_card(q):
    classes = ["chart-card"]
    if q["full"]:
        classes.append("chart-card-full")
    graph_class = "question-graph question-graph-tall" if q["tall"] else "question-graph"
    header_top = [html.Span(q["eyebrow"], className="chart-eyebrow")]
    if q["num"] == 6:
        header_top.append(html.Span(id="q6-meta", className="chart-meta-pill"))
    return html.Article(
        [
            html.Div([
                html.Div(header_top, className="chart-card-top"),
                html.H3(q["title"], className="chart-title"),
                html.P(q["description"], className="chart-description"),
            ], className="chart-card-header"),
            dcc.Graph(
                id=f"g-q{q['num']}",
                config={"displayModeBar": False, "responsive": True},
                className=graph_class,
            ),
        ],
        className=" ".join(classes),
        id=f"chart-q{q['num']}",
    )

CAT_OPTS = [{"label": c.replace("_", " ").title(), "value": c} for c in CATS]
PAY_OPTS = [{"label": p.replace("_", " ").title(), "value": p} for p in PAYS]

app = Dash(__name__); app.title = "Olist E-Commerce Dashboard"
server = app.server
app.layout = html.Div(className="dashboard-shell", children=[
    html.Header(className="dashboard-header", children=[
        html.Div(className="header-copy", children=[
            html.Div("OLIST E-COMMERCE  /  BUSINESS INSIGHTS", className="header-eyebrow"),
            html.H1("Performance Dashboard", className="header-title"),
            html.P(
                "Seven analytical views into sales trends, customer behavior, and regional delivery.",
                className="header-description",
            ),
        ]),
        html.Div(className="header-badges", children=[
            html.Span([html.Span(className="status-dot"), "Interactive Report"], className="header-badge"),
            html.Span("7 Questions", className="header-badge header-badge-accent"),
        ]),
    ]),
    html.Main(className="dashboard-main", children=[
        html.Div(DATA_ERROR, className="data-warning") if DATA_ERROR else html.Div(),
        html.Section(className="filter-panel", children=[
            html.Div(className="section-heading filter-heading", children=[
                html.Div([
                    html.Div("REFINE THE VIEW", className="section-eyebrow"),
                    html.H2("Explore the Data", className="section-title"),
                ]),
                html.Div("Filters apply across all KPIs and analytical views", className="section-note"),
            ]),
            html.Div([
                drop("Year", "f-year", [{"label": str(y), "value": y} for y in YEARS], 1),
                drop("State", "f-state", STATES, 1),
                drop("Category · Top 30", "f-cat", CAT_OPTS, 1.4),
                drop("Payment Type", "f-pay", PAY_OPTS, 1),
            ], className="filter-grid"),
        ]),
        html.Section(className="kpi-grid", children=[
            kpi("Revenue", "k-rev", "Gross item sales", "blue"),
            kpi("Orders", "k-ord", "Unique non-canceled orders", "navy"),
            kpi("Average Order Value", "k-aov", "Revenue per unique order", "teal"),
            kpi("Average Review", "k-score", "Mean customer score (1–5)", "amber"),
        ]),
        html.Section(className="charts-section", children=[
            html.Div(className="question-nav-bar", children=[
                html.Div(className="section-heading charts-heading", children=[
                    html.Div([
                        html.Div("QUESTION BY QUESTION", className="section-eyebrow"),
                        html.H2("Business Insights", className="section-title"),
                    ]),
                    html.Div("7 analytical views", className="section-note"),
                ]),
                html.Nav(className="question-nav", **{"aria-label": "Analytical Questions"}, children=[
                    html.A(
                        [html.Span(f"Q{q['num']}", className="q-num"), html.Span(q["pill"], className="q-pill")],
                        href=f"#chart-q{q['num']}",
                        className="question-link is-active" if q["num"] == 1 else "question-link",
                        **{"data-target": f"chart-q{q['num']}"},
                    )
                    for q in QUESTIONS
                ]),
            ]),
            html.Div([chart_card(q) for q in QUESTIONS], className="chart-grid"),
        ]),
    ]),
    html.Footer(className="dashboard-footer", children=[
        html.Span("OLIST  ·  E-COMMERCE ANALYTICS"),
        html.Span(f"{len(df):,} item records  ·  Canceled and unavailable orders excluded"),
    ]),
])

@app.callback([Output("k-rev", "children"), Output("k-ord", "children"), Output("k-aov", "children"),
               Output("k-score", "children"), Output("g-q1", "figure"), Output("g-q2", "figure"),
               Output("g-q3", "figure"), Output("g-q4", "figure"), Output("g-q5", "figure"),
               Output("g-q6", "figure"), Output("g-q7", "figure"), Output("q6-meta", "children")],
              [Input("f-year", "value"), Input("f-state", "value"), Input("f-cat", "value"), Input("f-pay", "value")])
def update(years, states, cats, pays):
    return build_figures(filter_df(years, states, cats, pays))

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
