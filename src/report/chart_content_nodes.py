

from statistics import mode
import textwrap

import textwrap

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker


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




class NodesChart(ChartContent):
    title = "Network Node Access Ratios"
    key = "node_overview"

    def render(self, pdf: PdfPages, report) -> None:
        rows = len(report.modes)
        columns = 1
        axesDict = self.create_figure_with_panels(report.figsize, rows, columns)
        for ax in axesDict.values():
            ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
        
        if len(report.poi_types) > 4:
            poi_string = ', '.join(report.poi_types[0:4]) + '\n' + ', '.join(report.poi_types[4:])
        else:
            poi_string = ', '.join(report.poi_types)

        body = (
                    "The relative number of travel network nodes accessible on the scenario network compared to the original network. "
                    "The value is expressed as a ratio by travel time along the x-axis, based on the cumulative count of travel network nodes accessible up to a given travel time. "
                    "When the line is below 1 there was a decrease in access. "
                    "Travel network nodes are filtered to include only nodes that facilitate access to one or more points of interest in the POI categories."
                )

        self.create_overview_plot(report, axesDict, pdf, 60, body, poi_string)

    
    def create_overview_plot(self, report, axesDict: dict, pdfWriter: PdfPages, total_minutes: float = 60, descText: str = None, poi_string=None):

        poi_relevant_nodes = self.get_unique_poi_nodes_from_scenario(report)
        legendSet = False

        for axIndx, mode in enumerate(report.modes):
            axKey = f"ax{axIndx+1}"
            output = {"X":[], "Y_PRENETWORK":[], "Y_POSTNETWORK":[], "POSTABOVE":[]}
            dm_pre = self.load_distance_matrix_from_scenario(report.project_folder, report.scenario_name, mode, "prenetwork")
            dest_cols_to_melt = ["from"] + list(set(dm_pre.columns).intersection(poi_relevant_nodes))
            dm_pre = dm_pre[dest_cols_to_melt]
            dm_pre.set_index("from", inplace=True)
            dm_post = self.load_distance_matrix_from_scenario(report.project_folder, report.scenario_name, mode, "postnetwork")
            dest_cols_to_melt = ["from"] + list(set(dm_post.columns).intersection(poi_relevant_nodes))
            dm_post = dm_post[dest_cols_to_melt]
            dm_post.set_index("from", inplace=True)
            dm_pre = dm_pre / 60
            dm_post = dm_post / 60
            v_pre = dm_pre.values
            v_post = dm_post.values
            fm_pre = np.isfinite(v_pre)
            fm_post = np.isfinite(v_post)


            for i in np.arange(.5, total_minutes, .5): 
                lta_pre = np.where((v_pre<=i) & fm_pre, 1, 0)
                lta_post = np.where((v_post<=i) & fm_post, 1, 0)
                output["X"].append(i)
                output["Y_PRENETWORK"].append(np.sum(lta_pre))
                output["Y_POSTNETWORK"].append(np.sum(lta_post))
                if np.sum(lta_pre) < np.sum(lta_post):
                    output["POSTABOVE"].append("ABOVE")
                else:
                    output["POSTABOVE"].append("BELOW")

            df_output = pd.DataFrame(output)
            df_output["Y_POSTNETWORK_SQRT"] = np.sqrt(df_output["Y_PRENETWORK"])
            df_output["Y_PRENETWORK_SQRT"] = np.sqrt(df_output["Y_POSTNETWORK"])
            minoriginal = min(df_output["Y_PRENETWORK"].min(), df_output["Y_POSTNETWORK"].min())
            maxoriginal = max(df_output["Y_PRENETWORK"].max(), df_output["Y_POSTNETWORK"].max())
            interval = int((maxoriginal - minoriginal) / 5)
            zerostoadd = 10 ** (len(str(interval))-1)
            interval = helper_functions.round_place(interval, zerostoadd)

            interval = max(1, int(interval))  # <--- ADD SAFEGUARD
            ticks = [i for i in range(0, int(maxoriginal)+interval, interval)]

            ticks_sqrt = [np.sqrt(x) for x in ticks]
            ticks_labels = [format(int(x), ',') for x in ticks]
            
            axesDict[axKey].plot(df_output["X"], df_output["Y_POSTNETWORK"] / df_output["Y_PRENETWORK"],
                                color="k", lw=1, label="Scenario Network to Original Network")
            handles, labels = axesDict[axKey].get_legend_handles_labels()
            if legendSet is False:
                axesDict["axLeg"].legend(handles, labels, title="Ratio", ncol=1, loc='upper center')
                axesDict["axLeg"].set_axis_off()
                legendSet = True
            if axIndx == len(report.modes)-1:
                axesDict[axKey].set_xlabel("Travel in Minutes from Origins")
            else:
                axesDict[axKey].get_xaxis().set_visible(False)
            axesDict[axKey].set_title(f"{report.mode_to_name[mode]}")
            
            #axesDict[axKey].set_ylabel("Ratio")
            # safe division: produce float series with NaN where denom == 0
            ratio = df_output["Y_POSTNETWORK"].astype(float).div(df_output["Y_PRENETWORK"].replace(0, np.nan))
            # drop NaN/inf for computing limits
            ratio_clean = ratio.replace([np.inf, -np.inf], np.nan).dropna()
            if not ratio_clean.empty:
                max_val = ratio_clean.max()
                min_val = ratio_clean.min()
                axesDict[axKey].set_ylim([round(min_val - 0.2, 1), round(max_val + 0.2, 1)])
            else:
                # fallback to a sensible default around 1.0 when no valid ratio data
                axesDict[axKey].set_ylim([0.95, 1.05])
            
            axesDict[axKey].yaxis.set_major_locator(mticker.MultipleLocator(0.1))
            
            axesDict[axKey].hlines(1, 0, total_minutes, colors='k', linestyles='dashed', alpha=.5, lw=.5)

            # if descText is None:
            #     descText = f"This figure shows a plot of the ratio of number of postnetwork nodes\n to prenetwork nodes in the minutes interval along thex-axis.\nThe total is cumulative. When the line is below 1\nthere was a decrease in access.\nMode: {mode}"
            # axesDict["axDesc"].text(.03, .5, descText, ha='left',va='center')
        
        report.render_desc_text(axesDict["axDesc"], descText, self.title, poi_type_str=poi_string)
            
        plt.tight_layout(rect=report.BOTTOM_RECT)
        pdfWriter.savefig()
