"""
Full report to compare prenetwork and postnetwork
"""

from . import BaseReport

from . import AccessMaps
from . import LollipopChart
from . import ParallelPoiChart
from . import PopulationDistributionMap
from . import NodesChart
from . import StackedBarChart



class ChangeDualReport(BaseReport):
    """Full comparison report."""

    report_title = "Scenario Analysis"

    # List of uninstantiated content classes to execute in order
    report_content = [
        PopulationDistributionMap,
        NodesChart,
        LollipopChart,
        StackedBarChart,
        AccessMaps,
    ]

