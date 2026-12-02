import math
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.colors
from matplotlib.ticker import StrMethodFormatter
import seaborn as sns

try:
    import arcpy
except ImportError:
    arcpy = None

from . import ChartContent

# TODO This is not working right. Needs fixing. The frequency count is too high, and there is an extra plot.
class HistogramChart(ChartContent):
    """Distribution of all distances or times"""
    title = "Histogram Chart"
    key = "histogram"

    def render(self, pdf: PdfPages, report) -> None:
        arcpy.AddMessage("Creating histogram figures.")
        rows = len(report.modes)
        columns = 1
        axesDict = self.create_figure_with_panels(report.figsize, rows, columns)
        for ax in axesDict.values():
            ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
        
        if len(report.poi_types) > 4:
            poi_string = ', '.join(report.poi_types[0:4]) + '\n' + ', '.join(report.poi_types[4:])
        else:
            poi_string = ', '.join(report.poi_types)
        descText = f"""Travel Time Distribution for all origins to network nodes in minutes.\nTravel network nodes are filtered to include only nodes that facilitate\naccess to one or more points of interest in the following POI categories:\n{poi_string}"""
        self.histogram_single_network(report, axesDict, pdf, descText)
        
    def histogram_single_network(self, report, axesDict:dict, pdfWriter: PdfPages, descText: str = None):
        """
            
            Args:
                pdf (pdfpages): pdf to write the figure to.
            Returns:
                None
        """
        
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
            sns.histplot(data=_dm_melt, x="value", bins=30, kde=True, ax=axesDict[axKey])
            if axIndx == len(report.modes)-1:
                axesDict[axKey].set_xlabel("Travel in Minutes from Origins")
            else:
                axesDict[axKey].get_xaxis().set_visible(False)
            axesDict[axKey].set_title(f"{report.mode_to_name[mode]}")
            axesDict[axKey].set_ylabel("Frequency of Network Nodes")


            axesDict["axDesc"].text(.03, .5, descText, ha='left',va='center')
        plt.tight_layout()
        pdfWriter.savefig()