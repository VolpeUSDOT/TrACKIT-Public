import math
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.colors
import seaborn as sns

try:
    import arcpy
except ImportError:
    arcpy = None

from . import ChartContent


class LollipopChart(ChartContent):
    """Cleveland dot plot / lollipop chart showing pre vs. post accessibility changes."""
    title = "Lollipop Chart"
    key = "lollipop"

    def render(self, pdf: PdfPages, report) -> None:
        self.summary_pre_post_change(pdf, report)
        
    def summary_pre_post_change(self, pdf, report):
        """
            This function creates a "cleveland dotplot" or "lollipop" chart of the pre and post total number of POIs (for cumulative)
            or pre and post travel times to destination (for dual) by POI type, mode, and threshold (for cumulative).
            Args:
                pdf (pdfpages): pdf to write the figure to.
            Returns:
                None
        """
        if report.metrics_type == report.METRIC_CUMULATIVE:
            arcpy.AddMessage("Total POIs from Original Network to Scenario Network by Threshold and Mode")
        elif report.metrics_type == report.METRIC_DUAL:
            arcpy.AddMessage("Change in Travel Time to Nth Destination between Original Network and Scenario Network by Threshold and Mode")
        
        # Page information is stored in the colors.json document
        page_width = report.page_width
        page_height = report.page_height

        
        raw_colors = report.report_settings.get("colors_for_categories", [])
        base_colors = list(raw_colors.values()) if isinstance(raw_colors, dict) else list(raw_colors)
        base_poi_labels = report.settings_info.get("abbrevs_for_categories", {})
        pal = {pt: base_colors[i] if i < len(base_colors) else "#808080" for i, pt in enumerate(report.poi_types)}
        poi_labels = {pt: base_poi_labels.get(pt, pt[:3].upper()) for pt in report.poi_types}
        label_to_poi = {v:k for k,v in poi_labels.items()}

        mode_to_name = {v:k for k,v in report.settings_info["mode_name_matching"].items()}
        
        # Create a List variable with the thresholds
        # Create a List variable with the number of threshold values
        if report.metrics_type == report.METRIC_CUMULATIVE:
            thresholds = [c for c in report.metrics_df_wide.columns if isinstance(c, str) and c.startswith("within_")]
            threshold_values = [int(c.strip("within_")) for c in report.metrics_df.columns if isinstance(c, str) and c.startswith("within_")]
            threshold_values_prefix = "within_"
        elif report.metrics_type == report.METRIC_DUAL:
            thresholds = ["travel_time_sec_pre", "travel_time_sec_post"]
            threshold_values = ["travel_time_sec"]
            threshold_values_prefix = ""
            nth_dict = dict(zip(report.metrics_df["poi_type"], report.metrics_df["nth_destination"]))
        
        for mode in report.metrics_df["mode"].unique():
            arcpy.AddMessage(f"Mode: {mode_to_name[mode]}")
            # Creates dataframe with pre- and postnetwork POI counts for selected mode, grouped by poi_type
            df_counts_wide = report.metrics_df_wide.copy()
            total_population = df_counts_wide.loc[(df_counts_wide["mode"] == mode)&(df_counts_wide["poi_type"]==df_counts_wide["poi_type"].iloc[0]), report.metrics_weight].sum()
            for threshold in thresholds:
                # Overwrite threshold counts with weighted by population versions, only in temp df_counts_wide DataFrame
                df_counts_wide[threshold] = df_counts_wide[threshold] * df_counts_wide[report.metrics_weight]
            df_counts = df_counts_wide[(df_counts_wide["mode"] == mode)].groupby("poi_type")[thresholds].sum() / total_population
            df_counts = df_counts.reset_index()
            df_counts["y"] = np.arange(len(df_counts))
            
            if report.metrics_type == report.METRIC_DUAL:
                df_counts["travel_time_sec_pre"] = df_counts["travel_time_sec_pre"] / 60.0
                df_counts["travel_time_sec_post"] = df_counts["travel_time_sec_post"] / 60.0

            # Subtract _pre columns from the _pre and _post columns in df_counts before feeding into the graph
            # NOTE: For dual, negative values (to the left of the 0-axis) are good and positive values (to the right of the 0-axis) are bad
            for t in threshold_values:
                df_counts[f"{threshold_values_prefix}{t}_post"] = df_counts[f"{threshold_values_prefix}{t}_post"] - df_counts[f"{threshold_values_prefix}{t}_pre"]
                df_counts[f"{threshold_values_prefix}{t}_pre"] = 0
            
            # Create a graphic with panels, one for each mode. The number of rows and columns are variable with number of thresholds. 
            row_count = int(math.ceil(len(threshold_values)/2))
            col_count = 2 if len(threshold_values) > 1 else 1
            axes = self.create_figure_with_panels((page_width, page_height), rows=row_count, columns=col_count, panels=len(threshold_values))
        
            # Create horizontal lines from the pre to post values for each poi_type
            counter = 1 
            for t in threshold_values:
                for i, row in df_counts.iterrows():
                    axes[f"ax{counter}"].hlines(y=row['y'], xmin=min(row[f"{threshold_values_prefix}{t}_pre"], row[f"{threshold_values_prefix}{t}_post"]), xmax=max(row[f"{threshold_values_prefix}{t}_pre"], row[f"{threshold_values_prefix}{t}_post"]), color=pal[row["poi_type"]], label=poi_labels[row["poi_type"]], linewidth=2, zorder=1)
                    axes[f"ax{counter}"].scatter(row[f"{threshold_values_prefix}{t}_post"], row["y"], color=pal[row["poi_type"]], marker=".", edgecolors="none", s=160, zorder=3)
                counter += 1
                        
            handles, labels = axes["ax1"].get_legend_handles_labels()
            if report.metrics_type == report.METRIC_CUMULATIVE:
                full_labels = [f"{label_to_poi.get(label, label)} ({label})" for label in labels]
            elif report.metrics_type == report.METRIC_DUAL:
                full_labels = [f"{label_to_poi.get(label, label)} ({label}, N={str(int(nth_dict.get(label_to_poi.get(label, label), 1)))})" for label in labels]
            else:
                full_labels = labels

            n_items = len(full_labels)

            # 1. Dynamically scale columns and target row depth
            if n_items <= 6:
                ncols = min(3, n_items)
                font_size = 9
                wrap_width = 32
            elif n_items <= 15:
                ncols = 4
                font_size = 8
                wrap_width = 24
            else:
                # Cap vertical depth at ~5-6 rows by spreading across more columns
                target_max_rows = 5
                ncols = min(6, math.ceil(n_items / target_max_rows))
                font_size = 7
                wrap_width = 18

            # 2. Wrap text so long labels do not push columns off-screen horizontally
            wrapped_labels = ["\n".join(textwrap.wrap(lbl, width=wrap_width)) for lbl in full_labels]

            # 3. Draw the legend with dynamic layout controls
            axes["axLeg"].legend(
                handles,
                wrapped_labels,
                title="POI Type",
                title_fontsize=font_size + 1,
                fontsize=font_size,
                ncols=ncols,                 # 'ncols' is standard; aliases 'ncol' in newer Matplotlib
                loc="upper center",
                bbox_to_anchor=(0.5, 1.0),   # Anchors inside the dedicated panel bounds
                columnspacing=1.0,           # Tightens spacing between columns
                labelspacing=0.4,            # Tightens spacing between rows
                handletextpad=0.5,           # Tightens gap between icon and text
                borderaxespad=0.2,
                frameon=True,
                fancybox=True
            )
            
            #axes["axLeg"].legend(handles, full_labels, title="POI Type", ncol=3, loc='upper center')
            axes["axLeg"].set_axis_off()
            
            counter = 1
            for t in threshold_values:
                if report.metrics_type == report.METRIC_CUMULATIVE:
                    axes[f"ax{counter}"].set_title(f"{t} Minutes", fontsize=10)
                    axes[f"ax{counter}"].set_xlabel("Difference in Average POI Count Reachable")
                elif report.metrics_type == report.METRIC_DUAL:
                    axes[f"ax{counter}"].set_title(f"Difference in Travel Time (min)", fontsize=10)
                    axes[f"ax{counter}"].set_xlabel("Difference in Travel Time to Nth Destination")
                axes[f"ax{counter}"].tick_params(axis='y')
                axes[f"ax{counter}"].set_yticks(df_counts["y"], labels)
                # Create local limits for subplot
                local_max = df_counts[f"{threshold_values_prefix}{t}_post"].max()
                local_min = df_counts[f"{threshold_values_prefix}{t}_post"].min()
                # Add a small buffer (10% of the range)
                x_range = local_max - local_min
                # If all values are the same, range is 0; provide a default buffer
                buffer = (x_range * 0.1) if x_range > 0 else 0.1
                x_limit_min = min(-0.1, local_min - buffer)
                x_limit_max = max(0.1, local_max + buffer)
                axes[f"ax{counter}"].xaxis.set_major_locator(mticker.MaxNLocator(nbins='auto', steps=[1, 2, 5, 10]))
                # axes[f"ax{counter}"].xaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
                # xticks = np.arange(0, max_val, 2)
                # xlabels = [int(round(x, 1)) for x in xticks]
                # axes[f"ax{counter}"].set_xticks(xticks, labels = xlabels)
                axes[f"ax{counter}"].set_xlim(x_limit_min, x_limit_max)
                axes[f"ax{counter}"].axvline(x=0, color='black', linewidth=0.5)
                counter += 1
                
            #if report.metrics_type == report.METRIC_CUMULATIVE:
            #    desc_text = f"""Lollipop Chart: Average change in the number of points of interest accessible\nto the average resident in each POI category for each travel time threshold.\nHorizontal lines show the average magnitude of change from the original network\nto the scenario network. Lines to the right of the 0-axis represent an average\nincrease in access; lines to the left of the 0-axis represent an average\ndecrease in access.\nMode: {mode_to_name[mode]}"""
            #elif report.metrics_type == report.METRIC_DUAL:
            #    desc_text = f"""Lollipop Chart: Average change in travel time to the Nth destination\nfor the average resident in each POI category. Horizontal lines show the average magnitude\nof change from the original network to the scenario network.\nLines to the right of the 0-axis represent an average increase in travel time (decrease in access);\nlines to the left of the 0-axis represent an average decrease in travel time (increase in access).\nMode: {mode_to_name[mode]}"""
            #axes["axDesc"].text(.02, .5, desc_text, ha='left',va='center')
            #plt.tight_layout()
            
            if report.metrics_type == report.METRIC_CUMULATIVE:
                body = (
                    "Average change in the number of points of interest accessible "
                    "to the average resident in each POI category for each travel time threshold. "
                    "Horizontal lines show the average magnitude of change from the original network "
                    "to the scenario network. Lines to the right of the 0-axis represent an average "
                    "increase in access; lines to the left of the 0-axis represent an average decrease in access."
                )
            elif report.metrics_type == report.METRIC_DUAL:
                body = (
                    "Average change in travel time to the Nth destination for the average "
                    "resident in each POI category. Horizontal lines show the average magnitude "
                    "of change from the original network to the scenario network. Lines to the right of the "
                    "0-axis represent an average increase in travel time (decrease in access); lines to the "
                    "left of the 0-axis represent an average decrease in travel time (increase in access)."
                )

            
            report.render_desc_text(axes["axDesc"], body, self.title, mode_name=report.mode_to_name[mode])

            
            # 4. Preserve page bottom margin
            plt.tight_layout(rect=report.BOTTOM_RECT)
            pdf.savefig()