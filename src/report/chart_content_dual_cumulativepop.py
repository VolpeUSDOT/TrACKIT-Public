

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.ticker import StrMethodFormatter
import matplotlib.gridspec as gridspec

import seaborn as sns
import textwrap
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




class CumulativePopulationbyTravelTime(ChartContent):
    title = "Running Total with Access to Nth Destination by Travel Time"
    key = "poiweight_timeranges"

    def render(self, pdf: PdfPages, report) -> None:

        if report.metrics_type != report.METRIC_DUAL:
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
        arcpy.AddMessage("Creating cumulative weight function.")
        self.create_plots(report, pdf)

    def create_plots(self, report,  pdfWriter: PdfPages):
        raw_colors = report.report_settings.get("colors_for_categories", [])
        base_colors = list(raw_colors.values()) if isinstance(raw_colors, dict) else list(raw_colors)
        pal = {pt: base_colors[i] if i < len(base_colors) else "#808080" for i, pt in enumerate(report.poi_types)}
        group_cols = ["poi_type", "mode"]
        mode_order = []
        for mode in report.modes:
            mode_name = report.mode_to_name.get(mode, mode)
            mode_order.append(mode_name)
        df_sum = (
                report.metrics_df.sort_values("travel_time_sec")
                .assign(sum=lambda df: df.groupby(group_cols)[report.metrics_weight].cumsum())
            )
        df_sum["tt_min"] = df_sum["travel_time_sec"] / 60
        df_sum["mode"] = df_sum["mode"].apply(lambda x: report.mode_to_name[x])
        total_origin_pop = df_sum.groupby("origin_id")[report.metrics_weight].mean().reset_index()[report.metrics_weight].sum()
        nth_destination = {row["poi_type"]:f"{row['nth_destination']:.0f}" for _, row in df_sum.groupby("poi_type")["nth_destination"].first().reset_index().iterrows()}
        pages_poi_types = []
        alpha_poi_types = sorted(report.poi_types)
        if len(alpha_poi_types) <=5:
            pages_poi_types.append(alpha_poi_types)
        else:
            groups = 0
            while groups<len(report.poi_types):
                pages_poi_types.append(alpha_poi_types[groups:groups+5])
                groups += 5
        for page_pois in pages_poi_types:
            max_tt = df_sum[df_sum["poi_type"].isin(page_pois)]["tt_min"].max()
            ticks = list(range(0, int(np.floor(max_tt)), 10))
            g = sns.FacetGrid(df_sum[df_sum["poi_type"].isin(page_pois)],
                            col="mode",
                            col_order=mode_order,
                            row="poi_type",
                            row_order=page_pois,
                            hue="poi_type",
                            palette=pal,
                            gridspec_kws={"bottom": 0.20})
            g.refline(y=total_origin_pop, color="black", linestyle="--", alpha=.5)
            g.map_dataframe(sns.lineplot, x="tt_min", y="sum", errorbar=None, lw=2)
            ax_desc = g.figure.add_axes([0.10, 0.02, 0.80, 0.12])
            ax_desc.axis("off")


            body = (
                f"How many/much {report.metrics_weight_label} can access N destinations within a given travel time? "
                f"Each line represents the running sum of {report.metrics_weight_label} with access to N destinations "
                f"at each travel time. The horizontal lines represent the total {report.metrics_weight_label} across all origins in the scenario. "
                f"The place where the curved line and horizontal line meet represents the travel time at which all of the {report.metrics_weight_label} has access to N destinations."
            )
            
            
            report.render_desc_text(ax_desc, body, self.title)
            


            g.set_titles(
                col_template="{col_name}", row_template="{row_name}"
            )
            g.set(xticks=ticks)
            for row_idx, row_axes in enumerate(g.axes):
                for col_idx,ax in enumerate(row_axes):
                # Get the existing title (which combines row and col strings)
                    current_title = ax.get_title()
                    mode = current_title.split("|")[1].strip()
                    poi = current_title.split("|")[0].strip()
                    if row_idx == 0: 
                        ax.set_title(f"{mode}\n{poi}, n={nth_destination[poi]}")
                    else:
                        ax.set_title(f"{poi}, n={nth_destination[poi]}")
                    if col_idx == 0:
                        ax.set_ylabel(f"{report.metrics_weight_label.replace('_', ' ').title()}\nwith Access")
                        ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
                    if row_idx == len(g.axes)-1:
                        ax.tick_params(axis='x', labelrotation=45)
                        ax.set_xlabel("Travel Time to\nNth Dest. (Minutes)")

            g.figure.set_size_inches(report.page_width, report.page_height)
            plt.tight_layout(rect=report.BOTTOM_RECT)
            pdfWriter.savefig()
