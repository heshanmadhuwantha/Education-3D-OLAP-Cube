
import json
from pathlib import Path

import plotly.graph_objects as go


# =========================================================
# PROJECT PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_FILE = PROJECT_ROOT / "web" / "cube_data.json"
OUTPUT_FILE = PROJECT_ROOT / "web" / "index.html"


# =========================================================
# LOAD CUBE DATA
# =========================================================

def load_cube_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            "cube_data.json not found. "
            "Run: python -m cube.build_3d_cube"
        )

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# =========================================================
# CREATE CUBE GEOMETRY
# =========================================================

def create_cube():

    print("\n========== CREATING 3D OLAP VISUALIZATION ==========")

    data = load_cube_data()

    cells = data["cells"]

    age_groups = data["dimensions"]["age_group"]
    genders = data["dimensions"]["gender"]
    outcomes = data["dimensions"]["outcome"]

    total_students = data["total_students"]

    # Equal outer cube dimensions: 3 x 3 x 3
    cube_size = 3

    dx = cube_size / len(age_groups)
    dy = cube_size / len(genders)
    dz = cube_size / len(outcomes)

    max_count = max(
        cell["student_count"] for cell in cells
    )

    min_count = min(
        cell["student_count"] for cell in cells
    )

    figure = go.Figure()

    # =====================================================
    # COLOUR SCALE
    # =====================================================

    colorscale = [
        [0.0, "#17324D"],
        [0.25, "#176B87"],
        [0.50, "#20A4A8"],
        [0.75, "#63C7A5"],
        [1.0, "#D8F3DC"]
    ]

    def get_color(value):

        if max_count == min_count:
            normalized = 0.5
        else:
            normalized = (
                (value - min_count) /
                (max_count - min_count)
            )

        for index in range(len(colorscale) - 1):

            lower = colorscale[index]
            upper = colorscale[index + 1]

            if lower[0] <= normalized <= upper[0]:

                ratio = (
                    (normalized - lower[0]) /
                    (upper[0] - lower[0])
                )

                import matplotlib.colors as mcolors

                c1 = mcolors.to_rgb(lower[1])
                c2 = mcolors.to_rgb(upper[1])

                rgb = tuple(
                    c1[i] + (c2[i] - c1[i]) * ratio
                    for i in range(3)
                )

                return "rgb({}, {}, {})".format(
                    int(rgb[0] * 255),
                    int(rgb[1] * 255),
                    int(rgb[2] * 255)
                )

        return colorscale[-1][1]

    # =====================================================
    # CUBE CELLS
    # =====================================================

    for cell in cells:

        x_index = cell["x"]
        y_index = cell["y"]
        z_index = cell["z"]

        x0 = x_index * dx
        x1 = x0 + dx

        y0 = y_index * dy
        y1 = y0 + dy

        z0 = z_index * dz
        z1 = z0 + dz

        count = cell["student_count"]

        color = get_color(count)

        # Eight vertices of each solid cell
        vertices = [
            (x0, y0, z0),
            (x1, y0, z0),
            (x1, y1, z0),
            (x0, y1, z0),
            (x0, y0, z1),
            (x1, y0, z1),
            (x1, y1, z1),
            (x0, y1, z1)
        ]

        x_values = [v[0] for v in vertices]
        y_values = [v[1] for v in vertices]
        z_values = [v[2] for v in vertices]

        # Six faces of the rectangular cell
        faces_i = [0, 0, 0, 1, 4, 0, 0, 0, 3, 3, 2, 2]
        faces_j = [1, 2, 4, 2, 5, 4, 3, 5, 7, 4, 6, 3]
        faces_k = [2, 3, 5, 6, 6, 5, 7, 6, 6, 7, 7, 6]

        figure.add_trace(
            go.Mesh3d(
                x=x_values,
                y=y_values,
                z=z_values,
                i=faces_i,
                j=faces_j,
                k=faces_k,
                color=color,
                opacity=1.0,
                flatshading=True,
                showscale=False,
                name=cell["age_group"],
                customdata=[[
                    cell["age_group"],
                    cell["gender"],
                    cell["outcome"],
                    count
                ]] * 8,
                hovertemplate=(
                    "<b>Age Group:</b> %{customdata[0]}<br>"
                    "<b>Gender:</b> %{customdata[1]}<br>"
                    "<b>Outcome:</b> %{customdata[2]}<br>"
                    "<b>Students:</b> %{customdata[3]}"
                    "<extra></extra>"
                )
            )
        )

    # =====================================================
    # CUBE OUTLINE
    # =====================================================

    edges = [
        (0, 0, 0), (3, 0, 0),
        (3, 3, 0), (0, 3, 0),
        (0, 0, 0), (0, 0, 3),
        (3, 0, 3), (3, 0, 0),
        (3, 3, 0), (3, 3, 3),
        (0, 3, 3), (0, 3, 0),
        (0, 0, 3), (3, 0, 3),
        (3, 3, 3), (0, 3, 3),
        (0, 0, 3), (0, 3, 3)
    ]

    edge_x = []
    edge_y = []
    edge_z = []

    for point in edges:
        edge_x.append(point[0])
        edge_y.append(point[1])
        edge_z.append(point[2])

    figure.add_trace(
        go.Scatter3d(
            x=edge_x,
            y=edge_y,
            z=edge_z,
            mode="lines",
            line=dict(
                color="#102A43",
                width=5
            ),
            hoverinfo="skip",
            showlegend=False
        )
    )

    # =====================================================
    # LAYOUT
    # =====================================================

    figure.update_layout(
        title=dict(
            text=(
                "<b>EDUCATION 3D OLAP CUBE</b>"
                "<br><sup>Student Distribution Analysis</sup>"
            ),
            x=0.5,
            font=dict(
                size=23,
                color="#17324D"
            )
        ),

        paper_bgcolor="#F4F8FB",
        plot_bgcolor="#F4F8FB",

        font=dict(
            family="Arial",
            color="#17324D"
        ),

        scene=dict(
            xaxis=dict(
                title="AGE GROUP",
                tickmode="array",
                tickvals=[
                    (i + 0.5) * dx
                    for i in range(len(age_groups))
                ],
                ticktext=age_groups,
                showbackground=True,
                backgroundcolor="#EAF1F6",
                gridcolor="#B8C9D6"
            ),

            yaxis=dict(
                title="GENDER",
                tickmode="array",
                tickvals=[
                    (i + 0.5) * dy
                    for i in range(len(genders))
                ],
                ticktext=genders,
                showbackground=True,
                backgroundcolor="#EAF1F6",
                gridcolor="#B8C9D6"
            ),

            zaxis=dict(
                title="ACADEMIC OUTCOME",
                tickmode="array",
                tickvals=[
                    (i + 0.5) * dz
                    for i in range(len(outcomes))
                ],
                ticktext=outcomes,
                showbackground=True,
                backgroundcolor="#EAF1F6",
                gridcolor="#B8C9D6"
            ),

            aspectmode="data",
            camera=dict(
                eye=dict(x=1.7, y=1.7, z=1.5)
            )
        ),

        margin=dict(
            l=0,
            r=0,
            t=90,
            b=0
        ),

        height=800,

        annotations=[
            dict(
                text=(
                    f"<b>Total Students: {total_students:,}</b>"
                    f" &nbsp; | &nbsp; "
                    f"Cube Cells: {len(cells)}"
                ),
                x=0.5,
                y=0.02,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(
                    size=16,
                    color="#176B87"
                )
            )
        ]
    )

    # =====================================================
    # SAVE HTML
    # =====================================================

    figure.write_html(
        str(OUTPUT_FILE),
        include_plotlyjs=True,
        full_html=True,
        config={
            "responsive": True,
            "displaylogo": False,
            "scrollZoom": True
        }
    )

    print("\n========== VISUALIZATION VALIDATION ==========")
    print(f"Cube cells: {len(cells)}")
    print(f"Age groups: {len(age_groups)}")
    print(f"Genders: {len(genders)}")
    print(f"Outcomes: {len(outcomes)}")
    print(f"Total students: {total_students}")

    print("\nGenerated file:")
    print(OUTPUT_FILE)

    print("\n3D OLAP VISUALIZATION GENERATED SUCCESSFULLY.")


if __name__ == "__main__":
    create_cube()
