"""
Full report to compare prenetwork and postnetwork
"""

from . import BaseReport
from . import PopulationDistributionMap
from . import ReachablePOICountByOrigin
from . import AccessMaps
from . import CumuPOICountByOrigin
from . import CumulativePopulationbyTravelTime
# from . import ReachableOriginCountByPOI
# from . import ReachableOriginWeightByPOI
# from . import ReachablePOIByOriginWeight


class SingleNetworkReportDual(BaseReport):
    """Full comparison report."""

    report_title = "Single Network Conditions"

    # List of uninstantiated section classes to execute in order
    report_content = [
        PopulationDistributionMap,
        ReachablePOICountByOrigin,
        CumulativePopulationbyTravelTime,
        AccessMaps
        # ReachablePOIByOriginWeight,
        # ReachableOriginCountByPOI,
        # ReachableOriginWeightByPOI
    ]

    def __init__(self, projectFolder, scenarioName, metricsFolder, metrics, section_classes = None, scratchFolder = None, metrics_type = "cumulative", metrics_weight = None, metrics_weight_label = None, metrics_run_name = None, network_type = None):
        super().__init__(projectFolder, scenarioName, metricsFolder, metrics, section_classes, scratchFolder, metrics_type, metrics_weight, metrics_weight_label, metrics_run_name, network_type)

        self.is_single_network = True
        
        if self.network_type is not None:
            if "prenetwork" in self.network_type:
                self.report_title = "Current Conditions Report"
            elif "postnetwork" in self.network_type:
                self.report_title = "Scenario Conditions Report"

