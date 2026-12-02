

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
from matplotlib.ticker import StrMethodFormatter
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




class ReachableByOrigin(ChartContent):
    title = "Network Node Access Ratios"
    key = "node_overview"

    def render(self, pdf: PdfPages, report) -> None:
        arcpy.AddMessage("Creating reachable node figures.")
        rows = len(report.modes)
        columns = 1
        axesDict = self.create_figure_with_panels(report.figsize, rows, columns)
        for ax in axesDict.values():
            ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
        
        if len(report.poi_types) > 4:
            poi_string = ', '.join(report.poi_types[0:4]) + '\n' + ', '.join(report.poi_types[4:])
        else:
            poi_string = ', '.join(report.poi_types)
        descText = f"""Network Node Access: The relative number of travel network nodes accessible on the\nscenario network. The value is expressed as travel time along the x-axis,\nbased on the cumulative count of travel network nodes accessible up to a given travel time.\nThe error bands represent the standard deviation in total nodes for each origin.\nTravel network nodes are filtered to include only nodes that facilitate\naccess to one or more points of interest in the following POI categories:\n{poi_string}"""
        self.create_cumulative_plot(report, axesDict, pdf, 30, descText)
        
        
        axesDict = self.create_figure_with_panels(report.figsize, rows, columns)
        for ax in axesDict.values():
            ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
        descText = f"""Network Node Access: The relative number of travel network nodes accessible on the\nscenario network. The value is expressed as travel time along the x-axis,\nbased on the count of travel network nodes accessible within 30 second intervals.\nThe error bands represent the standard deviation in total nodes for each origin.\nTravel network nodes are filtered to include only nodes that facilitate\naccess to one or more points of interest in the following POI categories:\n{poi_string}"""
        self.create_intervals_plot(report, axesDict, pdf, 30, descText)

    
    def create_cumulative_plot(self, report, axesDict:dict, pdfWriter: PdfPages, total_minutes: float = 60, descText: str = None):

        poi_relevant_nodes = self.get_unique_poi_nodes_from_scenario(report)
        legendSet = False
        for axIndx, mode in enumerate(report.modes):
            axKey = f"ax{axIndx+1}"
            
            _dm= self.load_distance_matrix_from_scenario(report.project_folder, report.scenario_name, mode, report.network_type)
            dest_cols_to_melt = ["from"] + list(set(_dm.columns).intersection(poi_relevant_nodes))
            _dm = _dm[dest_cols_to_melt]
            _dm.set_index("from", inplace=True)
            _dm = _dm / 60
            _dm_melt = _dm[np.isfinite(_dm)].melt(ignore_index=False).reset_index()


            output_cumulative = []
            for i in np.arange(.5, total_minutes, .5):
                _temp_c = _dm_melt[_dm_melt["value"] <= i].groupby("from")["variable"].count().reset_index()
                _temp_c["time"] = i
                output_cumulative.append(_temp_c)

            cumulative = pd.concat(output_cumulative)


            sns.lineplot(data=cumulative, x = "time", y = "variable", errorbar="sd", ax=axesDict[axKey])

            
            if legendSet is False:
                handles, labels = axesDict[axKey].get_legend_handles_labels()
                axesDict["axLeg"].legend(handles, labels, title="Cumulative Node Count", ncol=1, loc='upper center')
                axesDict["axLeg"].set_axis_off()
                legendSet = True
            if axIndx == len(report.modes)-1:
                axesDict[axKey].set_xlabel("Travel in Minutes from Origins")
            else:
                axesDict[axKey].get_xaxis().set_visible(False)
            axesDict[axKey].set_title(f"{report.mode_to_name[mode]}")
            axesDict[axKey].set_ylabel(None)
            axesDict[axKey].yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))

            axesDict["axDesc"].text(.03, .5, descText, ha='left',va='center')
            
        plt.tight_layout()
        pdfWriter.savefig()

    def create_intervals_plot(self, report, axesDict:dict, pdfWriter: PdfPages, total_minutes: float = 60, descText: str = None):

        poi_relevant_nodes = self.get_unique_poi_nodes_from_scenario(report)
        legendSet = False
        for axIndx, mode in enumerate(report.modes):
            axKey = f"ax{axIndx+1}"
            
            _dm= self.load_distance_matrix_from_scenario(report.project_folder, report.scenario_name, mode, report.network_type)
            dest_cols_to_melt = ["from"] + list(set(_dm.columns).intersection(poi_relevant_nodes))
            _dm = _dm[dest_cols_to_melt]
            _dm.set_index("from", inplace=True)
            _dm = _dm / 60
            _dm_melt = _dm[np.isfinite(_dm)].melt(ignore_index=False).reset_index()

            output_interval = []
            i_prev = 0
            for i in np.arange(.5, total_minutes, .5):
                
                _temp_int = _dm_melt[(_dm_melt["value"] <= i) & (_dm_melt["value"] > i_prev)].groupby("from")["variable"].count().reset_index()
                
                _temp_int["time"] = i
                
                output_interval.append(_temp_int)
                i_prev = i

            intervals = pd.concat(output_interval)


            sns.lineplot(data=intervals, x = "time", y = "variable", errorbar="sd", ax=axesDict[axKey])

            
            if legendSet is False:
                handles, labels = axesDict[axKey].get_legend_handles_labels()
                axesDict["axLeg"].legend(handles, labels, title="Node Count within Time Interval (30 seconds)", ncol=1, loc='upper center')
                axesDict["axLeg"].set_axis_off()
                legendSet = True
            if axIndx == len(report.modes)-1:
                axesDict[axKey].set_xlabel("Travel in Minutes from Origins")
            else:
                axesDict[axKey].get_xaxis().set_visible(False)
            axesDict[axKey].set_title(f"{report.mode_to_name[mode]}")
            axesDict[axKey].set_ylabel(None)
            axesDict[axKey].yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))

            axesDict["axDesc"].text(.03, .5, descText, ha='left',va='center')
            
        plt.tight_layout()
        pdfWriter.savefig()
