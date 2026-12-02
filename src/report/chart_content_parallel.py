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

import arcpy


from . import ChartContent


class ParallelPoiChart(ChartContent):
    """Parallel coordinate plot of accessible POI counts across time thresholds."""
    title = "POI Access Change by Travel Time"
    title_single = "POI Access Change by Travel Time skipped (only one threshold selected)"
    key = "parallel_poi"

    def render(self, pdf: PdfPages, report) -> None:
        self.summary_total_pois_by_threshold(pdf, report)


    def summary_total_pois_by_threshold(self, pdf, report):
        """
            This function creates a parallel coordinate plot of the total number of POIs by type, mode, and threshold.
            Args:
                pdf (pdfpages): pdf to write the figure to
            Returns:
                None
        """
        arcpy.AddMessage("Total POIs by Threshold")
        # Page information is stored in the colors.json document 
        page_width = report.page_width
        page_height = report.page_height
        pal = report.report_settings["network_type_colors"]
        
        thresholds = [c for c in report.metrics_df.columns if isinstance(c, str) and c.startswith("within_")]
        thresholds_tick_labels = [f"Within {c.split('_')[-1]}" for c in thresholds]

        if len(report.poi_types) > 12:
            ncols = 4
            nrows = len(report.poi_types) // 4 + 1
        elif len(report.poi_types) > 8:
            ncols = 3
            nrows = len(report.poi_types) // 3 + 1
        elif len(report.poi_types) > 1:
            ncols = 2
            nrows = len(report.poi_types) // 2 + 1
        else:
            ncols = 1
            nrows = 1
        
        if len(thresholds) > 1:
            for mode in report.metrics_df["mode"].unique():
                arcpy.AddMessage(f"Mode: {report.mode_to_name[mode]}")
                # Weight each census block "count" by the population, sum everything and divide by total population
                # Create a new column of count * population, calculate the total population as another variable, then do the group by on the weighted column
                df_counts = report.metrics_df.copy()
                pre_val = report.schema_info["field_name_prenetwork"]
                post_val = report.schema_info["field_name_postnetwork"]
                total_population = df_counts.loc[(df_counts["mode"] == mode)&(df_counts["network"]==pre_val)&(df_counts["poi_type"]==df_counts["poi_type"].iloc[0]), report.metrics_weight].sum()
                for threshold in thresholds:
                    # Overwrite threshold counts with weighted by population versions, only in temp df_counts DataFrame
                    df_counts[threshold] = df_counts[threshold] * df_counts[report.metrics_weight]
                axes = self.create_figure_with_panels((page_width, page_height), nrows, ncols, len(report.poi_types))
                for index, poi_type in enumerate(report.poi_types):
                    # Calculate weighted by population values for each POI type graph
                    df_counts_by_poi = df_counts[(df_counts["mode"] == mode)&(df_counts["poi_type"] == poi_type)].groupby("network")[thresholds].sum() / total_population
                    
                    # Renaming for legend clarity
                    df_counts_by_poi = df_counts_by_poi.rename(index={pre_val: "Original Network", post_val: "Scenario Network"})
                    
                    # Reindex ensures the "Original" row is first, which Seaborn uses to determine legend order
                    new_order = ["Original Network", "Scenario Network"]
                    df_counts_by_poi = df_counts_by_poi.reindex(new_order) 
                    
                    # Create local limits for subplot
                    local_max = df_counts_by_poi.values.max()
                    local_min = df_counts_by_poi.values.min()
                    # Add a small buffer (10% of the range)
                    y_range = local_max - local_min
                    # If all values are the same, range is 0; provide a default buffer
                    buffer = (y_range * 0.1) if y_range > 0 else 0.1
                    y_limit_min = max(0, math.floor(local_min - buffer))
                    y_limit_max = math.ceil(local_max + buffer)
            
                    # Create 3 standardized ticks for this specific range
                    standard_ticks = np.linspace(y_limit_min, y_limit_max, 3)
                    
                    # Plot lines
                    sns.lineplot(data=df_counts_by_poi.transpose(),
                                 palette=pal,
                                 dashes = {"Original Network": "", "Scenario Network": (2, 2)},
                                 ax=axes[f"ax{index+1}"], 
                                 linewidth=2)
                    axes[f"ax{index+1}"].get_legend().remove()
                    
                    # Format axes
                    axes[f"ax{index+1}"].set_xticklabels(thresholds_tick_labels, rotation=45)
                    axes[f"ax{index+1}"].set_ylim([y_limit_min, y_limit_max])
                    axes[f"ax{index+1}"].set_yticks(standard_ticks)
                    axes[f"ax{index+1}"].yaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
                    axes[f"ax{index+1}"].vlines(thresholds, y_limit_min, y_limit_max, colors="k", alpha=.5, linewidth=1)
                    axes[f"ax{index+1}"].set_title(poi_type, fontsize=10)

                handles, labels = axes["ax1"].get_legend_handles_labels()
                axes["axLeg"].legend(handles, labels, title="Network Type", ncol=3, loc='upper center')
                axes["axLeg"].set_axis_off()
                   
                # desc_text = f""".\nMode: {report.mode_to_name[mode]}"""



                body = (
                    "POI Access Change by Travel Time: The number of points of interest accessible to the average resident at each travel time threshold, "
                    "POI type, and mode on the Original Network vs. Scenario Network"
                    )
                report.render_desc_text(axes["axDesc"], body, self.title, mode_name=report.mode_to_name[mode])
                
                
                #axes["axDesc"].text(.02, .5, desc_text, ha='left',va='center')

                plt.tight_layout(rect=report.BOTTOM_RECT)
                pdf.savefig()
        else:
            arcpy.AddMessage("Only one threshold has been selected. Skipping creation of parallel coordinate plots by threshold.")
            