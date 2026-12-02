

import textwrap

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.ticker import StrMethodFormatter
import matplotlib.gridspec as gridspec
import seaborn as sns

import arcpy


from . import ChartContent
from pathlib import Path

try:
    from ..static_tools import helper_functions
except:
    import sys
    parent_dir = Path(__file__).resolve().parent.parent
    if str(parent_dir) not in sys.path:
        sys.path.insert(0, str(parent_dir))
    from static_tools import helper_functions




class CumuPOICountByOrigin(ChartContent):
    title = "Trace Chart"
    key = "poicount_timeranges"
    BOXPLOT_VERSION = "boxplot" #each time block is a boxplot
    BOXPLOT_DENSITY_VERSION = "boxplot_density" #box plot with density
    DENSITY_VERSION = "density" #shows average with 1 standard deviation band
    LINE_VERSION = "line" #Each origin is a transparent line

    PLOT_VERSION = DENSITY_VERSION

    def render(self, pdf: PdfPages, report) -> None:
        if report.metrics_type != report.METRIC_CUMULATIVE:
            return
        
        sns.set_theme(style="white",
              palette="Set2",
              rc={"font.size": 10,
              "axes.labelsize": 10,
              "axes.titlesize": 10,
              "xtick.labelsize": 10,
              "ytick.labelsize": 10})
        self.palette = sns.color_palette("Set2")
        self.cut_off_min = 30
        self.time_interval = 5
        arcpy.AddMessage("Creating origin trace chart.")
        self.create_plots(report, pdf)

    def create_plots(self, report,  pdfWriter: PdfPages):
        raw_colors = report.report_settings.get("colors_for_categories", [])
        raw_threshold_colors = ['#a6cee3', '#1f78b4',
                                '#b2df8a',
                                '#fb9a99',
                                '#fdbf6f',
                                '#e31a1c',
                                '#33a02c']
        base_colors = list(raw_colors.values()) if isinstance(raw_colors, dict) else list(raw_colors)
        base_poi_labels = report.settings_info.get("abbrevs_for_categories", {})
        pal = {pt: base_colors[i] if i < len(base_colors) else "#808080" for i, pt in enumerate(report.poi_types)}

        base_keys = ['origin_id', 'poi_type', 'mode', report.metrics_weight]
        within_cols = [c for c in report.metrics_df.columns if 'within' in c]
        pages_poi_types = []
        alpha_poi_types = sorted(report.poi_types)
        if len(alpha_poi_types) <=5:
            pages_poi_types.append(alpha_poi_types)
        else:
            groups = 0
            while groups<len(report.poi_types):
                pages_poi_types.append(alpha_poi_types[groups:groups+5])
                groups += 5

        metrics_df_melt = report.metrics_df.melt(id_vars=["origin_id", "poi_type", "network", "mode"], value_vars=within_cols).merge(report.metrics_df.groupby("origin_id")[report.metrics_weight].mean().reset_index())
        metrics_df_melt["variable"] = metrics_df_melt["variable"].apply(lambda x: f"{x.split('_')[0].strip().title()} {x.split('_')[1].strip()} min")
        metrics_df_melt = metrics_df_melt[metrics_df_melt["variable"].isin(metrics_df_melt["variable"].unique()[:3])]
        threshold_colors = {k:raw_threshold_colors[i] for i,k in enumerate(metrics_df_melt["variable"].unique())}
        header_colors = [threshold_colors[k] for i,k in enumerate(metrics_df_melt["variable"].unique())]


        for mode in report.modes:
            for page_pois in pages_poi_types:
                arcpy.AddMessage(f"Quadrant for {mode}, {page_pois}")
                title = f"Mode: {mode}"
                #_df_zero = metrics_df_melt.query(f"(network == '{report.network_type}') & (mode == '{mode}') & (poi_type in {page_pois}) & (value <=0)").copy()
                _df_gtzero = metrics_df_melt.query(f"(network == '{report.network_type}') & (mode == '{mode}') & (poi_type in {page_pois}) & (value >0)").copy()
                _df_gtzero["x_axis"] = None
                _df_gtzero["y_axis"] = None
                _df_gtzero["x_axis"] = _df_gtzero.groupby(["poi_type"])["value"].transform(
                    lambda x: (x - x.min()) / (x.max() - x.min()) if (x.max() - x.min()) != 0 else None
                )
                _df_gtzero["y_axis"] = np.log(_df_gtzero[report.metrics_weight] + .0001) # _df_gtzero[metrics_weight].rank(pct=True) #(_df_gtzero[metrics_weight] - _df_gtzero[metrics_weight].mean()) / _df_gtzero[metrics_weight].std()# np.sqrt(_df_gtzero[metrics_weight]) #(_df_gtzero[metrics_weight] - _df_gtzero[metrics_weight].min()) / (_df_gtzero[metrics_weight].max() - _df_gtzero[metrics_weight].min())#
                #_df_gtzero.groupby(["origin_id", "variable", "poi_type"])["y_axis"].max().reset_index()
                split = int((_df_gtzero["y_axis"].max() - _df_gtzero["y_axis"].min())/2.0)
                remove_empty = []
                for pt in page_pois:
                    if len(_df_gtzero.query(f"poi_type == '{pt}'")) <=0:
                        remove_empty.append(pt)
                _ = [page_pois.remove(x) for x in remove_empty]

                axes_dict = self.create_figure_with_panels(report.figsize, len(page_pois), 2, columns_gs=[.4, .6], add_legend=False)
                ax_indx = 1
                variable_count = _df_gtzero["variable"].nunique()
                cols = [x for x in _df_gtzero["variable"].unique()]
                for i, pt in enumerate(page_pois):

                    ax = axes_dict[f"ax{ax_indx}"]
                    legend = False
                    if i == 0:
                        legend = True
                    sns.scatterplot(data=_df_gtzero[_df_gtzero["poi_type"]==pt],
                                    x="x_axis",
                                    y="y_axis",
                                    hue="variable",
                                    legend=False,
                                    alpha=.2,
                                    size="x_axis",
                                    palette=threshold_colors,
                                    zorder=1,
                                ax=ax)

                    temp_poi = _df_gtzero.query(f"poi_type == '{pt}'")
                    max_x_value = temp_poi["value"].max()
                    min_x_value = temp_poi["value"].min()
                    max_y_value = _df_gtzero[report.metrics_weight].max()
                    min_y_value = _df_gtzero[report.metrics_weight].min()
                    
                    
                    # ax.axhline(y=split, color="red", linestyle="--")
                    # ax.axvline(x=.5, color="red", linestyle="--")
                    data = [[]] #for x in _df_gtzero["variable"].unique()]
                    traces = []
                    for i, x in enumerate(_df_gtzero["variable"].unique()):
                        max_cnt = temp_poi[temp_poi["variable"]==x].sort_values(["value", report.metrics_weight], ascending = False)
                        max_wt = temp_poi[temp_poi["variable"]==x].sort_values([report.metrics_weight,"value"], ascending = False)
                        min_cnt = temp_poi[temp_poi["variable"]==x].sort_values(["value", report.metrics_weight], ascending = True)
                        min_wt = temp_poi[temp_poi["variable"]==x].sort_values([report.metrics_weight,"value"], ascending = True)
                        table_str = []
                        previous = []
                        for z in [max_cnt, max_wt, min_cnt, min_wt]:
                            if len(z) > 0:
                                z = z.iloc[0]
                                if pd.notnull(z.all()):
                                    if z['origin_id'] not in previous:
                                        ax.scatter(z["x_axis"], z["y_axis"], facecolors=threshold_colors[x], edgecolors='black', linewidths=1, zorder=3)
                                        t_str = f"{z['origin_id']} ({z['value']}, {z[report.metrics_weight]})"
                                        table_str.append(t_str)
                                        traces.append(z['origin_id'])
                                        previous.append(z['origin_id'])
                        data[0].append("\n".join(table_str))
                    for trace in set(traces):
                        xs = temp_poi[temp_poi['origin_id']==trace]["x_axis"].values
                        ys = temp_poi[temp_poi['origin_id']==trace]["y_axis"].values
                        ax.plot(xs, ys,color="black", marker=".", alpha=.4, zorder=2)

                    ax.set_xticks([0,.5,1], labels=[str(int(min_x_value)),"<---- Total POI Within ---->", str(int(max_x_value))], size=6)
                    ax.set_title(f"{pt}", size=6)
                    ax.set_ylabel(None)
                    ax.set_xlabel(None)
                    ax.set_yticks([_df_gtzero["y_axis"].min(),split,_df_gtzero["y_axis"].max()],
                                labels=[str(min_y_value),f"<----Origin---->\n{report.metrics_weight_label}",
                                str(max_y_value)],
                                size=6,
                                va='center',
                                ha='center',
                                rotation=90)
                    table = axes_dict[f"ax{ax_indx+1}"].table(cellText=data, colLabels=cols, loc='center', cellLoc='left', colColours=header_colors)
                    axes_dict[f"ax{ax_indx+1}"].set_axis_off()
                    table.auto_set_font_size(False)
                    table.scale(1, 4)
                    for (row, col), cell in table.get_celld().items():
                        if row == 0:  # Row 0 contains the column headers
                            cell.set_text_props(fontsize=7) 
                            # Optional: reduce the cell height for the header row so it shrinks visually
                            cell.set_height(0.15)
                        else:
                            cell.set_text_props(fontsize=5)
                            cell.PAD = .05
                    ax_indx += 2
                    
                #handles, labels = axes_dict["ax1"].get_legend_handles_labels()
                #axes_dict["axLeg"].legend(handles, labels, title="Minutes", ncol=3, loc='upper center')
                if axes_dict["axLeg"]:
                    axes_dict["axLeg"].set_axis_off()
                axes_dict["ax1"].legend_ = None
                #desc_text = f"""Trace Chart: Examines individual Origins by their {report.metrics_weight_label} and total points of interest within three travel\n time thresholds for each POI category. The table lists origin ids by travel time\nthreshold for highlighted dotsselected because they had high/low values within time thresholds.\nThe paratheses shows the POI count at the origin threshold and the {report.metrics_weight_label} at the origin.\n The line connecting dots shows where origins were at different time thresholds\nMode: {report.mode_to_name[mode]}"""
                #axes_dict["axDesc"].text(.02, .5, desc_text, ha='left',va='center')
                
                body = (
                    "Examines individual Origins by their {report.metrics_weight_label} and total points of interest "
                    "within three travel time thresholds for each POI category. The table lists origin ids by travel time "
                    "threshold for highlighted dotsselected because they had high/low values within time thresholds. The "
                    "paratheses shows the POI count at the origin threshold and the {report.metrics_weight_label} at the origin."
                    "The line connecting dots shows where origins were at different time thresholds."
                )
                # 1. Wrap the body text
                wrapped_body = "\n".join(textwrap.wrap(body, width=95))

                # 2. Assemble with MathText bold markers
                desc_text = (
                    r"$\mathbf{Trace\ Chart:}$ "
                    + wrapped_body
                    + f"\n"
                    + rf"$\mathbf{{Mode:}}$ {report.mode_to_name[mode]}"
                )

                # 3. Draw text in axDesc
                plt.axes["axDesc"].text(
                    0.02, 
                    0.90, 
                    desc_text, 
                    ha='left', 
                    va='top', 
                    fontsize=8, 
                    linespacing=1.3, 
                    transform=plt.axes["axDesc"].transAxes
                )
                plt.axes["axDesc"].set_axis_off()
                
                
                plt.tight_layout(rect=[0.0, 0.05, 1.0, 1.0])
                pdfWriter.savefig()
