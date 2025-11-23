import os
import io
from flask import Flask, render_template, request, redirect, url_for, flash, make_response
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

app = Flask(__name__)
app.secret_key = "super-secret-key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data.csv")

df = pd.read_csv(DATA_PATH)

# ------------------------------
# Tema Çerezi Fonksiyonu
# ------------------------------
def get_theme_from_cookie(request):
    theme_cookie = request.cookies.get("theme")
    if theme_cookie in ["dark", "light"]:
        return theme_cookie
    return "light"


# ------------------------------
# INDEX SAYFASI
# ------------------------------
@app.route("/")
def index():
    theme = get_theme_from_cookie(request)

    describe_html = df.describe().to_html(classes="table table-striped table-bordered")

    buffer = io.StringIO()
    df.info(buf=buffer)
    info_str = buffer.getvalue()

    columns = df.columns.tolist()
    numeric_columns = df.select_dtypes(include="number").columns.tolist()

    return render_template(
        "index.html",
        theme=theme,
        describe_table=describe_html,
        info_text=info_str,
        columns=columns,
        numeric_columns=numeric_columns,
    )


# ------------------------------
# GRAFİK ÜRETME
# ------------------------------
@app.route("/plot", methods=["POST"])
def plot():
    theme = get_theme_from_cookie(request)

    chart_type = request.form.get("chart_type")
    x_col = request.form.get("x_column")
    y_col = request.form.get("y_column")

    if not chart_type:
        flash("Bir grafik türü seçilmedi.", "danger")
        return redirect(url_for("index"))

    # Grafik oluşturulacak dataframe
    if x_col:
        cols = [x_col]
        if y_col:
            cols.append(y_col)
        plot_df = df[cols].dropna()
    else:
        plot_df = df.dropna()

    sns.set_theme(style="darkgrid" if theme == "dark" else "whitegrid")

    fig, ax = plt.subplots(figsize=(7, 4))

    # -------------------- GRAFİK TÜRLERİ ---------------------
    try:
        if chart_type == "scatter":
            sns.scatterplot(data=plot_df, x=x_col, y=y_col, ax=ax)

        elif chart_type == "line":
            sns.lineplot(data=plot_df, x=x_col, y=y_col, ax=ax)

        elif chart_type == "bar":
            sns.barplot(data=plot_df, x=x_col, y=y_col, ax=ax)

        elif chart_type == "hist":
            sns.histplot(data=plot_df, x=x_col, kde=True, ax=ax)

        elif chart_type == "box":
            if y_col:
                sns.boxplot(data=plot_df, x=x_col, y=y_col, ax=ax)
            else:
                sns.boxplot(data=plot_df, x=x_col, ax=ax)

        elif chart_type == "pie":
            pie_counts = plot_df[x_col].value_counts()
            ax.pie(pie_counts, labels=pie_counts.index, autopct="%1.1f%%")
            ax.set_ylabel("")  # Pie chart y-label kaldırılır.

        elif chart_type == "heatmap":
            corr = df.select_dtypes(include="number").corr()
            sns.heatmap(corr, annot=True, cmap="viridis", ax=ax)

        else:
            flash("Bilinmeyen grafik türü.", "danger")
            return redirect(url_for("index"))

    except Exception as e:
        flash(f"Grafik oluşturulurken hata: {str(e)}", "danger")
        return redirect(url_for("index"))

    ax.set_title(f"{chart_type.capitalize()} Grafik")
    fig.tight_layout()

    # Plot kaydet
    plot_dir = os.path.join(BASE_DIR, "static", "plots")
    os.makedirs(plot_dir, exist_ok=True)

    plot_path = os.path.join(plot_dir, "plot.png")
    fig.savefig(plot_path, dpi=100)
    plt.close(fig)

    return render_template(
        "plot.html",
        theme=theme,
        plot_url=url_for("static", filename="plots/plot.png"),
    )



# UYGULAMA
if __name__ == "__main__":
    app.run(debug=True)
