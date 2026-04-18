import os
import sys

# 1. FIX PATHS FIRST: Ensure project root is in sys.path
# This must happen before importing any local modules
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import dash
from dash import html, dcc
import dash_bootstrap_components as dbc

# 2. INITIALIZE APP
# We explicitly set the pages_folder to ensure Dash finds it
app = dash.Dash(
    __name__,
    use_pages=True,
    pages_folder=os.path.join(os.path.dirname(__file__), "pages"),
    external_stylesheets=[dbc.themes.FLATLY],
    suppress_callback_exceptions=True
)

# Navbar
navbar = dbc.NavbarSimple(
    children=[
        dbc.NavItem(dbc.NavLink("COO Report", href="/")),
        dbc.NavItem(dbc.NavLink("CFO Report", href="/cfo")),
    ],
    brand="EnergiController Analytics",
    brand_href="/",
    color="primary",
    dark=True,
    className="mb-4"
)

app.layout = html.Div([
    navbar,
    dash.page_container
])

if __name__ == "__main__":
    print(f"Project Root: {project_root}")
    print("Starting EnergiController Dashboard...")
    app.run(debug=True, port=8050)
